"""Accession-level USD records. Filter before exposing any values to the model."""

import csv, gzip, json, sys
from pathlib import Path
from datetime import date
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNTIME = ROOT / ".runtime"
sys.path.insert(0, str(HERE.parent / "cycle-8"))
from model8 import (
    SEVEN,
    rows,
    ids,
    store,
    annual,
    TAGS,
    amounts,
    compare,
    parsed,
    calculate,
    INTERVALS,
)
from population import inventory
from evidence import pack, save

store.HERE = HERE
EXTRA = (
    "OperatingIncomeLoss",
    "InterestExpenseNonoperating",
    "AssetsCurrent",
    "LiabilitiesCurrent",
    "NetCashProvidedByUsedInOperatingActivities",
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "ProceedsFromDivestitureOfBusinesses",
    "IncomeLossFromDiscontinuedOperationsNetOfTax",
)
SAMPLE = {"forward": "", "forwardMix": "international", "forwardExt": "extension"}
MON = {
    1: ("01-01", "03-31", "06-30"),
    2: ("04-01", "06-30", "09-30"),
    3: ("07-01", "09-30", "12-31"),
}


def source_map():
    return {
        r["cik_or_quarter"]: r
        for n in (5, 6, 7)
        for r in rows(HERE.parent / f"cycle-{n}/sources.csv")
    }


def load(key, src):
    raw = gzip.decompress((RUNTIME / src["archive"] / (key + ".gz")).read_bytes())
    assert sha256(raw).hexdigest() == src["sha256_raw_json_or_sub_txt"], key
    return raw


def roster(wanted, archive):
    """Only period, filing and issuer metadata. Never discard a first report for its values."""
    result = {}
    for y, q in sorted({(y, q) for y, q, k in wanted}):
        _, end, limit = MON[q]
        key = f"{y}q{q + 1}"
        raw = load(key, archive[key]).decode("utf-8")
        for r in csv.DictReader(
            raw.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            if r["form"] != "10-Q":
                continue
            mark = (y, q, r["cik"].zfill(10))
            if mark not in wanted:
                continue
            f = date.fromisoformat(r["filed"]).isoformat()
            if not f"{y}-{end}" < f <= f"{y}-{limit}":
                continue
            v = (f, r["adsh"], r["fp"], r["period"])
            if mark not in result or v < result[mark]:
                result[mark] = v
    return result


def selected(job):
    k, entries, src = job
    data = json.loads(load(k, src))
    assert str(data["cik"]).zfill(10) == k
    records = []
    use = {}
    for y, q, entry, outcome in entries:
        a, b, c = MON[q]
        r = dict(cik=k, fiscal_year=y, quarter=q, facts=[])
        records.append(r)
        if not entry:
            continue
        f, acc, fp, end = entry
        r.update(filed=f, accession=acc, fp=fp, period=end)
        if fp != f"Q{q}" or end != f"{y}{b.replace('-', '')}":
            r["error"] = "wrong_period"
            continue
        assert f"{y}-{b}" < f <= f"{y}-{c}"
        if not outcome and q == 3:
            assert f <= f"{y}-12-{13 if y == 2026 else 12}"
        starts = [a] if outcome else [a, "01-01"]
        spans = {(f"{z}-{s}", f"{z}-{b}") for s in starts for z in [y, y - 1]}
        if not outcome and q == 3:
            spans.add((None, f"{y}-{b}"))
        use[(acc, f, fp)] = r, spans, outcome
    for t in (*TAGS, "NetIncomeLoss", *EXTRA):
        units = data.get("facts", {}).get("us-gaap", {}).get(t, {}).get("units", {})
        for v in units.get("USD") or units.get("usd") or []:
            key = v.get("accn"), v.get("filed"), v.get("fp")
            if key not in use or v.get("form") != "10-Q":
                continue
            r, spans, outcome = use[key]
            s, e = v.get("start"), v["end"]
            if (s, e) not in spans or (outcome and t in EXTRA):
                continue
            if t not in TAGS and e[:4] != str(r["fiscal_year"]):
                continue
            r["facts"].append([t, s, e, v["val"]])
    return records


def assemble(wanted, archive, output, source, override=None, observed=False):
    path = HERE / output
    if source:
        result = roster(wanted, archive) if override is None else override
        jobs = defaultdict(list)
        for key in sorted(wanted):
            y, q, k = key
            v = result.get(key)
            if (
                v
                and not observed
                and q == 3
                and v[0] > f"{y}-12-{13 if y == 2026 else 12}"
            ):
                v = None
            jobs[k].append((y, q, v, observed))
        with ProcessPoolExecutor(6) as pool:
            out = [
                r
                for piece in pool.map(
                    selected,
                    [(k, es, archive[k]) for k, es in sorted(jobs.items())],
                    chunksize=6,
                )
                for r in piece
            ]
        pack(path, out)
    grouped = {(r["fiscal_year"], r["quarter"], r["cik"]): r for r in store.read(path)}
    assert set(grouped) == wanted, (len(grouped), len(wanted))
    return grouped


def attempts():
    return {
        (int(r["year"]), r["cik"]): r
        for r in rows(SEVEN / "attempts.csv")
        if r["annual_reason"] == "incomplete"
    }


def history(source):
    cycle8 = list(rows(SEVEN.parent / "cycle-8/predictions.csv"))
    old = {(int(r["year"]), k) for r in cycle8 for k in ids(r)}
    pool = attempts()
    assert old.isdisjoint(pool)
    archive = source_map()
    orig = {}
    for a in annual():
        y, k = a["year"], a["cik"]
        if (y, k) in pool:
            assert (
                a["filed"] <= f"{y}-06-30" and a["accession"] == pool[y, k]["accession"]
            )
            orig[y, k] = a
    assert set(orig) == set(pool)
    needed = {(y, q, k) for y, k in set(pool) | old for q in [2, 3]}
    keys = {k for y, q, k in needed}
    assert not keys - archive.keys(), sorted(keys - archive.keys())[:5]
    store.write(
        "archives.csv", [archive[k] for k in sorted(archive) if k in keys or "q" in k]
    )
    print(len(needed), "quarterly input attempts", len(keys), "issuers", flush=True)
    index = None
    if source:
        index = roster(needed, archive)
        for r in store.read(SEVEN / "inputs.jsonl.gz"):
            y, k = r["year"], r["cik"]
            if (y, k) in old:
                assert index[y, 3, k][1] == r["accession"]
                index[y, 3, k] = (r["filed"], r["accession"], "Q3", f"{y}0930")
    inputs = assemble(needed, archive, "inputs.jsonl.gz", source, index)
    return cycle8, orig, inputs


def recruits(sample, source):
    folder = HERE / "recruit" / SAMPLE[sample]
    calls = list(rows(folder / "roster.csv"))
    keys = {k for r in calls for k in ids(r)}
    archive = {r["cik_or_quarter"]: r for r in rows(folder / "sources.csv")}
    src = {r["cik"]: r for r in rows(folder / "filings.csv") if r["cik"] in keys}
    data = {
        (2026, k): r
        for r in store.read(folder / "baseline.jsonl.gz")
        if (k := r["cik"]) in keys
    }
    forced = {
        (2026, q, k): (s[f"q{q}_filed"], s[f"q{q}"], f"Q{q}", end)
        for k, s in src.items()
        for q, end in [(2, "20260630"), (3, "20260930")]
    }
    assert len(forced) == 2 * len(keys) == 2 * len(data)
    inputs = assemble(set(forced), archive, sample + "-inputs.jsonl.gz", source, forced)
    return calls, data, inputs


if __name__ == "__main__":
    history(True)
