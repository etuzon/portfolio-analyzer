"""Post-grading design sensitivities. No new calls or gate changes."""

from collections import Counter, defaultdict
from math import comb, ceil, sqrt
from statistics import NormalDist
import numpy as np
from sources10 import store, rows, ids, SAMPLE
from statistics10 import sets, boot, summary, linked
from model10 import CAND, BASE


def count_overlaps(pool):
    # Each pair of calls once, even if all members repeat.
    seen = defaultdict(set)
    pairs = Counter()
    for i, r in enumerate(pool):
        for k in ids(r):
            for j in seen[k]:
                pairs[j, i] += 1
            seen[k].add(i)
    return pairs


def overlap(pool):
    pairs = count_overlaps(pool)
    all_ids = [k for r in pool for k in ids(r)]
    blocks = Counter(r["cik"] for r in linked(pool))
    industry = Counter(r["sic"] for r in pool)
    year = Counter(r["year"] for r in pool)
    return dict(
        calls=len(pool),
        targets=len(set(r["cik"] for r in pool)),
        members=len(set(all_ids)),
        reused_ciks=sum(n > 1 for n in Counter(all_ids).values()),
        max_appearances=max(Counter(all_ids).values()),
        pairs=comb(len(pool), 2),
        overlapping_pairs=len(pairs),
        share_two_or_more=sum(v >= 2 for v in pairs.values()),
        within_origin_shared=sum(pool[i]["year"] == pool[j]["year"] for i, j in pairs),
        same_sic_pairs=sum(comb(n, 2) for n in industry.values()),
        same_year_pairs=sum(comb(n, 2) for n in year.values()),
        year_count=len(year),
        industries=len(industry),
        linked=len(blocks),
        largest=max(blocks.values()),
        effective_equal_weight=len(pool) ** 2 / sum(n * n for n in blocks.values()),
    )


def crossed(pool, axis):
    # Cross two independent cluster draw vectors, with replacement. No fitting.
    # Separately by year and either four-digit SIC or full connectivity.
    left = (
        [x["cik"] for x in linked(pool)]
        if axis == "linked"
        else [x["sic"] for x in pool]
    )
    right = [x["year"] for x in pool]

    def matrix(keys, rng):
        order = {k: i for i, k in enumerate(sorted(set(keys)))}
        c = len(order)
        if c < 2:
            raise ValueError("No variation")
        return rng.multinomial(c, np.repeat(1 / c, c), size=5000)[
            :, [order[k] for k in keys]
        ]

    rng = np.random.default_rng(1102)
    weights = matrix(left, rng) * matrix(right, rng)
    diff = np.array(
        [int(x["accel"] == x["actual"]) - int(x["third"] == x["actual"]) for x in pool]
    )
    sizes = weights.sum(axis=1)
    dist = (weights @ diff)[sizes > 0] / sizes[sizes > 0]
    l, h = np.quantile(dist, [0.025, 0.975])
    return dict(
        axis=axis + " and year",
        groups=len(set(left)),
        years=len(set(right)),
        n=len(pool),
        draws=len(dist),
        gain=float(diff.mean()),
        low=float(l),
        high=float(h),
    )


def feasible(pool):
    for m in CAND:
        for ref in BASE:
            usable = [r for r in pool if r[m] and r[ref]]
            if not usable:
                continue
            diffs = [r for r in usable if r[m] != r[ref]]
            yield dict(
                sample=pool[0]["sample"],
                model=m,
                reference=ref,
                n=len(usable),
                changes=len(diffs),
                max_possible_gain=len(diffs) / len(usable),
                minimum_two_sided_p=min(1.0, 2.0 ** (1 - len(diffs))),
                changed_ciks=" ".join(r["cik"] for r in diffs),
            )


def plans(paired):
    p = sum(
        (r["accel"] == r["actual"]) != (r["third"] == r["actual"]) for r in paired
    ) / len(paired)
    z = NormalDist()
    for d in [0.03, 0.05]:
        n = ceil(
            ((z.inv_cdf(0.975) * sqrt(p) + z.inv_cdf(0.80) * sqrt(p - d * d)) / d) ** 2
        )
        for m, rho in [(1, 0), (4, 0.1), (10, 0.1), (10, 0.3)]:
            effect = 1 + (m - 1) * rho
            for observed in (1, 0.75):
                yield dict(
                    one_hit_rate=p,
                    effect=d,
                    independent=n,
                    cluster_size=m,
                    icc=rho,
                    design_effect=effect,
                    retention=observed,
                    target_issued=ceil(n * effect / observed / m) * m,
                )


def estimate_robustness():
    panels = sets()
    blocks = []
    crossed_results = []
    cliff = []
    omissions = []
    sensitivity = []
    for name, pool in panels.items():
        graded = [r for r in pool if r["actual"]]
        matched = [r for r in graded if r["accel"]]
        for eligibility, subset in [
            ("all", pool),
            ("graded", graded),
            ("paired", matched),
        ]:
            blocks.append(dict(panel=name, eligibility=eligibility, **overlap(subset)))
        for axis in ("sic", "linked"):
            crossed_results.append(dict(panel=name, **crossed(matched, axis)))
        for dim in ("year", "sic", "linked"):
            labels = (
                [r["cik"] for r in linked(matched)]
                if dim == "linked"
                else [r[dim] for r in matched]
            )
            deltas = []
            for exclude in sorted(set(labels)):
                sub = [r for r, k in zip(matched, labels) if k != exclude]
                diff = sum(
                    int(r["accel"] == r["actual"]) - int(r["third"] == r["actual"])
                    for r in sub
                )
                deltas.append(diff / len(sub))
            omissions.append(
                dict(panel=name, axis=dim, min_gain=min(deltas), max_gain=max(deltas))
            )
        # Every sensitivity retains the registered predictions and labels.
        if name == "final":
            finance = {
                (r["year"], r["cik"]): r
                for r in rows(store.HERE / "finance/exposure.csv")
                if r["panel"] == "final"
            }
            isolated = {
                (r["year"], r["cik"])
                for r in store.entries("recruitment-exposure.csv")
                if int(r["isolated"])
            }
            for criterion, discard in [
                ("no_prior_explicit", ["prior_explicit"]),
                ("no_prior_exact", ["prior_explicit", "prior_derived"]),
                ("no_exact_any_saved", ["any_explicit", "any_derived"]),
                ("strict_saved", ["any_explicit", "any_derived", "any_aggregate"]),
                ("outside_screens", []),
            ]:
                subset = []
                for r in matched:
                    key = r["year"], r["cik"]
                    if (
                        not any(int(finance[key][k]) for k in discard)
                        if discard
                        else key in isolated
                    ):
                        subset.append(r)
                ci = boot(subset, ["accel", "third"])["third"]
                sensitivity.append(
                    dict(
                        criterion=criterion,
                        n=len(subset),
                        accel_hits=summary(subset, "accel")["hits"],
                        third_hits=summary(subset, "third")["hits"],
                        **{
                            k: v
                            for k, v in ci.items()
                            if k not in ("linked_clusters", "year_clusters")
                        },
                        **overlap(subset),
                    )
                )
            store.write("sample-plan.csv", plans(matched))
    for panel in SAMPLE:
        pool = list(store.entries(panel + ".csv"))
        blocks.append(dict(panel=panel, eligibility="pending", **overlap(pool)))
        cliff.extend(feasible(pool))
    store.write("profile.csv", blocks)
    store.write("crossed.csv", crossed_results)
    store.write("leave-out.csv", omissions)
    store.write("feasibility.csv", cliff)
    store.write("sensitivity.csv", sensitivity)


if __name__ == "__main__":
    store.recorded("final", "final-results.sha256")
    estimate_robustness()
