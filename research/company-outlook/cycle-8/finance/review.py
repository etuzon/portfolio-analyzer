"""Financial cross-check, from raw filings to directional errors. No application imports."""

import gzip
import json
from collections import Counter
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256

from archive import HERE, PREV, STUDIES, members, output, read
from inline import SALES
from scope import AUDIT, JOINT, SPREAD, models, total

BASE = HERE.parent
METHODS = (
    "v6",
    "third",
    "growth",
    "margin",
    "both",
    "flat_growth",
    "flat_margin",
    "flat_both",
    "persistence",
    "neutral",
    "nine",
)


def key(r):
    return int(r["year"]), r["cik"]


def check_receipts():
    assert (
        sha256((HERE / "plan.md").read_bytes()).hexdigest()
        == (HERE / "plan.sha256").read_text().split()[0]
    )
    time = datetime.fromisoformat((HERE / "plan.utc").read_text().strip())
    for name in ("method", "forecasts", "early", "final"):
        stamp, digest, filename = (BASE / (name + ".utc")).read_text().split()
        assert time < (time := datetime.fromisoformat(stamp))
        index = BASE / filename
        assert sha256(index.read_bytes()).hexdigest() == digest
        for row in index.read_text().splitlines():
            h, filename = row.split("  ", 1)
            assert sha256((BASE / filename).read_bytes()).hexdigest() == h


def lines(path):
    with gzip.open(path) as stream:
        yield from map(json.loads, stream)


def check_values(expected, row):
    for k, v in expected.items():
        if k in ("growth_gap", "margin_gap"):
            col = "third_" + k.split("_")[0]
            assert abs(v - D(row[col])) < D("1e-8")
        elif isinstance(v, D):
            assert v == D(row[k]), (key(row), k, v, row[k])
        else:
            assert row[k] == v


def annual_data(need):
    records = {}
    for path in [
        PREV / "baseline-2020.jsonl.gz",
        STUDIES / "cycle-6/early-baseline.jsonl.gz",
        STUDIES / "cycle-6/final-baseline.jsonl.gz",
    ]:
        for r in lines(path):
            y, k = key(r)
            if y > 10000:
                y, m = divmod(y, 100)
                if m != 6:
                    continue
            if (y, k) not in need:
                continue
            assert (
                (y, k) not in records
                and r["end"] == f"{y - 1}-12-31"
                and r["filed"] <= f"{y}-06-30"
            )
            if r["accession"] in ("0001239819-19-000029", "0001610950-17-000005"):
                # Same income twice with one start off by a day. Match the revenue start.
                start = f"{y - 1}-01-01"
                assert any(
                    t in SALES and s == start and e == r["end"]
                    for t, s, e, v in r["facts"]
                )
                net = [
                    (s, v)
                    for t, s, e, v in r["facts"]
                    if t == "NetIncomeLoss"
                    and e == r["end"]
                    and s in (start, f"{y - 1}-01-02")
                ]
                assert (
                    len(net) == 2 and net[0][1] == net[1][1] and net[0][0] != net[1][0]
                )
                r["facts"] = [
                    v
                    for v in r["facts"]
                    if v[:2] != ["NetIncomeLoss", f"{y - 1}-01-02"]
                ]
            records[y, k] = AUDIT["metrics"](r)[0]
    assert set(records) == need
    return records


def period(row, part):
    y = row["year"]
    if not row.get("accession"):
        return
    day, end = {
        "third": ("07-01", "09-30"),
        "first": ("01-01", "03-31"),
        "nine": ("01-01", "09-30"),
    }[part]
    y += int(part == "first")
    latest = "06-30" if part == "first" else "12-12"
    assert row["fiscal_year"] == y and f"{y}-{end}" < row["filed"] <= f"{y}-{latest}"
    if part == "first" and row["report_date"] != f"{y}-{end}":
        return
    sales = []
    common = SALES - {"RevenueFromContractWithCustomerIncludingAssessedTax"}
    for year in [y, y - 1]:
        facts = [
            (t, D(str(v)))
            for t, s, e, v in row["facts"]
            if (s, e) == (f"{year}-{day}", f"{year}-{end}")
        ]
        vals = {v for t, v in facts if t in SALES}
        common &= {t for t, v in facts}
        if len(vals) != 1 or min(vals) <= 0 or not common:
            return
        sales.append(vals.pop())
        if year == y:
            profits = {v for t, v in facts if t == "NetIncomeLoss"}
            if len(profits) != 1:
                return
            net = profits.pop()
    return {
        "sales": 100 * (sales[0] - sales[1]) / sales[1],
        "margin": 100 * net / sales[0],
    }


def review():
    check_receipts()
    calls = {key(r): r for r in read(BASE / "predictions.csv")}
    need = {(int(r["year"]), k) for r in calls.values() for k in members(r)}
    annual = annual_data(need)
    q3 = {key(r): r for r in lines(PREV / "inputs.jsonl.gz") if key(r) in need}
    for phase in ("early", "final"):
        q1 = {key(r): r for r in lines(BASE / (phase + "-first.jsonl.gz"))}
        for r in read(BASE / (phase + "-grades.csv")):
            y, k = key(r)
            registered = calls.pop((y, k))
            assert all(v == r[f] for f, v in registered.items())
            ids = [(y, z) for z in members(r)]
            assert [q3[z]["accession"] for z in ids] == r["interim_accessions"].split()
            assert [q1[z].get("accession", "-") for z in ids] == r[
                "q1_accessions"
            ].split()
            a = SPREAD([annual[z] for z in ids])
            quarter = SPREAD([period(q3[z], "third") for z in ids])
            nine = SPREAD([period(q3[z], "nine") for z in ids])
            test = models(total(a), quarter)
            check_values(
                dict(**test, persistence=JOINT(a), nine=JOINT(nine), neutral="neutral"),
                r,
            )
            outcome = [period(q1[z], "first") for z in ids]
            if all(outcome):
                actual = SPREAD(outcome)
                assert r["actual"] == JOINT(actual)
                assert abs(actual["sales"] - D(r["actual_growth"])) < D("1e-8")
                assert abs(actual["margin"] - D(r["actual_margin"])) < D("1e-8")
            else:
                assert not r["actual"]
            yield (phase, r)
    assert not calls
    base = {r["cik"]: r for r in read(HERE / "scope.csv") if r["variant"] == "base"}
    for panel in ("original", "screened"):
        for r in read(BASE / ("q1-" + panel + ".csv")):
            ref = base.pop(r["cik"])
            assert (
                ref["panel"] == panel
                and ref["peers"] == r["peers"]
                and r["status"] == "pending"
            )
            for field in ("annual_points", "growth_points", "margin_points"):
                assert D(ref[field]) == D(r[field])
            for field in METHODS[:-3]:
                assert ref[field] == r[field]
                if field != "third":
                    assert D(ref[field + "_score"]) == D(r[field + "_score"])
    assert not base


def breakdown():
    cases = list(review())
    prior = {
        (r["phase"], int(r["year"]) - 1, r["cik"]): r
        for r in read(HERE / "exposure.csv")
    }
    for phase in ("early", "final"):
        all_rows = [r for p, r in cases if p == phase and r["actual"]]
        clear = [r for r in all_rows if r["clear"] == "1"]
        at_limit = [
            r
            for r in all_rows
            if max(abs(D(r["third_growth"])), abs(D(r["third_margin"]))) >= 20
        ]
        groups = {
            "all": all_rows,
            "clear": clear,
            "no_direct_or_derived": [
                r for r in clear if prior[(phase, *key(r))]["any_route"] == "0"
            ],
            "at_or_beyond_cap": at_limit,
            "within_caps": [r for r in all_rows if r not in at_limit],
            "agreement": [r for r in all_rows if r["third"] == r["v6"]],
            "disagreement": [r for r in all_rows if r["third"] != r["v6"]],
            "opposite_inputs": [
                r for r in all_rows if {r["third"], r["v6"]} == {"positive", "negative"}
            ],
            "unflagged": [r for r in all_rows if r["asset_event"] == r["flag"] == "0"],
        }
        for name, rows in groups.items():
            for model in METHODS:
                right = Counter(r["actual"] for r in rows if r[model] == r["actual"])
                yield {
                    "phase": phase,
                    "sample": name,
                    "method": model,
                    "n": len(rows),
                    "issuers": len({r["cik"] for r in rows}),
                    "years": len({r["year"] for r in rows}),
                    "hits": right.total(),
                    "positive": right["positive"],
                    "neutral": right["neutral"],
                    "negative": right["negative"],
                    "called_neutral": sum(r[model] == "neutral" for r in rows),
                    "reversals": sum(
                        {r[model], r["actual"]} == {"positive", "negative"}
                        for r in rows
                    ),
                    "changed_from_v6": sum(r[model] != r["v6"] for r in rows),
                    "corrected": sum(r[model] == r["actual"] != r["v6"] for r in rows),
                    "spoiled": sum(r[model] != r["actual"] == r["v6"] for r in rows),
                }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    output("breakdown", breakdown())
    print(
        "Reconstructed the annual and quarterly calculations for both stages and both open groups"
    )
