"""Paired comparison, one observation per target and period. No classification of missing data."""

from collections import Counter, defaultdict
from itertools import groupby

from periods import MAIN, ids
from metrics import summarize, paired, intervals, LABELS
from population import store

OTHERS = (
    "sales",
    "margin",
    "earnings",
    "change",
    "operating",
    "cash",
    "liquidity",
    "leverage",
    "interest",
    "service",
    "current_debt",
    "industry",
    "margin_peers",
    "cycle",
    "rates",
)
CUTS = (
    "year",
    "sic",
    "confidence",
    "regrouped",
    "changed_set",
    "q3_known",
    "roster_2026",
    "labor",
    "financing",
    "division",
    "asset_event",
    "clear",
    "unembedded",
    "exposure",
    "prior_basis",
    "comparison_recast_flag",
)


def linked(cases):
    graph = defaultdict(set)
    for r in cases:
        for k in ids(r):
            graph[k].update(ids(r))
    label = {}
    for k in sorted(graph):
        todo = {k}
        while todo:
            v = todo.pop()
            if v not in label:
                label[v] = k
                todo.update(graph[v] - label.keys())
    return [dict(r, cik=label[r["cik"]]) for r in cases]


def compare(cases, reference):
    usable = [dict(r, v6=r[reference]) for r in cases if r["actual"]]
    if not usable:
        return {}
    scores = paired(usable, "nine")
    conflicts = sum(not r["actual"] and r["nine"] != r[reference] for r in cases)
    corrected, spoiled = scores["corrected"], scores["spoiled"]
    teams = linked(usable)
    stats = intervals(teams, "nine")
    return dict(
        reference=reference,
        n=len(usable),
        hits=scores["hits"],
        reference_hits=scores["v6_hits"],
        corrected=corrected,
        spoiled=spoiled,
        changed=scores["changed"],
        gain=scores["gain"],
        missing_disagreements=conflicts,
        worst_gain=(corrected - spoiled - conflicts) / len(cases),
        best_gain=(corrected - spoiled + conflicts) / len(cases),
        **intervals(usable, "nine"),
        linked=stats["cik_clusters"],
        largest=max(Counter(r["cik"] for r in teams).values()),
        linked_low=stats.get("cik_gain_low"),
        linked_high=stats.get("cik_gain_high"),
    )


def summary(records, phase):
    metrics, groups, delta, matched = [], [], [], []
    limits = {}
    for outcome in ("next", "annual", "fourth"):
        candidates = [dict(r, actual=r[outcome]) for r in records]
        valid = [r for r in candidates if r["actual"]]
        if not valid:
            continue
        scores = {}
        for m in MAIN + OTHERS:
            sample = [r for r in valid if r[m]]
            if not sample:
                continue
            scores[m] = paired(sample, m)
            metrics.append(dict(outcome=outcome, model=m, **scores[m], **intervals(sample, m)))
            if m in OTHERS:
                for ref in (m, *MAIN):
                    matched.append(dict(outcome=outcome, subset=m, model=ref, **summarize(sample, ref)))
        cells = []
        for dim in CUTS:
            if outcome != "next" and dim in ("clear", "unembedded"):
                continue

            def key(r):
                return str(r[dim])

            for val, sample in groupby(sorted(valid, key=key), key):
                subset = list(sample)
                counts = {m: sum(r[m] == r["actual"] for r in subset) for m in MAIN}
                cells.append(dict(outcome=outcome, dimension=dim, value=val, n=len(subset), **counts))
        groups.extend(cells)
        scopes = {
            "all": candidates,
            "matched": [r for r in candidates if r["annual"] and r["fourth"] and r["next"]],
        }
        if outcome == "next":
            for part in ("clear", "unembedded"):
                scopes[part] = [r for r in candidates if r[part]]
        else:
            for part in ("known_target", "seen_filing", "seen_peers", "new_group"):
                scopes[part] = [r for r in candidates if r["exposure"] == part]
        estimates = {}
        for scope, group in scopes.items():
            for ref in MAIN[1:]:
                stat = compare(group, ref)
                if stat:
                    estimates[scope, ref] = stat
                    delta.append(dict(outcome=outcome, scope=scope, **stat))
        if outcome == "next":
            a, b = scores["nine"], scores["v6"]
            clean = estimates.get(("clear", "v6"), {})
            limits = dict(
                phase=phase,
                same_coverage=all(scores[k]["n"] == a["n"] for k in MAIN),
                gain=100 * (a["hits"] - b["hits"]) >= 3 * a["n"],
                beat_all=all(a["hits"] > scores[k]["hits"] for k in MAIN[1:]),
                reversals=a["reversals"] <= b["reversals"],
                clear=clean.get("n", 0) >= 30,
                clear_gain=clean.get("cik_gain_low", 0) > 0,
            )
            for ref in ("v6", "third", "persistence"):
                limits["issuer_" + ref] = estimates["all", ref].get("cik_gain_low", 0) > 0
            for dim in ("year", "sic"):
                supported = [c for c in cells if c["dimension"] == dim and c["n"] >= 30]
                limits[dim] = bool(supported) and all(
                    100 * (c["nine"] - c["v6"]) >= -5 * c["n"] for c in supported
                )
            for f in ("balanced_accuracy", "macro_f1"):
                limits[f] = a[f] is not None and b[f] is not None and a[f] >= b[f] - 0.01
            limits["all_pass"] = all(limits.values())
        print(phase, outcome, len(valid), {m: scores[m]["hits"] for m in MAIN}, flush=True)
    return dict(metrics=metrics, groups=groups, contrasts=delta, paired=matched, limits=[limits])


def batch(records, phase):
    reviews = defaultdict(list)
    for r in records:
        reviews[r["batch"]].append(r)
    for key, rows in groupby(store.entries("attempts.csv"), key=lambda a: a["batch"]):
        group = list(rows)
        if (int(group[0]["year"]) < 2020) != (phase == "early"):
            continue
        assert 1 <= len(group) <= 10
        cases = reviews[key]
        assert len(cases) == sum(r["reason"] == "forecast" for r in group)
        for out in ("next", "annual", "fourth"):
            valid = [r for r in cases if r[out]]
            review = dict(
                batch=key,
                phase=phase,
                sic=group[0]["sic"],
                outcome=out,
                attempts=len(group),
                calls=len(cases),
                pending=0,
                graded=len(valid),
                ungraded=len(cases) - len(valid),
            )
            for m in MAIN:
                counts = Counter((r[m], r[out]) for r in valid)
                review[m + "_accuracy"] = (
                    sum(counts[k, k] for k in LABELS) / len(valid) if valid else None
                )
                review[m + "_matrix"] = " ".join(f"{p}/{q}={n}" for (p, q), n in sorted(counts.items()))
            review["confidence"] = " ".join(
                f"{k}/{hit}={n}"
                for (k, hit), n in sorted(
                    Counter((r["confidence"], r["v6"] == r[out]) for r in valid).items()
                )
            )
            yield review
