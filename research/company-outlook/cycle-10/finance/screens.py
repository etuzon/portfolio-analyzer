"""Post-grading exposure audit of pre-outcome recruiting screens, including rejected candidates."""

import gzip
import json
import sys
from collections import defaultdict
from hashlib import sha256

from checks import HERE, RUNTIME, STUDY, raw, records, save
from statements import SALES
from verify_calls import members


def candidates():
    indexes = defaultdict(dict)
    for p in (STUDY / "recruit").rglob("attempts.csv"):
        sources = {r["cik_or_quarter"]: r for r in records(p.parent / "sources.csv")}
        for r in records(p):
            k = r["cik"]
            if not r["q3_filed"]:
                continue
            if k in indexes:
                a, _b = indexes[k]
                assert a["q2"] == r["q2"] and a["q3"] == r["q3"]
            indexes[k] = r, sources[k]
    return indexes


def remaining():
    return [
        r
        for r in records(STUDY / "final-grades.csv")
        if r["sample"] == "final" and r["year"] == "2025" and r["strict"] == "1"
    ]


def recover():
    # Replay only the tags, units, exact accessions and durations inspected by recruitment.
    keys = {k for r in remaining() for k in members(r)}
    originals = {
        r["cik"]: r["facts"]
        for r in raw(STUDY / "final-outcomes.jsonl.gz")
        if r["cik"] in keys and r["quarter"] == 1 and r["fiscal_year"] == 2026
    }
    for k, (r, source) in sorted(candidates().items()):
        if k not in keys:
            continue
        body = gzip.decompress((RUNTIME / source["archive"] / (k + ".gz")).read_bytes())
        assert sha256(body).hexdigest() == source["sha256_raw_json_or_sub_txt"]
        doc = json.loads(body)
        assert int(doc["cik"]) == int(k)
        for tag in (*SALES, "NetIncomeLoss"):
            amounts = defaultdict(set)
            units = doc["facts"].get("us-gaap", {}).get(tag, {}).get("units", {})
            for v in units.get("USD") or units.get("usd") or []:
                if v.get("form") != "10-Q" or v.get("fp") not in {"Q2", "Q3"}:
                    continue
                q = v["fp"].lower()
                if (v.get("accn"), v.get("filed")) != (r[q], r[q + "_filed"]):
                    continue
                period = {
                    (2, "04-01", "06-30"): "two",
                    (3, "07-01", "09-30"): "three",
                    (3, "01-01", "09-30"): "nine",
                }.get((int(q[-1]), v["start"][5:], v["end"][5:]))
                if period and v["start"][:4] == v["end"][:4] == "2026":
                    amounts[period].add(v["val"])
            if not amounts:
                continue

            def one(a):
                if len(a) == 1:
                    return next(iter(a))

            second, third, nine = (one(amounts[z]) for z in ("two", "three", "nine"))
            actual = one(
                {v for t, s, e, v in originals[k] if t == tag and s == "2026-01-01" and e == "2026-03-31"}
            )
            delta = None if None in (second, third, nine) else nine - second - third
            yield {
                "cik": k,
                "q2": r["q2"],
                "q3": r["q3"],
                "tag": tag,
                "second": second,
                "third": third,
                "nine": nine,
                "recovered": delta,
                "matching": int(delta is not None and delta == actual),
            }


def audit():
    screened = set(candidates())
    matched = {r["cik"] for r in records(HERE / "screen-facts.csv") if r["matching"] == "1"}
    for r in remaining():
        group = set(members(r))
        yield {
            "cik": r["cik"],
            "name": r["name"],
            "peers": r["peers"],
            "q3_screened": " ".join(sorted(group & screened)),
            "matched": " ".join(sorted(group & matched)),
            "third": r["third"],
            "accel": r["accel"],
            "actual": r["actual"],
        }


if __name__ == "__main__":
    if "--sources" in sys.argv:
        save("screen-facts.csv", recover())
    result = list(audit())
    save("screens.csv", result)
    for flag in ("q3_screened", "matched"):
        subset = [r for r in result if not r[flag]]
        paired = [r for r in subset if r["actual"]]
        print(
            "Without",
            flag,
            len(subset),
            len(paired),
            sum(r["third"] == r["actual"] for r in paired),
            sum(r["accel"] == r["actual"] for r in paired),
        )
