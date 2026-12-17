"""Rebuild coverage, paired classification metrics, intervals, changes and decision tests."""
from collections import Counter, defaultdict
from itertools import groupby

from spec import C4, PHASES, records, same, table
from annual import DIMS, DIVISIONS
from statistics_check import compare, intervals, scores

MAIN = ("v6", "margin_peers", "neutral", "persistence")
OTHER = (*DIMS, "service", "operating", "industry", "interest", "current_debt", "cycle", "rates",
         *("cash_" + name for name in DIVISIONS))
RELATED = {"0001618755", "0001618756"}


def phase_rows(phase, name):
    return [r for r in records(C4 / f"{name}.csv") if r["phase"] == phase]


def report(phase, name):
    return records(C4 / f"{phase}-{name}.csv")


def key(r):
    return int(r["year"]), r["cik"]


def batch_check(phase, attempts, calls, graded):
    counts = {b["batch"]: b for b in report(phase, "batches")}
    for name, group in groupby(attempts, key=lambda k: attempts[k]["batch"]):
        keys = set(group)
        b = counts.pop(name)
        assert 1 <= len(keys) <= 10 and {attempts[k]["sic"] for k in keys} == {b["sic"]}
        rows = [graded[k] for k in keys if k in graded]
        n = len(keys & calls.keys())
        compare(b, dict(attempts=len(keys), forecasts=n, graded=len(rows), inconclusive=n-len(rows), pending=0))
        for m in MAIN:
            assert int(b[m]) == sum(r[m] == r["actual"] for r in rows)
        if rows:
            same(b["v6_accuracy"], int(b["v6"])/len(rows))
        else:
            assert not b["v6_accuracy"]
        for col, index in (("v6_predicted_actual", lambda r: (r["v6"], r["actual"])),
                           ("confidence_hit", lambda r: (r["confidence"], r["v6"] == r["actual"]))):
            seen = Counter(index(r) for r in rows)
            assert set(b[col].split()) == {f"{a}/{c}={v}" for (a, c), v in seen.items()}
    assert not counts
    print(phase, len(report(phase, "batches")), "batches")


def coverage(phase, attempts, calls, graded):
    grades = table(phase, "grades")
    members = {r["cik"] for r in records(C4 / "roster-2026.csv")}
    for r in phase_rows(phase, "coverage"):
        group = r["sample"]
        ids = set(attempts)
        if group in ("nearest_first", "additional"):
            ids = {k for k, c in calls.items() if bool(int(c["new_coverage"])) == (group == "additional")}
        elif group in ("present_2026", "absent_2026"):
            ids = {k for k in attempts if (k[1] in members) == (group == "present_2026")}
        else:
            assert group == "all"
        resolved = ids.intersection(graded)
        open_cases = ids.intersection(calls) - resolved
        total = len(resolved) + len(open_cases)
        flips = sum(calls[k]["margin_peers"] != calls[k]["v6"] for k in open_cases)
        hits = {m: sum(graded[k][m] == graded[k]["actual"] for k in resolved) for m in MAIN}
        drift = hits["margin_peers"] - hits["v6"]
        compare(r, dict(rows=len(ids), legacy=sum(int(attempts[k]["legacy_scored"]) for k in ids),
                        forecasts=total, graded=len(resolved), unresolved=len(open_cases), unresolved_changes=flips,
                        missing_target=sum(grades[k]["status"].startswith("target_") for k in open_cases),
                        missing_peer=sum(grades[k]["status"].startswith("peer_") for k in open_cases),
                        lower_gain_pp=100*(drift-flips)/total, upper_gain_pp=100*(drift+flips)/total, **hits))
    missing = Counter((col, v) for r in attempts.values() for col in ("sales_check", "reason", "gaps")
                      for v in r[col].split())
    assert missing == {(r["field"], r["value"]): int(r["n"]) for r in phase_rows(phase, "missing")}
    screens = {key(r): r for r in phase_rows(phase, "sales-screen")}
    assert screens.keys() == {k for k, trial in attempts.items() if int(trial["legacy_scored"])}
    fallbacks = {key(r) for r in phase_rows(phase, "investment-fallback")}
    assert fallbacks.isdisjoint(calls)
    for k, s in screens.items():
        old, new = attempts[k]["legacy_peers"], calls.get(k, {}).get("peers", "")
        assert s["old"] == old and s["screened"] == new
        assert s["status"] == ("lost" if not new else "same" if old == new else "reselected")
        members = [k, *((k[0], cik) for cik in old.split())]
        assert s["reason"].split() == [f"{m[1]}/{attempts[m]['sales_check']}" for m in members if attempts[m]["sales_check"]]
        assert s["investment"].split() == [m[1] for m in members if m in fallbacks]
    print(phase, "sales screening", Counter(s["status"] for s in screens.values()))


def sensitivities(phase, graded):
    rel = {key(r): r for r in phase_rows(phase, "related-groups")}
    review = {key(r): r for r in phase_rows(phase, "annual-review")}
    assert review.keys() == graded.keys()
    members = {r["cik"] for r in phase_rows(phase, "matched-statements")}
    assert members == RELATED
    samples = defaultdict(list)
    for k, r in graded.items():
        flags = {name: int(bool({k[1], *r[field].split()} & RELATED)) for name, field in
                 (("in_pool", "pool"), ("in_ref", "peers"), ("in_alternative", "other_group"))}
        assert bool(flags["in_pool"]) == (k in rel)
        for record in (review[k], rel.get(k, {})):
            assert all(value == str(flags[col] if col in flags else phase if col == "phase" else r[col])
                       for col, value in record.items())
        samples["all"].append(r)
        if not flags["in_ref"] and not flags["in_alternative"]:
            samples["no_RBI_selected"].append(r)
        if not flags["in_pool"]:
            samples["no_RBI_pool"].append(r)
            if r["unseen_group"] == "1":
                samples["unseen_no_RBI_pool"].append(r)
        if not r["changed_concepts"]:
            samples["no_tag_change"].append(r)
        if not r["comparison_recast"]:
            samples["no_comparative_change"].append(r)
    checked = set()
    for r in phase_rows(phase, "robustness"):
        model = r["model"]
        sub = samples[r["sample"]]
        compare(r, scores(sub, model) | intervals(sub, model))
        checked.add((r["sample"], model))
    assert checked == {(name, m) for m in MAIN for name in samples}
    for name in ("no_RBI_selected", "no_RBI_pool", "unseen_no_RBI_pool"):
        sub = samples[name]
        print(phase, name, len(sub), "hits", [scores(sub, m)["hits"] for m in MAIN])


def metrics(phase, rows):
    stats = {}
    for item in report(phase, "metrics"):
        m = item["model"]
        subset = [r for r in rows if r[m]]
        values = scores(subset, m) | intervals(subset, m)
        compare(item, values)
        stats[m] = values
    assert set(stats) == {m for m in (*MAIN, *OTHER) if any(row[m] for row in rows)}
    paired = set()
    for item in report(phase, "paired"):
        subset = [r for r in rows if r[item["subset"]]]
        compare(item, scores(subset, item["model"]))
        paired.add((item["subset"], item["model"]))
    assert paired == {(m, b) for m in stats for b in (m, "v6", "neutral", "persistence")}
    for field in ("subgroups", "sensitivity"):
        for item in report(phase, field):
            m = item["model"]
            selected = [r for r in rows if r[item["dimension"]] == item["value"] and r[m]]
            compare(item, scores(selected, m) | (intervals(selected, m) if field == "sensitivity" else {}))
    alt, base = stats["margin_peers"], stats["v6"]
    new = [r for r in rows if int(r["unseen_group"])]
    gates = dict(same_coverage=alt["n"] == base["n"], gain=alt["gain"] >= 0.03,
                 issuer_lower=alt["cik_gain_low"] > 0, beat_neutral=alt["hits"] > stats["neutral"]["hits"],
                 beat_persistence=alt["hits"] > stats["persistence"]["hits"],
                 reversals=alt["reversals"] <= base["reversals"], unseen_count=len(new) >= 30,
                 unseen_issuer_lower=intervals(new, "margin_peers")["cik_gain_low"] > 0)
    for metric in ("balanced_accuracy", "macro_f1"):
        gates[metric] = alt[metric] - base[metric] >= -.01
    for dim in ("year", "sic"):
        counts = Counter(r[dim] for r in rows)
        tests = {name: scores([r for r in rows if r[dim] == name], "margin_peers")["gain"]
                 for name, n in counts.items() if n >= 30}
        gates[dim] = bool(tests) and min(tests.values()) >= -.05
        print(phase, dim, "eligible gains", tests)
    gates["all_pass"] = all(gates.values())
    assert {k: str(v) for k, v in gates.items()} == report(phase, "limits")[0]
    print(phase, len(stats), "methods", len(paired), "paired checks. Unmet", [k for k in gates if not gates[k]])


if __name__ == "__main__":
    for p in PHASES:
        trials, calls, graded = [table(p, k) for k in ("attempts", "predictions", "comparisons")]
        batch_check(p, trials, calls, graded)
        coverage(p, trials, calls, graded)
        sensitivities(p, graded)
        metrics(p, list(graded.values()))
