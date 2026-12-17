"""Exercise the read-only comparison with temporary synthetic statements. No live refresh."""

from contextlib import redirect_stdout
from datetime import UTC, datetime
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import forward
from forward import shadow
from engine import main


class Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2027, 3, 31, tzinfo=UTC)


def invalid(action):
    try:
        action()
    except (AssertionError, ValueError):
        return
    raise AssertionError("invalid observation accepted")


def fake(cik, blocked, competing):
    r = dict(cik=cik, year=2026, baseline_end="2025-12-31")
    if cik == blocked:
        return dict(r, reason="missing_original_annual")
    facts = [
        ["Revenues", "2025-01-01", "2025-12-31", 10000],
        ["Revenues", "2026-01-01", "2026-12-31", 10000],
        ["NetIncomeLoss", "2026-01-01", "2026-12-31", 1000],
    ]
    if cik == competing:
        facts.append(["SalesRevenueNet", "2026-01-01", "2026-12-31", 9000])
    return dict(
        r,
        end="2026-12-31",
        roster_end="2026-12-31",
        filed="2027-02-16",
        accession="synthetic",
        facts=facts,
    )


def check(panel):
    module, prefix, n = shadow.PANELS[panel]
    calls = module.frozen()
    blocked, competing = calls[0]["peers"].split()[0], calls[-1]["cik"]
    unavailable = {blocked} if panel == "original" else {blocked, competing}
    expected = [
        c["cik"]
        for c in calls
        if not unavailable.intersection({c["cik"], *c["peers"].split()})
    ]
    assert 0 < len(expected) < n
    today = Clock.now().date()
    with (
        TemporaryDirectory() as tmp,
        patch.object(module, "HISTORY", Path(tmp)),
        patch.object(main, "datetime", Clock),
        patch.object(module, "datetime", Clock),
        patch.object(shadow, "datetime", Clock),
        redirect_stdout(io.StringIO()) as buf,
    ):
        if panel == "original":
            with (
                patch.object(
                    module, "retrieve", lambda keys, folder: dict.fromkeys(keys)
                ),
                patch.object(
                    module, "observation", lambda k, *args: fake(k, blocked, competing)
                ),
            ):
                module.run(refresh=True)
        else:
            with patch.object(
                module,
                "observe",
                lambda client, folder, k, *args: fake(k, blocked, competing),
            ):
                module.check(True)
        (folder,) = Path(tmp).iterdir()
        chosen = shadow.snapshot(panel, folder, today)
        assert [r["cik"] for r in chosen] == expected and all(
            r["actual"] == "neutral" for r in chosen
        )
        invalid(lambda: shadow.snapshot(panel, folder, shadow.FORWARD))
        invalid(lambda: shadow.snapshot(panel, folder, datetime(2027, 4, 1).date()))
        buf.truncate(0)
        buf.seek(0)
        shadow.compare(panel)
        summaries = [
            json.loads(line)
            for line in buf.getvalue().splitlines()
            if line.startswith("{")
        ]
        assert {r["model"] for r in summaries} == set(shadow.MAIN)
        for summary in summaries:
            assert int(summary["n"]) == len(expected)
            assert int(summary["hits"]) == sum(
                r[summary["model"]] == "neutral" for r in chosen
            )
        receipt = folder / "complete.json"
        manifest = json.loads(receipt.read_text())
        grades = folder / "grades.csv"
        grades.write_text(grades.read_text().replace("neutral", "positive", 1))
        invalid(lambda: shadow.snapshot(panel, folder, today))
        manifest[grades.name] = shadow.digest(grades)
        receipt.write_text(json.dumps(manifest))
        invalid(lambda: shadow.snapshot(panel, folder, today))
    print(panel, "synthetic comparison verified", len(expected), "eligible of", n)


if __name__ == "__main__":
    with (
        patch.multiple(shadow, HERE=HERE, MAIN=forward.MAIN),
        patch.object(forward.store, "HERE", HERE),
    ):
        for panel in ["original", "screened"]:
            check(panel)
