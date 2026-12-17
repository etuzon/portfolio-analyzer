"""Reproduce the quarter-by-quarter forecast exercise without any application state."""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from disclosures import extract
from sources import (CACHE, CHECK, CIKS, END, LAST, PRELIMINARY, ROOT, collect, day,
                     exhibits, originals_and_facts, read, save)
# Previous quarter helpers import the current study's sources and issuer set.
import compare
import sensitivity
from predict import check, forecast, quarters, seal, span

INPUT = ROOT / "inputs"
SPLIT = "2024-07-01"


def digest_receipt(name):
    time, digest, file = (ROOT / (name + ".utc")).read_text().rstrip().split("  ")
    assert file == ("protocol" if name == "method" else name) + ".sha256"
    assert sha256((ROOT / file).read_bytes()).hexdigest() == digest
    check(file)
    return datetime.fromisoformat(time)


def verify_sources():
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "inputs"
        out.mkdir()
        collect(CACHE, out)
        exhibits(CACHE, out)
        originals_and_facts(CACHE, out)
        save(out / "releases.csv", extract(out))
        for path in out.glob("*.csv"):
            assert path.read_bytes() == (INPUT / path.name).read_bytes(), path.name
        path = out / "settlements.csv"
        save(path, extract(out, settlement=True))
        assert path.read_bytes() == (ROOT / path.name).read_bytes()
    print("Reconciled submission inventories, 8-K exhibits, inline facts and all 51 releases.")


def reproduce(name, data, freeze):
    expected = ROOT / (name + ".csv")
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / expected.name
        save(path, data)
        if freeze:
            with expected.open("xb") as out:
                out.write(path.read_bytes())
        assert expected.read_bytes() == path.read_bytes(), expected.name
    return expected.name


def as_of(freeze):
    """Change only the start of the final period in the earlier forecast rule."""
    released = read(INPUT / "releases.csv")
    assert len(released) == len({r["accession"] for r in released}) == 48
    calls = []
    for symbol in CIKS:
        history = []
        for r in released:
            if r["symbol"] != symbol:
                continue
            assert "2022-07-01" <= r["released"] <= LAST
            history.append(r)
            c = forecast(history)
            if r["released"] < SPLIT:
                c.update(phase="early", median_ratio=None, adjusted_m=None)
            else:
                assert c["phase"] == "final" and len(c["past_results"].split()) == 4
            calls.append(c)
        assert len(history) == 16
    assert Counter(c["phase"] for c in calls) == {"early": 24, "final": 24}
    file = reproduce("predictions", calls, freeze)
    if freeze:
        inputs = sorted("inputs/" + p.name for p in INPUT.glob("*.csv"))
        seal("predictions.sha256", ["method.utc", "protocol.sha256", "sources.py", "disclosures.py",
                                     "study.py", "../../cycle-5/events/revisions.py", file, *inputs])


def calendar_quarter(symbol, end):
    assert symbol in CIKS
    return f"{end[:4]}Q{day(end).month // 3}"


def reconcile():
    """Require equality to both current and prior quarter in the contemporaneous US GAAP filings."""
    releases = read(INPUT / "releases.csv") + read(ROOT / "settlements.csv")
    inventory = {r["accession"]: r for r in read(INPUT / "filings.csv")}
    assert set(inventory) == {PRELIMINARY} | {r["accession"] for r in releases}
    audit = []
    for symbol, cik in CIKS.items():
        quarterly = quarters(symbol, "2026-11-01")
        previous = None
        for r in (r for r in releases if r["symbol"] == symbol):
            filing = inventory[r["accession"]]
            stamp = r["released"]
            assert filing["cik"] == r["cik"] == f"{cik:010d}"
            assert filing["event"] <= stamp == filing["filed"] <= END
            (cur,) = (q for q in quarterly if q["end"] == r["quarter_end"])
            (old,) = (q for q in quarterly if q["end"] == r["prior_end"])
            assert 0 < compare.days(stamp, cur["end"]) <= 75 and stamp <= cur["filed"] <= CHECK
            assert 350 <= compare.days(cur["end"], old["end"]) <= 380 and old["filed"] < stamp
            assert (cur["usd"], old["usd"]) == (int(r["sales_usd"]), int(r["prior_usd"]))
            assert not previous or compare.days(cur["start"], previous) == 1
            previous = cur["end"]
            audit.append(dict(symbol=symbol, released=stamp, accession=r["accession"], **cur,
                              prior_report=old["report"], prior_deduct_9m=old["deduct_9m"],
                              prior_end=old["end"], prior_usd=old["usd"], prior_days=span(old),
                              gap_usd=cur["usd"] - int(r["sales_usd"]),
                              cover_lead=compare.days(stamp, filing["event"])))
    assert len(audit) == 51
    return audit


def metrics(cases):
    for phase in ("early", "final"):
        rows = [r for r in cases if r["phase"] == phase]
        groups = {"all": rows}
        for symbol in CIKS:
            groups[symbol] = [r for r in rows if r["symbol"] == symbol]
            groups["without " + symbol] = [r for r in rows if r["symbol"] != symbol]
        for year in sorted({r["issued"][:4] for r in rows}):
            groups[year] = [r for r in rows if r["issued"].startswith(year)]
        for quarter in range(1, 5):
            groups[f"Q{quarter}"] = [r for r in rows if day(r["end"]).month == quarter * 3]
        for group, subset in groups.items():
            for model in compare.METHODS:
                if phase == "final" or model != "adjusted":
                    yield compare.summarize(phase, group, subset, model)


def exposure():
    known = defaultdict(list)
    names = {f"{cik:010d}" for cik in CIKS.values()}
    assert not names.intersection((ROOT.parents[1] / "cycle-2/excluded-ciks.txt").read_text().split())
    for n in range(2, 6):
        directory = ROOT.parents[1] / f"cycle-{n}"
        assert not names.intersection(r["cik"].zfill(10) for r in read(directory / "events/inputs/filings.csv"))
        for path in sorted(directory.glob("*.jsonl.gz")):
            with gzip.open(path, "rt") as f:
                for line in f:
                    if not any(k in line for k in names):
                        continue
                    r = json.loads(line)
                    if r["cik"] in names and r.get("accession"):
                        known[r["accession"]].append(f"{directory.name}/{path.name}")
    return known


def disclosures(calls, cases):
    updates = read(INPUT / "updates.csv")
    extra = [r for r in read(INPUT / "filings.csv") if r["accession"] == PRELIMINARY]
    inventory = {r["accession"]: r for r in updates + extra}
    reviewed = read(INPUT / "review.csv")
    assert len(inventory) == len(reviewed) == len({r["accession"] for r in reviewed}) == 19
    for r in reviewed:
        d = inventory[r["accession"]]
        assert "7.01" in d["items"].split(",") or d["accession"] == PRELIMINARY
        (case,) = (c for c in cases if c["symbol"] == d["symbol"] and c["issued"] < d["filed"] < c["announced"])
        (call,) = (c for c in calls if c["accession"] == case["accession"])
        assert r["status"] in {"other", "qualitative", "anticipated", "correction", "unchanged"}
        if r["status"] == "unchanged":
            assert (d["symbol"], case["end"]) == ("META", "2022-12-31")
            assert (float(call["low_m"]), float(call["high_m"])) == (30000, 32500)
        yield dict(symbol=d["symbol"], issued=case["issued"], end=case["end"], filed=d["filed"],
                   days_to_end=compare.days(case["end"], d["filed"]),
                   days_to_result=compare.days(case["announced"], d["filed"]),
                   **r, replacement=False, source=d["cover"])


def articles(calls, cases):
    seen = set()
    for news in read(INPUT / "news.csv"):
        (result,) = (r for r in cases if r["symbol"] == news["symbol"] and r["end"] == news["target_end"])
        (call,) = (r for r in calls if r["accession"] == result["accession"])
        stamp = news["publication"][:10]
        assert call["issued"] <= stamp < result["announced"] and call["accession"] not in seen
        seen.add(call["accession"])
        nominal = float(call["raw_m"])
        observed = result["actual_m"]
        delta = gap = quoted = None
        if news["low_m"]:
            assert news["accession"] == call["accession"]
            assert all(float(news[k]) == float(call[k]) for k in ("low_m", "high_m"))
            quoted = float(news["reported_expectation_m"])
            delta = 100 * (quoted - nominal) / nominal
            gap = 100 * abs(quoted - observed) / observed
        else:
            assert news["accession"] == PRELIMINARY
        yield dict(symbol=call["symbol"], issued=call["issued"], article_date=stamp,
                   accession=news["accession"], days_to_end=compare.days(result["end"], stamp),
                   actual_m=observed, midpoint_m=nominal, quoted_m=quoted, quoted_minus_midpoint_pct=delta,
                   midpoint_ape_pct=abs(result["raw_error_pct"]), quoted_ape_pct=gap)


def run(stage, sources=False):
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    method = digest_receipt("method")
    if stage != "predict":
        digest_receipt("predictions")
    as_of(stage == "predict")
    locked = digest_receipt("predictions")
    for name, fields in (("sources", ["utc"]), ("originals", ["utc"]), ("exhibits", ["utc", "cover_utc"])):
        for r in read(INPUT / f"{name}.csv"):
            assert all(method < datetime.fromisoformat(r[k]) < locked for k in fields)
    if stage == "predict":
        print("Locked 48 forecasts.")
        return
    freeze = stage == "settle"
    if freeze:
        reproduce("settlements", extract(INPUT, settlement=True), True)
    else:
        assert locked < digest_receipt("results")
    calls = read(ROOT / "predictions.csv")
    audit = reconcile()
    with patch.object(compare, "period", calendar_quarter):
        cases = compare.grade(calls, audit)
    summary = list(metrics(cases))
    limits = compare.decide(summary)
    files = ["predictions.utc", "predictions.sha256", "settlements.csv"]
    for name, rows in (("reconciliation", audit), ("cases", cases), ("summary", summary),
                       ("limits", limits), ("updates", list(disclosures(calls, cases))),
                       ("news", list(articles(calls, cases)))):
        files.append(reproduce(name, rows, freeze))
    with patch.object(sensitivity, "earlier_studies", exposure):
        overlap = list(sensitivity.exposure(cases))
    files.append(reproduce("overlap", overlap, freeze))
    samples = sensitivity.diagnostics(cases, overlap)
    files.append(reproduce("sensitivity", samples, freeze))
    if freeze:
        seal("results.sha256", files)
    assert locked < digest_receipt("results")
    if sources:
        verify_sources()
    print("Reproduced 48 quarterly sales forecasts and comparisons.", limits)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("predict", "settle", "replay"), default="replay")
    parser.add_argument("--sources", action="store_true")
    args = parser.parse_args()
    run(args.stage, args.sources)
