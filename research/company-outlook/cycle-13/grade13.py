"""Manual independent custodian handoff. No collection, publication or automatic monitoring."""

import argparse
import fcntl
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from change13 import INDICATORS, calculate
from files13 import RT, D, read, sha, verify
from observe13 import identity, instant, pair, require, start

CHECKS = (
    "identity",
    "first_original",
    "accession",
    "period",
    "consolidation",
    "comparatives",
    "scope",
    "events",
    "units",
    "original_statements",
)
STORE = RT / "f011-cycle13-observations"
INVERSE = {
    "up": "down",
    "down": "up",
    "flat": "flat",
    "other": "adverse",
    "adverse": "other",
    "": "",
}


def integrity():
    for name in ["protocol", "inputs", "train", "forward", "handoff"]:
        verify(name)
    times = [
        instant((D / (key + ".utc")).read_text().strip())
        for key in ("protocol", "inputs", "train", "forward", "handoff")
    ]
    require(
        times == sorted(set(times)) and times[-1] < instant("2027-01-01T00:00:00Z"),
        "Out of order locks",
    )


def fields(key):
    if key == "liquidity":
        return {"assets", "liabs", "prior.assets", "prior.liabs"}
    if key == "acceleration":
        return {"sales", "prev_sales", "prior.sales", "prior.prev_sales"}
    if key == "deterioration":
        return set().union(*(fields(x) for x in ("acceleration", "operating", "cash")))
    den = "ytd" if key in ("interest", "cash") else "sales"
    return {den, key, "prev_" + den, "prev_" + key}


def adjudicate(c, h, values, sources, raw, grader, now):
    review = json.loads(raw)
    require((review["cik"], review["horizon"]) == (c, h), "Wrong review")
    require(
        review["receipts"] == [x["receipt_sha256"] for x in sources], "Review of different files"
    )
    analyst = identity(review["reviewer"])
    judge = identity(grader)
    when = instant(review["reviewed_utc"])
    for s in sources:
        require(len({analyst, judge, identity(s["custodian"])}) == 3, "Roles overlap")
        require(instant(s["received_utc"]) <= when <= now, "Review timing")
    require(set(review["decisions"]) == set(INDICATORS), "Partial review")
    result = calculate(values)
    accepted = {}
    for key, d in review["decisions"].items():
        require(
            isinstance(d["note"], str) and len(d["note"].strip()) >= 12,
            "Missing original evidence or disposition",
        )
        if d["status"] in ("unavailable", "unresolved", "incompatible"):
            continue
        require(
            d["status"] == "verified" and all(d["checks"][x] is True for x in CHECKS),
            "Unverified evidence",
        )
        label, delta, problem, _ = result[key]
        require(label and not problem, "Unsupported change")
        for field in fields(key):
            val = values[int(field.startswith("prior."))][field.removeprefix("prior.")]
            x = d["amounts"][field]
            require(
                isinstance(x, str) and Decimal(x).is_finite() and Decimal(x) == Decimal(val),
                "Independent transcription disagrees",
            )
        accepted[key] = {"actual": label, "change": delta}
    if "deterioration" in accepted:
        require(
            all(k in accepted for k in ("acceleration", "operating", "cash")), "Unsupported warning"
        )
    return accepted


def publish(folder, c, h, grader):
    now = datetime.now(UTC)
    start(h, now)
    integrity()
    values, sources = pair(folder, c, h, now)
    raw = (folder / h / "review.json").read_bytes()
    accepted = adjudicate(c, h, values, sources, raw, grader, now)
    # Read calls only after validating the independent observations.
    book = {r["indicator"]: r for r in read("forward.csv") if r["cik"] == c and h == r["horizon"]}
    require(set(book) == set(INDICATORS), "Changed roster")
    rows = []
    for key, x in accepted.items():
        forecasts = {k: book[key][k] for k in ("call", "season", "flat", "mode", "combined")}
        forecasts["exploratory_reverse"] = INVERSE[forecasts["season"]]
        hits = {k: (int(t == x["actual"]) if t else None) for k, t in forecasts.items()}
        rows.append(dict(indicator=key, **x, forecasts=forecasts, hits=hits))
    out = dict(
        cik=c,
        horizon=h,
        grader=identity(grader),
        utc=now.isoformat(),
        review=json.loads(raw),
        review_sha256=sha(raw),
        sources=sources,
        values=values,
        rows=rows,
    )
    path = STORE / h / c
    path.mkdir(exist_ok=True, parents=True)
    with (path / ".lock").open("a") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        append_event(path, out)


def append_event(path, out):
    # One complete immutable event, including unresolved review notes. No replacement of earlier grades.
    c, h, sources, values, rows = [out[k] for k in ("cik", "horizon", "sources", "values", "rows")]
    prior = {}
    for file in sorted(path.glob("*.json")):
        body = file.read_bytes()
        require(file.stem == sha(body), "Changed grade")
        event = json.loads(body)
        require((event["cik"], event["horizon"]) == (c, h), "Misplaced grade")
        if event["rows"]:
            require(
                event["sources"] == sources and event["values"] == values, "Prior evidence mismatch"
            )
        for r in event["rows"]:
            require(r["indicator"] not in prior, "Duplicate adjudication")
            prior[r["indicator"]] = r
    for r in rows:
        require(prior.get(r["indicator"], r) == r, "Prior grade conflict")
    out["rows"] = [r for r in rows if r["indicator"] not in prior]
    require(not prior or out["rows"], "No additional grade")
    data = json.dumps(out, ensure_ascii=False, sort_keys=True, indent=2).encode()
    with (path / (sha(data) + ".json")).open("xb") as f:
        f.write(data)
    print(c, h, len(out["rows"]), "new verified observations", sha(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("horizon", choices=("q1", "fy"))
    parser.add_argument("cik")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--grader", required=True)
    args = parser.parse_args()
    publish(args.folder, args.cik, args.horizon, args.grader)
