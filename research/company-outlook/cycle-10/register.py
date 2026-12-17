"""Append-only research receipts. Replaying can only reproduce identical evidence."""

from datetime import datetime, UTC, date
from argparse import ArgumentParser
from sources10 import HERE, store, SAMPLE, rows
from forecast10 import forward, historical
from grade10 import exposures, evaluate, known
from model10 import run
from controls10 import create


def lock():
    store.verify("controls.sha256")
    store.verify("design.sha256")
    create()
    run()
    files = [
        "protocol.md",
        "design.sha256",
        "design.utc",
        "readings.csv",
        "controls10.py",
        "controls.utc",
        "controls.sha256",
        "simulation-results.csv",
        "model10.py",
        "sources10.py",
        "forecast10.py",
        "grade10.py",
        "register.py",
        "archives.csv",
        "../cycle-7/attempts.csv",
        "../cycle-8/predictions.csv",
        "../cycle-9/status.csv",
        "checkpoint.csv",
        "checkpoint.py",
        *[f"../cycle-{i}/checksums.sha256" for i in range(2, 10)],
    ]
    files.extend(
        str(p.relative_to(HERE))
        for p in sorted((HERE / "recruit").glob("**/*"))
        if p.name
        in (
            "roster.csv",
            "baseline.jsonl.gz",
            "inputs.jsonl.gz",
            "second.jsonl.gz",
            "filings.csv",
            "sources.csv",
            "submissions.csv",
            "selection.md",
            "supplement.md",
        )
    )
    for n in range(2, 10):
        for line in (
            (HERE.parent / f"cycle-{n}/checksums.sha256").read_text().splitlines()
        ):
            digest, path = line.split("  ", 1)
            from hashlib import sha256

            assert (
                sha256((HERE.parent / f"cycle-{n}" / path).read_bytes()).hexdigest()
                == digest
            ), (n, path)
    store.seal("protocol.sha256", files)
    print("Method", store.stamp("method", "protocol.sha256"), flush=True)


def predict(source):
    t = store.recorded("method", "protocol.sha256")
    if not (HERE / "forecasts.utc").exists():
        assert datetime.now(UTC).date() == date(2026, 12, 13)
    historical(source)
    forward(source)
    files = [
        "method.utc",
        "protocol.sha256",
        "inputs.jsonl.gz",
        "attempts.csv",
        "predictions.csv",
        "known-predictions.csv",
    ]
    for s in SAMPLE:
        files.extend([s + ".csv", s + "-inputs.jsonl.gz"])
    store.seal("predictions.sha256", files)
    stamp = store.stamp("forecasts", "predictions.sha256")
    assert t < stamp and stamp.date() == date(2026, 12, 13)
    print("Forecasts", stamp, flush=True)


def grade(stage, source, seen):
    store.ready(stage)
    previous = "forecasts" if stage == "early" else "early"
    manifest = "predictions.sha256" if stage == "early" else "early-results.sha256"
    start = store.recorded(previous, manifest)
    evaluate(stage, source, seen)
    files = [
        previous + ".utc",
        manifest,
        stage + "-outcomes.jsonl.gz",
        stage + "-grades.csv",
    ]
    if stage == "final":
        known()
        files.append("known-grades.csv")
    receipt = stage + "-results.sha256"
    store.seal(receipt, files)
    assert store.stamp(stage, receipt) > start
    print(stage, store.recorded(stage, receipt), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=["freeze", "grade", "replay"], default="replay", nargs="?"
    )
    parser.add_argument("--sources", action="store_true")
    args = parser.parse_args()
    if args.stage != "grade":
        lock()
        predict(args.sources)
    if args.stage != "freeze":
        seen = exposures()
        for stage in ("early", "final"):
            grade(stage, args.sources, seen)
