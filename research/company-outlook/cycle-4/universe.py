"""Dated, single-registrant 10-K rosters. This stage never looks at outcomes."""
from collections import Counter, defaultdict
from datetime import date
import csv
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
C2, C3 = (HERE.parent / name for name in ("cycle-2", "cycle-3"))
CACHE = ROOT / ".runtime/f011-cycle4"
sys.path.insert(0, str(C3))
from sources import csv_rows, metadata, collect, roster

YEARS = (*range(2012, 2020), *range(2021, 2026))
NEW_EVENTS = {"0000796343", "0001585521", "0001261333"}
PHASES = ("early", "final")


def exclusions():
    entire = set((C2 / "excluded-ciks.txt").read_text().split()) | NEW_EVENTS
    screened = set()
    for folder in (C2, C3):
        entire.update(r["cik"].zfill(10) for r in csv_rows(folder / "events/inputs/filings.csv"))
        for stage in PHASES:
            for r in csv_rows(folder / f"{stage}-predictions.csv"):
                for k in [r["cik"], *r["peers"].split(), *r["other_group"].split()]:
                    screened.add((int(r["year"]), k))
    # The forward filings have had separate manual reviews. Do not treat those
    # companies' FY2025 statements as untouched outcomes for a 2025 origin.
    for path in (C2 / "forward-predictions.csv", C3 / "prospective-predictions.csv"):
        for r in csv_rows(path):
            screened.update((2025, k) for k in [r["cik"], *r["peers"].split()])
    return entire, screened


def annual(year):
    by_cik = {}
    for r in metadata(year):
        if (r["form"] == "10-K" and r["fp"] == "FY" and r["nciks"] == "1"
                and r["afs"] in ("1-LAF", "2-ACC") and len(r["sic"]) == 4
                and r["sic"].isdigit() and r["sic"][0] not in "69"
                and f"{year-1}0901" <= r["period"] <= f"{year}0331" and r["filed"] <= f"{year}0630"):
            cik = r["cik"].zfill(10)
            previous = by_cik.get(cik)
            if not previous or (r["filed"], r["adsh"]) < (previous["filed"], previous["adsh"]):
                by_cik[cik] = r
    for cik, r in sorted(by_cik.items()):
        yield dict(year=year, cik=cik, sic=r["sic"], name=r["name"], country=r["countryba"],
                   filed=date.fromisoformat(r["filed"]).isoformat(), accession=r["adsh"],
                   roster_end=date.fromisoformat(r["period"]).isoformat(), filer=r["afs"])


def members():
    entire, screened = exclusions()
    sample, summary = [], []
    for year in YEARS:
        rows = list(annual(year))
        remaining = [r for r in rows if r["cik"] not in entire]
        eligible = [r for r in remaining if (year, r["cik"]) not in screened]
        counts = Counter(r["sic"] for r in eligible)
        selected = [r for r in eligible if counts[r["sic"]] >= 3]
        summary.append(dict(year=year, annual=len(rows), first_or_events=len(rows)-len(remaining),
                            previous_forecasts=len(remaining)-len(eligible), small_groups=len(eligible)-len(selected),
                            attempts=len(selected), industries=len({r["sic"] for r in selected})))
        sample.extend(selected)
    return sample, summary


def archives():
    sources = {}
    for name, path in [("f011-cycle2", C2 / "sources.csv"), ("f011-cycle3", C3 / "sources.csv"),
                       ("f011-cycle3/prospective", C3 / "additional-sources.csv")]:
        for r in csv_rows(path):
            k, stamp, url, digest = r.values()
            sources.setdefault(k, (stamp, url, digest, name))
    if (CACHE / "observations.csv").exists():
        with (CACHE / "observations.csv").open() as f:
            for k, stamp, url, digest in csv.reader(f):
                assert k not in sources
                sources[k] = stamp, url, digest, CACHE.name
    return sources


if __name__ == "__main__":
    rows, summary = members()
    keys = {r["cik"] for r in rows}
    missing = sorted(keys - archives().keys())
    print(len(rows), "attempts", len(keys), "issuers", len(missing), "new files", flush=True)
    if sys.argv[1:] == ["fetch"]:
        CACHE.mkdir(exist_ok=True, parents=True)
        with patch.object(collect, "CACHE", CACHE), patch.object(roster, "CACHE", CACHE):
            roster.download(missing)
        print(len(keys - archives().keys()), "missing")
