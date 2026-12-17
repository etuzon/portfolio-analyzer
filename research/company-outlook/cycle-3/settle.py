"""Read the cycle 3 ledger. On a later date --refresh writes an isolated public SEC snapshot."""
import argparse
from collections import Counter
from datetime import date, datetime, timezone
import gzip
from hashlib import sha256
import json
import os
import time
from unittest.mock import patch

import httpx
from prospective import ARCHIVE, DEADLINE, END, FORWARD, HERE, MODELS, frozen, sales_check
import panel
from panel import digest, extract, pack, parsed, read, save, write
from sources import collect
from study import adjudicate
from metrics import intervals, paired

HISTORY = ARCHIVE / "followups"
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{}.json"
IDENTITY = ("year", "cik", "baseline_end", "filed", "accession", "roster_end")


def complete(row):
    if not row.get("facts") or row.get("reason") or row.get("end") != row["roster_end"]:
        return False
    data = parsed(row)
    now = data["latest"]
    return (not sales_check(row, data) and now.get("comparison_fiscal_date") == END
            and now.get("revenue_growth_percent") is not None and now.get("net_margin_percent") is not None)


def consistent(previous, record):
    # An incomplete provider extract can gain missing fields, never lose or revise a known fact.
    if complete(previous):
        return record == previous
    same = all(previous.get(k) == record.get(k) for k in IDENTITY)
    return same and set(map(tuple, previous.get("facts", []))) <= set(map(tuple, record.get("facts", [])))


def verified_history(directory):
    known = {}
    for receipt in sorted(directory.glob("*/complete.json")):
        for filename, expected in json.loads(receipt.read_text()).items():
            if digest(receipt.parent / filename) != expected:
                raise ValueError("changed prior observation")
        if digest(receipt.parent / "prospective.sha256") != digest(HERE / "prospective.sha256"):
            raise ValueError("different forecast set")
        for r in read(receipt.parent / "observed.jsonl.gz"):
            prior = known.get(r["cik"])
            if prior and not consistent(prior, r):
                raise ValueError("conflicting prior annual observation")
            if r.get("accession"):
                known[r["cik"]] = r
    return known


def first_annual(payload, cik, today):
    if str(payload["cik"]).zfill(10) != cik:
        raise ValueError("submission identity mismatch")
    recent = payload["filings"]["recent"]
    keys = ("form", "reportDate", "filingDate", "accessionNumber")
    rows = list(zip(*(recent[k] for k in keys), strict=True))
    # A truncated feed cannot prove whether an earlier filing appeared.
    if payload["filings"].get("files") and not any(filed <= FORWARD.isoformat() for _, _, filed, _ in rows):
        return None
    candidates = []
    for form, end, filed, accession in rows:
        if form != "10-K" or not end or not filed:
            continue
        period, publication = date.fromisoformat(end), date.fromisoformat(filed)
        if (335 <= (period - date.fromisoformat(END)).days <= 395
                and period <= publication <= min(today, DEADLINE)):
            if publication <= FORWARD:
                raise ValueError("outcome already public at recording")
            candidates.append((filed, accession, end))
    if not candidates:
        return None
    filed, accession, end = min(candidates)
    return dict(year=2026, cik=cik, baseline_end=END, filed=filed, accession=accession, roster_end=end)


def fetch(client, folder, url, name):
    time.sleep(.4)
    response = client.get(url)
    response.raise_for_status()
    raw = response.content
    save(folder / name, gzip.compress(raw, mtime=0))
    return raw


def observe(client, folder, cik, today, previous=None):
    if previous and complete(previous):
        return previous
    if previous:
        candidate = {k: previous[k] for k in IDENTITY}
    else:
        try:
            data = fetch(client, folder, SUBMISSIONS.format(cik), cik + "-submissions.gz")
        except httpx.HTTPError:
            return dict(year=2026, cik=cik, baseline_end=END, reason="submissions_unavailable")
        candidate = first_annual(json.loads(data), cik, today)
        if candidate is None:
            return dict(year=2026, cik=cik, baseline_end=END, reason="no_verified_annual")
    try:
        raw = fetch(client, folder, collect.FACTS.format(cik), cik + ".gz")
    except httpx.HTTPError:
        return previous or dict(candidate, reason="source_unavailable")
    with patch.object(panel, "CACHE", folder):
        record, = extract((cik, [candidate], sha256(raw).hexdigest()))
    if record.get("end") and record["end"] != record["roster_end"]:
        record["reason"] = "fiscal_date_mismatch"
    if previous and not consistent(previous, record):
        return previous
    return record


def evaluate(calls, records, today):
    before = {(2026, r["cik"]): parsed(r) for r in read(HERE / "prospective-baseline.jsonl.gz")}
    actual = {}
    for row in records:
        key = row["year"], row["cik"]
        if key in actual or key[0] != 2026 or row["baseline_end"] != END:
            raise ValueError("unexpected period or duplicate")
        if row.get("facts"):
            if not FORWARD < date.fromisoformat(row["filed"]) <= min(today, DEADLINE):
                raise ValueError("invalid publication date")
            if row.get("end") != row["roster_end"]:
                row = dict(row, reason="fiscal_date_mismatch")
        report = parsed(row)
        problem = sales_check(row, report)
        actual[key] = (dict(row, reason=problem) if problem else row, report)
    if set(actual) != {(2026, c["cik"]) for c in calls}:
        raise ValueError("incomplete or foreign observation set")
    grades, paired_rows = [], []
    for call in calls:
        result = adjudicate(call, before, actual)
        if result["actual"]:
            paired_rows.append(dict(call, actual=result["actual"]))
        elif today < DEADLINE:
            result["status"] = "pending_" + result["status"]
        grades.append(result)
    metrics = []
    for model in MODELS:
        subset = [r for r in paired_rows if r[model]]
        if subset:
            for comparator in dict.fromkeys((model, "v6", "persistence", "neutral")):
                metrics.append(dict(subset=model, model=comparator, **paired(subset, comparator),
                                    **intervals(subset, comparator)))
    return grades, metrics


def check(refresh=False):
    calls = frozen()
    if not refresh:
        print(len(calls), "original calls verified, no new observation")
        return
    stamp = datetime.now(timezone.utc)
    if stamp.date() <= FORWARD:
        raise ValueError("a follow-up requires a later date")
    previous = verified_history(HISTORY)
    folder = HISTORY / stamp.strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True)
    ua = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    with httpx.Client(headers={"User-Agent": ua}, timeout=45) as client:
        records = [observe(client, folder, k, stamp.date(), previous.get(k))
                   for k in sorted(c["cik"] for c in calls)]
    grades, stats = evaluate(calls, records, stamp.date())
    save(folder / "prospective.sha256", (HERE / "prospective.sha256").read_bytes())
    pack(folder / "observed.jsonl.gz", records)
    write(folder / "grades.csv", grades)
    if stats:
        write(folder / "metrics.csv", stats)
    receipt = {p.name: digest(p) for p in folder.iterdir()}
    save(folder / "complete.json", json.dumps(receipt, sort_keys=True, indent=2).encode())
    print(folder, Counter(r["status"] for r in grades))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="new public SEC check after recording")
    check(parser.parse_args().refresh)
