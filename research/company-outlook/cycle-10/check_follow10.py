"""Exercise every panel against synthetic SEC-shaped statements, without network or user data."""

import json
from datetime import date, datetime, UTC
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from contextlib import contextmanager
from follow10 import reader, ledger, SAMPLE, ids, follow8
from sources10 import store, HERE


class Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2027, 5, 20, 12, 30, tzinfo=UTC)


def fixture(k):
    acc = k + "-27-000006"
    f = "2027-05-10"
    sub = dict(
        cik=k,
        filings=dict(
            files=[],
            recent={
                key: [v]
                for key, v in zip(
                    follow8.KEYS,
                    (acc, f, "10-Q", "", "2027-03-31", "fixture.htm"),
                    strict=True,
                )
            },
        ),
    )

    def obs(y, v):
        return dict(
            accn=acc,
            filed=f,
            form="10-Q",
            fp="Q1",
            start=str(y) + "-01-01",
            end=str(y) + "-03-31",
            val=v,
        )

    data = {
        "Revenues": [obs(2027, 110), obs(2026, 100)],
        "NetIncomeLoss": [obs(2027, 11)],
    }
    return sub, dict(
        cik=k,
        facts={
            "us-gaap": {t: {"units": {"USD": values}} for t, values in data.items()}
        },
    )


class Dummy:
    def __init__(self, **kw):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def get(self, url):
        k = url.split("CIK")[-1][:10]
        self.raw = fixture(k)[0 if "submissions" in url else 1]
        self.content = json.dumps(self.raw).encode()
        return self

    def raise_for_status(self):
        pass

    def json(self):
        return self.raw


@contextmanager
def rejects(err):
    try:
        yield
    except err:
        return
    raise AssertionError("A negative check was accepted")


def main():
    with (
        TemporaryDirectory(prefix="synthetic-cycle10-") as tmp,
        reader() as api,
        patch.object(api, "CACHE", Path(tmp)),
        patch.object(api.httpx, "Client", Dummy),
        patch.object(api.time, "sleep", lambda x: None),
    ):
        for panel in SAMPLE:
            calls = ledger(panel, "q1")
            with rejects(ValueError):
                api.parse(calls[0]["cik"], *fixture(calls[0]["cik"]), date(2027, 3, 31))
            with patch.object(api, "datetime", Clock):
                api.collect(panel)
            folder = next((Path(tmp) / panel).iterdir())
            now = Clock.now().date()
            result = api.inspect_quarter(panel, "q1", folder, now)
            assert result["mechanical"] == len(calls) and not result["verified"]
            assert all(
                m["n"] == sum(bool(c[m["model"]]) for c in calls)
                for m in result["methods"]
            )
            from sources10 import rows

            assert all(
                r["actual"] == "neutral" and r["status"] == "manual_review"
                for r in rows(folder / "mechanical.csv")
            )
            obs = {r["cik"]: r for r in store.read(folder / "observed.jsonl.gz")}
            for index, error in enumerate(("no_filing", "ambiguous", "date", "late")):
                k = ids(calls[index])[1]
                sub, data = fixture(k)
                if error == "no_filing":
                    sub["filings"]["recent"]["form"][0] = "10-Q/A"
                if error == "ambiguous":
                    vals = data["facts"]["us-gaap"]["Revenues"]["units"]["USD"]
                    vals.append(dict(vals[0], val=112))
                if error == "date":
                    sub["filings"]["recent"]["reportDate"][0] = "2027-03-30"
                if error == "late":
                    sub["filings"]["recent"]["filingDate"][0] = "2027-07-01"
                obs[k] = api.parse(k, sub, data, now)
            cases, r = api.review(calls, obs, now)
            assert r["mechanical"] == len(calls) - 4 and all(
                x["status"] == "pending" for x in cases[:4]
            )
            later, _ = api.review(calls, obs, date(2027, 7, 2))
            assert all(x["status"] == "ungraded" for x in later[:4])
            sub, data = fixture(k)
            data["cik"] = "0"
            with rejects(AssertionError):
                api.parse(k, sub, data, now)
            sub["filings"]["files"] = [{"filingTo": "2027-04-01"}]
            with rejects(ValueError):
                api.parse(k, sub, fixture(k)[1], now)
            (folder / "mechanical.csv").write_text("synthetic corruption")
            with rejects(ValueError):
                api.inspect_quarter(panel, "q1", folder, now)
            print(panel, "synthetic evidence checks passed")
    assert store.HERE == HERE


if __name__ == "__main__":
    main()
