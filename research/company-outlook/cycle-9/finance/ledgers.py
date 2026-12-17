"""Finance replay. Independent of the live app, collectors and report builder."""
from datetime import date, timedelta
from decimal import Decimal as D
import gzip
import json
from runpy import run_path
from statistics import median

from filings import HERE, ROOT, SALES, direction, ratios, read, verify
from q2 import links

ANNUAL = run_path(str(ROOT / "cycle-2/finance_check.py"))
SPECS = [(2, "forward", "original", 95, 29), (3, "prospective", "screened", 50, 31)]
FREEZE = date(2026, 12, 12)
OBSERVE = date(2026, 12, 13)


def index(rows):
    data = {r["cik"]: r for r in rows}
    assert len(data) == len(rows)
    return data


def fixtures(path):
    with gzip.open(ROOT / path) as f:
        return index([r for r in map(json.loads, f) if r["year"] == 2026])


def members(row):
    keys = [row["cik"], *row["peers"].split()]
    assert len(set(keys)) == len(keys) and len(keys) in (3, 4)
    return keys


def guidance():
    issuers = set()
    for cycle in (4, 6):
        folder = ROOT / f"cycle-{cycle}/events/forward"
        calls = read(folder / "forecasts.csv")
        lags = read(folder / "lagged-errors.csv")
        assert len(calls) == 3 and len(lags) == 12
        for r in calls:
            history = [t for t in lags if t["symbol"] == r["symbol"]]
            assert len(history) == 4 and len({t["accession"] for t in history}) == 4
            assert all(t.get("resolved", t.get("announced")) < r["issued"] for t in history)
            z = (("midpoint_usd", "reported_usd") if cycle == 4 else ("midpoint_m", "actual_m"))
            bias = median(D(t[z[0]]) / D(t[z[1]]) for t in history)
            raw = (D(r["low_m"]) + D(r["high_m"])) / 2
            adjusted = raw / bias
            extrapolated = D(r["year_m"]) * D(r["last_m"]) / D(r["prior_m"])
            for field, value in [("adjusted_m", adjusted), ("raw_m", raw), ("growth_m", extrapolated)]:
                assert abs(D(r[field]) - value) < D("1e-9")
                assert D(100) * (value / D(r["year_m"]) - 1) > 1
                assert r[field[:-2] + "_direction"] == "up"
            assert adjusted > D(r["high_m"]) and r["status"] == "pending"
            start = date.fromisoformat(r["target_start" if cycle == 4 else "start"])
            assert start + timedelta(days=74) > OBSERVE or date.fromisoformat(r["end"]) > OBSERVE
            assert date.fromisoformat(r["recorded_utc"][:10]) == FREEZE
            print(r["symbol"], "midpoint/adjustment tie in USD millions", round((adjusted + raw) / 2, 2))
            issuers.add(r["cik"])
    assert len(issuers) == 6
    return issuers


def amount(data, month):
    # Interim periods must be directly reported and use a common eligible sales tag.
    assert "2026-09-30" < data["filed"] <= FREEZE.isoformat()
    sales = []
    common = set(SALES)
    for year in (2026, 2025):
        facts = [(tag, D(str(v))) for tag,start,end,v in data["facts"]
                 if start == f"{year}-{month}-01" and end == f"{year}-09-30"]
        common &= {t for t,_ in facts}
        assert common
        value, = {v for t,v in facts if t in (*SALES, "RevenueFromContractWithCustomerIncludingAssessedTax")}
        assert value > 0
        sales.append(value)
        if year == 2026:
            net, = {v for t,v in facts if t == "NetIncomeLoss"}
    return *sales, net


def score(gap, weight):
    return round(max(D(0), min(D(weight), D(weight) / 2 * (1 + gap / 20))), 1)


def verify_interim(target, interim, row):
    items = [interim[k] for k in members(target)]
    assert [i["accession"] for i in items] == row["interim_accessions"].split()
    for key, month in (("nine", "01"), ("third", "07")):
        measured = ratios([amount(record, month) for record in items])
        assert measured["direction"] == row[key]
        for k in ("growth", "margin"):
            assert abs(D(row[key + "_" + k]) - measured[k + "_pp"]) < D("1e-8")
    annual = sum(map(D, row["annual_parts"].split()))
    growth = score(measured["growth_pp"], 12)
    margin = score(measured["margin_pp"], 10)
    assert annual == D(row["annual_points"])
    assert growth == D(row["growth_points"]) and margin == D(row["margin_points"])
    for method, add, weight in (("v6", 0, 45), ("growth", growth, 57), ("margin", margin, 55),
                                ("both", growth + margin, 67), ("flat_growth", 6, 57),
                                ("flat_margin", 5, 55), ("flat_both", 11, 67)):
        points = round((annual + add) * 100 / weight, 1)
        assert points == D(row[method + "_score"])
        assert row[method] == ("negative" if points < 35 else "positive" if points >= 65 else "neutral")


def check_group(spec, guidance_ids, interim):
    cycle, prefix, panel, n, q = spec
    frozen = index(read(ROOT / f"cycle-{cycle}/{prefix}-predictions.csv"))
    baseline = fixtures(f"cycle-{cycle}/{prefix}-baseline.jsonl.gz")
    assert len(frozen) == n
    rates = {k: ANNUAL["metrics"](baseline[k])[0] for k in frozen}
    later = {cycle: index(read(ROOT / f"cycle-{cycle}/shadow-{panel}.csv")) for cycle in (5, 6, 7)}
    alerts = index([r for r in read(ROOT / "cycle-7/finance/affected.csv") if r["panel"] == panel])
    assert all(frozen.keys() == item.keys() for item in (*later.values(), alerts))
    samples = [index(read(ROOT / path)) for path in (
        f"cycle-8/q1-{panel}.csv", f"cycle-8/q2-{panel}.csv", f"cycle-8/annual-{panel}.csv",
        f"cycle-7/q2-{panel}.csv")]
    dates = [("01/01/2027","31/03/2027","30/06/2027"), ("01/04/2027","30/06/2027","30/09/2027"),
             ("01/01/2026","31/12/2026","06/03/2028"), ("01/04/2027","30/06/2027","30/09/2027")]
    quarter = samples[0]
    assert len(quarter) == q and all(s.keys() == quarter.keys() for s in samples)
    assert set(quarter) == {k for k, r in later[7].items() if r["third"] and r["nine"]}
    for k,r in frozen.items():
        assert baseline[k]["end"] == "2025-12-31" and baseline[k]["filed"] <= FREEZE.isoformat()
        assert r["as_of"] == "12/12/2026" and r["deadline"] == "06/03/2028"
        assert r["accession"] == baseline[k]["accession"]
        same = ("peers", "v6", "neutral", "persistence")
        assert all(all(shadow[k][f] == r[f] for f in (*same,"accession","score")) for shadow in later.values())
        gaps = ANNUAL["spreads"]([rates[j] for j in members(r)])
        assert ANNUAL["score"](gaps) == (D(r["score"]), r["v6"])
        assert direction(gaps["sales"], gaps["margin"]) == r["persistence"] and r["neutral"] == "neutral"
        sign = {"positive":1, "neutral":0, "negative":-1}[r["persistence"]]
        for i,field in ((5,"cash"),(6,"change")):
            expected = "neutral" if sign * gaps[field] < D("-1e-10") else r["persistence"]
            assert expected == later[i][k][field + "_persistence"]
        if k in quarter:
            for s,window in zip(samples, dates, strict=True):
                trial = s[k]
                assert tuple(trial[f] for f in ("start","end","by")) == window
                assert trial["status"] == "pending" and all(trial[f] == r[f] for f in same)
                assert trial["third"] == later[7][k]["third"] and trial["nine"] == later[7][k]["nine"]
                if "annual_parts" in trial:
                    verify_interim(r, interim, trial)
    for label, data in [("FY2026", frozen), ("paired_subset", quarter)]:
        ids = {c for r in data.values() for c in members(r)}
        graph = links(data.values())
        yield dict(panel=panel, scope=label, targets=len(data), issuer_ids=len(ids),
                   peer_only=" ".join(sorted(ids - set(data))), components=len(set(graph.values())),
                   holiday_overlap=" ".join(sorted(ids & guidance_ids)),
                   guidance_exposed_groups=sum(bool(set(members(r)) & guidance_ids) for r in data.values()),
                   control_flags=sum(bool(alerts[k]["control_or_reporting"]) for k in data),
                   buyout_groups=sum(bool(alerts[k]["bought_out"]) for k in data))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    annual_end = date(2025, 12, 31)
    print("Possible next annual ends", *(annual_end + timedelta(days=x) for x in (335,395)))
    firms = guidance()
    interim = fixtures("cycle-7/inputs.jsonl.gz")
    report = [row for spec in SPECS for row in check_group(spec, firms, interim)]
    verify(HERE / "overlap.csv", report)
    print("Checked six sales estimates, 145 annual baselines, 60 subsets for each of three horizons.")
