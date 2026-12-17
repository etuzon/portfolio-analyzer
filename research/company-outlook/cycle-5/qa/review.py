"""Shared evidence readers for the independent cycle 5 replay. No study or app imports."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "cycle-4/qa"))
from spec import C2, C3, C4, DAY, PHASES, TEMP, hash_file, inputs, records, same, stamp, verify  # noqa: F401
from spec import history as prior_history
from annual import DIMS, DIVISIONS, MACRO, METRICS, data, label, score, spread, variants  # noqa: F401
from financial import support  # noqa: F401

YEARS = {"early": range(2012, 2019), "final": range(2020, 2026)}
PRIMARY = "cash_persistence"
MAIN = ("v6", PRIMARY, "neutral", "persistence")
SIGN = {"positive": 1, "negative": -1, "neutral": 0}


def filtered(direction, gap):
    return "neutral" if SIGN[direction] * gap < -1e-10 else direction


def indexed(rows):
    by_id = {(int(r["year"]), r["cik"]): r for r in rows}
    assert len(by_id) == len(rows)
    return by_id


def evidence(phase, stage):
    return indexed(inputs(HERE / f"{phase}-{stage}.jsonl.gz"))


def report(phase, stage):
    return records(HERE / f"{phase}-{stage}.csv")


def table(phase, stage):
    return indexed(report(phase, stage))


def history():
    excluded, tested, baselines, graded = prior_history()
    excluded.update({"0000723125", "0000006951", "0000707549", "0001618755", "0001618756"})
    for phase in PHASES:
        for row in records(C4 / f"{phase}-predictions.csv"):
            for cik in [row["cik"], *row["peers"].split(), *row["other_group"].split()]:
                tested.add((int(row["year"]), cik))
        baselines.update(
            r["accession"] for r in inputs(C4 / f"{phase}-baseline.jsonl.gz") if r.get("accession")
        )
        graded.update(
            (r["cik"], DAY(r["outcome"])) for r in records(C4 / f"{phase}-grades.csv") if r["actual"]
        )
    assert len(graded) == 110 + 1013 + 959 + 618
    observed = {
        r["accession"]
        for folder in (C2, C3, C4)
        for p in PHASES
        for r in inputs(folder / f"{p}-actual.jsonl.gz")
        if "accession" in r
    }
    return excluded, tested, baselines, graded, observed
