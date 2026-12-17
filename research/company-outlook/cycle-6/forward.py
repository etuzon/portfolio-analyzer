"""Incremental research calls. Read only the existing ledgers and their dated snapshots."""

from argparse import ArgumentParser
from datetime import UTC, datetime
from statistics import median
from unittest.mock import patch
import json

from universe6 import HERE, LAST
from rule import PRIMARY, MAIN, confirm
import records as store
import shadow
import open_periods
from evidence import FORWARD
from forecast import member
from panel import parsed


def overlay(panel):
    module, prefix, n = shadow.PANELS[panel]
    base = module.frozen()
    if not isinstance(base, list):
        base = list(base)
    ids = {r["cik"] for r in base}
    assert len(ids) == len(base) == n
    raw = {r["cik"]: r for r in store.read(module.HERE / f"{prefix}-baseline.jsonl.gz") if r["cik"] in ids}
    values = {k: member(parsed(r))["net_margin_change_percent"] for k, r in raw.items()}
    for r in base:
        k = r["cik"]
        assert raw[k]["accession"] == r["accession"] and r["fiscal"] == "31/12/2025"
        assert r["as_of"] == "12/12/2026" and r["deadline"] == "06/03/2028"
        spread = values[k] - median(values[p] for p in r["peers"].split())
        if "change_spread" in r:
            assert float(r["change_spread"]) == spread
        new = confirm(r["persistence"], spread)
        assert new in ("neutral", r["persistence"])
        fields = "year cik name sic accession peers fiscal as_of deadline score v6 persistence neutral"
        yield {**{name: r[name] for name in fields.split()}, "change_spread": spread, PRIMARY: new}


def record():
    start = store.recorded("method", "protocol.sha256")
    if not (HERE / "shadow.utc").exists() and datetime.now(UTC).date() != FORWARD:
        raise ValueError("No backdating")
    ids = set()
    files = ["protocol.sha256", "method.utc", "rule.py", "forward.py"]
    for name, (module, prefix, n) in shadow.PANELS.items():
        old = json.loads((module.HERE / f"{prefix}-record.json").read_text())
        assert datetime.fromisoformat(old["recorded_utc"]) < start
        calls = list(overlay(name))
        assert ids.isdisjoint(r["cik"] for r in calls)
        ids.update(r["cik"] for r in calls)
        files.append(f"shadow-{name}.csv")
        store.write(files[-1], calls)
        print(name, n, sum(r[PRIMARY] != r["persistence"] for r in calls), "changed against repetition")
    store.seal("shadow.sha256", files)
    stamp = store.stamp("shadow", "shadow.sha256")
    assert stamp.date() == FORWARD and stamp > start
    # Validate the three prior records and their actual observation windows. No outcomes yet.
    with patch.object(open_periods, "HERE", HERE):
        open_periods.run()
    assert (LAST / "quarterly-thresholds.csv").read_bytes() == (
        HERE / "quarterly-thresholds.csv"
    ).read_bytes()


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--compare", choices=shadow.PANELS)
    with patch.object(store, "HERE", HERE):
        record()
        args = parser.parse_args()
        if args.compare:
            with patch.multiple(shadow, HERE=HERE, MAIN=MAIN):
                shadow.compare(args.compare)
