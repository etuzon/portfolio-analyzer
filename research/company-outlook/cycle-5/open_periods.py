"""What first reported revenue would make each open adjustment closer? No grading."""

from datetime import date, datetime, timedelta
from decimal import Decimal as D
from hashlib import sha256
import json

from sample import HERE, LAST, rows
from forecast import save_rows, display

FOLDER = LAST / "events/forward"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    manifest = FOLDER / "forecasts.sha256"
    receipt = json.loads((FOLDER / "record.json").read_text())
    assert digest(manifest) == receipt["manifest_sha256"] and receipt["validation_credit"] == 0
    for line in manifest.read_text().splitlines():
        checksum, filename = line.split("  ", 1)
        assert digest(FOLDER / filename) == checksum
    stamp = datetime.fromisoformat((HERE/"shadow.utc").read_text().split("  ")[0])
    results = []
    for r in rows(FOLDER/"forecasts.csv"):
        assert r["status"] == "pending" and r["recorded_utc"] == receipt["recorded_utc"]
        assert datetime.fromisoformat(r["recorded_utc"]) < stamp
        start = date.fromisoformat(r["target_start"])
        assert start <= stamp.date() < start + timedelta(days=74)
        if r["target_end"]:
            assert 75 <= (date.fromisoformat(r["target_end"]) - start).days + 1 <= 105
        raw, adjusted, growth, high, low = (D(r[k+"_m"]) for k in ("raw", "adjusted", "growth", "high", "low"))
        assert raw == (high+low)/2 and adjusted > max(high, growth) > 0
        tie_raw, tie_growth = (raw+adjusted)/2, (growth+adjusted)/2
        for other, tie in [(raw, tie_raw), (growth, tie_growth)]:
            for move in (-1, 0, 1):
                actual = tie + move
                delta = abs(other-actual) - abs(adjusted-actual)
                assert (delta > 0) - (delta < 0) == move
        results.append(dict(symbol=r["symbol"], cik=r["cik"], recorded_utc=r["recorded_utc"], as_of=display(stamp.date()),
                            fiscal_end=display(r["target_end"]) if r["target_end"] else r["target"],
                            low_m=low, high_m=high, midpoint_m=raw, adjusted_m=adjusted, growth_m=growth,
                            tie_with_midpoint_m=tie_raw, above_high_m=tie_raw-high, tie_with_growth_m=tie_growth,
                            extra_week=r["extra_week"], status="pending", validation_credit=0))
    assert len(results) == receipt["pending"] == 3
    save_rows(HERE / "quarterly-thresholds.csv", results)
    print("Three open sales forecasts. No result observed.")


if __name__ == "__main__":
    run()
