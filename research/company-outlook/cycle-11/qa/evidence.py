"""Reviewer implementation. No application, forecasting or finance imports."""

from pathlib import Path
import gzip, csv, collections, json, math, hashlib, re, itertools, datetime
from statistics import median
from decimal import Decimal

P = Path(__file__).resolve().parents[1]
R = P.parents[2] / ".runtime"
W = R / "f011-cycle11"
F = R / "f011-cycle11-forward"


def table(f):
    with (P / f).open(newline="") as fp:
        return list(csv.DictReader(fp))


def digest(b):
    return hashlib.sha256(b).hexdigest()


def packed(f):
    with gzip.open(P / f) as fp:
        return json.load(fp)


def check_hashes():
    for f, root in [
        (W / "prior.sha256", P.parent),
        (W / "app.sha256", P.parents[2]),
    ] + [
        (p, p.parent)
        for s in [".", "blind", "quarter", "forward", "finance"]
        for p in (P / s).glob("*.sha256")
    ]:
        for line in f.read_text().splitlines():
            h, path = line.split("  ", 1)
            assert digest((root / path).read_bytes()) == h, (f, path)
        print(f.parent.name, f.name, len(f.read_text().splitlines()))
    for directory, files in [
        ("blind", "design method forecasts 2018 2021 2024"),
        ("quarter", "design method forecasts 2011 2019 2026"),
        ("forward", "design membership registration"),
    ]:
        stamps = [
            datetime.datetime.fromisoformat(
                (P / directory / (s + ".utc")).read_text().strip()
            )
            for s in files.split()
        ]
        assert all(x < y for x, y in itertools.pairwise(stamps))


def direction(g, m):
    if g > 1 + 1e-10 and m > 0.5 + 1e-10:
        return "positive"
    if g < -1 - 1e-10 and m < -0.5 - 1e-10:
        return "negative"
    return "neutral"


def diff(values):
    return values[0] - median(values[1:])


def gaps(
    records,
    method="base",
    sales="sales",
    prev="prior",
    profit="ni",
    consolidated="group",
):
    if len(records) < 2:
        return
    gain = []
    income = []
    for row in records:
        x, y = row[sales], row[prev]
        a, b = row[profit], row[consolidated]
        if method == "strict" and b is None:
            return
        gain.append(100 * (x - y) / y)
        income.append(100 * (a if method == "base" or b is None else b) / x)
    return diff(gain), diff(income)


def call(*a, **kw):
    z = gaps(*a, **kw)
    return direction(*z) if z else None


def controls():
    seen = set()
    for a, b in zip(table("controls.csv"), table("controls-results.csv"), strict=True):
        assert a["id"] == b["id"]
        s, t, e, g, tx, d = key = tuple(
            Decimal(a[k]) if a[k] else None
            for k in [
                "prior",
                "current",
                "owner",
                "consolidated",
                "transaction",
                "debt",
            ]
        )
        assert key not in seen
        seen.add(key)

        def side(earn):
            return direction(float(100 * (t - s) / s), float(100 * earn / t - 5))

        for k, v in dict(
            base=side(e),
            partial=side(g if g is not None else e),
            strict=side(g) if g is not None else "",
            review=str(int(tx * 20 > t)),
        ).items():
            assert a[k] == b[k] == v
        assert (
            float(a["debt_points"])
            == float(b["debt_points"])
            == round(max(0, 1 - 100 * d / t / 30), 1)
        )
    print("independent controls", len(seen))
    assert len(seen) >= 1000


def roster():
    archives = {}
    for cycle in range(2, 8):
        f = P.parent / f"cycle-{cycle}/sources.csv"
        if f.exists():
            for r in table(f):
                name = r.get("cik_or_quarter", "")
                if re.fullmatch("[0-9]{4}q[1234]", name) and r.get("archive"):
                    archives[name] = r
    print("metadata archives", len(archives))
    assert archives
    out = {}
    for name, r in sorted(archives.items()):
        raw = gzip.decompress((R / r["archive"] / (name + ".gz")).read_bytes())
        assert digest(raw) == r["sha256_raw_json_or_sub_txt"]
        for record in csv.DictReader(
            raw.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            date = record["filed"]
            k = record["cik"].zfill(10)
            if record["form"] == "10-Q":
                yr = int(date[:4])
                if date[4:] >= "1001":
                    kind = "Q3"
                elif (
                    "0701" <= date[4:] <= "0915"
                    and record["period"] == str(yr) + "0630"
                    and record["fp"] == "Q2"
                ):
                    kind = "Q2"
                else:
                    continue
            elif (
                record["form"] in {"20-F", "40-F"}
                and record["fp"] == "FY"
                and date[4:] <= "0630"
            ):
                yr = int(date[:4]) - 1
                kind = "FY"
                if record["period"] != str(yr) + "1231":
                    continue
            else:
                continue
            ident = (kind, yr, k)
            if ident not in out or (record["accepted"], record["adsh"]) < (
                out[ident]["accepted"],
                out[ident]["adsh"],
            ):
                out[ident] = record
    return out


GAAP = {
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    "SalesRevenueNet",
}
TAX = "RevenueFromContractWithCustomerIncludingAssessedTax"
BAL = {"Assets", "PropertyPlantAndEquipment", "PropertyPlantAndEquipmentNet"}


def facts(raw, doc, y, qtr):
    vals = []
    if not raw:
        return vals
    for scheme, tags in raw["facts"].items():
        if scheme not in ("us-gaap", "ifrs-full") or (qtr and scheme != "us-gaap"):
            continue
        wanted = GAAP | {
            TAX,
            "NetIncomeLoss",
            "ProfitLoss",
            "PropertyPlantAndEquipmentNet",
            "Assets",
        }
        if not qtr:
            wanted |= {
                "Revenue",
                "ProfitLossAttributableToOwnersOfParent",
                "PropertyPlantAndEquipment",
            }
        for tag in wanted & set(tags):
            for unit, arr in tags[tag]["units"].items():
                if not re.fullmatch("[a-zA-Z]{3}", unit) or (
                    qtr and unit.upper() != "USD"
                ):
                    continue
                for obj in arr:
                    if (
                        obj["accn"] != doc["adsh"]
                        or obj["filed"].replace("-", "") != doc["filed"]
                        or obj["form"] != doc["form"]
                        or obj.get("fp") != doc["fp"]
                    ):
                        continue
                    z = int(obj["end"][:4])
                    if z not in {y, y - 1}:
                        continue
                    if tag in BAL:
                        if qtr and z != y - 1:
                            continue
                        start = None
                        end = f"{z}-12-31"
                    else:
                        m, n = {
                            None: ("01-01", "12-31"),
                            2: ("04-01", "06-30"),
                            3: ("07-01", "09-30"),
                        }[qtr]
                        start = f"{z}-{m}"
                        end = f"{z}-{n}"
                    if (obj.get("start"), obj["end"]) == (start, end):
                        vals.append([scheme, unit.upper(), tag, z, obj["val"]])
    return vals


def interpret(vals, y):
    groups = collections.defaultdict(list)
    for typ, unit, t, z, v in vals:
        groups[typ, unit].append((t, z, v))
    options = []
    for (typ, unit), rows in groups.items():
        us = typ == "us-gaap"
        rev = GAAP if us else {"Revenue"}
        overlap = set.intersection(
            *[{t for t, z, v in rows if z == i} & rev for i in [y - 1, y]]
        )

        def one(tags, year):
            vs = {v for t, z, v in rows if z == year and t in tags}
            if len(vs) == 1:
                return vs.pop()

        p, s = [one(rev | {TAX}, z) for z in (y - 1, y)]
        ni = one(
            {"NetIncomeLoss" if us else "ProfitLossAttributableToOwnersOfParent"}, y
        )
        if not overlap or ni is None or min(p or 0, s or 0) <= 0:
            continue
        a = one({"Assets"}, y - 1)
        ppe = one(
            {"PropertyPlantAndEquipmentNet" if us else "PropertyPlantAndEquipment"},
            y - 1,
        )
        cap = ppe / a if a and a > 0 and ppe is not None and ppe >= 0 else None
        options.append(
            dict(
                unit=unit,
                typ=typ,
                sales=s,
                prior=p,
                ni=ni,
                capital=cap,
                group=one({"ProfitLoss"}, y),
                tags=sorted(overlap),
            )
        )
    if len(options) == 1:
        return options[0]


def historical():
    docs = roster()
    excluded = set((P / "excluded.txt").read_text().split())
    for name, years, folder, q in [
        ("blind", [2018, 2021, 2024], "vault", False),
        ("quarter", [2011, 2019, 2026], "second-vault", True),
    ]:
        src = {x["k"]: x for x in table(name + "/sources.csv")}
        seen = set()
        assert excluded.isdisjoint(src)
        gr = table(name + "/population.csv")
        assert {x["k"] for x in gr if not x["reason"]} == set(src)
        need = "Q2" if q else "FY"
        eligible = {
            (y, k): r
            for (kind, y, k), r in docs.items()
            if kind == need and (q or y in years)
        }
        assert {(int(x["y"]), x["k"]) for x in gr} == set(eligible)
        candidates = {
            i: x
            for i, x in eligible.items()
            if i[1] not in excluded
            and x["nciks"] == "1"
            and (100 <= int(x["sic"] or 0) < 6000 or 7000 <= int(x["sic"] or 0) < 9000)
        }
        cnt = collections.Counter((y, x["sic"]) for (y, k), x in candidates.items())
        assert {
            (y, k) for (y, k), x in candidates.items() if cnt[y, x["sic"]] >= 3
        } == {(int(x["y"]), x["k"]) for x in gr if not x["reason"]}
        excluded.update(x["k"] for x in gr)
        for y in years:
            base = {x["k"]: x for x in packed(f"{name}/base-{y}.json.gz")}
            assert set(base) == {
                x["k"] for x in gr if not x["reason"] and x["y"] == str(y)
            }
            outcome = packed(f"{name}/outcome-{y}.json.gz")
            grades = {
                x["cik"]: x
                for x in (outcome["rows"] if q else table(f"{name}/grades-{y}.csv"))
            }
            data = outcome["data"] if q else outcome
            results = {}
            groups = collections.defaultdict(dict)
            for k, b in base.items():
                seen.add(k)
                rec = src[k]
                raw = None
                if rec["status"] == "ok":
                    body = gzip.decompress((W / folder / (k + ".gz")).read_bytes())
                    assert digest(body) == rec["digest"]
                    raw = json.loads(body)
                    assert int(raw["cik"]) == int(k)
                doc = eligible[y, k]
                assert b["acc"] == doc["adsh"] and b["sic"] == doc["sic"].zfill(4)
                vals = facts(raw, doc, y, 2 if q else None)
                assert sorted(vals) == sorted(b["values"]), k
                row = interpret(vals, y)
                if not row:
                    assert "calls" not in b
                    continue
                assert row.items() <= b.items()
                groups[b["sic"], row["unit"], row["typ"]][k] = row
                if k not in data:
                    continue
                end = docs.get(("Q3", y, k)) if q else docs.get(("FY", y + 1, k))
                if q and y == 2026:
                    path = W / folder / (k + ".history.gz")
                    hist = packed(path)["filings"]["recent"]
                    opts = [
                        (tm, acc, d, report)
                        for form, tm, acc, d, report in zip(
                            *(
                                hist[field]
                                for field in [
                                    "form",
                                    "acceptanceDateTime",
                                    "accessionNumber",
                                    "filingDate",
                                    "reportDate",
                                ]
                            )
                        )
                        if form == "10-Q" and "2026-10-01" <= d <= "2026-12-13"
                    ]
                    if opts:
                        tm, acc, d, period = min(opts)
                        end = dict(
                            adsh=acc,
                            filed=d.replace("-", ""),
                            period=period.replace("-", ""),
                            fp="Q3",
                            form="10-Q",
                        )
                if (
                    not end
                    or (q and (end["fp"] != "Q3" or end["period"] != str(y) + "0930"))
                    or (not q and (end["form"] != doc["form"] or end["nciks"] != "1"))
                ):
                    assert data[k].get("error")
                    continue
                vals = facts(raw, end, y if q else y + 1, 3 if q else None)
                assert sorted(vals) == sorted(data[k]["values"])
                out = interpret(vals, y if q else y + 1)
                if (
                    out
                    and (out["unit"], out["typ"]) == (row["unit"], row["typ"])
                    and set(out["tags"]) & set(row["tags"])
                    and (q or out["prior"] == row["sales"])
                ):
                    assert not data[k].get("error")
                    results[k] = out
                else:
                    assert data[k].get("error")
            ids = set()
            for pool in groups.values():
                repeats = collections.Counter(x["sales"] for x in pool.values())
                pool = {k: r for k, r in pool.items() if repeats[r["sales"]] == 1}
                if len(pool) < 3:
                    continue
                for k, r in pool.items():
                    ids.add(k)
                    order = lambda j: (abs(math.log(pool[j]["sales"] / r["sales"])), j)
                    peers = sorted(set(pool) - {k}, key=order)[:2]
                    viable = [
                        j
                        for j in pool
                        if j != k and None not in (r["capital"], pool[j]["capital"])
                    ]
                    prop = (
                        sorted(
                            viable,
                            key=lambda j: (
                                abs(pool[j]["capital"] - r["capital"]),
                                order(j),
                            ),
                        )[:2]
                        if len(viable) >= 2
                        else []
                    )
                    assert (
                        (peers, prop)
                        == (base[k]["peers"], base[k]["proposed"])
                        == (grades[k]["peers"].split(), grades[k]["proposed"].split())
                    )
                    fixed = [r] + [pool[j] for j in peers]
                    alt = [r] + [pool[j] for j in prop]
                    v = call(fixed)
                    tier = sum(call([r, p]) == v for p in fixed[1:])
                    predictions = dict(
                        persistence=v,
                        normalized=call(fixed, "partial"),
                        strict=call(fixed, "strict"),
                        peer=call(alt),
                        combined=call(alt, "partial"),
                        neutral="neutral",
                        agree=v if tier == 2 else None,
                    )
                    assert (
                        base[k]["tier"] == tier == int(grades[k]["tier"])
                        and predictions == base[k]["calls"]
                    )
                    for key, val in predictions.items():
                        assert val == (grades[k][key] or None)
                    want = (
                        call([results[j] for j in [k, *peers]])
                        if all(j in results for j in [k, *peers])
                        else None
                    )
                    assert want == (grades[k]["actual"] or None)
            assert ids == set(grades) == set(data)
            print(
                name,
                y,
                "inputs",
                len(base),
                "calls",
                len(ids),
                "complete",
                sum(bool(x["actual"]) for x in grades.values()),
            )
        assert seen == set(src)


if __name__ == "__main__":
    check_hashes()
    controls()
    historical()
