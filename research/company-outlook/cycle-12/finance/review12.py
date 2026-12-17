"""Independent arithmetic review of supplied files. No forecast or outcome acquisition."""

import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal as D
from math import ceil, isclose, sqrt
from statistics import median


def read(name):
    with open(name, newline="") as f:
        return list(csv.DictReader(f))


def equal(x, y):
    if x == "" or y is None:
        assert x == "" and y is None, (x, y)
    else:
        assert isclose(float(x), float(y), abs_tol=1e-10), (x, y)


def d(x):
    return D(x) if x else None


def match():
    profiles = {(r["year"], r["cik"]): r for r in read("../../cycle-11/inputs.csv")}
    accepted = {}
    for name in ["annual", "quarter"]:
        annual = name == "annual"
        fields = dict(zip(["sales", "prior", "ni"], ["qs", "qp", "qn"]))
        if annual:
            fields = {
                k: k
                for k in [
                    "sales",
                    "prior",
                    "ni",
                    "old",
                    "cfo",
                    "capex",
                    "debt",
                    "assets",
                    "liabs",
                ]
            }
        ok = verified = partial = focus = 0
        entries = read("../" + name + "_match.csv")
        for r in entries:
            k = (r["year"], r["cik"])
            old = profiles[k]
            assert r["accession"] == old["a" if annual else "q"]
            amounts = all(r[a] and d(r[a]) == d(old[b]) for a, b in fields.items())
            focus += int(amounts)
            if r["matched"] == "1":
                assert amounts and not r["issues"]
                ok += 1
                accepted[name, *k] = True
            else:
                assert r["issues"]
            if r["normalized_ok"] == "1":
                assert r["matched"] == "1" and not r["scope"]
                assert d(r["group"]) == d(old["group" if annual else "qg"])
                if annual:
                    assert d(r["oldgroup"]) == d(old["oldgroup"])
                if r["group"] and r["nci"]:
                    assert d(r["group"]) - d(r["nci"]) == d(r["ni"])
                verified += 1
                partial += int(not r["group"] or (annual and not r["oldgroup"]))
        print(
            name,
            len(entries),
            "amount-only,structural,scope,mixed-or-owner",
            focus,
            ok,
            verified,
            partial,
        )
    return accepted


def direction(a, b):
    i, j = D("1.0000000001"), D("0.5000000001")
    return (
        "positive"
        if a > i and b > j
        else "negative"
        if a < -i and b < -j
        else "neutral"
    )


def signal(m, period, strict=False):
    ratios = []
    profits = []
    for r in m:
        sales, base, income = (
            d(r[period + "_" + k])
            for k in ("sales", "prior_sales", "profit_loss" if strict else "net_income")
        )
        if income is None and strict:
            return "", None, None
        assert min(sales, base) > 0
        ratios.append(100 * sales / base)
        profits.append(100 * income / sales)
    a, b = (v[0] - median(v[1:]) for v in (ratios, profits))
    return direction(a, b), a, b


def forward():
    members = defaultdict(dict)
    for m in read("../forward/members.csv"):
        assert m["cik"] not in members[m["target"]]
        members[m["target"]][m["cik"]] = m
    rows = read("../forward/forecasts.csv")
    observed = set()
    for r in rows:
        t, h = r["cik"], r["horizon"]
        assert (t, h) not in observed
        observed.add((t, h))
        ids = [t, *r["peers"].split()]
        assert len(ids) == len(set(ids)) == len(members[t]) >= 3
        m = [members[t][k] for k in ids]
        assert len({(i["currency"], i["taxonomy"]) for i in m}) == 1
        assert r["status"] == "pending"
        assert r["neutral"] == "neutral" and r["persistence"] == signal(m, "annual")[0]
        if r["cohort"] == "foreign":
            assert h.startswith("FY_") and not any(
                r[k] for k in ("third", "nine", "agreement", "second", "accel")
            )
            basis, base, other = "annual", "persistence", "neutral"
        else:
            a, g, n = signal(m, "q3")
            b = signal(m, "nine")[0]
            c, x, _ = signal(m, "q2")
            assert (a, b, c) == (r["third"], r["nine"], r["second"])
            assert r["agreement"] == (a if a == b else "")
            assert r["accel"] == direction((3 * g - x) / 2, n)
            basis, base, other = {
                "FY_2026": ("nine", "nine", "persistence"),
                "FY_2027": ("annual", "persistence", "nine"),
            }.get(h, ("q3", "third", "nine"))
        assert (base, other) == (r["primary_method"], r["benchmark_method"])
        assert (r["primary"], r["benchmark"]) == (r[base], r[other])
        assert signal(m, basis, True)[0] == r["strict"]
    print(
        "Forward",
        len(rows),
        len(members),
        "agreement/strict",
        sum(bool(r["agreement"]) for r in rows),
        sum(bool(r["strict"]) for r in rows),
    )


def historical(accepted):
    series = defaultdict(list)
    for r in read("../experiments.csv"):
        h = r["horizon"]
        series[h].append(r)
        b = r["reference"]
        assert b == r["v6" if h == "annual" else "third"]
        a = [r["nine"], r["persistence"]]
        assert int(r["tier"]) == a.count(b)
        safe = (
            bool(a.count(b))
            and r["delete"] != "unstable"
            and not any({b, x} == {"positive", "negative"} for x in a)
        )
        assert (r["support"] == "standard") == safe
        assert r["restricted"] == (b if safe and r["evidence"] == "limited" else "")
        eligible = all(
            ("annual" if h == "annual" else "quarter", r["year"], k) in accepted
            for k in [r["cik"], *r["peers"].split()]
        )
        assert r["verified"] == (b if eligible else "")
    current = {k: [i for i in v if i["year"] >= "2020"] for k, v in series.items()}
    metrics = read("../metrics.csv")
    for mr in metrics:
        h, m = mr["horizon"], mr["method"]
        sub = m.startswith("expert") or m == "auto_two"
        pop = [r for r in current[h] if not sub or r["reviewed"] == "1"]
        calls = [r for r in pop if r[m]]
        graded = [r for r in calls if r["actual"]]
        assert [len(pop), len(calls), len(graded)] == [
            int(mr[t]) for t in ("attempted", "issued", "n")
        ], m
        equal(mr["coverage"], len(calls) / len(pop))
        c = Counter(
            (r[m] == r["actual"], r["reference"] == r["actual"]) for r in graded
        )
        wins, losses = c[True, False], c[False, True]
        unresolved = sum(not r["actual"] and r[m] != r["reference"] for r in calls)
        assert unresolved == int(mr["unknown_disagreements"])
        for metric, adjust in [("best_gain", unresolved), ("worst_gain", -unresolved)]:
            equal(mr[metric], (wins - losses + adjust) / len(calls) if calls else None)
        severe = sum({r["actual"], r[m]} == {"negative", "positive"} for r in graded)
        assert [wins, losses, c[True, True] + wins, c[True, True] + losses, severe] == [
            int(mr[t]) for t in ("wins", "losses", "hits", "reference_hits", "severe")
        ]
        if graded:
            equal(mr["accuracy"], (c[True, True] + wins) / len(graded))
            equal(mr["gain"], (wins - losses) / len(graded))
        if h in ("annual", "q1") and m in (
            "verified",
            "verified_group",
            "expert",
            "expert_both",
            "restricted",
            "supported",
        ):
            print(
                h,
                m,
                len(pop),
                len(calls),
                len(graded),
                "hits,wins,losses",
                mr["hits"],
                wins,
                losses,
            )
    bands = read("../calibration.csv")
    for r in bands:
        h, dim, lev = r["horizon"], r["dimension"], r["level"]
        train, test = (
            [
                int(i["actual"] == i["reference"])
                for i in series[h]
                if i["actual"]
                and (dim == "constant" or i[dim] == lev)
                and (i["year"] <= "2018" if early else i["year"] >= "2020")
            ]
            for early in (True, False)
        )
        assert [len(train), sum(train), len(test), sum(test)] == [
            int(r[t]) for t in ("train", "train_hits", "n", "hits")
        ]
        if train and test:
            p = sum(train) / len(train)
            equal(r["estimate"], p)
            equal(r["brier"], p * p + (1 - 2 * p) * sum(test) / len(test))
            equal(r["absolute"], abs(sum(test) / len(test) - p))
    for r in read("../loss.csv"):
        valid = [
            i
            for i in bands
            if i["dimension"] == r["dimension"]
            and i["horizon"] == r["horizon"]
            and i["train"] != "0"
            and i["n"] != "0"
        ]
        n = sum(int(x["n"]) for x in valid)
        assert int(r["graded"]) == n
        for k, x in [("brier", "brier"), ("ece", "absolute")]:
            equal(
                r[k], sum(float(i[x]) * int(i["n"]) for i in valid) / n if n else None
            )
    for r in read("../abstention.csv"):
        pop = [i for i in current[r["horizon"]] if i["actual"] and not i[r["method"]]]
        hit = sum(i["actual"] == i["reference"] for i in pop)
        assert (
            int(r["hits_withheld"]) == hit
            and int(r["errors_avoided"]) == len(pop) - hit
        )
    for h, rr in current.items():
        print(
            h,
            "standard with flagged evidence / unavailable deletion",
            sum(r["support"] == "standard" and r["evidence"] != "limited" for r in rr),
            sum(
                r["support"] == "standard" and r["delete"] == "unavailable" for r in rr
            ),
        )
    print("metrics,bands", len(metrics), len(bands))


def peers():
    with open("../peers/review.json") as f:
        p = json.load(f)
    byid = {(x["target"], x["candidate"]): x for x in p["pairs"]}
    tally = Counter()
    for m in read("second.csv"):
        r = byid[m["target"], m["candidate"]]
        a, b = r["grade"], m["grade"]
        tally[a, b] += 1
        if a != b:
            print("disagree", r["target_code"], r["candidate_code"], a, b)
    print("peer grades", tally)


def power():
    import numpy as np
    from scipy.stats import binom, norm

    rows = read("../power.csv")
    for r in rows:
        p = int(r["changed_hits"]) / int(r["grades"])
        a, delta = map(float, (r["alpha"], r["delta"]))
        if delta > p:
            assert not r["asymptotic"] and not r["exact_80"]
            continue
        n = ceil(
            (norm.isf(a / 2) * sqrt(p) + norm.ppf(0.8) * sqrt(p - delta**2)) ** 2
            / delta**2
        )
        assert n == int(r["asymptotic"])
        size = int(r["exact_80"])
        # Enumerate both rejection tails using a direct critical-count search.
        for count, k in [
            (size, "exact_power"),
            (size - 1, "before"),
            (n, "exact_at_asymptotic"),
        ]:
            m = np.arange(1, count + 1)
            lo, hi = np.full_like(m, -1), m // 2 + 1
            while max(hi - lo) > 1:
                x = (lo + hi) // 2
                reject = binom.cdf(x, m, 0.5) * 2 <= a
                lo = np.where(reject, x, lo)
                hi = np.where(reject, hi, x)
            q = (p + delta) / (2 * p)
            v = np.sum(
                binom.pmf(m, count, p) * (binom.cdf(lo, m, q) + binom.cdf(lo, m, 1 - q))
            )
            equal(r[k], v)
    print("power scenarios", len(rows))


def experts():
    data = {
        r["cik"]: r for r in read("../../cycle-11/inputs.csv") if r["year"] == "2024"
    }
    corrected = {
        1062231: 2811700000 - 42800000,
        1411207: 2518000000 - 15000000,
        1881487: 1107900000 - 39400000,
    }
    for r in read("../expert_bridges.csv"):
        if r["carrying_alternative"]:
            assert d(r["carrying_alternative"]) == corrected[int(r["cik"])]
        if int(r["cik"]) == 1175454:
            assert (d(r["original_sales"]), d(r["prior"])) == (
                (3757719000, 3427129000)
                if r["annual"] == "1"
                else (1029197000, 970892000)
            )
    rows = read("../expert_recheck.csv")
    for row in rows:
        for kind in (
            "base",
            "expert",
            "checked",
            "both",
            "checked_partial",
            "both_partial",
        ):
            changed = kind not in ("base", "expert")
            partial = kind.endswith("_partial")
            ids = [
                row["cik"],
                *row[
                    "proposed"
                    if kind == "expert" or kind.startswith("both")
                    else "peers"
                ].split(),
            ]
            if changed and set(ids) & set(row["unsupported"].split()):
                assert not row[kind]
                continue
            features = []
            for ident in ids:
                r = data[ident]
                if row["horizon"] == "annual":
                    s, p, n, o, c, k, b, a, l = [
                        d(r[x])
                        for x in (
                            "sales",
                            "prior",
                            "ni",
                            "old",
                            "cfo",
                            "capex",
                            "debt",
                            "assets",
                            "liabs",
                        )
                    ]
                    if partial and r["group"] and r["oldgroup"]:
                        n, o = d(r["group"]), d(r["oldgroup"])
                    if changed:
                        b = corrected.get(int(ident), b)
                    features.append(
                        [
                            100 * s / p,
                            100 * n / o,
                            100 * n / s,
                            100 * (c - abs(k)) / s,
                            -100 * b / s,
                            a / l,
                            100 * (n / s - o / p),
                        ]
                    )
                else:
                    s, p, n = (
                        d(r["qs"]),
                        d(r["qp"]),
                        d(r["qg"] if partial and r["qg"] else r["qn"]),
                    )
                    features.append([100 * s / p, 100 * n / s])
            gaps = [v[0] - median(v[1:]) for v in zip(*features, strict=True)]
            if len(gaps) == 2:
                call = direction(*gaps)
            else:
                pts = sum(
                    round(max(0, min(w, w * (1 + float(g) / scale) / 2)), 1)
                    for w, scale, g in zip(
                        (12, 10, 10, 5, 2, 1, 5),
                        (20, 30, 20, 15, 30, 0.8, 5),
                        gaps,
                        strict=True,
                    )
                )
                score = round(pts * 100 / 45, 1)
                call = (
                    "positive"
                    if score >= 65
                    else "negative"
                    if score < 35
                    else "neutral"
                )
            assert row[kind] == call, (kind, row["cik"], call, row[kind])
    for h in ("annual", "fourth", "q1", "q2"):
        matched = [
            r
            for r in rows
            if r["horizon"] == h and r["checked"] and r["both"] and r["actual"]
        ]
        print(
            "expert",
            h,
            len(matched),
            [
                sum(r[x] == r["actual"] for r in matched)
                for x in (
                    "base",
                    "checked",
                    "expert",
                    "both",
                    "checked_partial",
                    "both_partial",
                )
            ],
        )


if __name__ == "__main__":
    experts()
    forward()
    peers()
    historical(match())
    power()
