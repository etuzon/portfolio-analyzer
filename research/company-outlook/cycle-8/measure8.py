"""Matched prediction comparisons. Rates in output files are fractions."""

from collections import Counter, defaultdict

from model8 import METHODS, CHECKS
from metrics import paired, intervals
from statistics7 import linked

ALL = METHODS + CHECKS


def contrast(cases, m, ref):
    valid = [dict(r, benchmark=r[m], v6=r[ref]) for r in cases if r["actual"]]
    if not valid:
        return {}
    results = paired(valid, "benchmark")
    teams = linked(valid)
    resampled = intervals(teams, "benchmark")
    missing = sum(not r["actual"] and r[m] != r[ref] for r in cases)
    diff = results["corrected"] - results["spoiled"]
    return dict(
        model=m,
        reference=ref,
        n=len(valid),
        hits=results["hits"],
        reference_hits=results["v6_hits"],
        changed=results["changed"],
        corrected=results["corrected"],
        spoiled=results["spoiled"],
        gain=diff / len(valid),
        missing_disagreements=missing,
        worst_gain=(diff - missing) / len(cases),
        best_gain=(diff + missing) / len(cases),
        **intervals(valid, "benchmark"),
        linked=resampled["cik_clusters"],
        largest=max(Counter(x["cik"] for x in teams).values()),
        linked_low=resampled.get("cik_gain_low"),
        linked_high=resampled.get("cik_gain_high"),
    )


def groups(cases):
    for field in (
        "year",
        "sic",
        "clear",
        "outside_aggregates",
        "possible_subtraction",
        "target_seen",
        "member_accession_seen",
        "roster_2026",
        "regrouped",
        "asset_event",
        "flag",
        "labor",
        "rates",
        "batch",
    ):
        cells = defaultdict(list)
        for r in cases:
            cells[r[field]].append(r)
        for name, cell in sorted(cells.items()):
            valid = [r for r in cell if r["actual"]]
            yield dict(
                dimension=field,
                value=name,
                calls=len(cell),
                n=len(valid),
                **{m: sum(r[m] == r["actual"] for r in valid) for m in ALL},
            )


def checks(scores, contrasts, cells):
    primary, base = scores["both"], scores["v6"]
    limits = dict(
        same_coverage=all(s["n"] == base["n"] for s in scores.values()),
        gain=100 * (primary["hits"] - base["hits"]) >= 3 * base["n"],
        reversals=primary["reversals"] <= base["reversals"],
    )
    for m in METHODS:
        if m != "both":
            limits["beat_" + m] = primary["hits"] > scores[m]["hits"]
    for m in ("v6", "third", "persistence"):
        stat = contrasts["all", "both", m]
        limits["issuer_" + m] = stat.get("cik_gain_low", 0) > 0
        if m != "persistence":
            limits["linked_" + m] = (stat.get("linked_low") or 0) > 0
            clear = contrasts.get(("clear", "both", m), {})
            limits["clear_count"] = clear.get("n", 0) >= 30
            limits["clear_issuer_" + m] = clear.get("cik_gain_low", 0) > 0
    for field in ("balanced_accuracy", "macro_f1"):
        limits[field] = (
            all(s[field] is not None for s in (primary, base))
            and primary[field] >= base[field] - 0.01
        )
    for field in ("year", "sic"):
        tests = [c for c in cells if c["dimension"] == field and c["n"] >= 30]
        limits[field] = bool(tests) and all(
            100 * (c["both"] - c["v6"]) >= -5 * c["n"] for c in tests
        )
    limits["all_pass"] = all(limits.values())
    return limits


def summarize(cases):
    for r in cases:
        assert all(r[m] in ("positive", "neutral", "negative") for m in ALL)
    cells = list(groups(cases))
    stats, comparisons = [], {}
    scopes = dict(
        all=cases,
        clear=[r for r in cases if r["clear"]],
        no_aggregate=[r for r in cases if r["outside_aggregates"]],
        no_alert=[r for r in cases if not r["flag"] and not int(r["asset_event"])],
        no_subtraction=[r for r in cases if r["clear"] and not r["possible_subtraction"]],
    )
    for scope, subset in scopes.items():
        valid = [r for r in subset if r["actual"]]
        if not valid:
            continue
        for m in ALL:
            stats.append(
                dict(
                    scope=scope,
                    model=m,
                    calls=len(subset),
                    **paired(valid, m),
                    **intervals(valid, m),
                )
            )
            refs = ["v6", "third"]
            if m == "both":
                refs.extend(["growth", "margin", "persistence", "neutral", "nine"])
            if m in ("growth", "margin", "both"):
                refs.append("flat_" + m)
            for ref in refs:
                if ref != m:
                    comparisons[scope, m, ref] = contrast(subset, m, ref)
    scores = {r["model"]: r for r in stats if r["scope"] == "all"}
    limits = checks(scores, comparisons, cells)
    print(
        "Matched",
        scores["v6"]["n"],
        "of",
        len(cases),
        {m: s["hits"] for m, s in scores.items()},
        flush=True,
    )
    return dict(
        metrics=stats,
        contrasts=[dict(scope=k[0], **v) for k, v in comparisons.items()],
        groups=cells,
        limits=[limits],
        gaps=[dict(reason=k, n=v) for k, v in sorted(Counter(r["reason"] for r in cases).items())],
    )
