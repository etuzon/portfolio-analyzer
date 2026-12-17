"""Independent paired statistics, coverage, calibration and power on exposed data only."""

from collections import Counter, defaultdict
from statistics import mean
import numpy as np
from scipy.stats import norm, binom
from support import *


def check(row, **values):
    for k, z in values.items():
        try:
            close(row[k], z)
        except AssertionError as e:
            raise AssertionError(
                (k, row.get("horizon"), row.get("method"), row[k], z)
            ) from e


def hist():
    data = defaultdict(list)
    for r in read("experiments.csv"):
        data[r["horizon"]].append(r)
    return data


def severe(x, y):
    return {x, y} == {"positive", "negative"}


def ratio(x, y):
    return x / y if y else None


def matrix(row, rr, m):
    n = len(rr)
    joint = Counter((r["actual"], r[m]) for r in rr)
    hits = sum(joint[c, c] for c in LABELS)
    rev = joint["positive", "negative"] + joint["negative", "positive"]
    a = []
    f = []
    for c in LABELS:
        correct = joint[c, c]
        actual = sum(r["actual"] == c for r in rr)
        predicted = sum(r[m] == c for r in rr)
        a.append(ratio(correct, actual))
        f.append(ratio(2 * correct, actual + predicted))
        assert predicted - correct == int(row[c + "_fp"]) and actual - correct == int(
            row[c + "_fn"]
        )
        for j in LABELS:
            assert joint[c, j] == int(row[c + "_as_" + j])
    check(
        row,
        n=n,
        hits=hits,
        severe=rev,
        accuracy=ratio(hits, n),
        balanced=mean(a) if None not in a else None,
        macro_f1=mean(f) if None not in f else None,
    )


peers = {(x["year"], x["cik"]): x for x in read("../cycle-11/selection.csv")}
eligible = defaultdict(list)
for r in read("expert_inputs.csv"):
    eligible[r["sic"]].append(r["cik"])


def blocks(rows, m):
    labels = {}
    for x in rows:
        k = x["cik"]
        extra = []
        if m in ("two", "three", "five"):
            extra = peers[x["year"], k][m].split()
        elif m in ("peer", "combined"):
            extra = x["text_peers"].split()
        elif m.startswith("expert"):
            extra = x["eligible"].split()
        elif m == "auto_two":
            extra = eligible[x["sic"]]
        group = [k, *x["peers"].split(), *extra]
        rep = labels.get(k, k)
        former = set(labels[i] for i in group if i in labels and labels[i] != rep)
        if former:
            labels = {i: rep if j in former else j for i, j in labels.items()}
        labels.update(dict.fromkeys(group, rep))
    return [labels[x["cik"]] for x in rows]


def bootstrap(row, rr, m, d):
    rng = np.random.default_rng(1212)
    crossed = None
    expected = {}
    for axis in ("linked", "year", "sic", "issuer"):
        names = (
            blocks(rr, m)
            if axis == "linked"
            else [x["cik" if axis == "issuer" else axis] for x in rr]
        )
        ids, inv = np.unique(names, return_inverse=True)
        n = len(ids)
        assert int(row[axis]) == n
        bounds = [None, None]
        if n > 1:
            sampled = rng.choice(n, (5000, n))
            masses = np.bincount(inv)
            gain = np.bincount(inv, weights=d)
            bounds = np.percentile(
                gain[sampled].sum(1) / masses[sampled].sum(1), [2.5, 97.5]
            )
            if axis in ("linked", "year"):
                weights = np.zeros((5000, n), np.int16)
                for j in range(n):
                    weights[np.arange(5000), sampled[:, j]] += 1
                if axis == "linked":
                    crossed = weights[:, inv]
                else:
                    mix = crossed * weights[:, inv]
                    den = mix.sum(1)
                    ok = den > 0
                    expected["cross_low"], expected["cross_high"] = np.percentile(
                        (mix * d).sum(1)[ok] / den[ok], [2.5, 97.5]
                    )
        expected[axis + "_low"], expected[axis + "_high"] = bounds
    check(row, **expected)


def measures(data):
    current = {h: [x for x in rs if x["year"] >= "2020"] for h, rs in data.items()}
    main = read("metrics.csv") + read("lag_metrics.csv") + read("following_metrics.csv")
    for row in main:
        h, m = row["horizon"], row["method"]
        attempts = current[h]
        if m.startswith("expert") or m == "auto_two":
            attempts = [x for x in attempts if x["reviewed"] == "1"]
        issued = [x for x in attempts if x[m]]
        graded = [x for x in issued if x["actual"]]
        available = sum(bool(x["actual"]) for x in attempts)
        matrix(row, graded, m)
        d = np.array(
            [
                int(x[m] == x["actual"]) - int(x["reference"] == x["actual"])
                for x in graded
            ],
            dtype=int,
        )
        w = int((d == 1).sum())
        loss = int((d == -1).sum())
        missing = sum(not x["actual"] and x[m] != x["reference"] for x in issued)
        check(
            row,
            attempted=len(attempts),
            issued=len(issued),
            coverage=ratio(len(issued), len(attempts)),
            available=available,
            missing_results=len(attempts) - available,
            wins=w,
            losses=loss,
            reference_hits=sum(x["reference"] == x["actual"] for x in graded),
            reference_severe=sum(severe(x["actual"], x["reference"]) for x in graded),
            unknown_disagreements=missing,
            gain=ratio(w - loss, len(graded)),
            worst_gain=ratio(w - loss - missing, len(issued)),
            best_gain=ratio(w - loss + missing, len(issued)),
        )
        bootstrap(row, graded, m, d)
    common = read("common.csv")
    for r in common:
        family = [
            x["method"]
            for x in common
            if x["horizon"] == r["horizon"] and x["panel"] == r["panel"]
        ]
        matrix(
            r,
            [
                x
                for x in current[r["horizon"]]
                if x["actual"] and all(x[z] for z in family)
            ],
            r["method"],
        )
    subs = read("subgroups.csv")
    for r in subs:
        m = r["method"]
        rr = [x for x in current[r["horizon"]] if x[r["dimension"]] == r["level"]]
        check(r, attempted=len(rr), issued=sum(bool(x[m]) for x in rr))
        matrix(r, [x for x in rr if x[m] and x["actual"]], m)
    print(
        len(main),
        "method rows and 5,000 paired cluster draws per usable axis, including crossed draws.",
        len(subs),
        "subgroup rows and",
        len(common),
        "common-support comparisons.",
    )


def calibration(data):
    cells = read("calibration.csv")
    scores = read("loss.csv")
    holds = read("abstention.csv")
    for a in scores:
        h, f = a["horizon"], a["dimension"]
        total = [r for r in data[h] if r["actual"]]
        train = [r for r in total if r["year"] <= "2018"]
        late = [r for r in total if r["year"] >= "2020"]
        brier = []
        gaps = []

        def values(rr):
            return [
                int(r["reference"] == r["actual"])
                for r in rr
                if r.get(f, "all") == cell["level"]
            ]

        for cell in (r for r in cells if r["horizon"] == h and r["dimension"] == f):
            earlier, current = values(train), values(late)
            p, q = ratio(sum(earlier), len(earlier)), ratio(sum(current), len(current))
            check(
                cell,
                train=len(earlier),
                train_hits=sum(earlier),
                estimate=p,
                n=len(current),
                hits=sum(current),
                rate=q,
            )
            if earlier and current:
                gap = abs(p - q)
                b = [(p - u) ** 2 for u in current]
                check(cell, brier=mean(b), absolute=gap)
                brier.extend(b)
                gaps.extend([gap] * len(b))
            else:
                check(cell, brier=None, absolute=None)
        check(
            a, available=len(late), graded=len(brier), brier=mean(brier), ece=mean(gaps)
        )
    for row in holds:
        m = row["method"]
        pop = [r for r in data[row["horizon"]] if r["year"] >= "2020"]
        lost = [r for r in pop if not r[m]]
        unknown = sum(not x["actual"] for x in lost)
        saved = sum(x["reference"] == x["actual"] for x in lost)
        wrong = len(lost) - unknown - saved
        check(
            row,
            attempts=len(pop),
            issued=len(pop) - len(lost),
            known_withheld=len(lost) - unknown,
            unknown_withheld=unknown,
            hits_withheld=saved,
            errors_avoided=wrong,
            break_even=ratio(saved, wrong),
            equal_value_net=wrong - saved,
            double_error_net=wrong * 2 - saved,
            severe_avoided=sum(severe(x["reference"], x["actual"]) for x in lost),
        )
        for k in ("positive", "negative"):
            check(
                row,
                **{
                    k + "_outcomes": sum(z["actual"] == k for z in lost),
                    k + "_hits": sum(z["actual"] == z["reference"] == k for z in lost),
                },
            )
    print(
        len(cells),
        "calibration bands,",
        len(scores),
        "scores,",
        len(holds),
        "withholding scenarios.",
    )


def power(data):
    rows = read("power.csv")
    previous = [
        x
        for x in read("../cycle-10/final-grades.csv")
        if x["sample"] == "final" and x["quarter"] == "1"
    ]
    for r in rows:
        h, name = r["cohort"].split("_")
        old = name == "acceleration"
        m = {"text": "peer", "group": "normalized", "acceleration": "accel"}[name]
        cases = [
            x
            for x in (previous if old else data[h])
            if x["year"] >= "2020" and x["actual"] and x[m]
        ]
        discord = sum(
            (x["actual"] == x[m]) != (x["actual"] == x["third" if old else "reference"])
            for x in cases
        )
        p = discord / len(cases)
        check(r, grades=len(cases), changed_hits=discord, discordance=p)
        a = float(r["alpha"])
        delta = float(r["delta"])
        if delta > p:
            assert not any(
                r[v] for v in ("exact_80", "asymptotic", "before", "exact_power")
            )
            continue
        approx = math.ceil(
            (
                (norm.isf(a / 2) * p**0.5 + norm.isf(0.2) * (p - delta * delta) ** 0.5)
                / delta
            )
            ** 2
        )
        assert approx == int(r["asymptotic"])

        def power_at(n):
            # For m discordant pairs find the greatest losing count with null lower-tail mass <= alpha/2.
            counts = np.arange(n + 1)
            counts = counts[binom.pmf(counts, n, p) > 1e-17]
            accept = np.zeros(len(counts), int)
            width = max(counts) // 2 + 1
            while width:
                step = 1 << (int(width).bit_length() - 1)
                guess = accept + step
                accept += step * (binom.cdf(guess - 1, counts, 0.5) <= a / 2)
                width = step - 1
            q = (p + delta) / (2 * p)
            tails = binom.cdf(accept - 1, counts, q) + binom.cdf(
                accept - 1, counts, 1 - q
            )
            return sum(binom.pmf(counts, n, p) * tails)

        size = int(r["exact_80"])
        lo, hi = power_at(size - 1), power_at(size)
        assert lo < 0.8 <= hi
        check(r, exact_at_asymptotic=power_at(approx), before=lo, exact_power=hi)
    z = norm.isf(0.025)

    def wilson(k, n):
        return (2 * k + z * z - z * math.sqrt(z * z + 4 * k * (1 - k / n))) / (
            2 * (n + z * z)
        )

    minimum = next(v for v in range(31) if wilson(v, 30) >= 0.75)
    print(
        len(rows),
        "power designs. Wilson lower bound at 30 grades needs",
        minimum,
        "hits to reach 75%. Previous and passing lower bounds",
        round(wilson(minimum - 1, 30), 4),
        round(wilson(minimum, 30), 4),
    )


if __name__ == "__main__":
    data = hist()
    power(data)
    calibration(data)
    from lags import compare

    compare(data)
    data["following_year"] = read("following.csv")
    measures(data)
