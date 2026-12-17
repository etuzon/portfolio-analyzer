"""After grading, trace three strict holdout errors and their peers to original SEC statements."""

import gzip
import json
import sys
from decimal import Decimal as D
from hashlib import sha256
from statistics import median

from checks import HERE, STUDY, close, records, save
from quarterly import label
from sources import LOCAL, collect
from statements import INBOX, verify
from verify_calls import members

TARGETS = ("0001533924", "0001557746", "0001356576")


OTHER = ("0001069202", "0001419951")


def selected():
    assert (STUDY / "final.utc").is_file()
    ids = OTHER if "--screen" in sys.argv else TARGETS
    include = {
        r["cik"]: r
        for r in records(STUDY / "final-grades.csv")
        if r["sample"] == "final" and r["year"] == "2025" and r["cik"] in ids
    }
    assert len(include) == len(ids)
    for target in ids:
        row = include[target]
        assert row["actual"] and row["strict"] == "1" and row["accel"] != row["actual"]
        yield row


def sources():
    for row in selected():
        for k in members(row):
            i = members(row).index(k)
            name = "CIK" + k + ".json"
            raw_source = LOCAL if "--screen" in sys.argv else INBOX
            raw = gzip.decompress((raw_source / (name + ".gz")).read_bytes())
            assert sha256(raw).hexdigest() == (raw_source / (name + ".receipt")).read_text().split()[2]
            obj = json.loads(raw)
            assert int(obj["cik"]) == int(k)
            sub = obj["filings"]["recent"]
            for col, end in [
                ("second_accessions", "2025-06-30"),
                ("interim_accessions", "2025-09-30"),
                ("outcome_accessions", "2026-03-31"),
            ]:
                expected = row[col].split()[i]
                j = sub["accessionNumber"].index(expected)
                assert sub["reportDate"][j] == end and sub["form"][j] == "10-Q"
                url = f"https://www.sec.gov/Archives/edgar/data/{int(k)}/{expected.replace('-', '')}/{sub['primaryDocument'][j]}"
                yield {
                    "cik": k,
                    "name": obj["name"],
                    "target": row["cik"],
                    "accession": expected,
                    "filed": sub["filingDate"][j],
                    "accepted": sub["acceptanceDateTime"][j],
                    "end": end,
                    "url": url,
                }


def compare():
    rows = records(HERE / (prefix + "-amounts.csv"))
    by_key = {(r["cik"], r["start"]): r for r in rows}
    for r in selected():
        results = []
        for period, start in [("second", "2025-04-01"), ("third", "2025-07-01"), ("first", "2026-01-01")]:
            group = [by_key[k, start] for k in members(r)]
            growth = [100 * (D(x["sales_usd"]) / D(x["prior_usd"]) - 1) for x in group]
            profit = [100 * D(x["NetIncomeLoss"]) / D(x["sales_usd"]) for x in group]
            g, m = growth[0] - median(growth[1:]), profit[0] - median(profit[1:])
            if period == "second":
                previous = g
                close(g, r["input_g2"])
                close(m, r["input_m2"])
            if period == "third":
                close(g, r["input_g3"])
                close(m, r["input_m3"])
                forecast = (3 * g - previous) / 2
                assert label(g, m) == r["third"] and label(forecast, m) == r["accel"]
            if period == "first":
                close(g, r["actual_g"])
                close(m, r["actual_m"])
                assert label(g, m) == r["actual"]
            results.append(
                {
                    "name": r["name"],
                    "cik": r["cik"],
                    "peers": r["peers"],
                    "period": period,
                    "growth": growth[0],
                    "net_margin": profit[0],
                    "peer_growth": median(growth[1:]),
                    "peer_margin": median(profit[1:]),
                    "growth_gap": g,
                    "margin_gap": m,
                    "signal": label(g, m),
                    "adjusted_gap": forecast if period == "third" else "",
                    "acceleration": r["accel"] if period == "third" else "",
                }
            )
        yield from results


prefix = "screen-errors" if "--screen" in sys.argv else "errors"

if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if x != "--screen"]
    if args == ["--collect"]:
        if "--screen" in sys.argv:
            from sources import index

            for r in selected():
                for k in members(r):
                    index(k)
        collect(sources())
    elif args == ["--sources"]:
        verify(sources(), prefix)
    elif not args:
        save(prefix + "-check.csv", compare())
    else:
        raise SystemExit("expected --collect, --sources, or blank")
