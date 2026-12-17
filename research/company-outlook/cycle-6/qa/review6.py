"""Independent QA readers. Reuse the earlier reviewers' checks for unchanged rules."""

import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
C5 = HERE.parent / "cycle-5"
sys.path.append(str(C5 / "qa"))
from review import (  # noqa: F401
    C2,
    C3,
    C4,
    DAY,
    PHASES,
    SIGN,
    TEMP,
    data,
    filtered,
    hash_file,
    indexed,
    inputs,
    label,
    records,
    same,
    score,
    spread,
    stamp,
    support,
    verify,
    variants,
)

PRIMARY = "change_persistence"
MAIN = ("v6", PRIMARY, "neutral", "persistence")
PERIODS = [
    100 * yr + month
    for yr in (*range(2012, 2020), *range(2021, 2026))
    for month in (6, 12)
    if yr != 2025 or month == 6
]


def cutoff(slot):
    y, m = divmod(slot, 100)
    return date(y, m, 31 if m == 12 else 30)


def report(phase, stage):
    return records(HERE / f"{phase}-{stage}.csv")


def table(phase, stage):
    return indexed(report(phase, stage))


def evidence(phase, stage):
    return indexed(inputs(HERE / f"{phase}-{stage}.jsonl.gz"))


def history():
    # Count outcomes once and reserve *all* role memberships, even for ungraded calls.
    from review import history as up_to_four

    excluded, previous, baseline, graded, observed = up_to_four()
    excluded.update(r["cik"] for r in records(C5 / "finance/affiliates.csv"))
    excluded.update({"0001018724", "0001065088", "0001326801"})
    pending = {
        r["cik"] for name in ("original", "screened") for r in report("shadow", name)
    }
    for p in PHASES:
        for r in records(C5 / f"{p}-predictions.csv"):
            for k in (r["cik"], *r["peers"].split(), *r["other_group"].split()):
                previous.add((int(r["year"]), k))
        baseline.update(
            r["accession"]
            for r in inputs(C5 / f"{p}-baseline.jsonl.gz")
            if r.get("accession")
        )
        observed.update(
            r["accession"]
            for r in inputs(C5 / f"{p}-actual.jsonl.gz")
            if r.get("accession")
        )
        graded.update(
            (r["cik"], DAY(r["outcome"]))
            for r in records(C5 / f"{p}-grades.csv")
            if r["actual"]
        )
    assert len(graded) == 110 + 1013 + 959 + 618 + 591 and len(pending) == 145
    return excluded, previous, baseline, graded, observed, pending


def eligibility(issuer, end, prior):
    excluded, previous, *_, pending = prior
    mapped = end.year + int(end.month >= 9)
    omit = issuer in excluded or (issuer in pending and mapped == 2025)
    reserved = (not 4 <= end.month <= 8) and (mapped, issuer) in previous
    return omit, reserved
