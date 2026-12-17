"""Independent arithmetic and attribution review after immutable forecast and settlement locks."""

import gzip
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal as D
from hashlib import sha256
from statistics import median

from audit import normalize, sign
from extracts import rows, save
from obtain import R
from overseas import WAVES, B


def seal(B=B, WAVES=WAVES):
    times = []
    for prefix in ("design", "method", "forecasts", *WAVES):
        for line in (B / f"{prefix}.sha256").read_text().splitlines():
            h, p = line.split("  ")
            assert sha256((B / p).read_bytes()).hexdigest() == h
        times.append((B / f"{prefix}.utc").read_text())
    assert sorted(set(times)) == times


def pull(item, sources):
    k = item["k"]
    y = item["y"]
    rec = sources[k]
    if rec["status"] != "ok":
        assert not item["values"]
        return
    raw = gzip.decompress((R / "f011-cycle11/vault" / f"{k}.gz").read_bytes())
    assert sha256(raw).hexdigest() == rec["digest"]
    doc = json.loads(raw)
    assert int(doc["cik"]) == int(k)
    actual = []
    instant = {"Assets", "PropertyPlantAndEquipmentNet", "PropertyPlantAndEquipment"}
    fields = {
        "Revenue",
        "Revenues",
        "SalesRevenueNet",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "NetIncomeLoss",
        "ProfitLoss",
        "ProfitLossAttributableToOwnersOfParent",
    } | instant
    for tax in ("ifrs-full", "us-gaap"):
        for tag, data in doc["facts"].get(tax, {}).items():
            if tag not in fields:
                continue
            for currency, observations in data["units"].items():
                if not re.fullmatch("[a-zA-Z]{3}", currency):
                    continue
                for obs in observations:
                    if (
                        obs.get("accn") != item["acc"]
                        or obs["filed"].replace("-", "") != item["filed"]
                    ):
                        continue
                    if obs["form"] != item["form"] or obs.get("fp") != "FY":
                        continue
                    end = obs["end"]
                    if end not in (f"{y - 1}-12-31", f"{y}-12-31"):
                        continue
                    if obs.get("start") != (
                        None if tag in instant else end[:4] + "-01-01"
                    ):
                        continue
                    actual.append(
                        (tax, currency.upper(), tag, int(end[:4]), obs["val"])
                    )
    assert Counter(actual) == Counter(tuple(x) for x in item["values"])


def decode(item):
    periods = defaultdict(dict)
    for tax, unit, tag, y, x in item["values"]:
        assert (
            type(x) in [int, float]
            and D(str(x)).is_finite()
            and y in (item["y"], item["y"] - 1)
        )
        periods[tax, unit].setdefault((tag, y), set()).add(D(str(x)))
    choices = []
    for (tax, unit), series in periods.items():
        year = item["y"]

        def read(*keys, lag=0, series=series, year=year):
            values = set().union(*(series.get((k, year - lag), set()) for k in keys))
            return values.pop() if len(values) == 1 else None

        us = tax == "us-gaap"
        rev = (
            [
                "Revenues",
                "SalesRevenueNet",
                "RevenueFromContractWithCustomerExcludingAssessedTax",
            ]
            if us
            else ["Revenue"]
        )
        common = {t for t in rev if (t, year) in series and (t, year - 1) in series}
        if not common:
            continue
        rev.append("RevenueFromContractWithCustomerIncludingAssessedTax")
        s0, s1 = read(*rev, lag=1), read(*rev)
        parent = read(
            "NetIncomeLoss" if us else "ProfitLossAttributableToOwnersOfParent"
        )
        if None in (s0, s1, parent) or min(s0, s1) <= 0:
            continue
        ppe = read(
            "PropertyPlantAndEquipmentNet" if us else "PropertyPlantAndEquipment", lag=1
        )
        total = read("Assets", lag=1)
        cap = (
            ppe / total
            if ppe is not None and ppe >= 0 and total and total > 0
            else None
        )
        choices.append(
            {
                "k": item["k"],
                "tax": tax,
                "unit": unit,
                "sic": item["sic"],
                "sales": s1,
                "prior": s0,
                "parent": parent,
                "group": read("ProfitLoss"),
                "cap": cap,
                "tags": common,
                "acc": item["acc"],
            }
        )
    if len(choices) == 1:
        d = choices[0]
        for key, raw in [
            ("sales", "sales"),
            ("prior", "prior"),
            ("parent", "ni"),
            ("group", "group"),
        ]:
            assert d[key] == (D(str(item[raw])) if item[raw] is not None else None)
        return d
    return None


def compare(items, mode="owner"):
    if len(items) < 2:
        return "", None, None
    if mode == "strict" and any(r["group"] is None for r in items):
        return "", None, None

    def diff(vals):
        return vals[0] - median(vals[1:])

    g = diff([100 * (r["sales"] - r["prior"]) / r["prior"] for r in items])
    m = diff(
        [
            100
            * (r["parent"] if mode == "owner" or r["group"] is None else r["group"])
            / r["sales"]
            for r in items
        ]
    )
    return sign(g, m), g, m


def affiliation(y, ids):
    if y == 2021 and {"0001533232", "0001791863"}.issubset(ids):
        return "control"
    if y == 2018 and {"0001207179", "0001415916"}.issubset(ids):
        return "equity"
    return ""


def wave(y, raw=False):
    sources = {r["k"]: r for r in rows(B / "sources.csv")}
    roster = {
        r["k"]: r
        for r in rows(B / "population.csv")
        if not r["reason"] and int(r["y"]) == y
    }
    base = json.loads(gzip.decompress((B / f"base-{y}.json.gz").read_bytes()))
    observed = json.loads(gzip.decompress((B / f"outcome-{y}.json.gz").read_bytes()))
    ledger = rows(B / f"grades-{y}.csv")
    assert set(roster) == {r["k"] for r in base}
    assert set(roster).isdisjoint((B.parent / "excluded.txt").read_text().split())
    valid, done = {}, {}
    by_pool = defaultdict(list)
    for record in base:
        k = record["k"]
        assert record["y"] == y and all(
            record[t] == roster[k][t] for t in ["acc", "sic", "filed", "form"]
        )
        if raw:
            pull(record, sources)
        x = decode(record)
        if not x:
            continue
        valid[k] = x
        by_pool[x["sic"], x["tax"], x["unit"]].append(x)
    issued = {}
    for group in by_pool.values():
        n = Counter(x["sales"] for x in group)
        ok = [x for x in group if n[x["sales"]] == 1]
        if len(ok) < 3:
            continue
        for x in ok:
            issued[x["k"]] = [z for z in ok if z != x]
    assert set(issued) == set(observed) == {r["cik"] for r in ledger}
    for k, r in observed.items():
        if "values" not in r:
            assert r["error"] == "absent_changed_or_joint"
            continue
        assert r["y"] == y + 1 and r["form"] == roster[k]["form"]
        if raw:
            pull(r, sources)
        x = decode(r)
        if (
            x
            and x["tax"] == valid[k]["tax"]
            and x["unit"] == valid[k]["unit"]
            and x["tags"] & valid[k]["tags"]
            and x["prior"] == valid[k]["sales"]
        ):
            assert "error" not in r
            done[k] = x
        else:
            assert "error" in r
    yield from check(y, valid, done, ledger, roster, issued)


def check(y, valid, done, ledger, roster, issued):
    for r in ledger:
        k = r["cik"]
        x = valid[k]

        def size(z, x=x):
            return max(x["sales"], z["sales"]) / min(x["sales"], z["sales"]), z["k"]

        origin = sorted(issued[k], key=size)[:2]
        proposed = [
            a for a in issued[k] if a["cap"] is not None and x["cap"] is not None
        ]
        proposed = (
            sorted(proposed, key=lambda z: (abs(x["cap"] - z["cap"]), *size(z)))[:2]
            if len(proposed) >= 2
            else []
        )
        assert [a["k"] for a in origin] == r["peers"].split()
        assert [a["k"] for a in proposed] == r["proposed"].split()
        original = [x, *origin]
        other = [x, *proposed]
        base_call, g, m = compare(original)
        test, _g2, m2 = compare(original, "partial")
        tier = sum(compare([x, alt])[0] == base_call for alt in origin)
        tests = {
            "persistence": base_call,
            "normalized": test,
            "strict": compare(original, "strict")[0],
            "peer": compare(other)[0],
            "combined": compare(other, "partial")[0],
            "agree": base_call if tier == 2 else "",
            "neutral": "neutral",
            "tier": str(tier),
        }
        assert all(r[j] == v for j, v in tests.items())
        ids = [a["k"] for a in original]
        if all(i in done for i in ids):
            grade, og, om = compare([done[i] for i in ids])
        else:
            grade, og, om = "", None, None
        assert grade == r["actual"] and bool(r["missing"]) == bool(not grade)
        yield dict(
            year=y,
            target=k,
            name=roster[k]["name"],
            sic=x["sic"],
            currency=x["unit"],
            taxonomy=x["tax"],
            peers=r["peers"],
            proposed=r["proposed"],
            member_set=" ".join(sorted(ids)),
            link=affiliation(y, ids),
            growth_gap=g,
            owner_gap=m,
            partial_gap=m2,
            sales=x["sales"],
            prior=x["prior"],
            parent=x["parent"],
            group=x["group"],
            **tests,
            observed_growth_gap=og,
            observed_margin_gap=om,
            actual=grade,
        )


if __name__ == "__main__":
    seal()
    all_rows = []
    for y in WAVES:
        sample = list(wave(y, "--sources" in sys.argv))
        good = [r for r in sample if r["actual"]]
        print(
            y,
            len(sample),
            len(good),
            len({r["member_set"] for r in good}),
            Counter(r["link"] for r in good),
        )
        for name in (
            "persistence",
            "normalized",
            "strict",
            "peer",
            "combined",
            "agree",
            "neutral",
        ):
            print(
                name,
                sum(r[name] == r["actual"] for r in good),
                sum(bool(r[name]) for r in good),
            )
        all_rows.extend(sample)
    save("foreign-checks.csv", map(normalize, all_rows))
