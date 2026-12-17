"""Resample connected issuer groups including all shared peers. Every row has one vote."""

from collections import Counter
from decimal import Decimal as D
from functools import lru_cache

import numpy as np
from review import BASE, HERE, MODELS, PHASES, read, save


def connected(rows):
    # Merge disjoint sets incrementally. Assign the smallest included CIK to each component.
    parts = []
    for r in rows:
        team = {r["cik"], *r["peers"].split()}
        keep = []
        for block in parts:
            if block & team:
                team |= block
            else:
                keep.append(block)
        parts = [*keep, team]
    labels = {k: min(component) for component in parts for k in component}
    return [labels[r["cik"]] for r in rows]


@lru_cache(16)
def draw(n):
    return np.random.default_rng(1102).integers(n, size=(5000, n))


def estimates(rows, period, classes):
    counts = Counter(classes)
    labels = sorted(counts)
    bucket = {k: i for i, k in enumerate(labels)}
    observations = np.array(
        [[1, *(int(x[m] == x[period]) for m in MODELS)] for x in rows]
    )
    partition = np.zeros((len(counts), len(MODELS) + 1), dtype=np.int64)
    np.add.at(partition, [bucket[c] for c in classes], observations)
    total, first, *other = partition.sum(axis=0)
    report = {
        "n": total,
        "components": len(counts),
        "largest": max(counts.values()),
        "nine": first,
    }
    for k, number in zip(MODELS[1:], other):
        report[k] = number
        report["delta_" + k] = 100 * (first - number) / total
    if len(counts) > 1:
        size, main, *rivals = partition[draw(len(counts))].sum(axis=1).T
        for k, rival in zip(MODELS[1:], rivals):
            report["low_" + k], report["high_" + k] = np.percentile(
                100 * (main - rival) / size, [2.5, 97.5]
            )
    return report


def validate(rows, period, table, scope, outcome):
    for ref in MODELS[1:]:
        entry = table[period, scope, ref]
        assert outcome["n"] == int(entry["n"]) and outcome["nine"] == int(entry["hits"])
        assert outcome[ref] == int(entry["reference_hits"])
        assert outcome["components"] == int(entry["linked"]) and outcome[
            "largest"
        ] == int(entry["largest"])
        assert abs(float(entry["gain"]) * 100 - outcome["delta_" + ref]) < 1e-8
        for edge in ("low", "high"):
            if outcome["components"] > 1:
                assert (
                    abs(
                        float(entry["linked_" + edge]) * 100 - outcome[edge + "_" + ref]
                    )
                    < 1e-8
                )
            else:
                assert not entry["linked_" + edge]
        assert int(entry["corrected"]) == sum(
            r["nine"] == r[period] != r[ref] for r in rows
        )
        assert int(entry["spoiled"]) == sum(
            r["nine"] != r[period] == r[ref] for r in rows
        )
    for dimension in ("cik", "year", "sic"):
        extra = estimates(rows, period, [r[dimension] for r in rows])
        for ref in MODELS[1:]:
            check = table[period, scope, ref]
            assert extra["components"] == int(check[dimension + "_clusters"])
            for edge in ("low", "high"):
                origin = check[dimension + "_gain_" + edge]
                if origin:
                    assert abs(float(origin) * 100 - extra[edge + "_" + ref]) < 1e-8
                else:
                    assert extra["components"] <= 1


def diagnostics(rows, period):
    yield "all", rows
    yield (
        "matched",
        [x for x in rows if all(x[m] for m in ("next", "annual", "fourth"))],
    )
    if period == "next":
        for label in ("clear", "unembedded", "no_overlap"):
            yield label, [x for x in rows if x[label] == "1"]
        yield "both", [x for x in rows if x["unembedded"] == x["clear"] == "1"]
    else:
        for label in ("known_target", "seen_filing", "seen_peers", "new_group"):
            yield label, [x for x in rows if x["exposure"] == label]
    for m in ("0", "1"):
        yield "extreme_" + m, [x for x in rows if x["extreme"] == m]
    yield "no_assets", [x for x in rows if x["asset_event"] == "0"]
    yield "disagree", [x for x in rows if x["nine"] != x["third"]]


def main():
    rows = read(HERE / "grades.csv")
    summary, mechanism = [], []
    for phase in PHASES:
        expected = {
            (r["outcome"], r["scope"], r["reference"]): r
            for r in read(BASE / (phase + "-contrasts.csv"))
        }
        verified = set()
        for period in ("next", "annual", "fourth"):
            condition = [x for x in rows if x["phase"] == phase and x[period]]
            for label, group in diagnostics(condition, period):
                if not group:
                    continue
                result = estimates(group, period, connected(group))
                if (period, label, "v6") in expected:
                    validate(group, period, expected, label, result)
                    verified.update((period, label, k) for k in MODELS[1:])
                summary.append(dict(phase=phase, outcome=period, scope=label, **result))
            matched = [
                r for r in condition if r["annual"] and r["fourth"] and r["next"]
            ]
            mechanism.append(
                {
                    "phase": phase,
                    "outcome": period,
                    "n": len(condition),
                    "median_coverage": np.median(
                        [float(r["covered_sales"]) for r in matched]
                    ),
                    "hits": sum(r["nine"] == r[period] for r in matched),
                    "matched": len(matched),
                    "nine_correct_annual_wrong_both": sum(
                        r["nine"] == r["annual"]
                        and r["nine"] not in (r["next"], r["fourth"])
                        for r in matched
                    ),
                    "correct_annual_miss_period": sum(
                        r["nine"] == r["annual"] != r[period] for r in matched
                    ),
                    "pair_exposure": sum(int(r["debt_diff"]) > 0 for r in condition),
                    "pair_scores": sum(
                        r["score"] != r["pair_score"] for r in condition
                    ),
                    "pair_directions": sum(
                        r["v6"] != r["pair_direction"] for r in condition
                    ),
                    "outlay_exposure": sum(int(r["capex_diff"]) > 0 for r in condition),
                    "outlay_scores": sum(
                        r["score"] != r["other_score"] for r in condition
                    ),
                    "outlay_directions": sum(
                        r["v6"] != r["other_direction"] for r in condition
                    ),
                }
            )
        assert verified == set(expected)
        print(
            "Checked",
            phase,
            len(verified),
            "comparisons with paired intervals.",
            flush=True,
        )
    save("linked.csv", summary)
    save("mechanism.csv", mechanism)


def after_grading():
    # Two crossed inputs. Descriptive only, after observing the results.
    from review import SIGN

    cases = {p: read(BASE / f"{p}-grades.csv") for p in PHASES}
    for cohort in cases.values():
        for row in cohort:
            for rule, demand, earnings in (
                ("recent_growth", "third", "nine"),
                ("recent_margin", "nine", "third"),
            ):
                row[rule] = SIGN(
                    {
                        "sales": D(row[demand + "_growth"]),
                        "margin": D(row[earnings + "_margin"]),
                    }
                )
    for line in read(BASE / "components.csv"):
        stage, t, subset, m = (line[f] for f in ("phase", "outcome", "scope", "method"))
        data = [
            r
            for r in cases[stage]
            if r[t]
            and (
                subset == "all"
                or (subset == "no_explicit" and r["clear"] == "1")
                or (
                    subset == "same_groups"
                    and all(r[s] for s in ("next", "annual", "fourth"))
                )
            )
        ]
        assert len(data) == int(line["n"])
        assert sum(r[t] == r[m] for r in data) == int(line["hits"])
        assert sum({r[t], r[m]} == {"positive", "negative"} for r in data) == int(
            line["reversals"]
        )


if __name__ == "__main__":
    after_grading()
    main()
