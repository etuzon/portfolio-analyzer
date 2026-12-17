"""Package a dated offline report. This command does no grading or retrieval."""
import argparse
import csv
from datetime import date
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
PRIOR = STUDY.parent / "cycle-9" / "report"
BASES = ("third", "v6", "nine", "growth", "margin", "both", "persistence", "neutral")
TESTS = ("accel", "net", "operating", "cash", "debt", "stability", "industry", "scope", "abstain")
LABELS = ("positive", "neutral", "negative")
# The old viewer retained the issuer-level control, reporting and sales flags,
# exact forecasts, benchmark values and all 271 pending cases.
PRIOR_HASH = "da57790d5e740e6f45667c95c6bdddcf1f6af1fad65ada1d23a26a250c96d555"


def legacy():
    raw = (PRIOR / "index.html").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PRIOR_HASH
    data = json.loads(raw.decode().split('<script id="data" type="application/json">')[1].split("</script>")[0])
    assert sum(map(len, data["panels"].values())) == 271
    return {key: data[key] for key in ("panels", "issuers")}


def sources(items):
    for link in items.values():
        if link:
            url = urlsplit(link)
            assert url.scheme == "https" and url.netloc == "www.sec.gov" and url.path.startswith("/Archives/")


def guidance():
    with (STUDY / "finance" / "guidance-cases.csv").open() as fp:
        rows = list(csv.DictReader(fp))
    items = []
    for r in rows:
        if not r["donor_m"]:
            continue
        item = {k:r[k] for k in ("cycle", "symbol", "original", "announced", "report", "deduct")}
        for k in ("issue", "result", "end", "filed"):
            item[k] = date.fromisoformat(r[k]).strftime("%d/%m/%Y")
        for k in ("actual_m", "raw_m", "issuer_m", "donor_m", "raw_ape", "issuer_ape", "donor_ape"):
            item[k] = float(r[k])
        sources({k:item[k] for k in ("original", "announced", "report", "deduct")})
        items.append(item)
    with (STUDY / "finance" / "guidance-summary.csv").open() as fp:
        for row in csv.DictReader(fp):
            method = row["model"]
            if row["subset"] != "donors_available" or method not in ("raw", "issuer", "donor"):
                continue
            group = [i for i in items if i["cycle"] == row["cycle"]]
            assert len(group)==int(row["n"])
            mean = sum(i[method+"_ape"] for i in group)/len(group)
            assert math.isclose(mean,float(row["mape"]),abs_tol=1e-12)
    return items


def review_data():
    # Keep comparisons made after the lock separate from forecast inputs.
    review = {}
    for folder in ("", "international", "extension"):
        with (STUDY / "recruit" / folder / "roster.csv").open() as fp:
            for r in csv.DictReader(fp):
                assert r["cik"] not in review
                review[r["cik"]] = dict(ratio=float(r["size_ratio"]),
                  history=int(r["historical_members"]), comparisons=[])
    with (STUDY / "recruit" / "comparatives.csv").open() as fp:
        for r in csv.DictReader(fp):
            if r["sales_check"]==r["income_check"]=="equal":
                continue
            sources({k:r[k] for k in ("original_link", "comparison_link")})
            review[r["target"]]["comparisons"].append({k:r[k] for k in (
                "cik","part","original_link","comparison_link","original_sales",
                "comparative_sales","original_income","comparative_income","sales_check","income_check")})
    assert len(review) == 77
    assert sum(bool(r["comparisons"]) for r in review.values()) == 22
    return review


def gaps():
    result = {}
    for phase in ("early", "final", "known"):
        with (STUDY / (phase+"-grades.csv")).open() as fp:
            for r in csv.DictReader(fp):
                if not r["actual"]:
                    missing = [x.split() for x in r["missing"].split("|")]
                    assert all(len(x)==2 for x in missing)
                    result["-".join([r["sample"],r["year"],r["cik"]])] = missing
    return result


def load():
    data = json.loads((STUDY / "data.json").read_text())
    seen, samples = set(), {}
    omitted = gaps()
    notes = review_data()
    for r in data["rows"]:
        name = r["sample"]
        key = name, str(r["year"]), r["cik"]
        assert key not in seen, key
        seen.add(key)
        samples.setdefault(name, []).append(r)
        assert r["cik"] not in r["peers"] and len(set(r["peers"])) == len(r["peers"]) >= 2
        assert all(re.fullmatch(r"\d{10}", i) for i in [r["cik"], *r["peers"]])
        assert re.fullmatch(r"\d{4}", r["sic"])
        assert all(v is None or math.isfinite(v) for v in r["inputs"].values())
        assert all(v in (*LABELS, None) for v in r["calls"].values())
        assert r["actual"] in (*LABELS, None)
        if name.startswith("forward"):
            assert r["actual"] is None
            assert bool(notes[r["cik"]]["comparisons"]) == ("comparative" in r["flags"])
        else:
            assert ("-".join(key) in omitted) == (r["actual"] is None)
        sources(r["links"])
        for member in r.get("peerLinks", []):
            sources(member)
    for c in data["contrasts"]:
        model, ref = c["model"], c["reference"]
        paired = [r for r in samples[c["sample"]] if r["actual"] and r["calls"].get(model)
                  and r["calls"].get(ref)]
        assert len(paired) == c["n"]
        if paired:
            gain = sum((r["actual"] == r["calls"][model]) - (r["actual"] == r["calls"][ref])
                       for r in paired) / len(paired)
            assert math.isclose(gain, c["gain"], abs_tol=1e-12)
            for key in ("issuer", "linked", "sic", "year"):
                lo, hi = c.get(key + "_low"), c.get(key + "_high")
                if lo is not None or hi is not None:
                    assert -1 <= lo <= hi <= 1
    assert all(row["n"] > 0 for row in data["power"])
    return {**legacy(), **data, "tests": TESTS, "bases": BASES, "guidance": guidance(), "review":notes,"gaps":omitted}


def build(data):
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    source = (HERE / "template.html").read_text()
    script = "\n".join((HERE / p).read_text() for p in ("viewer.js", "pending.js", "evidence.js", "bind.js"))
    for key, body in (("CSS", (HERE / "style.css").read_text()), ("SCRIPT", script),
                      ("DATA", payload.replace("<", r"\u003c"))):
        token = "@@" + key + "@@"
        assert source.count(token) == 1
        source = source.replace(token, body)
    return source.encode()


def generate(check=False):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    target = HERE / "index.html"
    source = build(load())
    if check:
        assert target.read_bytes() == source, "Rebuild the report from source"
    else:
        target.write_bytes(source)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--check", action="store_true")
    generate(cli.parse_args().check)
