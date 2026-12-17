"""One explicit panel at a time. No command line options means offline inventory."""

import argparse
import gzip
import json
import os
import time
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256

import httpx

from checkpoint11 import DATA, HERE, read, save, url
from entries11 import amounts, first, flagged, history, link, signal
from predict11 import METHODS

ROOT = DATA / "followups"
PANELS = {"Q1_US": 27, "Q1_mixed": 5, "Q2_US": 26, "Q2_mixed": 3}
WINDOWS = {
    "Q1": ("2027-04-01", "2027-06-30", "01-01", "03-31"),
    "Q2": ("2027-07-01", "2027-09-30", "04-01", "06-30"),
}


def verify():
    for title in ("registration", "membership", "design"):
        for row in (HERE / (title + ".sha256")).read_text().splitlines():
            expected, filename = row.split("  ", 1)
            if sha256((HERE / filename).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Changed registration input {filename}")
    assert (
        (HERE / "design.utc").read_text()
        < (HERE / "membership.utc").read_text()
        < (HERE / "registration.utc").read_text()
    )
    calls = read(HERE / "forecasts.csv")
    assert Counter(c["panel"] for c in calls) == PANELS
    assert all(c["status"] == "pending" and c["as_of"] == "13/12/2026" for c in calls)
    members = {k for c in calls for k in ids(c)}
    assert len(members) == 3 * len(calls)
    assert members.isdisjoint(r["cik"] for r in read(HERE / "checkpoint.csv"))
    assert members.isdisjoint(c["alternate"] for c in calls)
    return calls


def ids(call):
    return [call["cik"], *call["peers"].split()]


def cases(panel):
    if panel not in PANELS:
        raise ValueError("Unregistered panel")
    return [r for r in verify() if r["panel"] == panel]


def period(panel, today):
    start, stop, _, _ = WINDOWS[panel[:2]]
    if not start <= today.isoformat() <= stop:
        raise ValueError("Collection restricted to this panel's registered filing window")
    return start, stop


def read_member(k, panel, submissions, facts, today, retrieved=None):
    start, _ = period(panel, today)
    quarter = panel[:2]
    _, _, since, end = WINDOWS[quarter]
    if any(str(obj["cik"]).zfill(10) != k for obj in (submissions, facts)):
        raise ValueError("Issuer identity mismatch")
    records = history(submissions, "2026-12-14", today.isoformat())
    row = {
        "cik": k,
        "accession": "",
        "url": "",
        "filed": "",
        "accepted": "",
        "flags": "",
        "reason": "",
        "sales": None,
        "prior_sales": None,
        "net_income": None,
        "tags": "",
        "profit_loss": None,
        "nci": None,
    }
    if records is None:
        return {**row, "reason": "incomplete_history"}
    row["flags"] = " ".join(r["accessionNumber"] for r in flagged(records))
    src = first(records, "10-Q", start, today.isoformat())
    if not src:
        return {**row, "reason": "missing_filing"}
    row.update(
        accession=src["accessionNumber"],
        url=link(k, src),
        filed=src["filingDate"],
        accepted=src["acceptanceDateTime"],
    )
    try:
        accepted = datetime.fromisoformat(src["acceptanceDateTime"])
    except (ValueError, TypeError):
        return {**row, "reason": "acceptance"}
    if (
        accepted.tzinfo is None
        or accepted.astimezone(UTC).date() > today
        or (retrieved is not None and accepted > retrieved)
    ):
        return {**row, "reason": "acceptance"}
    p = amounts(facts, src, quarter, 2027, since, end)
    if isinstance(p, str):
        return {**row, "reason": p}
    row.update(
        {field: p[field] for field in ("sales", "prior_sales", "net_income", "tags", "profit_loss", "nci")}
    )
    return row


def results(calls, observed):
    # Evidence can produce a mechanical classification only.
    for c in calls:
        group = [observed[k] for k in ids(c)]
        missing = [r["cik"] for r in group if r["reason"]]
        actual, growth, margin = (None, None, None) if missing else signal(group)
        yield {
            "panel": c["panel"],
            "cik": c["cik"],
            "name": c["name"],
            "peers": c["peers"],
            "status": "incomplete" if missing else "manual_review",
            "verified": 0,
            "review": c["review"],
            "missing": " ".join(missing),
            "event_members": " ".join(r["cik"] for r in group if r["flags"]),
            "mechanical": actual,
            "growth_gap": growth,
            "margin_gap": margin,
            **{m + "_match": int(c[m] == actual) if c[m] and actual else None for m in METHODS},
        }


def path_sources(calls):
    for k in sorted(k for c in calls for k in ids(c)):
        yield k, "submissions", url(k)
        yield k, "facts", f"https://data.sec.gov/api/xbrl/companyfacts/CIK{k}.json"


def replay(folder, panel, calls, today, complete):
    records = read(folder / "sources.csv")
    raw = {}
    stamps = {}
    for info, (k, kind, link_url) in zip(records, path_sources(calls), strict=True):
        assert (info["cik"], info["kind"], info["url"]) == (k, kind, link_url)
        assert info["retrieved_utc"][:10] == today.isoformat()
        data = gzip.decompress((folder / (k + "-" + kind + ".gz")).read_bytes())
        if sha256(data).hexdigest() != info["sha256"]:
            raise ValueError("Changed response")
        raw[k, kind] = json.loads(data)
        if kind == "submissions":
            stamps[k] = datetime.fromisoformat(info["retrieved_utc"])
    obs = {
        k: read_member(k, panel, raw[k, "submissions"], raw[k, "facts"], today, stamps[k])
        for c in calls
        for k in ids(c)
    }
    output = list(results(calls, obs))
    if complete:
        if read(folder / "observed.csv") != stringify(obs.values()) or read(
            folder / "mechanical.csv"
        ) != stringify(output):
            raise ValueError("Changed observations")
    else:
        save(folder / "observed.csv", list(obs.values()))
        save(folder / "mechanical.csv", output)
    return output


def stringify(records):
    return [{k: "" if v is None else str(v) for k, v in r.items()} for r in records]


def seal(folder, panel):
    return {
        "panel": panel,
        "registration": sha256((HERE / "registration.sha256").read_bytes()).hexdigest(),
        "files": {
            name: sha256((folder / name).read_bytes()).hexdigest()
            for name in ("sources.csv", "observed.csv", "mechanical.csv")
        },
    }


def collect(panel):
    calls = cases(panel)
    now = datetime.now(UTC)
    period(panel, now.date())
    folder = ROOT / panel / now.strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True, exist_ok=False)
    receipts = []
    agent = os.getenv("SEC_USER_AGENT", "Accounts Manager public financial research")
    with httpx.Client(headers={"User-Agent": agent}, timeout=45) as client:
        for k, kind, uri in path_sources(calls):
            for delay in (0.4, 5, 20):
                time.sleep(delay)
                if datetime.now(UTC).date() != now.date():
                    raise ValueError("Collect one UTC date per snapshot")
                try:
                    response = client.get(uri)
                    response.raise_for_status()
                    break
                except httpx.HTTPError:
                    if delay == 20:
                        raise
            stamp = datetime.now(UTC).isoformat()
            raw = response.content
            with (folder / (k + "-" + kind + ".gz")).open("xb") as f:
                f.write(gzip.compress(raw, mtime=0))
            receipts.append(
                {
                    "cik": k,
                    "kind": kind,
                    "url": uri,
                    "retrieved_utc": stamp,
                    "sha256": sha256(raw).hexdigest(),
                }
            )
    save(folder / "sources.csv", receipts)
    replay(folder, panel, calls, now.date(), False)
    with (folder / "complete.json").open("x") as f:
        json.dump(seal(folder, panel), f)
    return folder


def inspect(panel, folder):
    calls = cases(panel)
    today = datetime.strptime(folder.name, "%Y%m%dT%H%M%S%fZ").date()
    period(panel, today)
    if json.loads((folder / "complete.json").read_text()) != seal(folder, panel):
        raise ValueError("Incomplete or changed snapshot")
    records = replay(folder, panel, calls, today, True)
    print(panel, folder.name, dict(Counter(r["status"] for r in records)), "verified 0")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--collect", choices=PANELS)
    mode.add_argument("--inspect", choices=PANELS)
    opts = parser.parse_args()
    if opts.collect:
        inspect(opts.collect, collect(opts.collect))
    elif opts.inspect:
        completed = sorted((ROOT / opts.inspect).glob("*/complete.json"))
        if not completed:
            print(opts.inspect, "no completed snapshots")
        for receipt in completed:
            inspect(opts.inspect, receipt.parent)
    else:
        print("Frozen pending forecasts", dict(Counter(r["panel"] for r in verify())))
        print("Offline inventory only. No verified outcomes.")


if __name__ == "__main__":
    main()
