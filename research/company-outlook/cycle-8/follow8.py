"""Default is offline. Only --collect after 31 March 2027 requests public SEC evidence."""

from argparse import ArgumentParser
from datetime import UTC, date, datetime
import gzip
import json
import os
import re
import time
from unittest.mock import patch

import httpx

from model8 import HERE, SEVEN, METHODS, OPEN, ids, store, rows
from quarter8 import first, judge
from measure8 import contrast
from metrics import summarize
from sources7 import KEYS, ROOT
from evidence import save, digest, pack
import follow as previous

START = date(2027, 4, 1)
END = date(2027, 6, 30)
CACHE = ROOT / ".runtime/f012-cycle8/followups"


def ledger(panel, horizon):
    assert panel in OPEN and horizon in ("q1", "q2", "annual")
    store.recorded("method", "protocol.sha256")
    store.recorded("forecasts", "predictions.sha256")
    calls = list(store.entries(f"{horizon}-{panel}.csv"))
    assert len(calls) == len({r["cik"] for r in calls}) == OPEN[panel][-1]
    assert all(c["panel"] == panel and c["status"] == "pending" for c in calls)
    return calls


def parse(k, index, facts, day):
    if day < START:
        raise ValueError("Q1 2027 has not ended")
    assert str(index["cik"]).zfill(10) == str(facts["cik"]).zfill(10) == k
    filings = index["filings"]
    if any(a["filingTo"] > "2026-12-12" for a in filings["files"]):
        raise ValueError("Submission history is partial. Review the older files before comparison.")
    history = list(zip(*(filings["recent"][field] for field in KEYS), strict=True))
    return first(k, 2026, history, facts, min(day, END).isoformat())


def comparison(cases):
    valid = [r for r in cases if r["actual"]]
    result = dict(
        verified=False, requires_manual_review=True, total=len(cases), mechanical=len(valid)
    )
    if valid:
        result["methods"] = {m: summarize(valid, m) for m in METHODS}
        result["paired"] = [
            contrast(cases, m, ref) for m in ("growth", "margin", "both") for ref in ("v6", "third")
        ]
    return result


def review(calls, observed, day):
    if day < START:
        raise ValueError("Q1 2027 has not ended")
    assert {k for c in calls for k in ids(c)} == set(observed)
    for k, q in observed.items():
        assert k == q["cik"] and (q["year"], q["fiscal_year"]) == (2026, 2027)
        if q.get("accession"):
            assert START.isoformat() <= q["filed"] <= min(day, END).isoformat()
    indexed = {(2026, k): q for k, q in observed.items()}
    cases = []
    for c in calls:
        assert c["year"] == "2026" and c["by"] == "30/06/2027"
        assert len(set(ids(c))) == len(ids(c)) in (3, 4)
        out = judge(c, indexed)
        status = "manual_review" if out["actual"] else ("pending" if day <= END else "ungraded")
        cases.append({**c, **out, "status": status})
    return cases, comparison(cases)


def collect(panel):
    now = datetime.now(UTC)
    if now.date() < START:
        raise ValueError("First collection date is 01/04/2027")
    calls = ledger(panel, "q1")
    folder = CACHE / panel / now.strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    receipts, observed = [], {}
    agent = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    with httpx.Client(headers={"User-Agent": agent}, timeout=45) as client:
        for k in sorted({k for c in calls for k in ids(c)}):
            assert re.fullmatch(r"[0-9]{10}", k)
            data = []
            for route in ("submissions", "api/xbrl/companyfacts"):
                time.sleep(0.4)
                url = f"https://data.sec.gov/{route}/CIK{k}.json"
                reply = client.get(url)
                reply.raise_for_status()
                path = folder / (k + "-" + route.split("/")[-1] + ".gz")
                save(path, gzip.compress(reply.content, mtime=0))
                receipts.append(
                    dict(
                        name=path.name,
                        url=url,
                        retrieved=datetime.now(UTC).isoformat(),
                        sha256_gz=digest(path),
                    )
                )
                data.append(reply.json())
            observed[k] = parse(k, *data, now.date())
    cases, stats = review(calls, observed, now.date())
    with patch.object(store, "HERE", folder):
        store.write("sources.csv", receipts)
        pack(folder / "observed.jsonl.gz", observed.values())
        store.write("mechanical.csv", cases)
        save(folder / "comparison.json", json.dumps(stats, allow_nan=False, indent=2).encode())
        store.seal("complete.sha256", sorted(p.name for p in folder.iterdir()))
    print(folder, stats["mechanical"], "comparisons require manual confirmation")


def inspect_quarter(panel, horizon, folder, day):
    """Verify registered issuers, original documents and first measurements from a sealed snapshot."""
    calls = ledger(panel, horizon)
    q1 = horizon == "q1"
    with patch.object(store, "HERE", folder):
        store.verify("complete.sha256")
    files = {r["name"]: r for r in rows(folder / "sources.csv")}
    members = {k for c in calls for k in ids(c)}
    assert len(files) == len(members) * 2
    obs = {}
    for k in sorted(members):
        data = []
        for route in ("submissions", "api/xbrl/companyfacts"):
            name = k + "-" + route.split("/")[-1] + ".gz"
            path = folder / name
            assert files[name]["url"] == f"https://data.sec.gov/{route}/CIK{k}.json"
            assert digest(path) == files[name]["sha256_gz"]
            data.append(json.loads(gzip.decompress(path.read_bytes())))
        obs[k] = (parse if q1 else previous.parse)(k, *data, day)
    assert list(obs.values()) == list(store.read(folder / "observed.jsonl.gz"))
    if q1:
        cases, stats = review(calls, obs, day)
    else:
        originals = list(rows(SEVEN / f"q2-{panel}.csv"))
        grades, _ = previous.review(originals, obs, day)
        cases = []
        for c, r in zip(calls, grades, strict=True):
            assert all(c[f] == r[f] for f in ("cik", "peers", "sic", "v6", "third", "nine"))
            cases.append(dict(c, actual=r["actual"]))
        stats = comparison(cases)
    return stats


def inspect(panel, horizon):
    calls = ledger(panel, horizon)
    if horizon == "annual":
        base = previous.shadow.PANELS[panel][0].HISTORY
        receipt = "complete.json"
    else:
        base = (CACHE if horizon == "q1" else previous.Q2) / panel
        receipt = "complete.sha256"
    snapshots = sorted(base.glob("*/" + receipt))
    if not snapshots:
        print(panel, horizon, "no completed snapshot")
    for entry in snapshots:
        stamp = entry.parent.name
        assert re.fullmatch(r"[0-9]{8}T[0-9]{6}([0-9]{6})?Z", stamp)
        day = datetime.strptime(stamp[:8], "%Y%m%d").date()
        assert day <= datetime.now(UTC).date()
        if horizon == "annual":
            with patch.object(previous.shadow, "HERE", SEVEN):
                results = previous.shadow.snapshot(panel, entry.parent, day)
            available = {r["cik"]: r for r in results}
            cases = []
            for c in calls:
                grade = available.get(c["cik"])
                if grade:
                    assert all(
                        c[k] == grade[k] for k in ("v6", "peers", "third", "nine", "accession")
                    )
                cases.append(dict(c, actual=grade["actual"] if grade else ""))
            stats = comparison(cases)
        else:
            stats = inspect_quarter(panel, horizon, entry.parent, day)
        print(panel, horizon, stamp, json.dumps(stats, allow_nan=False))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group()
    args.add_argument("--collect", choices=OPEN, help="Only for new Q1 evidence")
    args.add_argument(
        "--inspect", choices=["q1", "q2", "annual"], help="Read local completed snapshots"
    )
    opts = parser.parse_args()
    if opts.collect:
        collect(opts.collect)
    else:
        for panel in OPEN:
            if opts.inspect:
                inspect(panel, opts.inspect)
            else:
                for horizon in ("q1", "q2", "annual"):
                    print(panel, horizon, len(ledger(panel, horizon)), "registered calls")
