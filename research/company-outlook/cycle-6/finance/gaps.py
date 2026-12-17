"""Alternate disclosures among previously known, otherwise complete cycle 5 cases."""

import csv
import gzip
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
from math import isfinite
from sys import argv

from documents import CACHE, SOURCE
from opportunity import HERE, save

DAY = date.fromisoformat
DEBT = "debt_to_revenue_percent"
CASH = "free_cash_flow_margin_percent"
STOCK = {
    "total": "LongTermDebt",
    "current": "LongTermDebtCurrent",
    "later": "LongTermDebtNoncurrent",
    "lease_total": "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
    "lease_current": "LongTermDebtAndCapitalLeaseObligationsCurrent",
    "lease_later": "LongTermDebtAndCapitalLeaseObligations",
    "broad": "DebtAndCapitalLeaseObligations",
    "current_debt": "DebtCurrent",
    "principal": "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",
    "short": "ShortTermBorrowings",
    "all": "DebtLongtermAndShorttermCombinedAmount",
}
FLOW = {
    "ocf": "NetCashProvidedByUsedInOperatingActivities",
    "plant": "PaymentsToAcquirePropertyPlantAndEquipment",
    "assets": "PaymentsToAcquireProductiveAssets",
    "other": "PaymentsToAcquireOtherProductiveAssets",
    "continuing": "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    "discontinued": "CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations",
}
TAGS = {**STOCK, **FLOW}


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def relevant(phase):
    attempts = {
        r["accession"]: r
        for r in read(SOURCE / f"{phase}-attempts.csv")
        if not r["sales_check"]
        and r["reason"] != "no_comparable_baseline"
        and r["gaps"] in (DEBT, CASH, "")
    }
    with gzip.open(SOURCE / f"{phase}-baseline.jsonl.gz", "rt") as f:
        for r in map(json.loads, f):
            if r["accession"] in attempts:
                case = attempts.pop(r["accession"])
                assert case["cik"] == r["cik"] and case["sic"] == r["sic"]
                periods = {
                    (a, v)
                    for tag, a, b, v in r["facts"]
                    if tag in case["supported_tags"].split()
                    and b == r["end"]
                    and a
                    and 335 <= (DAY(b) - DAY(a)).days + 1 <= 395
                }
                assert len(periods) == 1 and r["filed"] <= f"{r['year']}-06-30"
                start, sales = periods.pop()
                yield {
                    "phase": phase,
                    "year": r["year"],
                    "cik": r["cik"],
                    "name": r["name"],
                    "sic": r["sic"],
                    "accession": r["accession"],
                    "filed": r["filed"],
                    "start": start,
                    "end": r["end"],
                    "sales": sales,
                    "gap": case["gaps"],
                    "issued": int(case["reason"] == "forecast"),
                }
    assert not attempts


def lookup(facts, r, field):
    choices = {
        q["val"]
        for q in facts.get(TAGS[field], {}).get("units", {}).get("USD", [])
        if q["accn"] == r["accession"]
        and q["form"] == "10-K"
        and q["filed"] == r["filed"]
        and q["end"] == r["end"]
        and q.get("start") == (r["start"] if field in FLOW else None)
        and type(q["val"]) in (int, float)
        and isfinite(q["val"])
    }
    return choices.pop() if len(choices) == 1 else None


def collect(cases):
    by_cik = defaultdict(list)
    for r in cases:
        if r["gap"]:
            by_cik[r["cik"]].append(r)
    sources = {row["cik_or_quarter"]: row for row in read(SOURCE / "sources.csv")}
    for k, group in sorted(by_cik.items()):
        ref = sources[k]
        data = gzip.decompress(
            (CACHE.parent / ref["archive"] / (k + ".gz")).read_bytes()
        )
        assert sha256(data).hexdigest() == ref["sha256_raw_json_or_sub_txt"]
        obj = json.loads(data)
        assert int(obj["cik"]) == int(k)
        for r in group:
            yield dict(
                accession=r["accession"],
                **{tag: lookup(obj["facts"]["us-gaap"], r, tag) for tag in TAGS},
            )


def label(item):
    def has(*columns):
        return all(item[k] != "" and D(item[k]) >= 0 for k in columns)

    if item["gap"] == DEBT:
        assert not has("total") and not has("current", "later")
        if has("lease_total"):
            if has("lease_current", "lease_later"):
                if D(item["lease_total"]) == D(item["lease_current"]) + D(
                    item["lease_later"]
                ):
                    return "total_and_matching_pair"
                return "total_conflicts_with_pair"
            return "total_without_pair"
        if has("lease_current", "lease_later"):
            return "pair_without_total"
        if has("lease_current", "later") or has("current", "lease_later"):
            return "mixed_pair"
        return "other_debt_gap"
    if item["gap"] == CASH:
        assert not (item["ocf"] and (item["plant"] or item["assets"]))
        if item["ocf"] and item["other"]:
            return "other_outlay"
        if (
            (item["plant"] or item["assets"])
            and item["continuing"]
            and item["discontinued"]
        ):
            return "separate_operating_flows"
        return "other_cash_gap"
    return "complete"


def eligible(cases, allowed):
    groups = defaultdict(list)
    for r in cases:
        if label(r) in allowed | {"complete"}:
            groups[r["year"], r["sic"]].append(r)
    for group in groups.values():
        for r in group:
            in_range = [
                s for s in group if abs((DAY(r["end"]) - DAY(s["end"])).days) <= 120
            ]
            if len(in_range) >= 3:
                yield r, [s for s in in_range if s != r]


def group_counts(phase, cases):
    original = {r["accession"] for r in cases if r["issued"]}
    assert {r["accession"] for r, _ in eligible(cases, set())} == original
    for name in sorted({label(r) for r in cases if r["gap"]}):
        added = [r for r, peers in eligible(cases, {name}) if not r["issued"]]
        targeted = [r for r in cases if label(r) == name]
        yield {
            "phase": phase,
            "source": name,
            "members": len(targeted),
            "issuers": len({r["cik"] for r in targeted}),
            "new_possible": len(added),
            "target_missing": sum(bool(r["gap"]) for r in added),
            "peers_only": sum(not r["gap"] for r in added),
        }


def run():
    cases = [r for phase in ("early", "final") for r in relevant(phase)]
    if "--archives" in argv:
        save("tags.csv", list(collect(cases)))
    tags = {r["accession"]: r for r in read(HERE / "tags.csv")}
    counts = []
    for r in cases:
        if r["gap"]:
            r.update(tags.pop(r["accession"]))
    assert not tags
    for phase in ("early", "final"):
        sample = [r for r in cases if r["phase"] == phase]
        counts.extend(group_counts(phase, sample))
    save("tag-counts.csv", counts)
    for r in counts:
        print(*r.values())


if __name__ == "__main__":
    run()
