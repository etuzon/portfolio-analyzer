"""Independent QA inputs. Use prior reviewer utilities, never the study or app engine."""
import gzip
import json
from pathlib import Path
import sys
from datetime import datetime

if not __debug__:
    raise RuntimeError("Enable assertions")

C4 = Path(__file__).resolve().parents[1]
C2, C3 = (C4.parent / f"cycle-{k}" for k in (2, 3))
PHASES = ("early", "final")
TEMP = C4.parents[2] / ".runtime"

sys.path.insert(0, str(C3 / "qa"))
from checks import hash_file, records, same, verify  # noqa: E402


def DAY(s):
    return datetime.strptime(s, "%d/%m/%Y").date()


def inputs(file):
    with gzip.open(file) as stream:
        return list(map(json.loads, stream))


def evidence(phase, stage):
    rows = inputs(C4 / f"{phase}-{stage}.jsonl.gz")
    by_id = {(r["year"], r["cik"]): r for r in rows}
    assert len(by_id) == len(rows)
    return by_id


def table(phase, kind):
    rows = records(C4 / f"{phase}-{kind}.csv")
    by_id = {(int(r["year"]), r["cik"]): r for r in rows}
    assert len(by_id) == len(rows)
    return by_id


def stamp(folder, name):
    time, digest, manifest = (folder / f"{name}.utc").read_text().split()
    assert hash_file(folder / manifest) == digest
    verify(folder / manifest)
    return datetime.fromisoformat(time)


def history():
    excluded = set((C2 / "excluded-ciks.txt").read_text().split())
    assert len(excluded) == 132
    excluded.update({"0000796343", "0001261333", "0001585521"})
    tested, statements, graded = set(), set(), set()
    for folder, live in ((C2, "forward"), (C3, "prospective")):
        excluded.update(r["cik"].zfill(10) for r in records(folder / "events/inputs/filings.csv"))
        for phase in (*PHASES, live):
            for r in records(folder / f"{phase}-predictions.csv"):
                members = [r["cik"], *r["peers"].split(), *r.get("other_group", "").split()]
                tested.update((2025 if phase == live else int(r["year"]), k) for k in members)
            for r in inputs(folder / f"{phase}-baseline.jsonl.gz"):
                if r.get("accession"):
                    statements.add(r["accession"])
            if phase != live:
                for r in records(folder / f"{phase}-grades.csv"):
                    if r["actual"]:
                        graded.add((r["cik"], DAY(r["outcome"])))
    assert len(graded) == 1013 + 959
    graded.update((r["cik"], DAY(r["outcome_end"])) for r in records(C4.parent / "graded-cases.csv"))
    assert len(graded) == 110 + 1013 + 959
    return excluded, tested, statements, graded
