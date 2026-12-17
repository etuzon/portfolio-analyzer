"""Distinct forward forecasts without changing the cycle 2 ledger or live predictions."""
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timedelta, timezone
import gzip
import json
from math import log
from statistics import median
import sys
from unittest.mock import patch

import panel
from panel import HERE, CACHE, entries, extract, pack, parsed, read, save, seal, verify, write
from sources import collect, members, roster
from engine import OUTLOOK_MODEL_VERSION, evaluation_contract, forecast
from evidence import FORWARD, INCOME, digest
from forecast import confirm, display, hypotheses, member
from app.providers import _sec_fact_rows

ARCHIVE = CACHE / "prospective"
END = "2025-12-31"
DEADLINE = FORWARD + timedelta(days=450)
MODELS = ("v6", "cash", "neutral", "persistence", "margin", "operating")
SALES = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")


def sales_check(row, data):
    """Screen both sides of growth. Never alter or fill in the parser's selection."""
    if row.get("reason"):
        return row["reason"]
    if len(data["reports"]) < 2:
        return "missing_comparison"
    for r in data["reports"][:2]:
        values = {v for tag, start, end, v in row["facts"] if tag in SALES
                  and start == r["period_start"] and end == r["fiscal_date"]}
        if len(values) > 1:
            return "conflicting_sales"
        if not r["revenue"] or r["revenue"] <= 0 or values != {r["revenue"]}:
            return "unsupported_sales"
    return ""


def collect_baseline(download):
    roster_rows = list(members((2026,)))
    assert [(r["cik"], r["sic"]) for r in roster_rows] == [(r["cik"], r["sic"]) for r in entries("membership-2026.csv")]
    selected = [r for r in roster_rows if r["roster_end"] == END]
    # Keep the main study's source archive immutable. Only fetch previously unseen CIKs.
    hashes = {r["cik_or_quarter"]: r["sha256_raw_json_or_sub_txt"] for r in entries("sources.csv")}
    missing = sorted({r["cik"] for r in selected} - hashes.keys())
    if download:
        ARCHIVE.mkdir(parents=True, exist_ok=True)
        with patch.object(collect, "CACHE", ARCHIVE), patch.object(roster, "CACHE", ARCHIVE):
            roster.download(missing)
    extra = {}
    if missing:
        with (ARCHIVE / "observations.csv").open() as f:
            extra = {r[0]: r for r in csv.reader(f)}
        assert set(extra) == set(missing)
        write("additional-sources.csv", (dict(zip(("cik", "retrieved_utc", "url", "sha256_raw_json"), extra[k]))
                                         for k in missing))
    records = []
    for candidate in selected:
        k = candidate["cik"]
        folder = CACHE if k in hashes else ARCHIVE
        checksum = hashes[k] if k in hashes else extra[k][-1]
        with patch.object(panel, "CACHE", folder):
            r, = extract((k, [candidate], checksum))
        raw = json.loads(gzip.decompress((folder / (k + ".gz")).read_bytes()))
        facts = raw.get("facts", {}).get("us-gaap", {})
        r["known_next_period"] = any(335 <= (date.fromisoformat(a["end"])-date.fromisoformat(END)).days <= 395
                                     for a in _sec_fact_rows(facts, INCOME, FORWARD))
        records.append(r)
    pack(HERE / "prospective-baseline.jsonl.gz", records)


def generate():
    attempts, calls = [], []
    groups = defaultdict(dict)
    old = {r["cik"] for r in entries("../cycle-2/forward-attempts.csv")}
    for r in read(HERE / "prospective-baseline.jsonl.gz"):
        assert r["cik"] not in old and r["year"] == 2026 and r["filed"] <= FORWARD.isoformat()
        groups[r["sic"]][r["cik"]] = r
    for sic, rows in sorted(groups.items()):
        reports = {k: parsed(r) for k, r in rows.items()}
        companies = {k: member(data) for k, data in reports.items()}
        reasons = {}
        for k, r in rows.items():
            reasons[k] = (r.get("reason") or ("different_fiscal_end" if r.get("end") != END else "")
                          or ("outcome_already_known" if r["known_next_period"] else "")
                          or sales_check(r, reports[k]) or ("missing_metrics" if companies[k]["gaps"] else ""))
        for k, r in sorted(rows.items()):
            c = companies[k]
            pool = [p for p in rows if p != k and not reasons[p]]
            reason = reasons[k] or ("too_few_complete" if len(pool) < 2 else "forecast")
            attempts.append(dict(cik=k, name=r["name"], sic=sic, accession=r["accession"], reason=reason,
                                 gaps=" ".join(c["gaps"])))
            if reason != "forecast":
                continue
            peers = sorted(pool, key=lambda p: (abs(log(companies[p]["revenue"]/c["revenue"])), p))[:3]
            group = [c, *(companies[p] for p in peers)]
            base = forecast(reports, k, peers, FORWARD)
            assert base["score"] is not None and base["coverage"]["available_weight"] == 45
            assert base["coverage"]["usable_peer_count"] == len(peers)
            calls_by_rule = hypotheses(base["direction"], group, 2026, sic)
            op = [company["operating_margin_percent"] for company in group]
            spread = None if None in op else op[0] - median(op[1:])
            calls_by_rule["operating"] = confirm(base["direction"], spread, 0)
            calls.append(dict(year=2026, cik=k, name=r["name"], sic=sic, filed=display(r["filed"]),
                              fiscal=display(END), as_of=display(FORWARD), deadline=display(DEADLINE),
                              accession=r["accession"], peers=" ".join(peers), score=base["score"],
                              **{key: calls_by_rule[key] for key in MODELS},
                              cash_spread=calls_by_rule["cash_spread"], margin_spread=calls_by_rule["margin_spread"],
                              operating_spread=spread))
    assert calls and len({c["cik"] for c in calls}) == len(calls)
    write("prospective-attempts.csv", attempts)
    write("prospective-predictions.csv", calls)
    write("prospective-initial.csv", (dict(cik=c["cik"], status="pending", actual="") for c in calls))
    print("Prospective", Counter(a["reason"] for a in attempts), flush=True)
    files = ["prospective-method.sha256", "prospective.py", "prospective-baseline.jsonl.gz",
             "prospective-attempts.csv", "prospective-predictions.csv", "prospective-initial.csv"]
    if (HERE / "additional-sources.csv").exists():
        files.append("additional-sources.csv")
    seal("prospective.sha256", files)
    return calls


def frozen():
    verify("protocol.sha256")
    verify("prospective-method.sha256")
    verify("prospective.sha256")
    record = json.loads((HERE / "prospective-record.json").read_text())
    calls = list(entries("prospective-predictions.csv"))
    assert datetime.fromisoformat(record["recorded_utc"]).date() == FORWARD
    assert record["seal"] == digest(HERE / "prospective.sha256") and record["pending"] == len(calls)
    assert record["model"] == OUTLOOK_MODEL_VERSION and record["contract"] == evaluation_contract()
    assert {k for r in calls for k in r["peers"].split()} <= {r["cik"] for r in calls}
    return calls


def run(mode):
    verify("prospective-method.sha256")
    verify("protocol.sha256")
    new = not (HERE / "prospective-record.json").exists()
    if new and (mode != "record" or datetime.now(timezone.utc).date() != FORWARD):
        raise ValueError("New recordings require the actual study day")
    if not new:
        frozen()
    if mode in ("record", "check-sources"):
        collect_baseline(new)
    calls = generate()
    if new:
        stamp = datetime.now(timezone.utc)
        assert stamp.date() == FORWARD
        record = dict(recorded_utc=stamp.isoformat(), seal=digest(HERE / "prospective.sha256"),
                      model=OUTLOOK_MODEL_VERSION, contract=evaluation_contract(), primary="cash",
                      pending=len(calls), validation_credit=0)
        save(HERE / "prospective-record.json", (json.dumps(record, indent=2) + "\n").encode())
    verified = frozen()
    print(len(verified), "sealed forecasts,", len({r["sic"] for r in verified}), "industries,",
          sum(r["cash"] != r["v6"] for r in verified), "cash changes")


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "replay")
