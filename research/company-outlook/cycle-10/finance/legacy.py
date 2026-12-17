"""No new retrieval. Reconfirm membership, chronology and SEC boundary of the 271 frozen calls."""

import gzip
import json
import sys
from collections import Counter
from hashlib import sha256

from checks import BASE, RUNTIME, STUDY, records


def confirm():
    frozen = {}

    def add(rows, horizon, name, deadline):
        for r in rows:
            assert (horizon, name, r["cik"]) not in frozen
            frozen[horizon, name, r["cik"]] = (r.get("peers", ""), deadline)

    for cycle, annual, name in [(2, "forward", "original"), (3, "prospective", "screened")]:
        add(records(BASE / f"cycle-{cycle}" / (annual + "-predictions.csv")), "annual", name, "06/03/2028")
        for n, part, day in [(8, "q1", "30/06/2027"), (7, "q2", "30/09/2027")]:
            add(records(BASE / f"cycle-{n}" / f"{part}-{name}.csv"), part, name, day)
    for cycle, name in [(4, "software"), (6, "holiday")]:
        add(records(BASE / f"cycle-{cycle}" / "events/forward/forecasts.csv"), "guidance", name, "30/04/2027")
    assert len(frozen) == 271
    previous = records(BASE / "cycle-9/status.csv")
    names = set()
    for row in previous:
        assert frozen.pop((row["horizon"], row["panel"], row["cik"])) == (row["peers"], row["deadline"])
        assert row["status"] == "pending" and not row["actual"]
        if row["horizon"] == "guidance":
            assert row["announce_by"] == "31/03/2027"
        names.update([row["cik"], *row["peers"].split()])
    assert len(names) == 149 and not frozen
    prior = {x["cik"]: x for x in records(BASE / "cycle-9/sec.csv")}
    now = records(STUDY / "checkpoint.csv")
    assert len(now) == len(names) and set(prior) == names
    for r in now:
        k = r["cik"]
        names.remove(k)
        assert r["sha256"] == prior[k]["sha256"] and r["same_digest"] == "1"
        assert r["latest_filed"] < "2026-12-12" and r["latest_accepted"] < "2026-12-12T18:29:09"
        if "--sources" in sys.argv:
            body = gzip.decompress((RUNTIME / "f011-cycle10/check" / (k + ".gz")).read_bytes())
            assert sha256(body).hexdigest() == r["sha256"]
            obj = json.loads(body)
            assert int(obj["cik"]) == int(k)
            filings = obj["filings"]["recent"]
            assert max(filings["acceptanceDateTime"]) < "2026-12-12T18:29:09"
            assert max(filings["filingDate"]) < "2026-12-12"
            assert not any(
                f == "10-K" and p >= "2026-12-01"
                for f, p in zip(filings["form"], filings["reportDate"], strict=True)
            )
    assert not names
    print("Prior 271 and 149 distinct SEC histories:", Counter((r["horizon"], r["panel"]) for r in previous))


if __name__ == "__main__":
    confirm()
