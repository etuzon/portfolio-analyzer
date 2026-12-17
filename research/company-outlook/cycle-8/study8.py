"""Lock and replay the research in strict sequence. A different output can never overwrite a receipt."""

from datetime import UTC, date, datetime
from argparse import ArgumentParser
from unittest.mock import patch

from model8 import HERE, SEVEN, OPEN, store, predictions
from quarter8 import prior_exposure, extract, grade
from measure8 import summarize


def previous():
    for number in range(2, 8):
        with patch.object(store, "HERE", HERE.parent / f"cycle-{number}"):
            store.verify("checksums.sha256")
    store.verify("controls.sha256")


def lock():
    previous()
    files = [
        "protocol.md",
        "controls8.py",
        "controls.sha256",
        "controls.utc",
        "simulation-results.csv",
        "finance/plan.md",
        "finance/plan.utc",
        "finance/plan.sha256",
        "model8.py",
        "quarter8.py",
        "measure8.py",
        "study8.py",
        "../cycle-7/predictions.sha256",
        "../cycle-7/forecasts.utc",
        "../cycle-7/protocol.sha256",
        "../cycle-7/submissions.csv",
        "../cycle-7/sources.csv",
        "../cycle-7/inputs.jsonl.gz",
        "../cycle-7/attempts.csv",
        "../cycle-7/predictions.csv",
        *[f"../cycle-{n}/checksums.sha256" for n in range(2, 8)],
        *[
            "../../../app/" + f + ".py"
            for f in ("main", "providers", "outlook_scoring", "local_portfolio")
        ],
    ]
    store.seal("protocol.sha256", files)
    locked = store.stamp("method", "protocol.sha256")
    assert store.recorded("controls", "controls.sha256") < locked
    print("Method", locked, flush=True)


def predict():
    method = store.recorded("method", "protocol.sha256")
    if not (HERE / "forecasts.utc").exists() and datetime.now(UTC).date() != date(2026, 12, 13):
        raise ValueError("Registration closed")
    files = ["protocol.sha256", "method.utc"]
    for panel in ("history", *OPEN):
        batch = list(predictions(panel))
        assert len(batch) == (1680 if panel == "history" else OPEN[panel][-1])
        name = "predictions.csv" if panel == "history" else f"q1-{panel}.csv"
        store.write(name, batch)
        files.append(name)
        if panel != "history":
            for purpose, start, end, by in [
                ("q2", "01/04/2027", "30/06/2027", "30/09/2027"),
                ("annual", "01/01/2026", "31/12/2026", "06/03/2028"),
            ]:
                name = f"{purpose}-{panel}.csv"
                store.write(name, [dict(c, start=start, end=end, by=by) for c in batch])
                files.append(name)
        print(panel, len(batch), flush=True)
    store.seal("predictions.sha256", files)
    when = store.stamp("forecasts", "predictions.sha256")
    assert method < when and when.date() == date(2026, 12, 13)
    print("Forecasts", when, flush=True)


def evaluate(phase, sources, prior):
    store.ready(phase)
    previous_time = store.recorded("forecasts", "predictions.sha256")
    files = ["predictions.sha256", "forecasts.utc", f"{phase}-first.jsonl.gz"]
    if phase == "final":
        previous_time = store.recorded("early", "early-results.sha256")
        files.extend(["early-results.sha256", "early.utc"])
    calls = [
        r for r in store.entries("predictions.csv") if (int(r["year"]) < 2020) == (phase == "early")
    ]
    observed = extract(phase, calls, sources)
    cases = list(grade(calls, observed, prior))
    tables = dict(grades=cases, **summarize(cases))
    for label, table in tables.items():
        name = f"{phase}-{label}.csv"
        store.write(name, table)
        files.append(name)
    receipt = phase + "-results.sha256"
    store.seal(receipt, files)
    when = store.stamp(phase, receipt)
    assert previous_time < when
    print(phase, when, flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=("lock", "forecast", "early", "final", "replay"),
        default="replay",
        nargs="?",
    )
    parser.add_argument(
        "--sources",
        action="store_true",
        help="Re-extract original filings from retained public archives",
    )
    args = parser.parse_args()
    if args.stage in ("lock", "replay"):
        lock()
    if args.stage in ("forecast", "replay"):
        predict()
    if args.stage in ("early", "final", "replay"):
        store.recorded("forecasts", "predictions.sha256")
        prior = prior_exposure()
        for phase in ("early", "final"):
            if args.stage in (phase, "replay"):
                evaluate(phase, args.sources, prior)
