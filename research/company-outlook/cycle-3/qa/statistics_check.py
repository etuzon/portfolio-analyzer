"""Check reported comparisons using independently validated annual case rows."""

from collections import Counter, defaultdict
from statistics import mean

import numpy as np
from annual import LABELS, REVENUE, data
from archive import PHASES, read_panel
from checks import DAY, ROOT, records, same


def scores(group, model):
    n = len(group)
    m = Counter((r["actual"], r[model]) for r in group)
    yes = Counter(r["actual"] for r in group)
    pred = Counter(r[model] for r in group)
    hits = sum(m[k, k] for k in LABELS)
    base = sum(r["v6"] == r["actual"] for r in group)
    lost = sum(r["v6"] == r["actual"] and r[model] != r["actual"] for r in group)
    rev = m["positive", "negative"] + m["negative", "positive"]
    answer = dict(
        n=n,
        hits=hits,
        accuracy=hits / n,
        v6_hits=base,
        v6_accuracy=base / n,
        gain=(hits - base) / n,
        reversals=rev,
        reversal_rate=rev / n,
        changed=sum(r[model] != r["v6"] for r in group),
        spoiled=lost,
        corrected=hits + lost - base,
    )
    for k in LABELS:
        answer[k + "_actual"] = yes[k]
        answer[k + "_fp"] = pred[k] - m[k, k]
        answer[k + "_fn"] = yes[k] - m[k, k]
        for p in LABELS:
            answer[k + "_as_" + p] = m[k, p]
    answer["balanced_accuracy"] = mean(m[k, k] / yes[k] for k in LABELS) if len(yes) == 3 else None
    answer["macro_f1"] = mean(2 * m[k, k] / (yes[k] + pred[k]) for k in LABELS) if len(yes) == 3 else None
    return answer


def intervals(group, model):
    estimates = {}
    for field in ("year", "cik", "sic"):
        ids = sorted({r[field] for r in group})
        n = len(ids)
        estimates[field + "_clusters"] = n
        if n <= 1:
            continue
        ids = {k: i for i, k in enumerate(ids)}
        base = np.zeros(n, dtype=int)
        size = np.zeros(n, dtype=int)
        chosen = np.zeros(n, dtype=int)
        for row in group:
            i = ids[row[field]]
            size[i] += 1
            chosen[i] += row[model] == row["actual"]
            base[i] += row["v6"] == row["actual"]
        picks = np.random.default_rng(1102).choice(n, size=(5000, n), replace=True)
        n_obs = size[picks].sum(axis=1)
        for m, v in [("accuracy", chosen), ("gain", chosen - base)]:
            bounds = np.percentile(v[picks].sum(axis=1) / n_obs, [2.5, 97.5])
            for side, bound in zip(("low", "high"), bounds):
                estimates[field + "_" + m + "_" + side] = bound
    return estimates


def compare(row, stats):
    for k, v in stats.items():
        if k not in row:
            continue
        if v is None:
            assert row[k] == ""
        else:
            same(row[k], v, "1e-11")


def sales_issues(phase, rows):
    flags = defaultdict(dict)
    for stage in ("baseline", "actual"):
        for key, r in read_panel(phase, stage).items():
            if "end" not in r:
                continue
            cur = data(r)
            for end in (r["end"], cur["older"]):
                if not end:
                    continue
                obs = {
                    tag: v
                    for tag, start, e, v in r["facts"]
                    if start and e == end and 335 <= (DAY(e) - DAY(start)).days + 1 <= 395 and tag in REVENUE
                }
                if not set(obs).intersection(REVENUE[:3]):
                    flags[stage][key] = (r["accession"], end, obs)
    for alternative in (False, True):
        keep = []
        impacted = set()
        for r in rows:
            members = {r["cik"], *r["peers"].split()}
            if alternative:
                members.update(r["other_group"].split())
            ids = {(int(r["year"]), c) for c in members}
            problem = (ids & flags["baseline"].keys()) | (
                {(int(r["year"]), c) for c in [r["cik"], *r["peers"].split()]} & flags["actual"].keys()
            )
            if problem:
                impacted.update(k[1] for k in problem)
            else:
                keep.append(r)
        hits = {m: scores(keep, m)["hits"] for m in ["v6", "cash", "neutral", "persistence", "closer_dates"]}
        print(
            phase,
            "including alternative" if alternative else "original groups",
            sorted(impacted),
            "affected",
            len(rows) - len(keep),
            "kept",
            len(keep),
            hits,
        )


def diagnostic(rows):
    cohort = {r["cik"] for r in records(ROOT / "membership-2026.csv")}
    for stat in records(ROOT / "coverage.csv"):
        phase, group = stat["phase"], stat["group"]

        def check(r):
            return group == "all" or ((r["cik"] in cohort) == (group == "present_2026"))

        sub = [r for r in rows[phase] if check(r)]
        ids = {(r["year"], r["cik"]) for r in sub}
        attempts = [r for r in records(ROOT / f"{phase}-attempts.csv") if check(r)]
        calls = [r for r in records(ROOT / f"{phase}-predictions.csv") if check(r)]
        unresolved = sum(r["v6"] != r["cash"] and (r["year"], r["cik"]) not in ids for r in calls)
        n = len(calls)
        v6 = scores(sub, "v6")["hits"]
        cash = scores(sub, "cash")["hits"]
        compare(
            stat,
            dict(
                attempts=len(attempts),
                calls=n,
                graded=len(sub),
                v6=v6,
                cash=cash,
                issuers=len({r["cik"] for r in sub}),
                sics=len({r["sic"] for r in sub}),
                new_grades=sum(int(r["new_coverage"]) for r in sub),
                unfiltered=sum(int(r["unfiltered_scored"]) for r in attempts),
                unresolved_disagreements=unresolved,
                lower_gain=(cash - v6 - unresolved) / n,
                upper_gain=(cash - v6 + unresolved) / n,
            ),
        )
    for s in records(ROOT / "finance/selection.csv"):
        subset = rows[s["phase"]]
        groups = defaultdict(list)
        total = 0
        for r in subset:
            if r["v6"] == "neutral":
                total += int(r["actual"] == "neutral")
            else:
                groups[r["year"], r["v6"], r["sic"] if "SIC" in s["cells"] else ""].append(r)
        variable = changes = 0
        for sample in groups.values():
            n = len(sample)
            changed = sum(x["cash"] == "neutral" for x in sample)
            if 0 < changed < n:
                variable += 1
                changes += changed
            total += sum(
                (n - changed) / n
                if x["actual"] == x["v6"]
                else changed / n
                if x["actual"] == "neutral"
                else 0
                for x in sample
            )
        assert int(s["mixed_cells"]) == variable and int(s["changes_in_mixed_cells"]) == changes
        same(total, s["expected_hits"], "0.00000051")
        same(
            100 * (scores(subset, "cash")["hits"] - total) / len(subset),
            s["cash_minus_expected_pp"],
            "0.00000051",
        )


def panel(phase, rows):
    actual = {}
    counts = defaultdict(Counter)
    for trial in records(ROOT / f"{phase}-attempts.csv"):
        cell = counts[trial["batch"]]
        cell["attempts"] += 1
        cell["forecasts"] += trial["reason"] == "forecast"
    for case in rows:
        cell = counts[case["batch"]]
        cell["graded"] += 1
        for rule in ("cash", "v6", "persistence", "neutral"):
            cell[rule] += case[rule] == case["actual"]
    for row in records(ROOT / f"{phase}-batches.csv"):
        expected = counts.pop(row["batch"])
        assert 1 <= expected["attempts"] <= 10
        assert all(int(row[k]) == expected[k] for k in row if k != "batch")
    assert not counts
    for row in records(ROOT / "changes.csv"):
        if row["phase"] != phase:
            continue
        rule = row["model"]
        changes = Counter(
            r["actual"] for r in rows if r["v6"] == row["original"] and r[rule] and r["v6"] != r[rule]
        )
        assert int(row["changed"]) == sum(changes.values())
        assert all(changes[label] == int(row[label]) for label in LABELS)
    for s in records(ROOT / f"{phase}-metrics.csv"):
        model = s["model"]
        subset = [r for r in rows if r[model]]
        stats = scores(subset, model) | intervals(subset, model)
        compare(s, stats)
        actual[model] = stats
    for s in records(ROOT / f"{phase}-paired.csv"):
        subset = [r for r in rows if r[s["subset"]]]
        compare(s, scores(subset, s["model"]))
    for s in records(ROOT / f"{phase}-subgroups.csv"):
        group = [r for r in rows if r[s["dimension"]] == s["value"] and r[s["model"]]]
        compare(s, scores(group, s["model"]))
    for s in records(ROOT / "sensitivity.csv"):
        if s["phase"] == phase:
            for r in rows:
                r["same_peers"] = str(int(set(r["peers"].split()) == set(r["other_group"].split())))
            group = [r for r in rows if r[s["dimension"]] == s["value"]]
            compare(s, scores(group, s["model"]))
    cash, v = actual["cash"], actual["v6"]
    outcome = dict(
        same_coverage=cash["n"] == v["n"],
        gain=cash["gain"] >= 0.03,
        issuer_lower=bool(cash["cik_gain_low"] > 0),
        beat_neutral=cash["hits"] > actual["neutral"]["hits"],
        beat_persistence=cash["hits"] > actual["persistence"]["hits"],
        reversals=cash["reversals"] <= v["reversals"],
    )
    for k in ("balanced_accuracy", "macro_f1"):
        outcome[k] = cash[k] - v[k] >= -0.01
    for k in ("year", "sic"):
        counts = Counter(r[k] for r in rows)
        use = [scores([r for r in rows if r[k] == x], "cash")["gain"] for x, n in counts.items() if n >= 30]
        outcome[k] = len(use) > 0 and min(use) >= -0.05
        print(phase, k, counts.most_common(1), len(use), "eligible")
    outcome["all_pass"] = all(outcome.values())
    assert {k: str(v) for k, v in outcome.items()} == records(ROOT / f"{phase}-limits.csv")[0]
    print(
        phase,
        len(actual),
        "variants, paired outcomes and intervals verified. Unmet",
        [k for k in outcome if not outcome[k]],
    )
    sales_issues(phase, rows)


if __name__ == "__main__":
    cases = {p: records(ROOT / f"{p}-comparisons.csv") for p in PHASES}
    assert len({(r["cik"], r["outcome"]) for rows in cases.values() for r in rows}) == sum(
        map(len, cases.values())
    )
    for phase, rows in cases.items():
        panel(phase, rows)
    diagnostic(cases)
