"""Dated 10-K rosters only. No use of financial amounts or future membership."""

from collections import Counter
import csv
from datetime import date
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / ".runtime/f011-cycle6"
LAST = HERE.parent / "cycle-5"
sys.path.insert(0, str(LAST))
import sample as prior

PHASES = ("early", "final")
SLOTS = [y * 100 + m for y in range(2012, 2026) for m in (6, 12) if y != 2020 and (y, m) != (2025, 12)]
EVENTS = {"0001018724", "0001326801", "0001065088"}
rows = prior.rows
archives5 = prior.archives


def origin(slot):
    y, m = divmod(slot, 100)
    return date(y, m, 30 if m == 6 else 31)


def phase_of(slot):
    return "early" if slot < 202000 else "final"


def exclusions():
    entire, _ = prior.exclusions()
    entire.update(EVENTS)
    entire.update(r["cik"] for r in rows(LAST / "finance/affiliates.csv"))
    blocked = set()
    for path in ("cycle-2/forward-predictions.csv", "cycle-3/prospective-predictions.csv"):
        blocked.update(r["cik"] for r in rows(HERE.parent / path))
    previous = set()
    for n in range(2, 6):
        for stage in PHASES:
            for r in rows(HERE.parent / f"cycle-{n}/{stage}-predictions.csv"):
                for k in (r["cik"], *r["peers"].split(), *r["other_group"].split()):
                    previous.add((int(r["year"]), k))
    return entire, blocked, previous


def population(slot):
    """One original per CIK and window. March–October is the December cohort."""
    y, m = divmod(slot, 100)
    lo, hi = (f"{y - 1}1101", f"{y}0229") if m == 6 else (f"{y}0301", f"{y}1031")
    cutoff = origin(slot).strftime("%Y%m%d")
    first = {}
    for year in [y] if m == 6 else [y, y + 1]:
        for r in prior.prior.metadata(year):
            if (
                r["form"] != "10-K"
                or r["fp"] != "FY"
                or r["nciks"] != "1"
                or len(r["sic"]) != 4
                or not r["sic"].isdigit()
                or r["sic"][0] in "69"
                or not lo <= r["period"] <= hi
                or r["filed"] > cutoff
            ):
                continue
            cik = r["cik"].zfill(10)
            if cik not in first or (r["filed"], r["adsh"]) < (first[cik]["filed"], first[cik]["adsh"]):
                first[cik] = r
    for cik, r in sorted(first.items()):
        yield {
            "year": slot,
            "cik": cik,
            "sic": r["sic"],
            "name": r["name"],
            "country": r["countryba"],
            "filed": date.fromisoformat(r["filed"]).isoformat(),
            "accession": r["adsh"],
            "roster_end": date.fromisoformat(r["period"]).isoformat(),
            "filer": r["afs"],
        }


def members():
    omit, forward, prior_keys = exclusions()
    selected, summary = [], []
    for slot in SLOTS:
        all_rows = list(population(slot))
        eligible = []
        for r in all_rows:
            end = date.fromisoformat(r["roster_end"])
            # A September–December year end was a June forecast the following year.
            june_key = (end.year + (end.month >= 9), r["cik"])
            if r["cik"] in omit or (june_key[0] == 2025 and r["cik"] in forward):
                continue
            r["peer_only"] = int((end.month <= 3 or end.month >= 9) and june_key in prior_keys)
            eligible.append(r)
        freq = Counter(r["sic"] for r in eligible)
        sample = [r for r in eligible if freq[r["sic"]] >= 3]
        selected.extend(sample)
        summary.append(
            {
                "period": slot,
                "total": len(all_rows),
                "excluded": len(all_rows) - len(eligible),
                "sparse": len(eligible) - len(sample),
                "reference_only": sum(r["peer_only"] for r in sample),
                "attempts": sum(1 - r["peer_only"] for r in sample),
            }
        )
    return selected, summary


def archives():
    inventory = archives5()
    if (CACHE / "observations.csv").exists():
        with (CACHE / "observations.csv").open() as f:
            for key, stamp, url, digest in csv.reader(f):
                assert key not in inventory
                inventory[key] = stamp, url, digest, CACHE.name
    return inventory


if __name__ == "__main__":
    cohort, counts = members()
    keys = {r["cik"] for r in cohort}
    missing = sorted(keys - archives().keys())
    print(len(cohort), "rows", len(keys), "issuers", len(missing), "new files", flush=True)
    if sys.argv[1:] == ["fetch"] and missing:
        if (HERE / "forecasts.utc").exists():
            raise ValueError("Do not change the archive after forecasting")
        from retry import checked_fetch

        CACHE.mkdir(exist_ok=True, parents=True)
        with (
            patch.object(prior.prior.collect, "CACHE", CACHE),
            patch.multiple(prior.prior.roster, CACHE=CACHE, fetch=checked_fetch),
        ):
            prior.prior.roster.download(missing)
        print("Unverified", sorted(keys - archives().keys()))
