"""Independent controls and preservation of previous studies. No application imports."""

from datetime import date
from fractions import Fraction as Q
from pathlib import Path
import json
from statistics import median
import sys

HERE = Path(__file__).resolve().parents[1]
SIX = HERE.parent / "cycle-6"
sys.path.insert(0, str(SIX / "qa"))
from review6 import (
    C2,
    C3,
    C4,
    C5,
    DAY,
    PHASES as PHASES,
    TEMP as TEMP,
    data,
    hash_file,
    inputs,
    label,
    records,
    same,
    score,
    spread,
    stamp,
    support as support,
    verify,
)
from annual import DIMS, MACRO, METRICS, variants  # noqa: F401

CHIP = {"0000097476", "0001097864", "0000827054"}
MAIN = ("nine", "third", "v6", "persistence", "neutral")
LABELS = ("negative", "neutral", "positive")
SIGN = {v: i - 1 for i, v in enumerate(LABELS)}
PANELS = {
    "original": (C2, "forward", "forward-initial-check", 95),
    "screened": (C3, "prospective", "prospective-initial", 50),
}


def ids(row):
    return (row["cik"], *row["peers"].split())


def position(growth, margin):
    for name, sign in SIGN.items():
        if sign * growth > 1 + Q(1, 10**10) and 2 * sign * margin > 1 + Q(2, 10**10):
            return name
    return "neutral"


def raw(row):
    # Exact arithmetic for the synthetic USD profiles, including nonpositive profits.
    old, base, s, n, o, c, debt, ca, cl = (
        Q(row[k])
        for k in "previous_sales previous_earnings sales profit ocf outlay debt assets liabilities".split()
    )
    assert min(old, base, s, cl) > 0 and min(debt, ca) >= 0
    values = [
        100 * (s / old - 1),
        100 * (n / base - 1),
        100 * n / s,
        100 * (o - abs(c)) / s,
        -100 * debt / s,
        ca / cl,
        100 * (n / s - base / old),
    ]
    for term in ("nine", "third"):
        a, b, c = (Q(row[term + "_" + key]) for key in ("prior", "sales", "net"))
        assert min(a, b) > 0
        values.extend([100 * (b / a - 1), 100 * c / b])
    return tuple(values)


def controls():
    print("Synthetic control seal", stamp(HERE, "controls"))
    inputs_ = records(HERE / "simulations.csv")
    results = records(HERE / "simulation-results.csv")
    basis = tuple(map(median, zip(*(raw(r) for r in records(HERE / "simulation-peers.csv")))))
    weights = (12, 10, 10, 5, 2, 1, 5)
    spans = (20, 30, 20, 15, 30, Q(4, 5), 5)
    seen = set()
    changed = boundaries = 0
    for idx, (r, out) in enumerate(zip(inputs_, results, strict=True), 1):
        assert int(r["case"]) == int(out["case"]) == idx and out["passed"] == "True"
        vector = raw(r)
        seen.add(vector)
        d = [v - m for v, m in zip(vector, basis)]
        points = sum(
            round(min(2, max(0, 1 + x / s)) * Q(w, 2), 1) for x, w, s in zip(d[:7], weights, spans)
        )
        value = round(100 * points / 45, 1)
        expected = {
            "v6": "negative" if value < 35 else "positive" if value >= 65 else "neutral",
            "persistence": position(d[0], d[2]),
            "nine": position(*d[7:9]),
            "third": position(*d[9:11]),
        }
        assert Q(r["expected_score"]) == value == Q(out["score"])
        for model, prediction in expected.items():
            assert prediction == r["expected_" + model] == out[model], (idx, model)
        changed += expected["nine"] != expected["third"]
        boundaries += any(abs(d[i]) == 1 or 2 * abs(d[i + 1]) == 1 for i in [7, 9])
    assert len(seen) == len(inputs_) == 7 * 7 * 5 * 5 * 3
    print(len(seen), "distinct controls", changed, "interim disagreements", boundaries, "at a boundary")


def ledgers():
    for root in (C5, SIX):
        stamp(root, "shadow")
    combined = set()
    for panel, (folder, name, status, n) in PANELS.items():
        receipt = json.loads((folder / f"{name}-record.json").read_text())
        assert receipt["model"] == "report-outlook-v6" and receipt["validation_credit"] == 0
        manifest = folder / f"{name}.sha256"
        verify(manifest)
        assert hash_file(manifest) == receipt.get("seal", receipt.get("forecast_sha256"))
        calls = records(folder / f"{name}-predictions.csv")
        initial = records(folder / f"{status}.csv")
        by_id = {r["cik"]: r for r in calls}
        assert len(calls) == len(by_id) == len(initial) == n == receipt["pending"]
        assert {r["cik"] for r in initial} == by_id.keys()
        assert all(r["status"].startswith("pending") and not r["actual"] for r in initial)
        assert combined.isdisjoint(by_id)
        combined.update(by_id)
        annual = {}
        for r in inputs(folder / f"{name}-baseline.jsonl.gz"):
            k = r["cik"]
            if k in by_id:
                assert r["accession"] == by_id[k]["accession"]
                annual[k] = data({"roster_end": r["end"], **r})
        for c in calls:
            assert 3 <= len(ids(c)) == len(set(ids(c))) <= 4
            assert all(by_id[k]["sic"] == c["sic"] for k in ids(c))
            assert DAY(c["fiscal"]) < DAY(c["filed"]) <= DAY(c["as_of"]) == date(2026, 12, 12)
            assert DAY(c["deadline"]) == date(2028, 3, 6)
            group = [annual[k] for k in ids(c)]
            assert score(group) == (float(c["score"]), c["v6"])
            assert label(group) == c["persistence"]
        for prior, column in [(C5, "cash"), (SIX, "change")]:
            old = records(prior / f"shadow-{panel}.csv")
            for c, r in zip(calls, old, strict=True):
                assert not {"actual", "grade", "outcome"}.intersection(r)
                assert all(r[k] == c[k] for k in r.keys() & c.keys())
                gap = spread([annual[k] for k in ids(c)], column)
                same(r[column + "_spread"], gap)
                repeat = c["persistence"]
                assert r[column + "_persistence"] == (
                    "neutral" if SIGN[repeat] * gap < -1e-10 else repeat
                )
        print(panel, n, "annual calls pending")
    return combined


def quarterlies(annual):
    seen = set()
    for folder, symbols in [(C4, {"ADBE", "DOCU", "ZM"}), (SIX, {"AMZN", "EBAY", "META"})]:
        path = folder / "events/forward"
        verify(path / "forecasts.sha256")
        if folder == C4:
            stamp_ = json.loads((path / "record.json").read_text())
            assert stamp_["manifest_sha256"] == hash_file(path / "forecasts.sha256")
            assert stamp_["announcement_cutoff"] == "2027-03-31"
            assert stamp_["filing_cutoff"] == "2027-04-30"
        else:
            stamp(path, "forecasts")
        open_ = records(path / "forecasts.csv")
        errors = records(path / "lagged-errors.csv")
        assert len(open_) == 3 and {r["symbol"] for r in open_} == symbols
        for r in open_:
            assert r["cik"] not in seen and r["cik"] not in CHIP
            seen.add(r["cik"])
            assert r["status"] == "pending" and r["issued"] < r["recorded_utc"][:10] == "2026-12-12"
            if folder == SIX:
                assert r["announce_by"] == "2027-03-31" and r["confirm_by"] == "2027-04-30"
            history = []
            for t in errors:
                if t["symbol"] != r["symbol"]:
                    continue
                assert t["issued"] < (t.get("resolved") or t["announced"]) < r["issued"]
                ratio = Q(t.get("midpoint_usd") or t["midpoint_m"]) / Q(
                    t.get("reported_usd") or t["actual_m"]
                )
                same(float(ratio), t["ratio"], "1e-12")
                history.append(ratio)
            assert len(history) == 4
            mid = (Q(r["low_m"]) + Q(r["high_m"])) / 2
            assert mid == Q(r["raw_m"])
            same(float(mid / median(history)), r["adjusted_m"], "1e-8")
            same(float(Q(r["year_m"]) * Q(r["last_m"]) / Q(r["prior_m"])), r["growth_m"], "1e-8")
        print(*sorted(symbols), "three open quarters, four earlier ratios each")
    assert seen & annual == {"0001018724", "0001326801"}


if __name__ == "__main__":
    controls()
    quarterlies(ledgers())
