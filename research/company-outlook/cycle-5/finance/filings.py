"""Check original SEC filings and measure related-company exposure after grading."""

import gzip
import sys
from collections import defaultdict
from decimal import Decimal as D
from hashlib import sha256
from statistics import median

from review import (
    CAPEX,
    CASH,
    HERE,
    MATH,
    MODELS,
    PHASES,
    ROOT,
    baseline,
    day,
    forecast,
    inspect_overlap,
    key,
    read,
    save,
    statements,
)

MM = D(10**6)
URLS = {r["url"].split("/")[-2]: r for r in read(HERE / "filings-sources.csv")}
SIGNED = {
    "0000023082-12-000039": ("2740", "1254", "1486"),
    "0001437749-13-003794": ("3.233475", "0.234807", "2.998668"),
    "0001156174-13-000002": ("0.446166", "0.288631", "0.157535"),
    "0001185185-13-000714": ("5.855", "1.900", "3.955"),
}


def link(r):
    url = URLS[r["accession"].replace("-", "")]["url"]
    assert "/data/" + str(int(r["cik"])) + "/" in url
    return url


def verify():
    root = HERE.parents[3] / ".runtime/f011-cycle5-finance"
    for accession, r in URLS.items():
        filename = r["url"].split("/")[-1] + ".gz"
        file = root / (accession + "_" + filename)
        data = gzip.decompress((file if file.exists() else root / filename).read_bytes())
        assert sha256(data).hexdigest() == r["sha256_raw_htm"]


def ownership(phase, paths, original, calls):
    # Prespecified check on the wider population.
    prior = {}
    for (end, sales, cash), members in inspect_overlap([paths]):
        for cik, acc in members.items():
            prior[acc] = (cik, end, sales, cash)
    attempts = {r["accession"]: r for r in read(ROOT / f"{phase}-attempts.csv")}
    tagged = {acc for acc in prior if attempts[acc]["reason"] == "possible_shared_operations"}
    found = {acc for acc in prior if attempts[acc]["reason"] == "forecast"}
    print(phase, "sales and cash matches", len(prior), "quarantined", len(tagged), "forecast", len(found))

    # Broader diagnostic across actual target or peer positions, with no equal-income requirement.
    linked = defaultdict(list)
    used = {(int(r["year"]), k) for r in calls for k in [r["cik"], *r["peers"].split()]}
    incomplete = {"0001193125-13-233505", "0001193125-13-109839"}
    signed = set()
    for k in sorted(used):
        item = original[k]
        metrics = baseline(item)
        debt = {
            tag: value
            for tag, start, end, value in item["facts"]
            if tag.startswith("LongTermDebt") and not start and end == item["end"]
        }
        if debt.get("LongTermDebtCurrent", 0) < 0:
            signed.add(item["accession"])
            assert debt["LongTermDebt"] > 0
            assert ("LongTermDebtNoncurrent" not in debt) == (item["accession"] in incomplete)
        linked[item["end"], metrics["sales"]].append(item)
    assert signed == (set(SIGNED) | incomplete if phase == "early" else set())
    duplicates = []
    for (end, sales), members in sorted(linked.items()):
        if len(members) == 1:
            continue
        assert len(members) == 2
        for i, r in enumerate(members):
            other = members[1 - i]
            m = baseline(r)
            duplicates.append(
                {
                    "phase": phase,
                    "year": r["year"],
                    "fiscal": day(end),
                    "cik": r["cik"],
                    "issuer": r["name"],
                    "other": other["cik"],
                    "sales_usd_m": sales / MM,
                    "net_usd_m": m["net"] / MM,
                    "ocf_usd_m": m["cash"] / MM,
                    "equal_cash": int(m["cash"] == baseline(other)["cash"]),
                    "filed": day(r["filed"]),
                    "url": link(r),
                }
            )
    assert {r["url"].split("/")[-2] for r in duplicates if r["equal_cash"]} == {
        a.replace("-", "") for a in found
    }
    return duplicates


def sensitivity(phase, pairs, calls):
    graded = [r for r in calls if r["phase"] == phase and r["actual"]]

    def affected(call, scope):
        group = [call["cik"], *call["peers"].split()]

        def member(p):
            return p["cik"] in group and (
                scope == "all_years"
                or (
                    str(p["year"]) == call["year"]
                    and (
                        scope == "same_year"
                        or (scope == "sales_cash" and p["equal_cash"])
                        or (scope == "both_present" and p["other"] in group)
                    )
                )
            )

        return any(member(p) for p in pairs)

    for scope in ("none", "sales_cash", "both_present", "same_year", "all_years"):
        keep = [r for r in graded if not affected(r, scope)]
        stats = {m: sum(r[m] == r["actual"] for r in keep) for m in MODELS}
        yield {
            "phase": phase,
            "excluded": scope,
            "removed": len(graded) - len(keep),
            "kept": len(keep),
            **stats,
        }


def debt(original):
    found = []
    for r in original.values():
        if r["accession"] not in SIGNED:
            continue
        total, current, noncurrent = map(D, SIGNED[r["accession"]])
        get, _, _ = MATH["from_usd"](r)
        assert get("LongTermDebt", instant=True)[-1] == total * MM
        assert get("LongTermDebtCurrent", instant=True)[-1] == -current * MM
        assert get("LongTermDebtNoncurrent", instant=True)[-1] == noncurrent * MM
        assert total == current + noncurrent and current > 0
        found.append(
            {
                "issuer": r["name"],
                "filed": day(r["filed"]),
                "total_usd_m": total,
                "short_term_or_current": current,
                "noncurrent": noncurrent,
                "url": link(r),
            }
        )
    assert len(found) == len(SIGNED)
    save("signed-debt.csv", found)


def examples(original, calls):
    # Two absent metrics, and two possible definitions of long-term debt.
    for cik in ("0000087347", "0001320695"):
        record = original[2025, cik]
        link(record)
        get, sales, _ = MATH["from_usd"](record)
        attempt = next(r for r in read(ROOT / "final-attempts.csv") if key(r) == (2025, cik))
        assert attempt["reason"] == "target_missing_metrics" and not attempt["sales_check"]
        if cik == "0000087347":
            assert attempt["gaps"] == "debt_to_revenue_percent" and sales[-1] == 36289 * MM
            assert (
                get("LongTermDebt", instant=True)[-1]
                is get("LongTermDebtCurrent", instant=True)[-1]
                is None
            )
            assert get("LongTermDebtNoncurrent", instant=True)[-1] == 11023 * MM
        else:
            assert attempt["gaps"] == "free_cash_flow_margin_percent" and sales[-1] == 3354 * MM
            assert get(CASH)[-1] == D("265.8") * MM and get(*CAPEX)[-1] is None
            assert get(CASH)[-1] / MM - D("139.7") == D("126.1")
    call = next(r for r in calls if key(r) == (2021, "0001809519"))
    for cik, inputs in (
        ("0001809519", ("681.126", "7.029", "659.888")),
        ("0001828016", ("2209.8", "104.6", "2209.8")),
    ):
        record = original[2021, cik]
        link(record)
        get, _, _ = MATH["from_usd"](record)
        assert tuple(
            get(tag, instant=True)[-1] / MM
            for tag in ("LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent")
        ) == tuple(map(D, inputs))
    keys = [(2021, cik) for cik in [call["cik"], *call["peers"].split()]]
    members = [baseline(original[k]) for k in keys]
    for k in range(len(members)):
        members[k]["single"] = members[k]["by_pair"]
        for i, m in enumerate(members):
            if i != k:
                m["single"] = m["m"]
        print("Substitute only", keys[k], forecast(members, "single")[0]["score"])
    assert forecast(members)[0]["score"] == D("34.7")
    assert forecast(members, "by_pair")[0]["score"] == D("35.1")


def investment(original, calls):
    readings = read(HERE / "filings-inputs.csv")
    call = next(r for r in calls if key(r) == (2025, "0001869198"))
    ids = [call["cik"], *call["peers"].split()]
    after = {
        key(r): r
        for r in statements(ROOT / "final-actual.jsonl.gz")
        if r["year"] == 2025 and r["cik"] in ids
    }
    for kind, records in (("baseline", original), ("outcome", after)):
        data = [f for f in readings if f["kind"] == kind]
        assert [f["cik"] for f in data] == ids
        sales = [D(f["sales"]) for f in data]
        growth = [100 * (s / D(f["prior_sales"]) - 1) for s, f in zip(sales, data, strict=True)]
        margins = [100 * D(f["income"]) / s for s, f in zip(sales, data, strict=True)]
        for f in data:
            r = records[key(f)]
            link(r)
            assert (
                f["filed"] == day(r["filed"])
                and f["fiscal"] == day(r["end"])
                and f["accession"] == r["accession"]
            )
            _, rev, net = MATH["from_usd"](r)
            prev = MATH["from_usd"](r, True)[1]
            assert (
                rev[-1] / MM == D(f["sales"])
                and prev[-1] / MM == D(f["prior_sales"])
                and net[-1] / MM == D(f["income"])
            )
            if kind == "baseline":
                m = baseline(r)
                assert m["cash"] / MM == D(f["ocf"]) and m["capex"] / MM == D(f["capex"])
                assert m["m"]["leverage"] == -100 * D(f["debt"]) / D(f["sales"])
        leads = {k: v[0] - median(v[1:]) for k, v in (("growth", growth), ("margin", margins))}
        print(kind, "growth and margin gaps", leads)
        assert leads["growth"] > 1 and leads["margin"] > D(".5")
    m = [baseline(original[2025, k]) for k in ids]
    as_is, gaps = forecast(m)
    assert as_is["v6"] == call["actual"] == "positive" and as_is["cash_persistence"] == "neutral"
    assert gaps["operating_cash"] > 0 and gaps["cash"] < 0
    for r in m:
        r["company"] = dict(r["m"])
    expanded = m[0]["cash"] - m[0]["capex"] + D("207.421") * MM + D("15.577") * MM
    assert expanded == D("273.580") * MM
    m[0]["company"]["cash"] = 100 * expanded / m[0]["sales"]
    other, alternate = forecast(m, "company")
    assert other["cash_persistence"] == "positive"
    print("Life Time FCF gap", gaps["cash"], "including sales proceeds", alternate["cash"])


def run():
    calls = read(HERE / "calls.csv")
    pairs = []
    for phase in PHASES:
        path = ROOT / f"{phase}-baseline.jsonl.gz"
        original = {key(r): r for r in statements(path)}
        pairs.extend(ownership(phase, path, original, [r for r in calls if r["phase"] == phase]))
        if phase == "early":
            debt(original)
        else:
            examples(original, calls)
            investment(original, calls)
    save("affiliates.csv", pairs)
    save("affiliates-impact.csv", [r for p in PHASES for r in sensitivity(p, pairs, calls)])
    if sys.argv[1:] == ["--sources"]:
        verify()
    print(len(URLS), "original filings in the supporting manifest")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions are required.")
    run()
