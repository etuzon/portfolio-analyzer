"""Offline packaging and consistency checks for Cycle 11. No retrieval or grading."""
import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
PRIOR = STUDY.parent
ARCHIVE = PRIOR / "cycle-10"
FORWARD = STUDY / "forward"
FINANCE = STUDY / "finance"
LABELS = {"positive", "negative", "neutral", None, ""}
DOCUMENTS = {
    "cycle-9/report/index.html": "da57790d5e740e6f45667c95c6bdddcf1f6af1fad65ada1d23a26a250c96d555",
    "cycle-10/data.json": "6d36e3b83910739878abaa02a667f1565514ad1c08717c93766137477283a22a",
    "cycle-10/recruit/comparatives.csv": "00a059b526c78e48b2e30081864200c928ab08f347dc9f09a261c019ebc4cc40",
}


def csv_rows(path):
    with path.open(encoding="utf8", newline="") as fp:
        return list(csv.DictReader(fp))


def earlier():
    for path, sha in DOCUMENTS.items():
        assert hashlib.sha256((PRIOR / path).read_bytes()).hexdigest() == sha
    old = (PRIOR / "cycle-9/report/index.html").read_text()
    snapshot = json.loads(old.split('<script id="data" type="application/json">')[1].split("</script>")[0])
    issuers, panels = snapshot["issuers"], snapshot["panels"]
    latest = [r for r in json.loads((ARCHIVE / "data.json").read_text())["rows"]
              if r["sample"].startswith("forward")]
    comparisons = csv_rows(ARCHIVE / "recruit/comparatives.csv")
    ratios = {r["cik"]: float(r["size_ratio"]) for folder in ("", "international", "extension")
              for r in csv_rows(ARCHIVE / "recruit" / folder / "roster.csv")}
    assert sum(map(len, panels.values())) == 271 and len(ratios) == len(latest) == 77
    assert len(comparisons) == 462
    for r in latest:
        assert r["actual"] is None
        r["comparisons"] = [v for v in comparisons if v["target"] == r["cik"]
                            and (v["sales_check"] != "equal" or v["income_check"] != "equal")]
        r["ratio"] = ratios[r["cik"]]
        assert bool(r["comparisons"]) == ("comparative" in r["flags"])
        panels.setdefault(r["sample"], []).append(r["cik"])
    assert sum(bool(r["comparisons"]) for r in latest) == 22
    return dict(issuers=issuers, panels=panels, previous={r["cik"]: r for r in latest})


def financial_review(previous):
    members = csv_rows(FINANCE / "members.csv")
    groups = csv_rows(FINANCE / "groups.csv")
    assert len(members) == len({r["cik"] for r in members}) == 231
    assert len(groups) == 77
    for flag, count in (("comparative", 22), ("attribution", 46)):
        assert sum(flag in r["flags"].split() for r in groups) == count
    annual = {r["target"]: r for r in csv_rows(FINANCE / "annual-comparisons.csv")}
    annual_issuers = {r["cik"]: r for r in csv_rows(FINANCE / "annual-members.csv")}
    assert len(annual) == 15 and len(annual_issuers) == 45
    bridges = csv_rows(FINANCE / "bridges.csv")
    reviewed = {(r["cik"], r["part"]): r for r in bridges if r["scope"] == "quarter"}
    for member in members:
        member["matched_prior"] = reviewed[member["cik"], "third"]["old_url"]
        member["ytd"] = [r for r in bridges if r["cik"] == member["cik"] and r["scope"] == "ytd"
                         and (r["sales_check"] != "equal" or r["income_check"] != "equal")]
    assert len(reviewed) == 462
    for group in groups:
        key = group["target"]
        initial = previous[key]
        ids = [key, *initial["peers"]]
        assert group["peers"].split() == initial["peers"]
        assert group["third"] == initial["calls"]["third"]
        assert bool(initial["comparisons"]) == ("comparative" in group["flags"].split())
        lookup = {m["cik"]: m for m in members if m["target"] == key}
        assert set(lookup) == set(ids)
        for issue in initial["comparisons"]:
            follow_up = reviewed[issue["cik"], issue["part"]]
            assert follow_up["target"] == key
            issue["resolved"] = follow_up
        initial["review"] = group
        initial["members"] = [lookup[i] for i in ids]
        if key in annual:
            initial["annual"] = annual[key]
            assert math.isclose(float(annual[key]["v6"]), initial["inputs"]["v6"])
            assert annual[key]["v6_direction"] == initial["calls"]["v6"]
            for member in initial["members"]:
                member["annual"] = annual_issuers[member["cik"]]
        for k in ("original_growth_gap", "original_margin_gap"):
            assert math.isclose(float(group[k]), initial["inputs"]["g3" if "growth" in k else "m3"],
                                abs_tol=1e-6), (key, k)
        assert all(group[k] in LABELS for k in ("third", "partial_third", "strict_third", "earlier_third"))


def verify_registry(legacy):
    records = csv_rows(FORWARD / "pending.csv")
    assert len(records) == 348 and len(csv_rows(FORWARD / "checkpoint.csv")) == 380
    assert all(r["status"] == "pending" for r in records)
    index = {(r["panel"].removeprefix("guidance-"), r["cik"]): r for r in records}
    assert len(index) == 348
    for key, group in legacy["panels"].items():
        for item in group:
            cik = item if isinstance(item, str) else item["cik"]
            record = index.pop((key, cik))
            if isinstance(item, str):
                source = legacy["previous"] if key.startswith("forward") else legacy["issuers"]
                assert source[cik]["peers"] == record["peers"].split()
    assert not index


def forthcoming():
    forecasts = csv_rows(FORWARD / "forecasts.csv")
    members = csv_rows(FORWARD / "members.csv")
    assert len(forecasts) == len({r["cik"] for r in forecasts})
    assert len(members) == len({r["cik"] for r in members})
    assert not {r["cik"] for r in members} & {r["cik"] for r in csv_rows(FORWARD / "checkpoint.csv")}
    for r in forecasts:
        assert r["status"] == "pending"
        assert r["panel"] in {"Q1_US", "Q2_US", "Q1_mixed", "Q2_mixed"}
        assert r["deadline"] == ("30/06/2027" if r["panel"].startswith("Q1") else "30/09/2027")
        assert all(r[k] in LABELS for k in ("third", "nine", "persistence", "neutral", "accel", "normalized", "abstain"))
        local = {m["cik"]: m for m in members if m["target"] == r["cik"]}
        ids = [r["cik"], *r["peers"].split()]
        assert len(set(ids)) == 3 and set(ids) <= local.keys() and 3 <= len(local) <= 4
        r["members"] = [local[k] for k in ids + sorted(set(local) - set(ids))]
    assert sum(len(r["members"]) for r in forecasts) == len(members)
    return forecasts


def verify_analysis(data):
    models = {m["id"] for m in data["models"]}
    sets = {s["id"] for s in data["sets"]}
    for cohort in data["sets"]:
        assert cohort["base"] in models
        assert 0 <= cohort["graded"] <= cohort["attempts"]
        for r in cohort["metrics"]:
            assert r["id"] in models
            assert 0 <= r["hits"] <= r["n"] <= min(r["issued"], cohort["graded"])
            assert r["issued"] <= cohort["attempts"]
            if r["n"]:
                assert math.isclose(r["hits"] / r["n"], r["accuracy"], abs_tol=1e-7)
                assert math.isclose((r["wins"] - r["losses"]) / r["n"], r["delta"], abs_tol=1e-7)
            else:
                assert r["accuracy"] is None
            if r["lo"] is not None:
                assert -1 <= r["lo"] <= r["hi"] <= 1
            for k in ("balanced", "f1", "accuracy"):
                assert r[k] is None or 0 <= r[k] <= 1
        for band in cohort["bands"]:
            assert band["tier"] in (0, 1, 2)
            if band["n"]:
                assert math.isclose(band["hits"] / band["n"], band["accuracy"], abs_tol=1e-7)
    for r in data["cases"]:
        assert r["dataset"] in sets | {"forward"}
        assert all(r[k] in LABELS for k in ("base", "normalized", "peer", "combined", "actual"))
        if r["dataset"] == "forward":
            assert r["actual"] is None
    for r in data["sources"]:
        assert urlsplit(r["url"]).scheme == "https"


def international():
    """Join the sealed records after the last wave has been graded."""
    path = STUDY / "blind"
    names = {(r["y"], r["k"]): r["name"] for r in csv_rows(path / "population.csv") if not r["reason"]}
    attempts, members = [], {}
    finance = {(r["year"], r["target"]): r for r in csv_rows(FINANCE / "foreign-checks.csv")}
    primary = {r["accession"]: r["url"] for r in csv_rows(FINANCE / "foreign-sources.csv")}
    for lock in ("forecasts", "2018", "2021", "2024"):
        for line in (path / f"{lock}.sha256").read_text().splitlines():
            digest, name = line.split("  ")
            assert hashlib.sha256((path / name).read_bytes()).hexdigest() == digest
    for year in ("2018", "2021", "2024"):
        with gzip.open(path / f"base-{year}.json.gz") as fp:
            base = {r["k"]: r for r in json.load(fp) if r.get("calls")}
        with gzip.open(path / f"outcome-{year}.json.gz") as fp:
            outcomes = json.load(fp)
        rows = csv_rows(path / f"grades-{year}.csv")
        assert {r["cik"] for r in rows} == set(base) == set(outcomes)
        for r in rows:
            cik = r["cik"]
            a, result = base[cik], outcomes[cik]
            assert a["peers"] == r["peers"].split() and a["proposed"] == r["proposed"].split()
            assert all(r[k] == (v or "") for k, v in a["calls"].items())
            assert bool(r["missing"]) != bool(r["actual"])
            fields = ("acc", "form", "prior", "sales", "ni", "group", "capital", "error")
            info = {k: a.get(k) for k in fields}
            later = {k: result.get(k) for k in fields}
            for item in (info, later):
                item["url"] = primary.get(item["acc"])
            comparison = finance[year, cik]
            assert comparison["actual"] == r["actual"]
            r["association"] = comparison["link"]
            for field in ("growth_gap", "owner_gap", "partial_gap", "observed_growth_gap", "observed_margin_gap"):
                r[field] = comparison[field]
            members[year + "-" + cik] = dict(name=names[year, cik], **info, later=later)
            attempts.append(r)
    return dict(foreign=attempts, foreignCompanies=members)


def quality():
    rows = csv_rows(STUDY / "replay.csv")
    records = {}
    for mode, method in (("annual", "v6"), ("q1", "third")):
        cohort = [r for r in rows if r["mode"] == mode and 2020 <= int(r["year"]) <= 2025]
        assert len(cohort) == 850
        blocks = []
        for checks in range(5):
            selected = [r for r in cohort if int(r["quality"]) == checks]
            grades = [r for r in selected if r["actual"] and r[method]]
            hits = sum(r["actual"] == r[method] for r in grades)
            blocks.append(dict(checks=checks, attempts=len(selected), n=len(grades), hits=hits))
        records[method] = blocks
    return records


def enrich(data):
    metrics = {(r["dataset"], r["id"]): r for r in csv_rows(STUDY / "metrics.csv")}
    bands = {(r["dataset"], int(r["tier"])): r for r in csv_rows(STUDY / "bands.csv") if r["measure"] == "tier"}
    level_fields = [label + suffix for label in ("cik", "linked", "sic", "year") for suffix in ("_n", "_lo", "_hi")]
    for cohort in data["sets"]:
        for row in cohort["metrics"]:
            evidence = metrics[cohort["id"], row["id"]]
            for k in ("hits", "n", "issued"):
                assert int(evidence[k]) == row[k]
            for k in ("ref_hits", "ref_severe", "changed", "changed_peers", "largest",
                      "lost_signals", "skipped_positive", "skipped_negative", "unresolved_changed", *level_fields):
                row[k] = float(evidence[k]) if evidence[k] else None
        for band in cohort["bands"]:
            evidence = bands[cohort["id"], int(band["tier"])]
            assert int(evidence["n"]) == band["n"]
            for k in ("brier", "brier_constant", "abs_gap", "train_n"):
                band[k] = float(evidence[k]) if evidence[k] else None


def us_inputs():
    profiles = {r["year"] + "-" + r["cik"]: {k: r[k] for k in (
        "name", "a", "q", "sales", "prior", "ni", "old", "group", "oldgroup", "qs", "qp", "qn", "qg"
    )} for r in csv_rows(STUDY / "inputs.csv") if int(r["year"]) >= 2020}
    selections = {}
    for r in csv_rows(STUDY / "selection.csv"):
        if int(r["year"]) < 2020:
            continue
        key = r["year"] + "-" + r["cik"]
        methods = list(r)[5:]
        selections[key] = dict(original=r["original"], choices={m: r[m] for m in methods})
        assert key in profiles
        for method in ["original", *methods]:
            assert all(r["year"] + "-" + c in profiles for c in r[method].split())
    for r in csv_rows(STUDY / "calls.csv"):
        if int(r["year"]) < 2020:
            continue
        key = r["year"] + "-" + r["cik"]
        record = selections[key]
        assert r["peers"] == record["original"]
        record[r["mode"]] = dict(calls=[r[k] for k in record["choices"]], quality=r["quality"], tier=r["tier"])
    for r in csv_rows(STUDY / "scores.csv"):
        if int(r["year"]) >= 2020:
            selections[r["year"] + "-" + r["cik"]]["scores"] = [r["original"], r["normalized"]]
    examples = []
    for line in (STUDY / "examples.psv").read_text().splitlines():
        cik, year, mode, _, _ = line.split("|")
        examples.append("-".join([mode, year, cik]))
    return dict(inputs=profiles, selection=selections, examples=examples)


def shared_comparisons(data):
    """Verify the same-case hit counts against the per-company records."""
    summaries = csv_rows(STUDY / "common.csv")
    common = {}
    for key, ref in (("annual", "v6"), ("q1", "third")):
        methods = [ref, "normalized", "peer", "combined"]
        rows = {r["method"]: r for r in summaries if r["dataset"] == key and r["set"].split() == methods}
        assert set(rows) == set(methods)
        keys = ["base", *methods[1:]]
        cases = [c for c in data["cases"] if c["dataset"] == key and c["actual"] and all(c[k] for k in keys)]
        hits = [int(rows[m]["hits"]) for m in methods]
        assert all(int(rows[m]["n"]) == len(cases) for m in methods)
        assert hits == [sum(c[k] == c["actual"] for c in cases) for k in keys]
        common[key] = dict(n=len(cases), hits=hits)
    limits = {r["sample"]: r for r in csv_rows(STUDY / "independence.csv")}
    reuse = {}
    for key, ids in (("foreign", ("f2018", "f2021", "f2024")), ("standalone", ("q2011", "q2026"))):
        row = limits[key + "-across-years"]
        total = int(row["rows"])
        maximum = int(row["max_without_company_reuse"])
        assert total == sum(s["graded"] for s in data["sets"] if s["id"] in ids)
        assert 0 < maximum <= total
        reuse[key] = dict(total=total, maximum=maximum)
    return dict(common=common, reuse=reuse)


def load():
    data = json.loads((STUDY / "data.json").read_text())
    verify_analysis(data)
    enrich(data)
    data.update(shared_comparisons(data))
    legacy = earlier()
    financial_review(legacy["previous"])
    verify_registry(legacy)
    shadows = {r["cik"]: r for r in data["cases"] if r["dataset"] == "forward"}
    assert set(shadows) == set(legacy["previous"])
    peers = {r["dataset"]: r for r in csv_rows(STUDY / "crossed.csv")
             if r["method"] == "peer" and r["group"] == "linked"}
    assert peers.keys() == {"annual", "q1"}
    for key, row in peers.items():
        cohort = next(s for s in data["sets"] if s["id"] == key)
        metric = next(m for m in cohort["metrics"] if m["id"] == "peer")
        assert metric["n"] == int(row["n"]) and math.isclose(float(row["delta"]), metric["delta"])
        assert float(row["low"]) < 0 < float(row["high"])
        cohort["joint"] = row
    changes = [r for r in csv_rows(STUDY / "blind/grades-2024.csv")
               if r["actual"] and r["normalized"] != r["persistence"]]
    trio = {"0000911971", "0001386716", "0001415921"}
    assert len(changes) == 3 and {r["cik"] for r in changes} == trio
    assert all(set(r["peers"].split()) == trio - {r["cik"]} for r in changes)
    stress = csv_rows(FINANCE / "kodiak-sensitivity.csv")
    amounts = csv_rows(FINANCE / "kodiak-amounts.csv")
    assert len(stress) == 8 and len(amounts) == 6
    assert {r["url"] for r in csv_rows(FINANCE / "quarter-sources.csv")} == {r["url"] for r in amounts}
    return dict(**data, **legacy, kodiak=amounts, stress=stress, new=forthcoming(), **international(), **us_inputs(), quality=quality(), simulations=len(csv_rows(STUDY / "controls-results.csv")))


def build(data):
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    template = (HERE / "template.html").read_text()
    script = "\n".join((HERE / path).read_text() for path in
                        ("common.js", "families.js", "records.js", "results.js", "audit.js", "forecasts.js", "international.js", "reading.js", "navigate.js"))
    for key, value in (("CSS", (HERE / "style.css").read_text()),
                       ("SCRIPT", script), ("DATA", payload.replace("<", r"\u003c"))):
        token = "@@" + key + "@@"
        assert template.count(token) == 1
        template = template.replace(token, value)
    return template.encode()


def generate(check=False):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    content = build(load())
    path = HERE / "index.html"
    if check:
        assert path.read_bytes() == content, "Rebuild the report from the preserved research"
    else:
        path.write_bytes(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    generate(parser.parse_args().check)
