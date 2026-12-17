"""Synthetic point-in-time checks of the read-only annual comparison and new Q2 observation."""

from contextlib import redirect_stdout, ExitStack
from datetime import UTC, date, datetime
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import follow
from follow import store, MAIN, ids, shadow, KEYS
from engine import main

sys.path.insert(0, str(follow.HERE.parent / "cycle-6/qa"))
from snapshots import Clock as AnnualClock, fake, invalid


def annual(panel):
    module, _, total = shadow.PANELS[panel]
    assert len(module.frozen()) == total
    live = [r for r in store.entries(f"shadow-{panel}.csv") if r["nine"]]
    k = live[0]["peers"].split()[0]
    competing = live[-1]["cik"]
    excluded = {k} if panel == "original" else {k, competing}
    expected = [r for r in live if excluded.isdisjoint(ids(r))]
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        stack.enter_context(patch.object(module, "HISTORY", Path(tmp)))
        for m in (main, module, shadow):
            stack.enter_context(patch.object(m, "datetime", AnnualClock))
        log = stack.enter_context(redirect_stdout(io.StringIO()))
        if panel == "original":
            with (
                patch.object(module, "retrieve", lambda keys, folder: dict.fromkeys(keys)),
                patch.object(module, "observation", lambda issuer, *a: fake(issuer, k, competing)),
            ):
                module.run(refresh=True)
        else:
            with patch.object(
                module, "observe", lambda client, folder, issuer, *a: fake(issuer, k, competing)
            ):
                module.check(True)
        log.truncate(0)
        log.seek(0)
        follow.annual(panel)
        rows = [json.loads(line) for line in log.getvalue().splitlines() if line.startswith("{")]
        assert [r["model"] for r in rows] == list(MAIN)
        for r in rows:
            assert r["n"] == len(expected)
            assert r["hits"] == sum(c[r["model"]] == "neutral" for c in expected)
        (folder,) = Path(tmp).iterdir()
        (folder / "grades.csv").write_bytes(b"altered")
        invalid(lambda: follow.annual(panel))
    print(panel, len(expected), "comparable synthetic annual grades, corrupted snapshot rejected")


def fixture(k):
    records = [
        ["later", "2027-09-01", "10-Q", "", "2027-06-30", "later.htm"],
        ["first", "2027-07-31", "10-Q", "", "2027-06-30", "first.htm"],
        ["event", "2027-07-02", "8-K", "2.01,5.01", "2027-07-01", "change.htm"],
    ]
    headers = dict(zip(KEYS, zip(*records)))
    index = dict(cik=k, filings=dict(recent=headers, files=[]))

    def data(t):
        return dict(
            units=dict(
                USD=[
                    dict(accn=acc, form="10-Q", fp="Q2", filed=filed, start=start, end=end, val=v)
                    for acc, filed, start, end, v in [
                        (
                            "first",
                            "2027-07-31",
                            "2027-04-01",
                            "2027-06-30",
                            100 if t == "Revenues" else 9,
                        ),
                        ("first", "2027-07-31", "2026-04-01", "2026-06-30", 100),
                        ("first", "2027-07-31", "2027-01-01", "2027-06-30", 200),
                        ("later", "2027-09-01", "2027-04-01", "2027-06-30", 999),
                    ]
                ]
            )
        )

    return index, dict(
        cik=k, facts={"us-gaap": {t: data(t) for t in ("Revenues", "NetIncomeLoss")}}
    )


def quarterly(panel):
    follow.store.recorded("follow", "follow.sha256")
    calls = list(store.entries("q2-" + panel + ".csv"))
    inputs = {k: fixture(k) for r in calls for k in ids(r)}
    parse = follow.parse
    day = date(2027, 9, 30)
    observed = {k: parse(k, *v, day) for k, v in inputs.items()}
    assert all(
        r["accession"] == "first"
        and r["events"][0]["accession"] == "event"
        and len(r["facts"]) == 4
        for r in observed.values()
    )
    result, stats = follow.review(calls, observed, day)
    assert stats["mechanical"] == len(calls) and not stats["verified"]
    assert all(c["actual"] == "neutral" and c["status"] == "manual_review" for c in result)
    k = calls[0]["peers"].split()[0]
    invalid(lambda: parse("9999999999", *inputs[k], day))
    invalid(lambda: follow.review(calls, observed, date(2027, 6, 30)))
    invalid(lambda: follow.review(calls, observed, date(2027, 7, 22)))
    assert "accession" not in parse(k, *inputs[k], date(2027, 7, 30))
    observed[k]["facts"].append(["SalesRevenueNet", "2027-04-01", "2027-06-30", 222])
    pending, stats = follow.review(calls, observed, day)
    missing, stats = follow.review(calls, observed, date(2027, 10, 1))
    for c, before, after in zip(calls, pending, missing, strict=True):
        if k in ids(c):
            assert before["status"] == "pending" and after["status"] == "ungraded"
        else:
            assert before["actual"] == after["actual"] == "neutral"

    class QClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2027, 9, 30, tzinfo=UTC)

    class NoClock(QClock):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 12, tzinfo=UTC)

    with patch.object(follow, "datetime", NoClock), patch.object(follow.httpx, "Client") as network:
        invalid(lambda: follow.quarter(panel))
        network.assert_not_called()
    with (
        TemporaryDirectory() as tmp,
        patch.object(follow, "datetime", QClock),
        patch.object(follow, "Q2", Path(tmp)),
        patch.object(follow.time, "sleep"),
        patch.object(follow.httpx, "Client") as fake_client,
    ):

        def response(url):
            k = url.rsplit("CIK", 1)[1].split(".")[0]
            return follow.httpx.Response(
                200,
                request=follow.httpx.Request("GET", url),
                json=inputs[k][int("companyfacts" in url)],
            )

        fake_client.return_value.__enter__.return_value.get.side_effect = response
        follow.quarter(panel)
        (folder,) = (Path(tmp) / panel).iterdir()
        with patch.object(store, "HERE", folder):
            store.verify("complete.sha256")
            assert len(list(store.entries("sources.csv"))) == 2 * len(inputs)
            assert all(r["status"] == "manual_review" for r in store.entries("mechanical.csv"))
            assert not json.loads((folder / "comparison.json").read_text())["verified"]
            (folder / "mechanical.csv").write_bytes(b"changed")
            invalid(lambda: store.verify("complete.sha256"))


if __name__ == "__main__":
    for name in shadow.PANELS:
        annual(name)
        quarterly(name)
    print("Synthetic follow-ups passed. No new results requested.")
