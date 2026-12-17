"""Reinspect the retained SEC archives and classify every original Q1 observation.

Replay only once the historical grades are sealed. No network or model imports.
"""

import gzip
import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

from oracle import HERE, SEVEN, ids, inputs, records, rows, series, stamp

# The previous QA readers are located by the oracle import above.
# isort: split
from cases import PERIOD, direction, period
from evidence7 import DELIST, Q_TAGS, raw, submissions

PERIOD["first"] = ("01-01", "03-31")
PHASES = ("early", "final")


def source(job):
    k, start, entries, original, checks = job
    assert original["url"] == "https://data.sec.gov/api/xbrl/companyfacts/CIK" + k + ".json"
    data = json.loads(raw(original))
    assert str(data["cik"]).zfill(10) == k
    history = submissions(k, entries, start)
    values = defaultdict(Counter)
    for tag in Q_TAGS:
        for unit, facts in (
            data.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {}).items()
        ):
            if unit.upper() != "USD":
                continue
            for f in facts:
                if f["form"] == "10-Q" and f.get("fp") == "Q1":
                    values[f["accn"], f["filed"]][tag, f.get("start"), f["end"], f["val"]] += 1
    events = missing = wrong_date = 0
    for r in checks:
        assert k == r["cik"]
        y = r["year"]
        yr = y + 1
        assert r["fiscal_year"] == yr
        to = f"{yr}-06-30"
        quarter = f"{yr}-03-31"
        matches = [
            (d, a, end, doc)
            for a, (d, form, end, _, doc) in history.items()
            if form == "10-Q" and quarter < d <= to
        ]
        if matches:
            d, a, end, doc = min(matches)
            assert (d, a, end, doc) == tuple(
                r[key] for key in ("filed", "accession", "report_date", "document")
            )
            spans = {(f"{z}-01-01", f"{z}-03-31") for z in (y, yr)}
            expected = {v: n for v, n in values[a, d].items() if v[1:3] in spans}
            assert Counter(map(tuple, r["facts"])) == expected, (y, k)
            wrong_date += end != quarter
        else:
            assert "accession" not in r and not r["facts"]
            missing += 1
        flags = {}
        for a, (day, form, _, items, doc) in history.items():
            if not f"{y}-12-12" < day <= to:
                continue
            base = form.removesuffix("/A")
            risk_items = set(items.replace(" ", "").split(",")) & {"1.03", "2.01", "5.01"}
            if base in (DELIST | {"25", "25-NSE"}) or (base == "8-K" and risk_items):
                flags[a] = (day, form, items, doc)
        assert len(flags) == len(r["events"])
        for event in r["events"]:
            assert flags[event["accession"]] == tuple(
                event[t] for t in ("filed", "form", "items", "document")
            )
        events += len(flags)
    return len(checks), missing, wrong_date, events


def verify_archives(evidence):
    cutoff = stamp(SEVEN, "method")
    sources = {r["cik_or_quarter"]: r for r in records(SEVEN / "sources.csv")}
    earliest = {}
    for r in inputs(SEVEN / "inputs.jsonl.gz"):
        k = r["cik"]
        earliest[k] = min(earliest.get(k, "9999"), str(r["year"]))
    indices = defaultdict(list)
    for r in records(SEVEN / "submissions.csv"):
        assert datetime.fromisoformat(r["retrieved_utc"]) < cutoff
        indices[r["cik"]].append(r)
    needed = defaultdict(list)
    for (y, k), obs in evidence.items():
        assert datetime.fromisoformat(sources[k]["retrieved_utc"]) < cutoff
        needed[k].append(obs)
    jobs = [(k, earliest[k] + "-01-01", indices[k], sources[k], needed[k]) for k in sorted(needed)]
    with ProcessPoolExecutor(4) as pool:
        observed = list(pool.map(source, jobs, chunksize=5))
    print(
        len(jobs),
        "issuers. Requests, missing originals, mismatched dates, alerts:",
        *map(sum, zip(*observed)),
        flush=True,
    )


def inventories():
    # Same-tag subtraction implies possible exposure, even if revisions conflict.
    tags, accessions, aggregates = defaultdict(set), set(), set()
    for folder in HERE.parent.glob("cycle-[2-7]"):
        for path in folder.rglob("*.jsonl.gz"):
            with gzip.open(path) as f:
                for item in map(json.loads, f):
                    if item.get("accession"):
                        accessions.add(item["accession"])
                    for tag, start, end, _ in item.get("facts", []):
                        if not start or not end or tag not in Q_TAGS:
                            continue
                        y = int(end[:4])
                        key = (y, item["cik"])
                        if start <= f"{y}-01-01" and end >= f"{y}-03-31":
                            aggregates.add(key)
                        if start[:4] == end[:4]:
                            tags[key, tag].add((start[5:], end[5:]))
    explicit, derived = set(), set()
    for (key, tag), values in tags.items():
        if ("01-01", "03-31") in values:
            explicit.add(key)
        if ("04-01", "06-30") not in values:
            continue
        if ("01-01", "06-30") in values or (
            ("07-01", "09-30") in values
            and (("01-01", "09-30") in values or {("01-01", "12-31"), ("10-01", "12-31")} <= values)
        ):
            derived.add(key)
    return explicit, derived, aggregates, accessions


def grades():
    state = [stamp(HERE, key) for key in ("controls", "method", "forecasts", *PHASES)]
    assert state == sorted(set(state))
    print("Verified local seals", *state)
    explicit, derived, aggregates, accessions = inventories()
    roster = {r["cik"] for r in records(SEVEN.parent / "cycle-6/roster-2026.csv")}
    calls = series(rows("predictions"))
    observed = {}
    clear_total = 0
    for phase in PHASES:
        tests = series(rows(phase + "-grades"))
        assert tests.keys() == {k for k in calls if (k[0] < 2020) == (phase == "early")}
        needed = {(int(r["year"]), k) for r in tests.values() for k in ids(r)}
        evidence = series(inputs(HERE / (phase + "-first.jsonl.gz")))
        assert evidence.keys() == needed
        assert observed.keys().isdisjoint(needed)
        observed.update(evidence)
        parsed = {}
        for (y, k), r in evidence.items():
            assert r["fiscal_year"] == y + 1
            if r.get("accession"):
                assert f"{y + 1}-03-31" < r["filed"] <= f"{y + 1}-06-30"
            if r.get("accession") and r.get("report_date") != f"{y + 1}-03-31":
                parsed[y, k] = "report_date"
            else:
                parsed[y, k] = period(r, "first")
        for key, r in tests.items():
            y, k = key
            assert calls[key].items() <= r.items()
            members = [(y, h) for h in ids(r)]
            next_keys = {(y + 1, h) for h in ids(r)}
            filings = [evidence[j].get("accession", "-") for j in members]
            assert filings == r["q1_accessions"].split()
            flags = [h for h in ids(r) if evidence[y, h]["events"]]
            assert r["flagged_members"].split() == flags
            facts = {j: parsed[j] for j in members}
            errors = [(j, v) for j, v in facts.items() if isinstance(v, str)]
            assert " | ".join(h + " " + problem for (_, h), problem in errors) == r["missing"]
            if errors:
                item, problem = errors[0]
                assert r["reason"] == ("target_" if key == item else "peer_") + problem
                assert r["actual"] == r["actual_growth"] == r["actual_margin"] == ""
            else:
                assert r["reason"] == "graded"
                answer, g, m = direction(facts.values())
                assert r["actual"] == answer
                for field, val in (("growth", g), ("margin", m)):
                    assert abs(float(r["actual_" + field]) - val) < max(1e-9, abs(val) * 1e-12)
            indicators = {
                "flag": bool(flags),
                "clear": explicit.isdisjoint(next_keys),
                "target_seen": (y + 1, k) in explicit,
                "member_accession_seen": not accessions.isdisjoint(filings),
                "possible_subtraction": not derived.isdisjoint(next_keys),
                "outside_aggregates": aggregates.isdisjoint(next_keys),
                "roster_2026": k in roster,
            }
            assert all(str(int(v)) == r[name] for name, v in indicators.items()), key
            clear_total += indicators["clear"]
            assert r["labor"] == ("slack" if float(r["unemployment"]) >= 5 else "tighter")
            assert r["rates"] == ("high" if float(r["policy_upper"]) >= 4 else "lower")
        print(
            phase, len(tests), "groups", dict(Counter(x["reason"] for x in tests.values())), flush=True
        )
    assert len(calls) == 1680 and clear_total == 342
    return observed


if __name__ == "__main__":
    confirmed = grades()
    if sys.argv[1:] == ["--archives"]:
        verify_archives(confirmed)
