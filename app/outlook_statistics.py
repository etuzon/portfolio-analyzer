"""Descriptive monitoring on matched support. No fitting or selection."""
from __future__ import annotations

from collections import Counter, defaultdict
import math
from statistics import mean, median

import numpy as np


def rate(k, n):
    return 100 * k / n if n else None


def wilson(k, n):
    if not n:
        return None, None
    z = 1.959963984540054
    p = k / n
    mid = p + z*z/(2*n)
    width = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return tuple(100 * max(0, min(1, (mid + s*width)/(1+z*z/n))) for s in (-1, 1))


def _sign(x):
    return (x > 0) - (x < 0)


def _metrics(rows, model, objective, attempts):
    n = len(rows)
    binary = objective in ("A", "B")
    size = objective == "C"
    cells = Counter()
    errors, lead = [], []
    by_year = defaultdict(list)
    for row in rows:
        predicted, actual = row["models"][model], row["actual"]
        cells[_sign(actual), _sign(predicted)] += 1
        error = predicted - actual
        errors.append(error)
        if actual == predicted == 1 and row.get("lead_days") is not None:
            lead.append(row["lead_days"])
        if row["year"]:
            by_year[row["year"]].append((_sign(actual) == _sign(predicted), abs(error)))

    labels = (0, 1) if binary else (-1, 0, 1)
    hits = sum(cells[k, k] for k in labels)
    lower, upper = wilson(hits, n)
    classes = {}
    for k in labels:
        tp = cells[k, k]
        fp = sum(cells[i, k] for i in labels if i != k)
        fn = sum(cells[k, i] for i in labels if i != k)
        tn = n - tp - fp - fn
        classes[str(k)] = dict(tp=tp, fp=fp, fn=fn, tn=tn, recall=rate(tp, tp+fn),
                               precision=rate(tp, tp+fp), specificity=rate(tn, tn+fp),
                               f1=rate(2*tp, 2*tp+fp+fn))

    def macro(key):
        values = [item[key] for item in classes.values()]
        return None if None in values else mean(values)

    interim = [r["interim_days"] for r in rows if r.get("interim_days") is not None
               and r["models"][model] == r["actual"] == 1]
    serious = [r for r in rows if r.get("serious")]
    caught = sum(r["models"][model] == 1 for r in serious)
    trend = [dict(year=y, n=len(t), accuracy=rate(sum(a for a, _ in t), len(t)),
                  mae=mean(b for _, b in t) if size else None) for y, t in sorted(by_year.items())]
    decline = None
    if len(trend) > 1:
        last, prev = trend[-1], trend[-2]
        decline = last["mae"] > prev["mae"] if size else last["accuracy"] < prev["accuracy"]
    absolute = list(map(abs, errors))
    return dict(
        n=n, correct=hits, incorrect=n-hits, attempts=attempts,
        opposite=None if binary else cells[-1, 1]+cells[1, -1],
        accuracy=rate(hits, n), lower=lower, upper=upper,
        coverage=rate(n, attempts), exclusion_rate=rate(attempts-n, attempts),
        balanced=macro("recall"), macro_f1=macro("f1"), classes=classes,
        **(classes["1"] if binary else dict.fromkeys(classes["1"])),
        serious=len(serious) if objective == "A" else None,
        serious_hits=caught if objective == "A" else None, serious_rate=rate(caught, len(serious)),
        lead_days=median(lead) if lead else None,
        interim_days=median(interim) if interim else None, interim_n=len(interim),
        mae=mean(absolute) if n and size else None,
        median_ae=median(absolute) if n and size else None,
        bias=mean(errors) if n and size else None, trend=trend, decline=decline,
        issuers=len({r["issuer"] for r in rows}), sectors=len({r["sector"] for r in rows if r["sector"]}),
        origins=len(trend), groups=len({r["group"] for r in rows if r["group"]}),
    )


def _cluster_draws(indices, diff, rng):
    """Resample sufficient statistics, retaining whole groups and crossed years.

    For directional differences, clusters with identical sums AND counts in
    every origin are exchangeable. Pool their multinomial probabilities, never
    their observations. The draw law is unchanged, the random stream differs.
    """
    if isinstance(indices, tuple):
        code, years = indices
        origins = int(years.max()) + 1
    else:
        code, years, origins = indices, 0, 1
    length = int(code.max()) + 1
    cell = code * origins + years
    columns = [np.bincount(cell, weights=weights, minlength=length * origins)
               for weights in (None, *diff.T)]
    profiles = np.column_stack(columns).reshape(length, -1)
    profiles, multiplicity = np.unique(profiles, axis=0, return_counts=True)
    probs = multiplicity / length
    draws = []
    for _ in range(50):
        weights = rng.multinomial(length, probs, size=100)
        # Avoid materializing a draw-by-observation matrix, or spawning
        # a separate multithreaded BLAS pool on every API request.
        sums = np.einsum("ij,jk->ik", weights, profiles).reshape(100, origins, -1)
        if origins > 1:
            year_weights = rng.multinomial(origins, np.full(origins, 1/origins), size=100)
            sums = np.einsum("ij,ijk->ik", year_weights, sums)
        else:
            sums = sums[:, 0, :]
        valid = sums[sums[:, 0] > 0]
        draws.append(valid[:, 1:] / valid[:, :1])
    return np.concatenate(draws)


def _paired(rows, models, ref, size):
    """Resample whole clusters. Cross exposure and origin on the same matched cases.

    These repeatable exploratory intervals have no role in an archived panel's
    predeclared tests. Never substitute independent-row errors for a missing axis.
    """
    comparisons = {}
    for m in models:
        if m == ref:
            continue
        comparisons[m] = dict(n=len(rows), wins=0, losses=0, delta=None, low=None, high=None,
                              adjusted_p=None, omissions={}, intervals={})
    if not rows or not comparisons:
        return comparisons
    keys = list(comparisons)

    def loss(r, m):
        x, y = r["models"][m], r["actual"]
        return abs(x-y) if size else 100 * int(x == y)

    diff = np.array([[loss(r, m)-loss(r, ref) for m in keys] for r in rows], dtype=float)
    delta = diff.mean(axis=0)
    for i, m in enumerate(keys):
        improvement = diff[:, i] * (-1 if size else 1)
        comparisons[m].update(delta=float(delta[i]), wins=int(sum(improvement > 0)),
                              losses=int(sum(improvement < 0)))
    axes = {}
    for axis in ("issuer", "sector", "industry", "year", "group"):
        labels = [r[axis] for r in rows]
        if not all(labels) or len(set(labels)) < 2:
            continue
        _, codes, counts = np.unique(labels, return_inverse=True, return_counts=True)
        totals = np.stack([np.bincount(codes, weights=d) for d in diff.T], axis=1)
        loo = (diff.sum(axis=0)-totals)/(len(rows)-counts[:, None])
        axes[axis] = codes
        for i, m in enumerate(keys):
            comparisons[m]["omissions"][axis] = [float(loo[:, i].min()), float(loo[:, i].max())]

    if "year" in axes and "group" in axes:
        axes["cross"] = (axes["group"], axes["year"])
    rng = np.random.default_rng(1102)
    tails = []
    for name, indices in axes.items():
        if len(rows) > 2000 and not size:
            draw = _cluster_draws(indices, diff, rng)
        else:
            draws = []
            for _ in range(50):
                weights = 1
                for code in indices if name == "cross" else (indices,):
                    length = int(code.max())+1
                    weights = weights * rng.multinomial(length, np.full(length, 1/length), size=100)[:, code]
                den = weights.sum(axis=1)
                nonempty = den > 0
                draws.append((weights[nonempty] @ diff) / den[nonempty, None])
            draw = np.concatenate(draws)
        low, high = np.percentile(draw, (2.5, 97.5), axis=0)
        tails.append((1+(abs(draw-delta) >= abs(delta)).sum(axis=0))/(len(draw)+1))
        for i, m in enumerate(keys):
            ci = [float(low[i]), float(high[i])]
            comparisons[m]["intervals"][name] = ci
            if name == "cross":
                comparisons[m].update(low=ci[0], high=ci[1])
    if len(axes) == 6:
        for i, m in enumerate(keys):
            # Constant differences give a degenerate bootstrap, not certainty.
            if np.ptp(diff[:, i]):
                comparisons[m]["raw_p"] = float(np.max(tails, axis=0)[i])
    return comparisons


def adjust_family(studies):
    """Holm across the full displayed family, including unavailable contrasts."""
    all_pairs = [p for study in studies for p in study["comparisons"].values()]
    running = 0
    for i, pair in enumerate(sorted(all_pairs, key=lambda p: p.get("raw_p", 1))):
        if "raw_p" in pair:
            running = min(1, max(running, (len(all_pairs)-i)*pair.pop("raw_p")))
            pair["adjusted_p"] = running
    return studies


def study(key, objective, unit, models, reference, rows, kind="historical"):
    eligible = [r for r in rows if not r["reason"]]
    stats = {m: _metrics(eligible, m, objective, len(rows)) for m in models}
    for m in models:
        stats[m]["issued"] = sum(r["models"].get(m) is not None for r in rows)
        if objective == "A":
            stats[m]["reviews"] = sum(r["models"].get(m) == 1 for r in rows)
    comparisons = _paired(eligible, models, reference, objective == "C")
    for m, pair in comparisons.items():
        if objective == "C":
            continue
        unresolved = [r for r in rows if r["actual"] is None and r["reason"] in
                      ("missing_outcome", "missing_peer", "missing_both", "missing_target",
                       "pending", "withheld", "deleted", "provider_error")
                      and r["models"].get(m) is not None and r["models"].get(reference) is not None]
        changed = sum(r["models"][m] != r["models"][reference] for r in unresolved)
        pair.update(unknown_switches=changed, missing=len(unresolved),
                    bounds=[rate(pair["wins"]-pair["losses"]+sign*changed, len(eligible)+len(unresolved))
                            for sign in (-1,1)])
        if objective == "A":
            severe = [r["models"] for r in eligible if r.get("serious")]
            pair.update(serious_gained=sum(x[m] > x[reference] for x in severe),
                        serious_lost=sum(x[m] < x[reference] for x in severe))
    return dict(key=key, objective=objective, unit=unit, kind=kind, models=models, reference=reference,
                rows=rows, stats=stats, comparisons=comparisons)
