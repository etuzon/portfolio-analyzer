"""Offline, independent verification of filing selection, units and research provenance."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CACHE = BASE.parents[2] / ".runtime"
RECRUIT = CACHE / "f011-cycle10-recruit"
SALES = {"Revenues", "SalesRevenueNet", "RevenueFromContractWithCustomerExcludingAssessedTax"}
REVENUE = SALES | {"RevenueFromContractWithCustomerIncludingAssessedTax"}
FIELDS = {
    "NetIncomeLoss",
    "OperatingIncomeLoss",
    "InterestExpenseNonoperating",
    "AssetsCurrent",
    "LiabilitiesCurrent",
    "NetCashProvidedByUsedInOperatingActivities",
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "ProceedsFromDivestitureOfBusinesses",
    "IncomeLossFromDiscontinuedOperationsNetOfTax",
}
NEW = {"forward": "recruit", "forwardMix": "recruit/international", "forwardExt": "recruit/extension"}


def rows(name):
    with (BASE / name).open() as file:
        return list(csv.DictReader(file))


def read(name):
    with gzip.open(BASE / name) as file:
        yield from map(json.loads, file)


def members(record):
    return [record["cik"]] + record["peers"].split()


def verified(path, digest):
    body = gzip.decompress(path.read_bytes())
    assert sha256(body).hexdigest() == digest, path
    return body


def seals():
    count = 0
    for name in [
        "design",
        "controls",
        "recruit/members",
        "registration",
        "protocol",
        "predictions",
        "early-results",
        "final-results",
    ] + [f"../cycle-{n}/checksums" for n in range(2, 10)]:
        path = BASE / (name + ".sha256")
        for line in path.read_text().splitlines():
            h, p = line.split("  ", 1)
            assert sha256((path.parent / p).read_bytes()).hexdigest() == h, (path, p)
            count += 1
    for i in rows("readings.csv"):
        assert sha256((BASE / i["document"]).read_bytes()).hexdigest() == i["sha256"]
    prev = None
    for stamp in [
        "recruit/selection",
        "recruit/supplement",
        "design",
        "controls",
        "recruit/members",
        "method",
        "forecasts",
        "registration",
        "early",
        "final",
    ]:
        s = (BASE / (stamp + ".utc")).read_text().strip().split()
        t = datetime.fromisoformat(s[0])
        if len(s) > 1:
            assert sha256((BASE / stamp).parent.joinpath(s[2]).read_bytes()).hexdigest() == s[1]
        assert prev is None or t > prev
        prev = t
    print("File hashes checked", count, "readings", len(rows("readings.csv")), "UTC order valid")


def frozen():
    old = rows("../cycle-9/status.csv")
    assert Counter((r["horizon"], r["panel"]) for r in old) == {
        ("guidance", "software"): 3,
        ("guidance", "holiday"): 3,
        ("annual", "original"): 95,
        ("annual", "screened"): 50,
        ("q1", "original"): 29,
        ("q1", "screened"): 31,
        ("q2", "original"): 29,
        ("q2", "screened"): 31,
    }
    for r in old:
        assert (
            not r["actual"]
            and r["status"] == "pending"
            and r["deadline"]
            == {"guidance": "30/04/2027", "annual": "06/03/2028", "q1": "30/06/2027", "q2": "30/09/2027"}[
                r["horizon"]
            ]
        )
        assert r["announce_by"] == ("31/03/2027" if r["horizon"] == "guidance" else "")
    covered = {c for r in old for c in members(r)}
    seals = {r["cik"]: r for r in rows("../cycle-9/sec.csv")}
    assert set(seals) == covered == {r["cik"] for r in rows("checkpoint.csv")} and len(covered) == 149
    for r in rows("checkpoint.csv"):
        c = r["cik"]
        assert r["sha256"] == seals[c]["sha256"]
        data = json.loads(verified(CACHE / "f011-cycle10/check" / f"{c}.gz", r["sha256"]))
        f = data["filings"]["recent"]
        assert (
            str(data["cik"]).zfill(10) == c
            and max(f["filingDate"]) < "2026-12-12"
            and max(f["acceptanceDateTime"]) < "2026-12-12T18:29:09"
        )
        assert max(f["filingDate"]) == r["latest_filed"]
    print("Legacy pending", len(old), "SEC histories", len(covered))
    for sample, dir in NEW.items():
        new = rows(sample + ".csv")
        roster = rows(dir + "/roster.csv")
        assert len(new) == len(roster)
        access = {r["cik"]: r for r in rows(dir + "/filings.csv")}
        submissions = {r["cik"]: r for r in rows(dir + "/submissions.csv") if r["archive"].startswith("CIK")}
        for r, s in zip(new, roster, strict=True):
            assert r["status"] == "pending" and r["start"] == "01/01/2027" and r["deadline"] == "30/06/2027"
            assert members(r) == members(s) and len(members(r)) == 3
            for c in members(r):
                assert c not in covered
                covered.add(c)
                v = access[c]
                chk = submissions[c]
                data = json.loads(verified(RECRUIT / (chk["archive"] + ".gz"), chk["sha256"]))
                assert str(data["cik"]).zfill(10) == c and data["sic"].zfill(4) == r["sic"] == v["sic"], (
                    c,
                    sample,
                )
                recent = data["filings"]["recent"]
                for period, form, begin, end, required in [
                    ("annual", "10-K", "01-01", "06-30", "2025-12-31"),
                    ("q2", "10-Q", "07-01", "09-30", "2026-06-30"),
                    ("q3", "10-Q", "10-01", "12-13", "2026-09-30"),
                ]:
                    first = min(
                        (f, a, d)
                        for f, a, d, t in zip(
                            recent["filingDate"],
                            recent["accessionNumber"],
                            recent["reportDate"],
                            recent["form"],
                        )
                        if "2026-" + begin <= f <= "2026-" + end and t == form
                    )
                    assert first == (v[period + "_filed"], v[period], required), (c, first)
                for f, t, it in zip(recent["filingDate"], recent["form"], recent["items"]):
                    if "2026-01-01" <= f <= "2026-12-13":
                        assert not t.startswith(("15-", "25"))
                        assert t not in ("8-K", "8-K/A") or not {"1.03", "2.01", "4.02", "5.01"}.intersection(
                            it.split(",")
                        )
        print(sample, len(new), "trios", len(access), "members")
    docs = rows("recruit/originals.csv")
    for r in docs:
        verified(RECRUIT / "html" / (r["cik"] + "-" + r["period"] + ".gz"), r["sha256"])
    print("Original document hashes", len(docs))


def archived(r):
    return verified(CACHE / r["archive"] / (r["cik_or_quarter"] + ".gz"), r["sha256_raw_json_or_sub_txt"])


def check_facts(job):
    entry, records = job
    body = archived(entry)
    if not records:
        return 0, 0
    data = json.loads(body)
    assert str(data["cik"]).zfill(10) == entry["cik_or_quarter"]
    contracts = defaultdict(list)
    for f, stage in records:
        if "accession" not in f or f.get("error"):
            assert not f["facts"]
            continue
        y, q = f["fiscal_year"], f["quarter"]
        assert f["fp"] == f"Q{q}" and f["period"] == str(y) + ["", "0331", "0630", "0930"][q]
        contracts[f["accession"], f["filed"], f["fp"]].append((f, stage))
    values = defaultdict(set)
    for tag in REVENUE | FIELDS:
        units = data["facts"].get("us-gaap", {}).get(tag, {}).get("units", {})
        for currency, vv in units.items():
            if currency.upper() != "USD":
                continue
            for v in vv:
                if v["form"] != "10-Q":
                    continue
                key = v["accn"], v["filed"], v["fp"]
                if key not in contracts:
                    continue
                vstart, end = v.get("start"), v["end"]
                for r, stage in contracts[key]:
                    y, q = r["fiscal_year"], r["quarter"]
                    if stage == "outcome" and tag not in REVENUE | {"NetIncomeLoss"}:
                        continue
                    span = ["", "01-01", "04-01", "07-01"][q]
                    if end[5:] != ["", "03-31", "06-30", "09-30"][q] or int(end[:4]) not in (y, y - 1):
                        continue
                    if int(end[:4]) != y and tag not in REVENUE:
                        continue
                    if vstart is None:
                        if q != 3 or stage == "outcome" or int(end[:4]) != y:
                            continue
                    elif vstart not in {end[:5] + span, end[:5] + ("01-01" if stage == "input" else span)}:
                        continue
                    values[id(r)].add((tag, vstart, end, v["val"]))
    n = 0
    for f, _ in records:
        truth = set(map(tuple, f["facts"]))
        assert truth == values[id(f)], (f["cik"], f["fiscal_year"], f["quarter"], truth ^ values[id(f)])
        n += len(truth)
    return len(records), n


def sources():
    index = {}
    for path in ["archives.csv"] + [dir + "/sources.csv" for dir in NEW.values()]:
        for r in rows(path):
            k = r["cik_or_quarter"]
            assert k not in index or index[k]["sha256_raw_json_or_sub_txt"] == r["sha256_raw_json_or_sub_txt"]
            index[k] = r
    observations = defaultdict(list)
    expected = set()
    fixed = {(int(s["year"]), c) for s in rows("../cycle-8/predictions.csv") for c in members(s)}
    for path in ["inputs", "early-outcomes", "final-outcomes"] + [name + "-inputs" for name in NEW]:
        stage = "outcome" if "outcome" in path else "input"
        for r in read(path + ".jsonl.gz"):
            c = r["cik"]
            observations[c].append((r, stage))
            if r["fiscal_year"] != 2026 or stage == "outcome":
                expected.add((r["fiscal_year"], r["quarter"], c))
    assert not set(observations) - set(index)
    selection = {}
    periods = {(year, q) for year, q, _ in expected}
    for year, q in periods:
        key = f"{year}q{q + 1}"
        table = csv.DictReader(
            archived(index[key]).decode("utf8").splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
        )
        for r in table:
            if r["form"] != "10-Q":
                continue
            ck = year, q, r["cik"].zfill(10)
            if ck not in expected:
                continue
            d = r["filed"]
            filed = d[:4] + "-" + d[4:6] + "-" + d[6:]
            row = filed, r["adsh"], r["fp"], r["period"]
            if ck not in selection or row < selection[ck]:
                selection[ck] = row
    exceptions = 0
    kept = {
        (r["year"], r["cik"]): (r["filed"], r["accession"])
        for r in read("../cycle-7/inputs.jsonl.gz")
        if (r["year"], r["cik"]) in fixed
    }
    for c, data in observations.items():
        for r, stage in data:
            y, q = r["fiscal_year"], r["quarter"]
            if y == 2026 and stage == "input":
                continue
            first = selection.get((y, q, c))
            if stage == "input" and q == 3 and first and first[0] > f"{y}-12-12":
                first = None
            if first is None:
                assert not r.get("accession"), (y, q, c)
                continue
            assert first[1] == r.get("accession"), (c, y, q, first)
            if first != (r.get("filed"), r.get("accession"), r.get("fp"), r.get("period")):
                assert kept[y, c] == (r["filed"], r["accession"])
                assert stage == "input" and q == 3 and (y, c) in fixed
                exceptions += 1
    print("Dated SEC roster checks", len(expected), "inherited index exceptions", exceptions, flush=True)
    work = [(ref, observations[c]) for c, ref in index.items() if c.isdigit()]
    with ProcessPoolExecutor(5) as pool:
        result = list(pool.map(check_facts, work, chunksize=12))
    print(
        "SEC Company Facts hashes",
        len(work),
        "quarterly records",
        sum(m for m, _ in result),
        "distinct values by record",
        sum(n for _, n in result),
    )


if __name__ == "__main__":
    seals()
    frozen()
    sources()
