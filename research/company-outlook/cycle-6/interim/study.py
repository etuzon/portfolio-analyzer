"""Interim 10-Q study. Predict and verify with only public accession evidence."""

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from universe6 import ROOT, PHASES, archives, exclusions, prior, rows
import records as db
from evidence import pack, read
from panel import parsed
from predictions import ADDITIONAL, SALES, sales
from metrics import summarize, intervals

YEARS = (2013, 2015, 2017, 2019, 2021, 2023, 2025)
MODELS = ("first_quarter", "seasonal", "neutral", "persistence", "v6")
SALES_TAGS = (*SALES, ADDITIONAL)


def lock():
    inputs = [
        "protocol.md",
        "study.py",
        "../protocol.sha256",
        "../universe6.py",
        "../method.utc",
        "../final.utc",
        "../final-results.sha256",
    ]
    for n in range(2, 6):
        for p in PHASES:
            inputs.extend(
                f"../../cycle-{n}/{p}-{part}" for part in ("baseline.jsonl.gz", "predictions.csv")
            )
    db.seal("protocol.sha256", inputs)
    print(db.stamp("method", "protocol.sha256"))


def annual():
    omit, blocked, _ = exclusions()
    seen = set()
    for cycle in range(2, 6):
        for phase in PHASES:
            path = HERE.parents[1] / f"cycle-{cycle}"
            forecast = [r for r in rows(path / f"{phase}-predictions.csv") if int(r["year"]) in YEARS]
            keys = {(int(r["year"]), k) for r in forecast for k in [r["cik"], *r["peers"].split()]}
            raw = {
                (r["year"], r["cik"]): r
                for r in read(path / f"{phase}-baseline.jsonl.gz")
                if (r["year"], r["cik"]) in keys
            }
            assert set(raw) == keys
            opening = {key: parsed(v) for key, v in raw.items()}
            for r in forecast:
                y = int(r["year"])
                assert r["as_of"] == f"30/06/{y}" and (y, r["cik"]) not in seen
                seen.add((y, r["cik"]))
                ids = [r["cik"], *r["peers"].split()]
                members = [(y, k) for k in ids]
                assert 3 <= len(members) == len(set(members)) <= 4 and all(
                    raw[k]["sic"] == r["sic"] for k in members
                )
                reason = ""
                if not omit.isdisjoint(ids) or (y == 2025 and not blocked.isdisjoint(ids)):
                    reason = "reserved"
                elif any(raw[k]["end"] != f"{y - 1}-12-31" for k in members):
                    reason = "fiscal_end"
                elif any(sales(raw[k], opening[k])[0] for k in members):
                    reason = "sales"
                elif len({opening[k]["latest"]["revenue"] for k in members}) < len(ids):
                    reason = "matching_sales"
                yield {
                    "cycle": cycle,
                    "origin": phase,
                    "phase": "early" if y < 2021 else "final",
                    "year": y,
                    "cik": r["cik"],
                    "name": r["name"],
                    "sic": r["sic"],
                    "peers": r["peers"],
                    "as_of": r["as_of"],
                    "annual_accession": r["accession"],
                    "v6": r["v6"],
                    "persistence": r["persistence"],
                    "reason": reason,
                }


def roster(wanted):
    matches = {}
    # A filing for a quarter ending in March is in Q2. September results are filed in Q4.
    for window in sorted({y + int(q == 3) for y, q, k in wanted}):
        for r in prior.prior.metadata(window):
            if r["form"] != "10-Q" or r["fp"] not in {"Q1", "Q3"} or not r["period"]:
                continue
            y = int(r["period"][:4])
            q = int(r["fp"][-1])
            key = (y, q, r["cik"].zfill(10))
            if key not in wanted:
                continue
            end, limit = (f"{y}0331", f"{y}0630") if q == 1 else (f"{y}0930", f"{y}1231")
            if r["period"] == end and end < r["filed"] <= limit:
                pair = (date.fromisoformat(r["filed"]).isoformat(), r["adsh"])
                matches[key] = min(matches.get(key, pair), pair)
    for y, q, k in sorted(wanted):
        stamp, acc = matches.get((y, q, k), ("", ""))
        yield {"year": y, "quarter": q, "cik": k, "filed": stamp, "accession": acc, "facts": []}


def extract(job):
    k, records, source = job
    raw = gzip.decompress((ROOT / ".runtime" / source["archive"] / (k + ".gz")).read_bytes())
    assert sha256(raw).hexdigest() == source["sha256_raw_json_or_sub_txt"]
    contents = json.loads(raw)
    assert str(contents["cik"]).zfill(10) == k
    by_acc = {(r["accession"], r["filed"]): r for r in records if r["accession"]}
    for concept in (*SALES_TAGS, "NetIncomeLoss"):
        units = contents.get("facts", {}).get("us-gaap", {}).get(concept, {}).get("units", {})
        for obs in units.get("USD") or units.get("usd") or ():
            r = by_acc.get((obs.get("accn"), obs.get("filed")))
            if r and obs.get("form") == "10-Q" and obs.get("fp") == f"Q{r['quarter']}":
                r["facts"].append([concept, obs.get("start"), obs["end"], obs["val"]])
    return records


def capture(wanted, filename):
    groups = defaultdict(list)
    for r in roster(wanted):
        groups[r["cik"]].append(r)
    sources = {r["cik_or_quarter"]: r for r in db.entries("sources.csv")}
    with ProcessPoolExecutor(5) as pool:
        evidence = [
            r
            for part in pool.map(
                extract, [(k, lines, sources[k]) for k, lines in groups.items()], chunksize=8
            )
            for r in part
        ]
    pack(HERE / filename, sorted(evidence, key=lambda r: (r["year"], r["quarter"], r["cik"])))


def metrics(r):
    if not r["accession"]:
        return "no_filing"
    m, n = ("01-01", "03-31") if r["quarter"] == 1 else ("07-01", "09-30")
    sales_amounts = []
    tags = set(SALES)
    for y in (r["year"], r["year"] - 1):
        amounts = [(t, v) for t, s, e, v in r["facts"] if s == f"{y}-{m}" and e == f"{y}-{n}"]
        revenue = {v for t, v in amounts if t in SALES_TAGS}
        if len(revenue) != 1 or min(revenue) <= 0:
            return "ambiguous_or_missing_sales"
        tags.intersection_update(t for t, v in amounts)
        sales_amounts.append(revenue.pop())
        if y == r["year"]:
            values = {v for t, v in amounts if t == "NetIncomeLoss"}
            if len(values) != 1:
                return "ambiguous_or_missing_profit"
            net = values.pop()
    if not tags:
        return "sales_scope"
    now, before = sales_amounts
    return 100 * (now - before) / before, 100 * net / now


def members(r):
    return [r["cik"], *r["peers"].split()]


def required(records, forecast):
    return {
        (y, q, k)
        for r in records
        if not r["reason"]
        for k in members(r)
        for y, q in ([(int(r["year"]), 1), (int(r["year"]) - 1, 3)] if forecast else [(int(r["year"]), 3)])
    }


def load(filename, wanted):
    result = {
        (r["year"], r["quarter"], r["cik"]): (metrics(r), r["accession"]) for r in read(HERE / filename)
    }
    assert set(result) == wanted
    return result


def direction(group, year, q, evidence):
    values, accs = [], []
    for pos, k in enumerate(members(group)):
        pair, acc = evidence[year, q, k]
        if isinstance(pair, str):
            return {"reason": ("peer_" if pos else "target_") + pair, "unavailable": k}
        values.append(pair)
        accs.append(acc)
    g, m = [values[0][i] - median(v[i] for v in values[1:]) for i in (0, 1)]
    sign = (
        "positive"
        if g > 1 + 1e-10 and m > 0.5 + 1e-10
        else "negative"
        if g < -1 - 1e-10 and m < -0.5 - 1e-10
        else "neutral"
    )
    return {"label": sign, "growth": g, "margin": m, "accessions": " ".join(accs)}


def predict(fresh):
    db.recorded("method", "protocol.sha256")
    trials = list(annual())
    wanted = required(trials, True)
    filename = "inputs.jsonl.gz"
    if fresh:
        db.registry([{"cik": k} for y, q, k in wanted])
        capture(wanted, filename)
    evidence = load(filename, wanted)
    predictions = []
    for r in trials:
        if r["reason"]:
            continue
        c = dict(r, neutral="neutral")
        for method, y, q in (("first_quarter", r["year"], 1), ("seasonal", r["year"] - 1, 3)):
            a = direction(c, y, q, evidence)
            if "reason" in a:
                r.update(reason=method + "_" + a["reason"], unavailable=a["unavailable"])
                break
            c[method] = a.pop("label")
            c.update({method + "_" + k: v for k, v in a.items()})
        else:
            predictions.append(c)
    db.write("attempts.csv", trials)
    db.write("predictions.csv", predictions)
    db.seal(
        "predictions.sha256",
        ["protocol.sha256", "method.utc", filename, "sources.csv", "attempts.csv", "predictions.csv"],
    )
    print(len(trials), len(predictions), db.stamp("forecasts", "predictions.sha256"))


def compare(cases):
    stats = []
    for m in MODELS:
        paired = [dict(r, v6=r["seasonal"], model=r[m]) for r in cases]
        s = summarize(cases, m)
        stats.append(dict(model=m, **s, **intervals(paired, "model")))
    checks = []
    for dim in ("year", "sic", "cycle"):
        for v in sorted({r[dim] for r in cases}):
            part = [r for r in cases if r[dim] == v]
            checks.append(
                dict(
                    dimension=dim,
                    value=v,
                    n=len(part),
                    **{m: sum(r[m] == r["actual"] for r in part) for m in MODELS},
                )
            )
    a, b = stats[:2]
    limits = {
        "gain": 100 * (a["hits"] - b["hits"]) >= 3 * len(cases),
        "issuer": a.get("cik_gain_low", 0) > 0,
        "other": all(a["hits"] > r["hits"] for r in stats[2:]),
        "reversals": a["reversals"] <= b["reversals"],
    }
    for dim in ("sic", "year"):
        cells = [r for r in checks if r["dimension"] == dim and r["n"] >= 30]
        limits[dim] = bool(cells) and all(
            100 * (r["first_quarter"] - r["seasonal"]) >= -5 * r["n"] for r in cells
        )
    for field in ("balanced_accuracy", "macro_f1"):
        limits[field] = a[field] is not None and b[field] is not None and a[field] >= b[field] - 0.01
    limits["all_pass"] = all(limits.values())
    return {"metrics": stats, "groups": checks, "limits": [limits]}


def observe(phase, fresh):
    db.ready(phase)
    calls = [r for r in db.entries("predictions.csv") if r["phase"] == phase]
    wanted = required(calls, False)
    filename = phase + "-actual.jsonl.gz"
    if fresh:
        capture(wanted, filename)
    evidence = load(filename, wanted)
    before = {r["accession"] for r in read(HERE / "inputs.jsonl.gz") if r["accession"]}
    assert not any(acc in before for _, acc in evidence.values())
    grades, cases = [], []
    for r in calls:
        d = direction(r, int(r["year"]), 3, evidence)
        if "reason" in d:
            grades.append(dict(r, actual="", **d))
        else:
            cases.append(dict(r, actual=d.pop("label"), **d))
            grades.append(cases[-1])
    tables = dict(grades=grades, **compare(cases))
    files = ["predictions.sha256", "forecasts.utc", filename]
    for name, items in tables.items():
        files.append(f"{phase}-{name}.csv")
        db.write(files[-1], items)
    db.seal(phase + "-results.sha256", files)
    print(
        phase,
        len(calls),
        len(cases),
        {r["model"]: r["hits"] for r in tables["metrics"]},
        db.stamp(phase, phase + "-results.sha256"),
    )


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "replay"
    assert mode in ("lock", "predict", "early", "final", "replay", "archives")
    db.HERE, db.archives = HERE, archives
    if mode == "lock":
        lock()
    if mode in ("predict", "archives", "replay"):
        predict(mode != "replay")
    for p in PHASES:
        if mode in (p, "archives", "replay"):
            observe(p, mode != "replay")
