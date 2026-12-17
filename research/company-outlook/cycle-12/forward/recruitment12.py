"""Offline next-wave planning. Never infer a call, control relationship or grade."""

import argparse
from collections import Counter, defaultdict
from datetime import date
from math import isfinite
from pathlib import Path

from collect12 import CUT, D, prior, rows, save
from register12 import verify
from selection12 import partition, ratio, triples


def used_ids():
    old, _ = prior()
    return old | {r["cik"] for t in ("members.csv", "exclusions.csv") for r in rows(D / t)}


def reserves():
    # A reserve is an identified and screened issuer without a suitable triple at the registered origin.
    ref = {r["cik"]: r for r in rows(D / "frame.csv")}
    groups = defaultdict(list)
    for r in rows(D / "attempts.csv"):
        if r["reason"] == "reserve":
            groups[r["cohort"], ref[r["cik"]]["sic"], r["taxonomy"], r["currency"]].append(r)
    for (cohort, sic, tax, unit), group in sorted(groups.items()):
        details = {r["cik"]: {"annual_sales": float(r["sales"])} for r in group}
        assert not list(triples(list(details), details))
        lo = min(r["annual_sales"] for r in details.values())
        hi = max(r["annual_sales"] for r in details.values())
        yield {
            "cohort": cohort,
            "sic": sic,
            "taxonomy": tax,
            "currency": unit,
            "count": len(group),
            "members": " ".join(sorted(details)),
            "minimum_sales": lo,
            "maximum_sales": hi,
            "spread": hi / lo,
            "minimum_new_members": 1
            if any(a != b and ratio([a, b], details) <= 10 for a in details for b in details)
            else 2,
        }


def propose(data, as_of, used):
    if as_of <= date.fromisoformat(CUT):
        raise ValueError("Use a fresh, independently dated origin")
    details = {}
    groups = defaultdict(list)
    owners = set()
    for row in data:
        k = row["cik"]
        if k in details or k in used:
            raise ValueError("Prior or duplicate CIK")
        if not (k.isdigit() and len(k) == 10 and row["sic"].isdigit() and len(row["sic"]) == 4):
            raise ValueError("Identity")
        if not ("0100" <= row["sic"] < "6000" or "7000" <= row["sic"] < "9000"):
            raise ValueError("Unsupported industry")
        if not row["owner"] or row["owner"] in owners:
            raise ValueError("Owner not independently cleared")
        owners.add(row["owner"])
        if (
            row["taxonomy"] not in ("us-gaap", "ifrs-full")
            or len(row["currency"]) != 3
            or not row["currency"].isalpha()
            or row["currency"] != row["currency"].upper()
        ):
            raise ValueError("Basis")
        if (
            row["permission"] != "cleared"
            or not row["market"]
            or not row["business"]
            or not row["source"].startswith("https://")
        ):
            raise ValueError("Incomplete review")
        if (
            not date.fromisoformat(row["period_end"])
            <= date.fromisoformat(row["filed"])
            <= as_of
            < date.fromisoformat(row["outcome_start"])
        ):
            raise ValueError("Look-ahead")
        size = float(row["annual_sales"])
        if not isfinite(size) or size <= 0:
            raise ValueError("Invalid size")
        details[k] = {**row, "annual_sales": size}
        groups[
            partition(row), row["business"], row["market"], row["period_end"], row["outcome_start"]
        ].append(k)
    for key, ids in sorted(groups.items()):
        counts = Counter(details[k]["annual_sales"] for k in ids)
        for ks in triples([k for k in ids if counts[details[k]["annual_sales"]] == 1], details):
            yield {
                "as_of": as_of.isoformat(),
                "target": ks[0],
                "peers": " ".join(ks[1:]),
                "size_ratio": ratio(ks, details),
                "sic": key[0][0],
                "taxonomy": key[0][1],
                "currency": key[0][2],
                "business": key[1],
                "market": key[2],
                "period_end": key[3],
                "outcome_start": key[4],
                "status": "proposed_only",
            }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--future", type=Path, help="Dated and cleared candidate metadata")
    parser.add_argument("--as-of", type=date.fromisoformat)
    args = parser.parse_args()
    for name in ("design", "membership", "registration"):
        verify(name)
    if args.future:
        if not args.as_of:
            raise ValueError("As-of required")
        import csv
        import sys

        sample = list(propose(rows(args.future), args.as_of, used_ids()))
        if sample:
            w = csv.DictWriter(sys.stdout, fieldnames=list(sample[0]))
            w.writeheader()
            w.writerows(sample)
        else:
            print("No proposed groups")
    else:
        records = list(reserves())
        save(D / "reserves.csv", records)
        print(
            len(records),
            "remaining cells",
            sum(r["count"] for r in records),
            "firms",
            Counter(r["minimum_new_members"] for r in records),
        )
