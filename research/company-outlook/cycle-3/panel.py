"""Portable, original-accession evidence and local immutable receipts."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from datetime import date, datetime, timedelta, timezone
import gzip
from hashlib import sha256
import json
import sys

from sources import CACHE, HERE, OLD, Q1, YEARS, csv_rows, exclusions, members, metadata
from evidence import TAGS, digest, normalized, origin, pack, read, save
from engine import report
from forecast import save_rows

PHASES = ("early", "final")


def write(name, rows):
    save_rows(HERE / name, list(rows))


def entries(name):
    return csv_rows(HERE / name)


def verify(name):
    for line in (HERE / name).read_text().splitlines():
        expected, filename = line.split("  ", 1)
        if digest(HERE / filename) != expected:
            raise ValueError("changed file: " + filename)


def seal(name, files):
    data = "".join(f"{digest(HERE / f)}  {f}\n" for f in files)
    save(HERE / name, data.encode())


def receipt(name, artifact):
    verify(artifact)
    path = HERE / name
    if not path.exists():
        stamp = datetime.now(timezone.utc).isoformat()
        save(path, f"{stamp}  {digest(HERE / artifact)}  {artifact}\n".encode())
    stamp, checksum, filename = path.read_text().strip().split("  ")
    assert filename == artifact and checksum == digest(HERE / artifact)
    return datetime.fromisoformat(stamp)


def check_frozen():
    verify("protocol.sha256")
    verify("predictions.sha256")
    assert receipt("method.utc", "protocol.sha256") <= receipt("forecasts.utc", "predictions.sha256")


def year_group(y):
    assert y in YEARS
    return "early" if y < 2021 else "final"


def source_manifest():
    previous = [list(r.values()) for r in csv_rows(OLD / "sources.csv") if r["cik_or_quarter"].endswith("q1")]
    with (CACHE / "observations.csv").open() as f:
        recordings = previous + list(csv.reader(f))
    hashes = {r[0]: r[-1] for r in recordings}
    assert len(hashes) == len(recordings)
    assert len([key for key in hashes if "q" in key]) == 61
    for key, expected in hashes.items():
        if "q" in key:
            folder = Q1 if key.endswith("q1") else CACHE
            assert sha256(gzip.decompress((folder / f"{key}.gz").read_bytes())).hexdigest() == expected
    write("sources.csv", (dict(zip(("cik_or_quarter", "retrieved_utc", "url", "sha256_raw_json_or_sub_txt"), r))
                          for r in sorted(recordings)))
    return hashes


def extract(job):
    cik, rows, expected = job
    path = CACHE / (cik + ".gz")
    if not expected:
        assert not path.exists()
        return [dict(row, reason="missing_source") for row in rows]
    raw = gzip.decompress(path.read_bytes())
    assert sha256(raw).hexdigest() == expected
    contents = json.loads(raw)
    assert str(contents["cik"]).zfill(10) == cik
    gaap = contents.get("facts", {}).get("us-gaap", {})
    # No other accession or date can enter the annual input, even as a comparative.
    wanted = {(r["accession"], r["filed"]): [] for r in rows if "accession" in r}
    for tag in TAGS:
        units = gaap.get(tag, {}).get("units", {})
        for r in units.get("USD") or units.get("usd") or ():
            key = r.get("accn"), r.get("filed")
            if key in wanted and r.get("fp") == "FY" and r.get("form") == "10-K":
                wanted[key].append([tag, r.get("start"), r["end"], r["val"]])
    for r in rows:
        if "accession" not in r:
            continue
        r["facts"] = wanted[r["accession"], r["filed"]]
        annual = normalized(r)
        if not annual:
            r["reason"] = "missing_original_annual"
            continue
        end = max(item["fiscalDateEnding"] for item in annual)
        if abs((date.fromisoformat(end) - date.fromisoformat(r["roster_end"])).days) > 16:
            r["reason"] = "inconsistent_annual_end"
        else:
            r["end"] = end
    return rows


def parsed(row):
    if "reason" in row:
        return report(dict(cik=row["cik"], sic=row.get("sic")))
    return report(row)


def materialize(rows, hashes, filename):
    groups = defaultdict(list)
    for r in rows:
        groups[r["cik"]].append(r)
    jobs = [(cik, group, hashes.get(cik)) for cik, group in sorted(groups.items())]
    with ProcessPoolExecutor(5) as pool:
        result = [r for chunk in pool.map(extract, jobs, chunksize=8) for r in chunk]
    result.sort(key=lambda r: (r["year"], r.get("sic", ""), r["cik"]))
    assert len(result) == len({(r["year"], r["cik"]) for r in result})
    pack(HERE / filename, result)
    print(filename, len(result), flush=True)


def baselines():
    verify("protocol.sha256")
    hashes = source_manifest()
    rows = list(members())
    assert not exclusions().intersection(r["cik"] for r in rows)
    for r in rows:
        assert r["filed"] <= origin(r["year"]).isoformat()
    for phase in PHASES:
        materialize([r for r in rows if year_group(r["year"]) == phase], hashes, f"{phase}-baseline.jsonl.gz")


def subsequent(year):
    for row in metadata(year + 1):
        yield row
    key = f"{year+1}q3"
    with gzip.open(CACHE / f"{key}.gz", "rt", encoding="utf-8") as f:
        yield from csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)


def next_roster(phase):
    keys = {(int(r["year"]), cik) for r in entries(f"{phase}-predictions.csv")
            for cik in [r["cik"], *r["peers"].split()]}
    wanted = {k: date.fromisoformat(r["end"]) for r in read(HERE / f"{phase}-baseline.jsonl.gz")
              if (k := (r["year"], r["cik"])) in keys}
    assert set(wanted) == keys
    first = {}
    for year in sorted({y for y, _ in keys}):
        start = origin(year)
        for r in subsequent(year):
            key = year, r["cik"].zfill(10)
            if key not in keys or r["form"] != "10-K" or r["fp"] != "FY" or not r["period"]:
                continue
            filed = date.fromisoformat(r["filed"])
            period = date.fromisoformat(r["period"])
            if (start < filed <= start + timedelta(days=450) and 319 <= (period - wanted[key]).days <= 411):
                candidate = filed.isoformat(), r["adsh"], period.isoformat()
                first[key] = min(first.get(key, candidate), candidate)
    for key in sorted(keys):
        record = dict(year=key[0], cik=key[1], baseline_end=wanted[key].isoformat())
        if key in first:
            record["filed"], record["accession"], record["roster_end"] = first[key]
        else:
            record["reason"] = "no_next_annual_by_deadline"
        yield record


def actuals(phase):
    check_frozen()
    assert phase in PHASES
    if phase == "final":
        verify("early-results.sha256")
    hashes = {r["cik_or_quarter"]: r["sha256_raw_json_or_sub_txt"] for r in entries("sources.csv")}
    materialize(next_roster(phase), hashes, f"{phase}-actual.jsonl.gz")


if __name__ == "__main__":
    if sys.argv[1] == "baseline":
        baselines()
    else:
        actuals(sys.argv[1])
