"""Build the 13 December 2026 snapshot from local, frozen public evidence."""
import argparse
import csv
import hashlib
import io
import json
from datetime import date
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
METHODS = ("v6", "third", "growth", "margin", "both", "nine", "persistence", "neutral")
DIRECTIONS = ("positive", "neutral", "negative")
DEADLINES = {"q1": "30/06/2027", "q2": "30/09/2027", "annual": "06/03/2028"}


def csv_rows(path):
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf8"))))


def rows(cycle, filename):
    base = STUDY.parent / f"cycle-{cycle}"
    seal = {2: "forward", 3: "prospective"}.get(cycle, "checksums")
    if filename.startswith("events/forward/"):
        base /= "events/forward"
        filename = filename.removeprefix("events/forward/")
        seal = "forecasts"
    checks = (base / f"{seal}.sha256").read_text().splitlines()
    digests = {Path(p): h for h, p in (s.split(maxsplit=1) for s in checks)}
    source = base / filename
    if hashlib.sha256(source.read_bytes()).hexdigest() != digests[Path(filename)]:
        raise ValueError(f"Changed input {source}")
    return csv_rows(source)


def indexed(records):
    result = {r["cik"]: r for r in records}
    assert len(records) == len(result)
    return result


def historical_counts():
    """Historical context only. Recheck each count from the paired targets."""
    cases = rows(8, "final-grades.csv")
    earlier = {(r["year"], r["cik"]): r for r in rows(7, "final-grades.csv")}
    assert len(cases) == len(earlier) == 850
    for r in cases:
        old = earlier[r["year"], r["cik"]]
        assert all(old[k] == r[k] for k in ("peers", "v6", "third", "nine", "persistence"))
        r.update(q1=r["actual"], q2=old["next"], fy=old["annual"])
    history = {}
    metrics = rows(8, "horizons.csv")
    contrasts = csv_rows(STUDY / "historical-paired.csv")
    previous = {(r["horizon"],r["sample"],r["reference"]): r
                for r in rows(8, "horizon-contrasts.csv") if r["phase"] == "final"}
    for sample in ("all", "matched"):
        for horizon in ("q1", "q2", "fy"):
            group = [
                r for r in cases if r[horizon]
                and (sample == "all" or all(r[k] for k in ("q1", "q2", "fy")))
            ]
            n = len(group)
            models, intervals = {}, {}

            def select(table):
                return (r for r in table if r["phase"] == "final"
                        and r["sample"] == sample and r["horizon"] == horizon)

            for r in select(metrics):
                m = r["model"]
                if m not in METHODS:
                    continue
                hits = sum(c[m] == c[horizon] for c in group)
                severe = sum({c[m], c[horizon]} == {"positive", "negative"} for c in group)
                assert int(r["n"]) == n and int(r["hits"]) == hits
                assert int(r["reversals"]) == severe and isclose(float(r["accuracy"]), hits/n)
                counts, recalls, f1 = {}, [], []
                for label in DIRECTIONS:
                    actual = sum(c[horizon] == label for c in group)
                    fp = sum(c[m] == label != c[horizon] for c in group)
                    fn = sum(c[horizon] == label != c[m] for c in group)
                    counts[label] = [actual, fp, fn]
                    assert counts[label] == [int(r[f"{label}_{k}"]) for k in ("actual", "fp", "fn")]
                    tp = actual - fn
                    recalls.append(tp / actual)
                    f1.append(2 * tp / (2 * tp + fp + fn))
                assert isclose(sum(recalls)/3, float(r["balanced_accuracy"]))
                assert isclose(sum(f1)/3, float(r["macro_f1"]))
                models[m] = dict(hits=hits, severe=severe, errors=counts,
                                 balanced=float(r["balanced_accuracy"]), f1=float(r["macro_f1"]))
            assert set(models) == set(METHODS)
            for r in contrasts:
                if r["sample"] != sample or r["horizon"] != horizon:
                    continue
                model, ref = r["model"], r["reference"]
                if model == "both":
                    saved = previous[horizon, sample, ref]
                    assert all(isclose(float(v),float(saved[k]),abs_tol=1e-12)
                               for k,v in r.items() if k not in ("sample","horizon","model","reference"))
                assert model != ref and int(r["n"]) == n
                gain = (models[model]["hits"] - models[ref]["hits"]) / n
                assert isclose(gain, float(r["gain"]), abs_tol=1e-12)
                interval = dict(gain=gain, won=int(r["corrected"]), lost=int(r["spoiled"]))
                assert interval["won"] == sum(c[model] == c[horizon] != c[ref] for c in group)
                assert interval["lost"] == sum(c[model] != c[horizon] == c[ref] for c in group)
                assert isclose((interval["won"] - interval["lost"])/n, gain, abs_tol=1e-12)
                for unit in ("cik", "sic", "year", "linked"):
                    count = int(r[unit if unit == "linked" else unit + "_clusters"])
                    field = unit if unit == "linked" else unit + "_gain"
                    lo, hi = (float(r[field + k]) for k in ("_low", "_high"))
                    assert -1 <= lo <= hi <= 1
                    interval[unit] = [count, lo, hi]
                intervals.setdefault(model, {})[ref] = interval
            for model in METHODS:
                assert set(intervals[model]) == {"third", "v6", "nine"} - {model}
            history[horizon + "-" + sample] = dict(n=n, models=models, intervals=intervals)
    return history


def guidance(cycle):
    calls = rows(cycle, "events/forward/forecasts.csv")
    sources = rows(cycle, "events/forward/inputs/exhibits.csv")
    threshold = indexed(rows(5, "quarterly-thresholds.csv"))
    result = []
    for r in calls:
        assert r["status"] == "pending"
        low, mid, high, adjusted = (float(r[k + "_m"]) for k in ("low", "raw", "high", "adjusted"))
        tie = (mid + adjusted) / 2
        assert (low + high) / 2 == mid and adjusted > high
        if cycle == 4:
            assert isclose(tie, float(threshold[r["cik"]]["tie_with_midpoint_m"]))
        else:
            assert isclose(tie, float(r["tie_m"]))
        start = r.get("target_start", r.get("start"))
        end = r.get("target_end", r.get("end"))
        source, = (s["url"] for s in sources if s["accession"] == r["accession"] and "991" in s["url"])
        assert source.startswith("https://www.sec.gov/Archives/edgar/data/")
        fmt = lambda d: date.fromisoformat(d).strftime("%d/%m/%Y") if d else ""
        result.append(dict(
            cik=r["cik"], symbol=r["symbol"], start=fmt(start), end=fmt(end), issued=fmt(r["issued"]),
            low=low, high=high, tie=tie, url=source,
            amounts={k: float(r[k + "_m"]) for k in ("raw", "adjusted", "growth", "last", "year")},
            directions={k: r[k + "_direction"] for k in ("raw", "adjusted", "growth", "last", "year", "always_up")},
        ))
    assert len(result) == 3
    return result


def load():
    history = historical_counts()
    panels = {"software": guidance(4), "holiday": guidance(6)}
    issuers = {}
    q3 = indexed([r for r in rows(8, "finance/sources.csv") if r["year"] == "2026"])
    alerts = indexed(rows(7, "finance/affected.csv"))
    for panel, cycle, source, size, count in (
        ("original", 2, "forward-predictions.csv", 95, 29),
        ("screened", 3, "prospective-predictions.csv", 50, 31),
    ):
        annual = indexed(rows(cycle, source))
        checks = [indexed(rows(c, f"shadow-{panel}.csv")) for c in (5, 6, 7)]
        original_q2 = indexed(rows(7, f"q2-{panel}.csv"))
        assert all(set(t) == set(annual) for t in checks) and len(annual) == size
        for cik, r in annual.items():
            cash, change, interim = [t[cik] for t in checks]
            assert all(t[k] == r[k] for t in (cash, change, interim)
                       for k in ("peers", "v6", "accession", "persistence", "neutral"))
            assert r["fiscal"] == "31/12/2025" and r["deadline"] == DEADLINES["annual"]
            assert cik not in issuers and set(r["peers"].split()) <= set(annual) - {cik}
            signed = dict(v6=r["v6"], persistence=r["persistence"], neutral=r["neutral"],
                          annualMargin=r["margin"], cash=r["cash"], repeatCash=cash["cash_persistence"],
                          repeatMargin=change["change_persistence"])
            if cycle == 3:
                signed["operating"] = r["operating"]
            else:
                for k in ("other_peers", "sales", "earnings", "leverage", "liquidity",
                          "change", "service", "sector", "cycle"):
                    signed[k] = r[k]
            assert all(not d or d in DIRECTIONS for d in signed.values())
            assert alerts[cik]["peers"] == r["peers"]
            issuers[cik] = dict(
                name=r["name"], peers=r["peers"].split(), sic=r["sic"], accession=r["accession"],
                filed=r["filed"], score=r["score"], annual=signed,
                control=alerts[cik]["control_or_reporting"].split(),
                q3=q3[cik]["url"] if cik in q3 else "",
            )
        for horizon, deadline in DEADLINES.items():
            calls = indexed(rows(8, f"{horizon}-{panel}.csv"))
            assert len(calls) == count and set(calls) == set(original_q2)
            assert set(calls) == {k for k, r in checks[2].items() if r["third"] and r["nine"]}
            for cik, r in calls.items():
                target = issuers[cik]
                assert r["by"] == deadline and r["status"] == "pending"
                assert r["panel"] == panel and r["peers"].split() == target["peers"]
                assert all(r[k] == original_q2[cik][k] == checks[2][cik][k]
                           for k in ("v6", "peers", "nine", "third", "persistence", "neutral"))
                ids = [cik, *target["peers"]]
                assert r["annual_accessions"].split() == [annual[k]["accession"] for k in ids]
                assert r["interim_accessions"].split() == [q3[k]["accession"] for k in ids]
                data = {k: r[k] for k in (*METHODS, "v6_score", "growth_score", "margin_score",
                                          "both_score", "third_growth", "third_margin")}
                assert all(data[k] in DIRECTIONS for k in METHODS)
                assert data == target.setdefault("quarter", data)
            panels[horizon + "-" + panel] = list(annual if horizon == "annual" else calls)
    verify_status(panels, issuers)
    sources = {}
    for r in csv_rows(STUDY / "finance/statements.csv") + csv_rows(STUDY / "finance/q2-statements.csv"):
        assert r["url"].startswith("https://www.sec.gov/Archives/edgar/data/")
        sources[r["cik"] + "-" + r["quarter_end"]] = r["url"]
    return dict(panels=panels, issuers=issuers, history=history, sources=sources)


def verify_status(panels, issuers):
    """This is a dated report. Never present changed evidence as still pending."""
    pending = csv_rows(STUDY / "status.csv")
    submissions = indexed(csv_rows(STUDY / "sec.csv"))
    assert len(submissions) == 149 and sum(bool(r["facts_sha256"]) for r in submissions.values()) == 95
    assert all(r["post_freeze"] == "0" for r in submissions.values())
    assert all(r["observed_utc"].startswith("2026-12-13T") for r in submissions.values())
    assert max(date.fromisoformat("-".join(reversed(r["latest_filed"].split("/"))))
               for r in submissions.values()) == date(2026, 12, 11)
    entries = {(r["horizon"], r["panel"], r["cik"]): r for r in pending}
    assert len(entries) == len(pending) == sum(map(len, panels.values())) == 271
    for key, panel in panels.items():
        horizon, name = key.split("-") if "-" in key else ("guidance", key)
        for row in panel:
            sales = horizon == "guidance"
            cik = row["cik"] if sales else row
            record = entries.pop((horizon, name, cik))
            assert cik in submissions and record["as_of"] == "13/12/2026"
            assert record["status"] == "pending" and not record["actual"]
            assert record["peers"].split() == ([] if sales else issuers[cik]["peers"])
            assert record["deadline"] == ("30/04/2027" if sales else DEADLINES[horizon])
            if sales:
                assert record["announce_by"] == "31/03/2027"
            else:
                target = issuers[cik]
                assert bool(int(record["quarterly_pair"])) == ("quarter" in target)
                target["latest"] = submissions[cik]["latest_filed"]
                if horizon == "annual":
                    assert target["control"] == record["control_or_reporting"].split()
                    target["alerts"] = {
                        k: [s.split("/")[0] for s in record[k].split()]
                        for k in ("asset_event", "annual_sales_flag", "q3_recast") if record[k]
                    }
    assert not entries


def generate(check=False):
    if not __debug__:
        raise RuntimeError("Verification requires Python assertions")
    payload = json.dumps(load(), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    source = (HERE / "template.html").read_text()
    for key, text in (("CSS", (HERE / "style.css").read_text()),
                      ("JS", (HERE / "render.js").read_text()),
                      ("DATA", payload.replace("<", r"\u003c"))):
        assert source.count("@@" + key + "@@") == 1
        source = source.replace("@@" + key + "@@", text)
    target = HERE / "index.html"
    if check:
        assert target.read_bytes() == source.encode("utf8"), "Rebuild index.html"
    else:
        target.write_text(source, encoding="utf8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--check", action="store_true")
    generate(cli.parse_args().check)
