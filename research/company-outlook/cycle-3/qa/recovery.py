"""Exercise the research refresh through simulated SEC HTTP responses. No real outcome or network."""

import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import httpx
from checks import ROOT, hash_file, records

sys.path.insert(0, str(ROOT))
import settle  # noqa: E402
from engine import main  # noqa: E402


class Clock(datetime):
    tick = 0

    @classmethod
    def now(cls, tz=None):
        return datetime(2027, 3, 4 + cls.tick, tzinfo=timezone.utc)


def submissions(cik):
    rows = [
        ("10-K", "2026-12-31", "2027-02-22", "original"),
        ("10-K", "2026-12-31", "2027-02-23", "late"),
        ("10-K/A", "2026-12-31", "2027-02-24", "amended"),
        ("10-K", "2025-12-31", "2026-02-22", "prior"),
    ]
    columns = dict(zip(("form", "reportDate", "filingDate", "accessionNumber"), zip(*rows[::-1])))
    return dict(cik=cik, filings=dict(recent=columns))


def facts(cik, situation):
    before = dict(
        start="2025-01-01",
        end="2025-12-31",
        form="10-K",
        fp="FY",
        val=1000,
        accn="original",
        filed="2027-02-22",
    )
    now = dict(before, start="2026-01-01", end="2026-12-31", val=1000)
    later = dict(now, val=2000, accn="late", filed="2027-02-23")
    amendment = dict(now, val=3000, accn="amended", form="10-K/A", filed="2027-02-24")
    if situation == "changed":
        before = dict(before, val=900)
    series = dict(Revenues=[before, now, later, amendment], NetIncomeLoss=[dict(now, val=100)])
    if situation == "partial":
        del series["NetIncomeLoss"]
    return dict(
        cik=int(cik), facts={"us-gaap": {tag: {"units": {"USD": rows}} for tag, rows in series.items()}}
    )


def run():
    files = {path: hash_file(path) for path in ROOT.glob("prospective*")}
    calls = settle.frozen()
    ids = {r["cik"] for r in calls}
    assert len(ids) == len(calls)
    absent, partial, error = (calls[i]["cik"] for i in (0, len(calls) // 2, -1))
    state = {absent: "absent", partial: "partial", error: "error"}
    requested = []
    original = httpx.Client

    def handle(request):
        path = request.url.path
        cik = path.rsplit("CIK", 1)[1].split(".")[0]
        kind = "sub" if "submissions" in path else "facts"
        assert request.url.host == "data.sec.gov" and cik in ids
        requested.append((cik, kind))
        if (kind, state.get(cik)) in (("sub", "absent"), ("facts", "error")):
            return httpx.Response(503)
        return httpx.Response(200, json=submissions(cik) if kind == "sub" else facts(cik, state.get(cik)))

    def mock_client(**kwargs):
        return original(transport=httpx.MockTransport(handle))

    with (
        TemporaryDirectory() as folder,
        patch.object(settle, "HISTORY", Path(folder)),
        patch.object(settle, "datetime", Clock),
        patch.object(main, "datetime", Clock),
        patch.object(settle.time, "sleep", lambda _: None),
        patch.object(httpx, "Client", mock_client),
    ):
        sealed = {}
        for i in range(4):
            Clock.tick = i
            requested.clear()
            if i == 1:
                state = {partial: "changed"}
            elif i > 1:
                state = {}
            settle.check(True)
            expected = {absent, partial, error} if i == 0 else {partial} if i == 1 else set()
            paths = sorted(Path(folder).glob("*/grades.csv"))
            assert len(paths) == i + 1
            grades = records(paths[-1])
            assert len(grades) == len(calls)
            for g, c in zip(grades, calls, strict=True):
                blocked = expected.intersection({c["cik"], *c["peers"].split()})
                assert g["cik"] == c["cik"]
                if blocked:
                    assert g["status"].startswith("pending_") and g["actual"] == ""
                else:
                    assert g["status"] == "graded" and g["actual"] == "neutral"
            prior = settle.verified_history(Path(folder))
            assert all(r["accession"] == "original" for r in prior.values())
            assert all(hash_file(p) == checksum for p, checksum in sealed.items())
            sealed[paths[-1]] = hash_file(paths[-1])
            if i == 1:
                assert set(requested) == {
                    (absent, "sub"),
                    (absent, "facts"),
                    (partial, "facts"),
                    (error, "facts"),
                }
            if i == 2:
                assert requested == [(partial, "facts")]
            if i == 3:
                assert not requested
        for path in (paths[0], paths[-1].parent / "observed.jsonl.gz"):
            original_content = path.read_bytes()
            path.write_bytes(original_content + b"damage")
            try:
                settle.verified_history(Path(folder))
            except ValueError:
                pass
            else:
                raise AssertionError("a modified snapshot passed verification")
            path.write_bytes(original_content)
            assert len(settle.verified_history(Path(folder))) == len(calls)
    assert all(hash_file(p) == checksum for p, checksum in files.items())
    print("Four temporary, synthetic refreshes preserved first filings and earlier snapshots")


if __name__ == "__main__":
    logging.getLogger("httpx").setLevel(logging.WARNING)
    run()
