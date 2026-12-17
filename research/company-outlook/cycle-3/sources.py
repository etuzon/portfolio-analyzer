"""Build annual June panels from public SEC submission metadata, with no outcome filter."""
import csv
from collections import Counter, defaultdict
from datetime import date
import gzip
from hashlib import sha256
import os
from pathlib import Path
import sys
import time
import httpx

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = HERE.parent / "cycle-2"
sys.path.insert(0, str(OLD))
import collect
import roster

CACHE = ROOT / ".runtime/f011-cycle3"
Q1 = ROOT / ".runtime/f011-cycle2"
collect.CACHE = roster.CACHE = CACHE
YEARS = (*range(2012, 2021), *range(2022, 2026))
EVENTS = {"0001397187", "0001467373", "0000898293", "0001559720", "0001108524"}


def quarters(year):
    return (f"{year-1}q3", f"{year-1}q4", f"{year}q1", f"{year}q2")


def download_rosters():
    CACHE.mkdir(parents=True, exist_ok=True)
    ua = os.environ.get("SEC_USER_AGENT", "Accounts Manager public financial research")
    with httpx.Client(headers={"User-Agent": ua}, timeout=60) as client:
        for y in range(2012, 2027):
            for key in quarters(y) + (("2026q3",) if y == 2026 else ()):
                if key.endswith("q1"):
                    continue  # reuse prior public SEC snapshots
                url = collect.ARCHIVE.replace("{}q1", key)
                for delay in (0, 8, 25):
                    time.sleep(delay)
                    try:
                        raw = collect.fetch(client, key, url, roster=True)
                        print(key, len(raw), flush=True)
                        break
                    except (httpx.HTTPError, ValueError, AssertionError) as exc:
                        print(key, type(exc).__name__, flush=True)
                else:
                    raise RuntimeError(key)


def csv_rows(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def exclusions():
    old = set((OLD / "excluded-ciks.txt").read_text().splitlines())
    for phase in ("early", "final", "forward"):
        old.update(r["cik"] for r in csv_rows(OLD / f"{phase}-attempts.csv"))
    return old | EVENTS


def metadata(year):
    for key in quarters(year):
        folder = Q1 if key.endswith("q1") else CACHE
        with gzip.open(folder / f"{key}.gz", "rt", encoding="utf-8") as f:
            yield from csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)


def candidates(year, omit):
    seen = {}
    for r in metadata(year):
        cik = r["cik"].zfill(10)
        if (cik not in omit and r["form"] == "10-K" and r["fp"] == "FY" and r["nciks"] == "1"
                and r["countryba"] == "US" and r["afs"] in ("1-LAF", "2-ACC")
                and len(r["sic"]) == 4 and r["sic"].isdigit() and r["sic"][0] not in "69"
                and f"{year-1}0901" <= r["period"] <= f"{year}0331"
                and r["filed"] <= f"{year}0630"):
            key = (r["filed"], r["adsh"])
            if cik not in seen or key < seen[cik][0]:
                seen[cik] = key, dict(year=year, cik=cik, sic=r["sic"], name=r["name"],
                                      filed=date.fromisoformat(r["filed"]).isoformat(), accession=r["adsh"],
                                      roster_end=date.fromisoformat(r["period"]).isoformat(), filer=r["afs"])
    return [v for _, v in sorted(seen.values())]


def members(years=YEARS, cap=40):
    omit = exclusions()
    for y in years:
        groups = defaultdict(list)
        for r in candidates(y, omit):
            groups[r["sic"]].append(r)
        for sic in sorted(groups):
            if len(groups[sic]) >= 3:
                yield from sorted(groups[sic], key=lambda t: sha256(t["cik"].encode()).digest())[:cap]


if __name__ == "__main__" and sys.argv[1] == "rosters":
    download_rosters()

if __name__ == "__main__" and sys.argv[1] in ("sample", "facts"):
    rows = list(members())
    keys = list(dict.fromkeys(r["cik"] for r in rows))
    print(len(keys), len(rows), Counter(r["year"] for r in rows), flush=True)
    if sys.argv[1] == "facts":
        roster.download(keys)
