"""Replay dated quarterly comparisons offline. Neither archives nor results are portfolio data."""

from argparse import ArgumentParser
from collections import Counter
from datetime import datetime
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from disclosures import PRELIMINARY, extract, period
from sources import CHECK, CIKS, END, LAST, ROOT, archive, day, read, save
from supplements import issuer
import compare
import predict
import sensitivity

INPUT = ROOT / "inputs"


def receipt(name):
    stamp, digest, file = (ROOT / (name + ".utc")).read_text().rstrip().split("  ")
    assert file == ("protocol" if name == "method" else name) + ".sha256"
    assert sha256((ROOT / file).read_bytes()).hexdigest() == digest
    predict.check(file)
    return datetime.fromisoformat(stamp)


def table(name, rows, freeze):
    path = ROOT / (name + ".csv")
    with TemporaryDirectory() as tmp:
        temp = Path(tmp) / path.name
        save(temp, list(rows))
        if freeze:
            with path.open("xb") as output:
                output.write(temp.read_bytes())
        assert temp.read_bytes() == path.read_bytes(), path.name
    return path.name


def verify_sources():
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "inputs"
        out.mkdir()
        archive(out)
        save(out / "releases.csv", extract(out))
        save(out / "investor-relations.csv", list(issuer()))
        for path in out.glob("*.csv"):
            assert path.read_bytes() == (INPUT / path.name).read_bytes(), path.name
        table("settlements", extract(out, settlement=True), False)
    print("Reproduced submission inventories, exhibits, inline amounts and issuer revisions.")


def opening(freeze):
    method = receipt("method")
    if not freeze:
        receipt("predictions")
    for r in read(INPUT / "facts.csv"):
        assert r["filed"] <= LAST
    calls = predict.predict()
    assert Counter(c["phase"] for c in calls) == {"early": 24, "final": 24}
    table("predictions", calls, freeze)
    if freeze:
        files = ["protocol.sha256", "method.utc", "sources.py", "disclosures.py", "supplements.py",
                 "scope.md", "study.py", "predictions.csv", "../../graded-cases.csv"]
        files.extend(f"../../cycle-{n}/events/cases.csv" for n in range(2, 7))
        files.extend(sorted("inputs/" + p.name for p in INPUT.glob("*.csv")))
        predict.seal("predictions.sha256", files)
    stamp = receipt("predictions")
    for name, fields in (("sources", ["utc"]), ("originals", ["utc"]), ("exhibits", ["utc", "cover_utc"]),
                         ("investor-relations", ["utc"])):
        for r in read(INPUT / f"{name}.csv"):
            assert all(method < datetime.fromisoformat(r[k]) < stamp for k in fields)
    for n in range(2, 7):
        assert set(CIKS).isdisjoint(r["symbol"] for r in read(ROOT.parents[1] / f"cycle-{n}/events/cases.csv"))


def closing(freeze, sources):
    """Extend evidence by only the three next periodic filings. Keep calls unchanged."""
    if freeze or sources:
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "inputs"
            out.mkdir()
            archive(out, complete=True)
            last = {
                r["accession"]
                for r in read(out / "periodic.csv")
                if r["event"] <= LAST < r["filed"]
            }
            assert len(last) == 3
            for name in ("facts", "periodic", "inline", "originals"):
                field = "accession" if name in ("originals", "periodic") else "accn"
                rows = [r for r in read(out / f"{name}.csv") if r[field] in last]
                assert {r[field] for r in rows} == last
                table("closing-" + name, rows, freeze)
    if freeze:
        table("settlements", extract(INPUT, settlement=True), True)
    inventory = {r["accession"]: r for r in read(INPUT / "filings.csv")}
    releases = read(INPUT / "releases.csv") + read(ROOT / "settlements.csv")
    assert set(inventory) == PRELIMINARY | {r["accession"] for r in releases}
    parts = ["closing-" + name + ".csv" for name in ("facts", "periodic", "inline", "originals")]
    audit = []
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "inputs"
        out.mkdir()
        for name in ("facts", "periodic"):
            complete = read(INPUT / f"{name}.csv") + read(ROOT / f"closing-{name}.csv")
            save(out / f"{name}.csv", complete)
        with patch.object(predict, "ROOT", out.parent):
            for symbol, cik in CIKS.items():
                reports = predict.quarters(symbol, "2026-05-01")
                previous = None
                for r in (r for r in releases if r["symbol"] == symbol):
                    stamp = r["released"]
                    filing = inventory[r["accession"]]
                    assert filing["cik"] == r["cik"] == f"{cik:010d}"
                    assert filing["event"] <= stamp == filing["filed"] <= END
                    (cur,) = (q for q in reports if q["end"] == r["quarter_end"])
                    (old,) = (q for q in reports if q["end"] == r["prior_end"])
                    assert 0 < compare.days(stamp, cur["end"]) <= 75 and stamp <= cur["filed"] <= CHECK
                    assert 350 <= compare.days(cur["end"], old["end"]) <= 380 and old["filed"] < stamp
                    assert (cur["usd"], old["usd"]) == (int(r["sales_usd"]), int(r["prior_usd"])), (symbol, stamp)
                    assert not previous or compare.days(cur["start"], previous) == 1
                    previous = cur["end"]
                    audit.append(dict(symbol=symbol, released=stamp, accession=r["accession"], **cur,
                                      prior_report=old["report"], prior_deduct_9m=old["deduct_9m"],
                                      prior_end=old["end"], prior_usd=old["usd"], prior_days=predict.span(old),
                                      gap_usd=cur["usd"] - int(r["sales_usd"]),
                                      cover_lead=compare.days(stamp, filing["event"])))
    assert len(audit) == 51
    return audit, parts


def summarize(cases):
    for phase in ("early", "final"):
        panel = [r for r in cases if r["phase"] == phase]
        groups = {"all": panel}
        for symbol in CIKS:
            groups[symbol] = [r for r in panel if r["symbol"] == symbol]
            groups["without " + symbol] = [r for r in panel if r["symbol"] != symbol]
        for year in sorted({r["issued"][:4] for r in panel}):
            groups[year] = [r for r in panel if r["issued"].startswith(year)]
        for direction in compare.DIRECTIONS:
            groups[direction] = [r for r in panel if r["actual_direction"] == direction]
        for group, rows in groups.items():
            for model in compare.METHODS:
                if rows and (phase == "final" or model != "adjusted"):
                    yield compare.summarize(phase, group, rows, model)


def overlap(cases):
    for n in range(2, 7):
        assert set(CIKS).isdisjoint(r["symbol"] for r in read(ROOT.parents[1] / f"cycle-{n}/events/cases.csv"))
    periodic = read(INPUT / "periodic.csv") + read(ROOT / "closing-periodic.csv")
    annual = {r["accession"]: ["potential_cycle_1_10K"] for r in periodic if r["form"] == "10-K"}
    with patch.object(sensitivity, "earlier_studies", lambda: annual):
        return list(sensitivity.exposure(cases))


def diagnostics(cases, exposure):
    used = {r["result"] for r in exposure if r["previously_seen_in"]}
    final = [r for r in cases if r["phase"] == "final"]
    periods = {r["accession"]: r["report"] for r in read(ROOT / "reconciliation.csv")}
    strata = {"all": final,
              "without 10-K results": [c for c in final if periods[c["release"]] not in used],
              "without rounded terminal news": [c for c in final if c["accession"] != "0000827054-25-000182"],
              "no terminal releases": [c for c in final if c["announced"] <= LAST]}
    for row in final:
        strata["omit " + row["accession"]] = [c for c in final if c != row]
    for dim in ("symbol", "year"):
        def key(r, group=dim):
            return r["symbol"] if group == "symbol" else r["issued"][:4]
        labels = sorted({key(r) for r in final})
        for draw in product(labels, repeat=len(labels)):
            strata["draw " + " ".join(draw)] = [c for k in draw for c in final if key(c) == k]
    return list(sensitivity.effects(strata))


def updates(calls, cases):
    other = read(INPUT / "updates.csv") + [r for r in read(INPUT / "filings.csv") if r["accession"] in PRELIMINARY]
    meta = {r["accession"]: r for r in other}
    reviewed = read(INPUT / "review.csv")
    assert len(meta) == len(reviewed) == len(set(r["accession"] for r in reviewed)) == 12
    for r in reviewed:
        d = meta[r["accession"]]
        name, stamp = d["symbol"], d["filed"]
        group = [c for c in cases if c["symbol"] == name and c["issued"] < stamp < c["announced"]]
        if not group:
            assert r["status"] == "outside_window" and stamp > max(c["announced"] for c in cases if c["symbol"] == name)
            continue
        (case,) = group
        assert (d["accession"] in PRELIMINARY) == (r["status"] == "preliminary")
        yield dict(symbol=name, issued=case["issued"], end=case["end"], filed=stamp, **r,
                   days_to_end=compare.days(case["end"], stamp),
                   days_to_result=compare.days(case["announced"], stamp), source=d["cover"])


def news(calls, cases):
    seen = set()
    for r in read(INPUT / "news.csv"):
        (case,) = (c for c in cases if c["accession"] == r["accession"])
        (call,) = (c for c in calls if c["accession"] == r["accession"])
        date = r["publication"][:10]
        assert case["issued"] <= date < case["announced"] and case["accession"] not in seen
        assert r["symbol"] == call["symbol"] and all(float(call[k]) == float(r[k]) for k in ("low_m", "high_m"))
        seen.add(case["accession"])
        estimate, actual, mid = map(float, (r["reported_expectation_m"], case["actual_m"], call["raw_m"]))
        yield dict(symbol=case["symbol"], accession=case["accession"], issued=case["issued"],
                   end=case["end"], date=date, days_to_end=compare.days(case["end"], date),
                   actual_m=actual, midpoint_m=mid, quoted_m=estimate,
                   quoted_minus_midpoint_pct=100 * (estimate - mid) / mid,
                   midpoint_ape_pct=abs(case["raw_error_pct"]), quoted_ape_pct=100 * abs(estimate - actual) / actual)


def revisions(calls, cases):
    for r in read(INPUT / "investor-relations.csv"):
        (case,) = (c for c in cases if (c["symbol"], c["issued"], c["end"]) == (r["symbol"], r["issued"], r["target"]))
        (call,) = (c for c in calls if c["accession"] == case["accession"])
        stamp = r["date"]
        assert case["issued"] < stamp < case["end"] < case["announced"]
        actual, raw = case["actual_m"], float(call["raw_m"])
        if r["kind"] == "range":
            updated = (float(r["low_m"]) + float(r["high_m"])) / 2
        else:
            assert r["kind"] == "near_low" and float(r["reference_m"]) == float(call["low_m"])
            updated = float(r["reference_m"])
        change = 100 * (updated - raw) / raw
        gap = 100 * abs(updated - actual) / actual
        yield dict(symbol=r["symbol"], issued=r["issued"], accession=case["accession"], revision=stamp,
                   end=case["end"], release=case["announced"], days_to_end=compare.days(case["end"], stamp),
                   days_to_release=compare.days(case["announced"], stamp), scenario_only=r["kind"] != "range",
                   initial_m=raw, updated_or_scenario_m=updated, actual_m=actual, change_pct=change,
                   over_1pct=abs(change) > 1, initial_ape_pct=abs(case["raw_error_pct"]), new_ape_pct=gap,
                   gain_pp=abs(case["raw_error_pct"]) - gap)


def run(stage, sources):
    if not __debug__:
        raise RuntimeError("Enable Python assertions.")
    opening(stage == "predict")
    if stage == "predict":
        print("Sealed 48 rolling forecasts.")
        return
    fresh = stage == "settle"
    if not fresh:
        assert receipt("results") > receipt("predictions")
    if sources:
        verify_sources()
    audit, parts = closing(fresh, sources)
    calls = read(ROOT / "predictions.csv")
    with patch.object(compare, "period", period):
        cases = compare.grade(calls, audit)
    summary = list(summarize(cases))
    limits = compare.decide(summary)
    files = ["predictions.sha256", "predictions.utc", "settlements.csv", *parts]
    for name, rows in (("reconciliation", audit), ("cases", cases), ("summary", summary),
                       ("limits", limits), ("updates", updates(calls, cases)), ("news", news(calls, cases)),
                       ("revisions", revisions(calls, cases))):
        files.append(table(name, rows, fresh))
    exposure = overlap(cases)
    files.append(table("overlap", exposure, fresh))
    files.append(table("sensitivity", diagnostics(cases, exposure), fresh))
    if fresh:
        predict.seal("results.sha256", files)
    assert receipt("results") > receipt("predictions")
    print("Reproduced 48 quarterly forecasts.", limits)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--stage", choices=("predict", "settle", "replay"), default="replay")
    parser.add_argument("--sources", action="store_true")
    args = parser.parse_args()
    run(args.stage, args.sources)
