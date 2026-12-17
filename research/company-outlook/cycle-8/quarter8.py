"""Read a single original first-quarter accession and its own year-ago comparison."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
import json

from model8 import HERE, SEVEN, TAGS, rows, store, amounts, ids, compare
from sources7 import submissions, FORMS, FLAGS, ROOT
from collect7 import load
from evidence import pack


def first(k, y, history, data, until):
    """y is the forecast year. Do not accept a replacement for a failed original."""
    assert str(data["cik"]).zfill(10) == k
    fiscal = y + 1
    assert f"{fiscal}-04-01" <= until <= f"{fiscal}-06-30"
    q = dict(year=y, fiscal_year=fiscal, cik=k, events=[], facts=[])
    for acc, filed, form, items, period, doc in sorted(history, key=lambda r: (r[1], r[0])):
        if not f"{y}-12-12" < filed <= until:
            continue
        base = form.removesuffix("/A")
        if base in FORMS | {"25", "25-NSE"} or (
            base == "8-K" and FLAGS.intersection(s.strip() for s in items.split(","))
        ):
            q["events"].append(
                dict(accession=acc, filed=filed, form=form, items=items, document=doc)
            )
        if form == "10-Q" and filed > f"{fiscal}-03-31" and "accession" not in q:
            q.update(accession=acc, filed=filed, report_date=period, document=doc)
    if "accession" in q:
        spans = {(f"{z}-01-01", f"{z}-03-31") for z in (y, fiscal)}
        for t in (*TAGS, "NetIncomeLoss"):
            units = data.get("facts", {}).get("us-gaap", {}).get(t, {}).get("units", {})
            for v in units.get("USD") or units.get("usd") or ():
                if (
                    v.get("form") == "10-Q"
                    and v.get("fp") == "Q1"
                    and v.get("accn") == q["accession"]
                    and v.get("filed") == q["filed"]
                    and (v.get("start"), v.get("end")) in spans
                ):
                    q["facts"].append([t, v["start"], v["end"], v["val"]])
    return q


def value(q):
    if q.get("accession") and q["report_date"] != f"{q['fiscal_year']}-03-31":
        return "report_date"
    return amounts(q, "first")


def judge(c, observations):
    found = [observations[int(c["year"]), k] for k in ids(c)]
    group = [value(q) for q in found]
    errors = [q["cik"] + " " + v for q, v in zip(found, group, strict=True) if isinstance(v, str)]
    result = dict(
        q1_accessions=" ".join(q.get("accession", "-") for q in found),
        flagged_members=" ".join(q["cik"] for q in found if q["events"]),
        flag=int(any(q["events"] for q in found)),
        missing=" | ".join(errors),
    )
    if errors:
        result.update(
            actual="",
            actual_growth="",
            actual_margin="",
            reason=("target_" if isinstance(group[0], str) else "peer_") + errors[0].split()[1],
        )
    else:
        label, g, m = compare(group)
        result.update(actual=label, actual_growth=g, actual_margin=m, reason="graded")
    return result


def read_source(job):
    k, years, indices, source = job
    assert indices
    for r in indices:
        _, receipt = load(r["archive"])
        assert dict(cik=k, **receipt) == r
    history = submissions([r["archive"] for r in indices])
    data = gzip.decompress((ROOT / ".runtime" / source["archive"] / (k + ".gz")).read_bytes())
    assert sha256(data).hexdigest() == source["sha256_raw_json_or_sub_txt"]
    payload = json.loads(data)
    return [first(k, y, history, payload, f"{y + 1}-06-30") for y in years]


def extract(phase, calls, sources):
    needed = {(int(c["year"]), k) for c in calls for k in ids(c)}
    path = HERE / f"{phase}-first.jsonl.gz"
    if sources:
        manifests = defaultdict(list)
        years = defaultdict(list)
        archives = {r["cik_or_quarter"]: r for r in rows(SEVEN / "sources.csv")}
        for r in rows(SEVEN / "submissions.csv"):
            manifests[r["cik"]].append(r)
        for y, k in sorted(needed):
            years[k].append(y)
        jobs = [(k, years[k], manifests[k], archives[k]) for k in sorted(years)]
        with ProcessPoolExecutor(5) as pool:
            records = [r for batch in pool.map(read_source, jobs, chunksize=6) for r in batch]
        pack(path, sorted(records, key=lambda r: (r["year"], r["cik"])))
    result = {}
    for q in store.read(path):
        y, k = q["year"], q["cik"]
        assert (y, k) not in result and q["fiscal_year"] == y + 1
        assert not q.get("accession") or f"{y + 1}-03-31" < q["filed"] <= f"{y + 1}-06-30"
        result[y, k] = q
    assert set(result) == needed
    return result


def prior_exposure():
    """Use only date, concept, issuer and filing presence. Amounts never enter prediction."""
    explicit, aggregated, accessions = set(), set(), set()
    pieces = defaultdict(set)
    for path in sorted(HERE.parent.glob("cycle-[2-7]/**/*.jsonl.gz")):
        for r in store.read(path):
            if r.get("accession"):
                accessions.add(r["accession"])
            for t, s, e, _ in r.get("facts", []):
                if not (s and e and t in (*TAGS, "NetIncomeLoss")):
                    continue
                y = int(e[:4])
                key = (y, r["cik"])
                if s == f"{y}-01-01" and e == f"{y}-03-31":
                    explicit.add(key)
                elif s <= f"{y}-01-01" and e >= f"{y}-03-31":
                    aggregated.add(key)
                if s[:4] == e[:4]:
                    pieces[key, t].add((s[5:], e[5:]))
    # Same-tag subtraction risk, without assuming numbers from different filings tie.
    derived = set()
    for (key, t), spans in pieces.items():
        ends = {"01-01": "03-31", "04-01": "06-30", "07-01": "09-30", "10-01": "12-31"}
        if ("04-01", ends["04-01"]) not in spans:
            continue
        if (
            ("01-01", "06-30") in spans
            or {("01-01", "09-30"), ("07-01", "09-30")} <= spans
            or {("01-01", "12-31"), ("07-01", "09-30"), ("10-01", "12-31")} <= spans
        ):
            derived.add(key)
    return explicit, aggregated, derived, accessions


def grade(calls, obs, prior):
    explicit, aggregated, derived, accessions = prior
    roster = {r["cik"] for r in rows(SEVEN.parent / "cycle-6/roster-2026.csv")}
    for c in calls:
        y = int(c["year"])
        keys = [(y + 1, k) for k in ids(c)]
        record = judge(c, obs)
        clear = explicit.isdisjoint(keys)
        yield dict(
            **c,
            **record,
            clear=int(clear),
            target_seen=int(keys[0] in explicit),
            member_accession_seen=int(
                bool(accessions.intersection(record["q1_accessions"].split()))
            ),
            possible_subtraction=int(not derived.isdisjoint(keys)),
            outside_aggregates=int(clear and aggregated.isdisjoint(keys)),
            roster_2026=int(c["cik"] in roster),
            labor="slack" if float(c["unemployment"]) >= 5 else "tighter",
            rates="high" if float(c["policy_upper"]) >= 4 else "lower",
        )
