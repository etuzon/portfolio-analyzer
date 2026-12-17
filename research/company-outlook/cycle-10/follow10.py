"""Manual SEC follow-up for one new panel at a time. No arguments means offline inventory."""

from argparse import ArgumentParser
from contextlib import contextmanager
from unittest.mock import patch
from sources10 import RUNTIME, HERE, SAMPLE, ids, store
from model10 import BASE, CAND
from statistics10 import comparison
import follow8

# The cycle 8 reader uses the shared evidence module. Preserve the study path.
store.HERE = HERE
CACHE = RUNTIME / "f011-cycle10/followups"


def ledger(panel, horizon):
    assert panel in SAMPLE and horizon == "q1"
    store.verify("registration.sha256")
    assert store.recorded("method", "protocol.sha256") < store.recorded(
        "forecasts", "predictions.sha256"
    )
    lines = list(store.entries(panel + ".csv"))
    assert len(lines) == dict(forward=11, forwardMix=4, forwardExt=62)[panel]
    assert len({k for r in lines for k in ids(r)}) == 3 * len(lines)
    for r in lines:
        assert r["sample"] == panel and r["status"] == "pending" and r["quarter"] == "1"
        assert r["as_of"] == "13/12/2026" and (r["start"], r["end"], r["deadline"]) == (
            "01/01/2027",
            "31/03/2027",
            "30/06/2027",
        )
        assert r["accel"] and bool(r.get("v6")) == (panel != "forwardExt")
    return [dict(r, by=r["deadline"]) for r in lines]


def mechanical(cases):
    sample = cases[0]["sample"]
    assert all(c["sample"] == sample for c in cases)
    stats = []
    pairs = []
    for m in CAND + BASE:
        s, items = comparison(sample, cases, m, refs=BASE if m in CAND else ())
        stats.append(s)
        pairs.extend(items)
    return dict(
        verified=False,
        requires_manual_review=True,
        total=len(cases),
        mechanical=sum(bool(c["actual"]) for c in cases),
        methods=stats,
        paired=pairs,
    )


@contextmanager
def reader():
    # Reuse audited original Q1 parsing, immutable collection and replay only.
    # The new ledger, output directory and comparison population are local to this process.
    with patch.multiple(follow8, ledger=ledger, comparison=mechanical, CACHE=CACHE):
        yield follow8


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--collect", choices=SAMPLE)
    action.add_argument("--inspect", choices=SAMPLE)
    opts = cli.parse_args()
    with reader() as api:
        if opts.collect:
            api.collect(opts.collect)
        elif opts.inspect:
            api.inspect(opts.inspect, "q1")
        else:
            for panel in SAMPLE:
                print(
                    panel,
                    len(ledger(panel, "q1")),
                    "registered predictions. No outcomes read.",
                )
