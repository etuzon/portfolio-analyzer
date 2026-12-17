"""Freeze dated original-accession extracts. No database, screener or live history."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import gzip
from hashlib import sha256
from unittest.mock import patch

from universe import HERE, ROOT, PHASES, YEARS, csv_rows, archives, members
import panel
from evidence import digest, origin, pack, read, save
from forecast import save_rows

if not __debug__:
    raise RuntimeError("Enable Python assertions")

ADDITIONAL = "RevenueFromContractWithCustomerIncludingAssessedTax"


def entries(name):
    return csv_rows(HERE / name)


def write(name, rows):
    save_rows(HERE / name, list(rows))


def verify(name):
    for line in (HERE / name).read_text().splitlines():
        checksum, path = line.split("  ", 1)
        if digest(HERE / path) != checksum:
            raise ValueError("Altered input " + path)


def seal(name, files):
    save(HERE / name, "".join(f"{digest(HERE / p)}  {p}\n" for p in files).encode())
    verify(name)


def stamp(name, artifact):
    verify(artifact)
    path = HERE / (name + ".utc")
    if not path.exists():
        value = datetime.now(timezone.utc).isoformat()
        save(path, f"{value}  {digest(HERE / artifact)}  {artifact}\n".encode())
    return recorded(name, artifact)


def recorded(name, artifact):
    verify(artifact)
    value, sha, filename = (HERE / (name + ".utc")).read_text().strip().split("  ")
    assert filename == artifact and sha == digest(HERE / artifact)
    return datetime.fromisoformat(value)


def ready(phase):
    assert phase in PHASES
    start = recorded("method", "protocol.sha256")
    locked = recorded("forecasts", "predictions.sha256")
    assert start <= locked
    if phase == "final":
        assert locked <= recorded("early", "early-results.sha256")


def registry(rows):
    locations = archives()
    keys = {r["cik"] for r in rows}
    quarters = [k for k in locations if "q" in k]
    assert len(quarters) == 61
    for k in quarters:
        raw = (ROOT / ".runtime" / locations[k][3] / (k + ".gz")).read_bytes()
        assert sha256(gzip.decompress(raw)).hexdigest() == locations[k][2]
    write("sources.csv", (dict(cik_or_quarter=k, retrieved_utc=stamp, url=url,
                               sha256_raw_json_or_sub_txt=checksum, archive=folder)
                          for k, (stamp, url, checksum, folder) in sorted(locations.items())
                          if k in keys or k in quarters))


def extract(job):
    cik, rows, source = job
    if not source:
        return [dict(row, reason="missing_source") for row in rows]
    folder = ROOT / ".runtime" / source["archive"]
    # Use the original cycle 3 parser unchanged. The extra tag can veto, never supply, sales.
    with patch.object(panel, "CACHE", folder), patch.object(panel, "TAGS", [*panel.TAGS, ADDITIONAL]):
        return panel.extract((cik, rows, source["sha256_raw_json_or_sub_txt"]))


def materialize(rows, filename):
    locations = {r["cik_or_quarter"]: r for r in entries("sources.csv")}
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["cik"]].append(r)
    jobs = [(cik, group, locations.get(cik)) for cik, group in sorted(grouped.items())]
    with ProcessPoolExecutor(5) as pool:
        records = [r for chunk in pool.map(extract, jobs, chunksize=6) for r in chunk]
    assert len(records) == len({(r["year"], r["cik"]) for r in records})
    records.sort(key=lambda r: (r["year"], r.get("sic", ""), r["cik"]))
    pack(HERE / filename, records)
    print(filename, len(records), flush=True)


def baselines():
    recorded("method", "protocol.sha256")
    rows, summary = members()
    write("sampling.csv", summary)
    registry(rows)
    assert all(r["year"] in YEARS and r["filed"] <= origin(r["year"]).isoformat() for r in rows)
    for phase in PHASES:
        materialize([r for r in rows if (r["year"] < 2020) == (phase == "early")],
                    f"{phase}-baseline.jsonl.gz")


def actuals(phase):
    ready(phase)
    # Find the first original for each fixed reference member. Do not resample the cohort.
    with patch.object(panel, "HERE", HERE):
        rows = list(panel.next_roster(phase))
    materialize(rows, f"{phase}-actual.jsonl.gz")
