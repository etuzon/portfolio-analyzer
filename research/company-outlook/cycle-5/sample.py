"""Select historical filers using only dated 10-K rosters and prior study membership."""

import csv
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / ".runtime/f011-cycle5"
LAST = HERE.parent / "cycle-4"
sys.path.insert(0, str(LAST))
import universe as prior  # noqa: E402

PHASES = ("early", "final")
YEARS = (*range(2012, 2019), *range(2020, 2026))
EVENTS = {"0000723125", "0000006951", "0000707549"}
RELATED = {"0001618755", "0001618756"}
rows = prior.csv_rows


def exclusions():
    entire, screened = prior.exclusions()
    for phase in PHASES:
        for r in rows(LAST / f"{phase}-predictions.csv"):
            for k in (r["cik"], *r["peers"].split(), *r["other_group"].split()):
                screened.add((int(r["year"]), k))
    return entire | RELATED | EVENTS, screened


def annual(year):
    first = {}
    for r in prior.metadata(year):
        if (r["form"] == "10-K" and r["fp"] == "FY" and r["nciks"] == "1"
                and len(r["sic"]) == 4 and r["sic"].isdigit() and r["sic"][0] not in "69"
                and f"{year-1}0901" <= r["period"] <= f"{year}0331" and r["filed"] <= f"{year}0630"):
            cik = r["cik"].zfill(10)
            old = first.get(cik)
            if not old or (r["filed"], r["adsh"]) < (old["filed"], old["adsh"]):
                first[cik] = r
    for cik, r in sorted(first.items()):
        yield dict(year=year, cik=cik, sic=r["sic"], name=r["name"], country=r["countryba"],
                   filed=date.fromisoformat(r["filed"]).isoformat(), accession=r["adsh"],
                   roster_end=date.fromisoformat(r["period"]).isoformat(), filer=r["afs"])


def members():
    omit, seen = exclusions()
    selected, summary = [], []
    for year in YEARS:
        population = list(annual(year))
        available = [r for r in population if r["cik"] not in omit]
        new = [r for r in available if (year, r["cik"]) not in seen]
        counts = Counter(r["sic"] for r in new)
        sample = [r for r in new if counts[r["sic"]] >= 3]
        selected.extend(sample)
        summary.append(dict(year=year, annual=len(population), excluded_issuer=len(population)-len(available),
                            previous_panel=len(available)-len(new), small_groups=len(new)-len(sample),
                            attempts=len(sample), industries=len({r["sic"] for r in sample})))
    return selected, summary


def archives():
    inventory = prior.archives()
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
    print(len(cohort), "attempts", len(keys), "issuers", len(missing), "new files", flush=True)
    if sys.argv[1:] == ["fetch"]:
        CACHE.mkdir(exist_ok=True, parents=True)
        with patch.object(prior.collect, "CACHE", CACHE), patch.object(prior.roster, "CACHE", CACHE):
            prior.roster.download(missing)
        print(len(keys - archives().keys()), "missing")
