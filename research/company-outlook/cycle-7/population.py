"""Reopen only historical annual inputs for calendar-year peer selection."""

from collections import Counter, defaultdict
import csv
from itertools import groupby
import sys

from collect7 import HERE, CACHE, forward, load

SIX = HERE.parent / "cycle-6"
sys.path.insert(0, str(SIX))
from universe6 import PHASES, ROOT, archives, exclusions, prior, rows
import records as store
from panel import parsed
from forecast import member
from predictions import sales
from rule import duplicates

REG = CACHE.parent
EVENTS = {"0000097476", "0001097864", "0000827054"}


def missing_year():
    omit, _, _ = exclusions()
    cohort = [
        r
        for r in prior.annual(2020)
        if r["roster_end"] == "2019-12-31" and r["cik"] not in omit | EVENTS
    ]
    counts = Counter(r["sic"] for r in cohort)
    return [r for r in cohort if counts[r["sic"]] >= 3]


def additions(src):
    for k in {r["cik"] for r in src} - archives().keys():
        name = "CIK" + k + "-facts.json"
        if (CACHE / (name + ".receipt")).exists():
            _, a = load(name)
            yield k, (a["retrieved_utc"], a["url"], a["sha256"], "f011-cycle7/sec")


def inventory():
    return {**archives(), **dict(additions(missing_year()))}


def materialize2020():
    from evidence import pack

    src = missing_year()
    locations = inventory()
    groups = defaultdict(list)
    for r in src:
        groups[r["cik"]].append(r)
    from concurrent.futures import ProcessPoolExecutor

    jobs = [
        (
            k,
            g,
            dict(archive=locations[k][3], sha256_raw_json_or_sub_txt=locations[k][2])
            if k in locations
            else None,
        )
        for k, g in sorted(groups.items())
    ]
    with ProcessPoolExecutor(5) as pool:
        results = [r for batch in pool.map(store.extract, jobs, chunksize=8) for r in batch]
    pack(HERE / "baseline-2020.jsonl.gz", sorted(results, key=lambda r: (r["sic"], r["cik"])))


def annual():
    for phase in PHASES:
        for r in store.read(SIX / (phase + "-baseline.jsonl.gz")):
            if r["year"] % 100 == 6 and r["roster_end"].endswith("12-31") and r["cik"] not in EVENTS:
                yield dict(r, year=r["year"] // 100)
        if phase == "early":
            yield from store.read(HERE / "baseline-2020.jsonl.gz")


def assess():
    for (year, sic), group in groupby(annual(), key=lambda r: (r["year"], r["sic"])):
        batch = list(group)
        assert len(batch) == len({r["cik"] for r in batch})
        reports = {r["cik"]: parsed(r) for r in batch}
        blocked = duplicates({k: v["latest"] for k, v in reports.items()})
        for i, r in enumerate(sorted(batch, key=lambda r: r["cik"])):
            k = r["cik"]
            v = reports[k]
            c = member(v)
            error, tags = sales(r, v)
            reason = (
                "matching_sales"
                if k in blocked
                else error
                or (
                    "off_calendar"
                    if r["end"] != f"{year - 1}-12-31"
                    or v["latest"]["comparison_fiscal_date"] != f"{year - 2}-12-31"
                    else "incomplete"
                    if c["gaps"]
                    else ""
                )
            )
            yield (
                r,
                dict(
                    year=year,
                    cik=k,
                    sic=sic,
                    name=r["name"],
                    batch=f"{year}-{sic}-{i // 10 + 1}",
                    accession=r["accession"],
                    tags=tags,
                    matching=blocked.get(k, ""),
                    gaps=" ".join(c["gaps"]),
                    annual_reason=reason,
                ),
            )


def stage():
    request = {}
    for base, cohort in groupby(assess(), key=lambda t: (t[0]["year"], t[0]["sic"])):
        batch = list(cohort)
        eligible = [r for r, a in batch if not a["annual_reason"]]
        for r, a in batch:
            if not a["annual_reason"] and len(eligible) < 3:
                a["annual_reason"] = "under_three"
            if not a["annual_reason"]:
                request.setdefault(r["cik"], f"{r['year']}-01-01")
            yield r, a
    if __name__ == "__main__":
        with (REG / "candidates.csv").open("w") as f:
            csv.writer(f).writerows(sorted(request.items()))
        print(len(request), "needed for control screen", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "missing":
        ids = sorted({r["cik"] for r in missing_year()} - archives().keys())
        print(len(ids))
        (REG / "missing.txt").write_text("".join(k + "\n" for k in ids))
    if sys.argv[1] == "screen":
        # Alias only the newly archived SEC facts within the ignored research cache.
        for k, info in additions(missing_year()):
            dest = CACHE / (k + ".gz")
            if not dest.exists():
                dest.hardlink_to(CACHE / ("CIK" + k + "-facts.json.gz"))
        materialize2020()
        print(Counter(a["annual_reason"] for _, a in stage()))
