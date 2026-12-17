"""Optional local public-archive replay, independent of the sample and extraction programs."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from hashlib import sha256

from review import HERE, PHASES, TEMP, evidence, history, records
from archive import TAGS

TAGS = TAGS | {"RevenueFromContractWithCustomerIncludingAssessedTax"}
YEARS = [*range(2012, 2019), *range(2020, 2026)]
ISO = date.fromisoformat


def raw(info):
    path = TEMP / info["archive"] / (info["cik_or_quarter"] + ".gz")
    data = gzip.decompress(path.read_bytes())
    assert sha256(data).hexdigest() == info["sha256_raw_json_or_sub_txt"]
    return data


def check_issuer(job):
    info, lines = job
    cik = info["cik_or_quarter"]
    facts = json.loads(raw(info))
    assert str(facts["cik"]).zfill(10) == cik
    asked = {(r["filed"], r["accession"]): Counter() for r in lines if "accession" in r}
    for tag, values in facts.get("facts", {}).get("us-gaap", {}).items():
        if tag not in TAGS:
            continue
        for units, series in values["units"].items():
            if units.upper() != "USD":
                continue
            for obs in series:
                if obs.get("fp") != "FY" or obs["form"] != "10-K":
                    continue
                k = obs["filed"], obs["accn"]
                if k in asked:
                    asked[k][tag, obs.get("start"), obs["end"], obs["val"]] += 1
    for row in lines:
        if "accession" in row:
            assert Counter(map(tuple, row["facts"])) == asked[row["filed"], row["accession"]], (
                cik,
                row["year"],
            )
    return len(lines)


def archives():
    all_sources = {r["cik_or_quarter"]: r for r in records(HERE / "sources.csv")}
    eligible = defaultdict(dict)
    filings = defaultdict(list)
    quarters = [k for k in all_sources if "q" in k]
    assert len(quarters) == 61
    assert len(all_sources) == len(records(HERE / "sources.csv"))
    for k, row in all_sources.items():
        if k not in quarters:
            assert row["url"].endswith("CIK" + k + ".json")
    for quarter in quarters:
        data = raw(all_sources[quarter])
        for f in csv.DictReader(data.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
            if f["form"] != "10-K" or f["fp"] != "FY" or not f["period"]:
                continue
            cik, sic, filed, period = f["cik"].zfill(10), f["sic"], ISO(f["filed"]), ISO(f["period"])
            candidate = (filed, f["adsh"], period)
            filings[cik].append(candidate)
            y = filed.year + (filed.month > 6)
            if len(sic) != 4 or not sic.isdigit() or sic[0] in "69":
                continue
            if f["nciks"] != "1":
                continue
            if date(y - 1, 9, 1) <= period <= date(y, 3, 31):
                entry = (*candidate, sic, f["countryba"], f["name"], f["afs"])
                eligible[y][cik] = min(entry, eligible[y].get(cik, entry))
    exclude, previous, *_ = history()
    attempts = {}
    counts = {int(s["year"]): s for s in records(HERE / "sampling.csv")}
    assert sorted(counts) == YEARS
    for y in YEARS:
        potential = eligible[y]
        first = potential.keys() - exclude
        untested = first - {k for year, k in previous if year == y}
        sic_counts = Counter(potential[k][3] for k in untested)
        sample = {k for k in untested if sic_counts[potential[k][3]] >= 3}
        expected = dict(
            annual=len(potential),
            excluded_issuer=len(potential) - len(first),
            previous_panel=len(first) - len(untested),
            small_groups=len(untested) - len(sample),
            attempts=len(sample),
            industries=sum(n >= 3 for n in sic_counts.values()),
        )
        assert all(int(counts[y][k]) == v for k, v in expected.items())
        attempts.update({(y, k): potential[k] for k in sample})
    collected = defaultdict(list)
    for phase in PHASES:
        baseline, outcomes = evidence(phase, "baseline"), evidence(phase, "actual")
        assert set(baseline) == {k for k in attempts if (k[0] < 2020) == (phase == "early")}
        for key, row in baseline.items():
            assert attempts[key] == (
                ISO(row["filed"]),
                row["accession"],
                ISO(row["roster_end"]),
                row["sic"],
                row["country"],
                row["name"],
                row["filer"],
            )
            collected[row["cik"]].append(row)
        for (year, cik), row in outcomes.items():
            start = date(year, 6, 30)
            baseline_end = ISO(baseline[year, cik]["end"])
            assert baseline_end == ISO(row["baseline_end"])
            period = [
                f
                for f in filings[cik]
                if start < f[0] <= start + timedelta(days=450) and 319 <= (f[2] - baseline_end).days <= 411
            ]
            if period:
                assert min(period) == (ISO(row["filed"]), row["accession"], ISO(row["roster_end"]))
            else:
                assert row["reason"] == "no_next_annual_by_deadline"
            collected[cik].append(row)
    member = {r["cik"]: (r["sic"], r["accession"]) for r in records(HERE / "roster-2026.csv")}
    assert member == {k: (v[3], v[1]) for k, v in eligible[2026].items()}
    assert set(all_sources) - set(quarters) <= set(collected)
    rejected = records(HERE / "rejected.csv")
    quarantine = TEMP / "f011-cycle5/rejected"
    assert rejected == records(quarantine / "record.csv")
    assert collected.keys() - all_sources.keys() == {r["cik_requested"] for r in rejected}
    for r in rejected:
        cik = r["cik_requested"]
        content = gzip.decompress((quarantine / (cik + ".gz")).read_bytes())
        assert r["url"].endswith("CIK" + cik + ".json") and sha256(content).hexdigest() == r["sha256"]
        assert r["reason"] == "missing_cik" and not json.loads(content).get("cik")
    jobs = []
    absent = 0
    for cik, rows in collected.items():
        if cik not in all_sources:
            assert all(r["reason"] == "missing_source" for r in rows)
            absent += len(rows)
        else:
            jobs.append((all_sources[cik], rows))
    print(
        len(quarters),
        "rosters",
        len(attempts),
        "attempts",
        len(member),
        "2026 members",
        len(jobs),
        "issuer files",
        absent,
        "unavailable records",
        flush=True,
    )
    with ProcessPoolExecutor(4) as workers:
        total = sum(workers.map(check_issuer, jobs, chunksize=6))
    print(total, "source records verified including blank outcomes")


if __name__ == "__main__":
    archives()
