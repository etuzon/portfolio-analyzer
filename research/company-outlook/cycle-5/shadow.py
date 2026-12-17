"""Record incremental predictions once. Later read verified results from each original ledger."""

import argparse
import json
import re
from datetime import UTC, datetime
from unittest.mock import patch

from method import MAIN, PRIMARY, filtered
from sample import HERE, rows
import records as store
import followup
import settle
from evidence import FORWARD, digest, read
from metrics import paired, intervals

PANELS = {"original": (followup, "forward", 95), "screened": (settle, "prospective", 50)}


def overlay(calls):
    fields = "year cik name sic accession peers fiscal as_of deadline score v6 persistence neutral cash_spread"
    for r in calls:
        assert (r["year"], r["as_of"], r["fiscal"], r["deadline"]) == (
            "2026", "12/12/2026", "31/12/2025", "06/03/2028")
        new = filtered(r["persistence"], float(r["cash_spread"]))
        assert new in {r["persistence"], "neutral"}
        yield {**{k: r[k] for k in fields.split()}, PRIMARY: new}


def record():
    start = store.recorded("method", "protocol.sha256")
    if not (HERE / "shadow.utc").exists() and datetime.now(UTC).date() != FORWARD:
        raise ValueError("The recording date has passed")
    files = ["protocol.sha256", "method.utc", "method.py", "shadow.py"]
    known = set()
    for panel, (module, prefix, n) in PANELS.items():
        calls = list(overlay(module.frozen()))
        ids = {r["cik"] for r in calls}
        assert len(ids) == len(calls) == n and not known & ids
        assert all(set(r["peers"].split()) <= ids for r in calls)
        known.update(ids)
        assert start > datetime.fromisoformat(json.loads((module.HERE / f"{prefix}-record.json").read_text())["recorded_utc"])
        files.append(f"shadow-{panel}.csv")
        store.write(files[-1], calls)
        print(panel, n, "recorded cases,", sum(r[PRIMARY] != r["persistence"] for r in calls), "cash conflicts")
    store.seal("shadow.sha256", files)
    stamp = store.stamp("shadow", "shadow.sha256")
    assert stamp.date() == FORWARD and stamp > start
    print("Recorded", stamp.isoformat())


def snapshot(panel, folder, day):
    """No network, no regrading from edited CSVs. Rebuild with each original eligibility rule."""
    module, prefix, n = PANELS[panel]
    if not FORWARD < day <= datetime.now(UTC).date():
        raise ValueError("Invalid observation day")
    expected = json.loads((folder / "complete.json").read_text())
    manifest = f"{prefix}.sha256"
    assert {"observed.jsonl.gz", "grades.csv", manifest} <= expected.keys()
    assert expected[manifest] == digest(module.HERE / manifest)
    for name, checksum in expected.items():
        assert (folder / name).parent == folder and digest(folder / name) == checksum
    base = module.frozen()
    evidence = list(read(folder / "observed.jsonl.gz"))
    assert len(evidence) == n and {r["cik"] for r in evidence} == {r["cik"] for r in base}
    if panel == "original":
        followup.previously_observed()
        results = followup.review(base, evidence, day)[0]
    else:
        settle.verified_history(settle.HISTORY)
        results = settle.evaluate(base, evidence, day)[0]
    saved = list(rows(folder / "grades.csv"))
    assert len(saved) == len(results) == n
    forecasts = list(rows(HERE / f"shadow-{panel}.csv"))
    eligible = []
    for call, grade, stored in zip(forecasts, results, saved, strict=True):
        assert call["cik"] == stored["cik"] == grade["cik"]
        assert all(str(grade.get(k, "")) == value for k, value in stored.items())
        if grade["actual"]:
            assert grade["status"] == "graded"
            eligible.append(dict(call, actual=grade["actual"]))
    return eligible


def compare(panel):
    folder = PANELS[panel][0].HISTORY
    receipts = sorted(folder.glob("*/complete.json"))
    if not receipts:
        print(panel, "no later snapshot")
    for receipt in receipts:
        stamp = receipt.parent.name
        assert re.fullmatch(r"[0-9]{8}T[0-9]{6}([0-9]{6})?Z", stamp)
        day = datetime.strptime(stamp[:8], "%Y%m%d").date()
        cases = snapshot(panel, receipt.parent, day)
        print(panel, stamp, len(cases), "graded,", PANELS[panel][2] - len(cases), "ungraded")
        if cases:
            for model in MAIN:
                print(json.dumps(dict(model=model, **paired(cases, model), **intervals(cases, model))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare", choices=PANELS)
    args = parser.parse_args()
    with patch.object(store, "HERE", HERE):
        record()
        if args.compare:
            compare(args.compare)
