"""Independent Cycle 30 arithmetic. Read only the frozen exposed US ledger."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from datetime import date
from decimal import Decimal as D
from pathlib import Path
from statistics import median

import numpy as np

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parents[2] / "ledger.csv"
DIGEST = "35ba5e44b279fef97aeeed047bb00d4932bdb92794c061cfd72a1f7999bf6dba"
PERIODS = ("q1", "q2", "q3", "nine", "annual")
INPUTS = (*PERIODS, "median", "shared", "flat")
AXES = ("year", "group", "sector", "id")
STATS = ("mae", "median", "bias", "direction_pp")
YEARS = {str(y): n for y, n in enumerate([51, 63, 66, 87, 65], 2020)}


def num(r, field):
    x = D(r[field])
    assert x.is_finite(), (r["id"], r["year"], field)
    return x


def target(r):
    return 100 * (num(r, "op") - num(r, "prev_op")) / num(r, "prev_sales")


def reconcile(r, index):
    """Verify control identities and filing keys on common support only."""
    y = int(r["year"])
    assert date(y + 2, 1, 1) <= date.fromisoformat(r["published"]) <= date(y + 2, 6, 30)
    assert not r["missing"] and min(num(r, f) for f in ("prev_sales", "sales")) > 0
    assert target(r) == num(r, "out_profit")
    assert f"/data/{int(r['id'])}/" in r["outcome"]
    assert all(r[k] for k in AXES)
    assert num(r, "c_profit_flat") == 0
    assert num(r, "c_profit_median") == median(num(r, "c_profit_" + p) for p in PERIODS[:3])
    assert num(r, "c_profit_q3") == 100 * (
        num(r, "raw_op") - num(r, "raw_prev_op")
    ) / num(r, "raw_prev_sales")
    assert all(r[p + "_date"] for p in PERIODS)
    assert r["q1_date"] < r["q2_date"] < r["q3_date"]
    for p in PERIODS:
        growth = num(r, p + "_sales")
        assert growth > -100 and growth == num(r, "c_sales_" + p)
        # Delta operating margin + current margin times sales growth.
        implied = num(r, p + "_pp") + num(r, p + "_margin") * growth / 100
        assert abs(implied - num(r, "c_profit_" + p)) < D("1e-22")
    if r["c_profit_product"]:
        peers = r["product_ids"].split()
        assert len(set(peers)) == len(peers) >= 2 and r["id"] not in peers
        others = [index[peer, r["year"]] for peer in peers]
        assert all(o["q3_date"] < r["decision"] for o in others)
        assert median(num(o, "c_profit_q3") for o in others) == num(r, "c_profit_product")


def membership():
    assert hashlib.sha256(LEDGER.read_bytes()).hexdigest() == DIGEST
    with LEDGER.open(newline="") as f:
        us = [r for r in csv.DictReader(f) if r["sample"] == "US"]
    index = {(r["id"], r["year"]): r for r in us}
    assert len(index) == len(us) == 781
    counts, overlap, gaps = Counter(), Counter(), Counter()
    matched, unknown = [], []
    for r in us:
        y = int(r["year"])
        cut = date(y, 12, 12)
        assert r["year"] in YEARS and date.fromisoformat(r["decision"]) == cut
        for p in PERIODS:
            if r[p + "_date"]:
                assert date(y, 1, 1) <= date.fromisoformat(r[p + "_date"]) < cut
                assert f"/data/{int(r['id'])}/" in r[p + "_url"]
        if r["peer_date"]:
            assert date.fromisoformat(r["peer_date"]) < cut
        assert r["nine_date"] == r["q3_date"] != "" and r["q3_url"] == r["nine_url"]
        curr, prev = num(r, "raw_sales"), num(r, "raw_prev_sales")
        assert min(curr, prev) > 0 and num(r, "nine_sales") > -100
        assert num(r, "q3_sales") == 100 * (curr - prev) / prev
        assert bool(r["raw_gross"]) == bool(r["raw_prev_gross"])
        gross = bool(r["raw_gross"])
        controls = all(r["c_profit_" + p] for p in INPUTS)
        label = all(r[k] for k in ("sales", "prev_sales", "op", "prev_op", "published", "outcome"))
        assert label == bool(r["out_profit"]) == (not r["missing"])
        overlap[f"gross={int(gross)},controls={int(controls)},outcome={int(label)}"] += 1
        if not gross:
            counts["input"] += 1
            continue
        gm_change = 100 * (num(r, "raw_gross") / curr - num(r, "raw_prev_gross") / prev)
        assert abs(gm_change - num(r, "gross_pp")) < D("1e-22")
        if not controls:
            counts["control"] += 1
            continue
        for p in INPUTS:
            num(r, "c_profit_" + p)
        if not label:
            counts["outcome"] += 1
            gaps[r["missing"]] += 1
            unknown.append(r)
            continue
        reconcile(r, index)
        matched.append(r)
    matched.sort(key=lambda r: (r["year"], r["id"]))
    assert counts == {"input": 396, "control": 19, "outcome": 34}
    assert Counter(r["year"] for r in matched) == YEARS
    distinct = {k: len({r[k] for r in matched}) for k in AXES}
    assert distinct == {"id": 163, "year": 5, "group": 47, "sector": 49}
    assert sum(bool(r["c_profit_product"]) for r in matched) == 17
    keys = "\n".join(r["year"] + "," + r["id"] for r in matched)
    audit = dict(attempts=len(us), matched=len(matched), excluded=counts, unknown=gaps,
                 cells=overlap, distinct=distinct, years=YEARS, key_hash=hashlib.sha256(keys.encode()).hexdigest(),
                 first=keys.splitlines()[0], last=keys.splitlines()[-1])
    return audit, matched, unknown


def calls(r, product=False):
    gm0 = num(r, "raw_prev_gross") / num(r, "raw_prev_sales")
    gm1 = num(r, "raw_gross") / num(r, "raw_sales")
    q3 = num(r, "q3_sales")
    nine = num(r, "nine_sales")
    f = {"prior": gm0 * nine, "flat": D(0)}
    for k in ("q3", "nine", "annual", "median", "shared"):
        f[k] = num(r, "c_profit_" + k)
    f["cycle19"] = gm1 * q3
    f["cycle22"] = sum(num(r, "c_profit_" + p) for p in PERIODS[:3]) / 3
    f["swap_growth"] = gm0 * q3
    f["swap_margin"] = gm1 * nine
    if product:
        f["product"] = num(r, "c_profit_product")
    return f


def sign(x):
    return (x > 0) - (x < 0)


def score(rows, product=False):
    """Rows are paired. Count wins and signs in signed decimal units before conversion."""
    forecasts = [calls(r, product) for r in rows]
    models = list(forecasts[0])
    errors, hits, wlt = [], [], []
    for r, pred in zip(rows, forecasts):
        y = target(r)
        errors.append([v - y for v in pred.values()])
        hits.append([sign(v) == sign(y) for v in pred.values()])
        wlt.append([sign(abs(e) - abs(errors[-1][0])) for e in errors[-1]])
    e = np.array(errors, dtype=float)
    h = np.array(hits, dtype=int)
    w = np.array(wlt)
    ab = np.abs(e)

    def panel(i):
        stats = np.stack([ab[i].mean(0), np.median(ab[i], axis=0),
                          e[i].mean(0), 100 * h[i].mean(0)], axis=1)
        return {name: dict(zip(STATS, m.tolist()), hits=int(h[i, j].sum()),
                           wlt=[int((w[i, j] == s).sum()) for s in (1, -1, 0)])
                for j, (name, m) in enumerate(zip(models, stats))}

    def values(k):
        return np.array([r[k] for r in rows])

    within = {yr: panel(values("year") == yr) for yr in YEARS}
    summary = dict(n=len(rows), all=panel(slice(None)), within=within,
                   distinct={k: len(set(values(k))) for k in AXES},
                   years=Counter(r["year"] for r in rows))
    if product:
        return summary
    delta = ab[:, :1] - ab
    omissions = {}
    for k in AXES:
        codes = values(k)
        omitted = {v: delta[codes != v].mean(0) for v in sorted(set(codes))}
        omissions[k] = {}
        for j, name in enumerate(models):
            x = {str(v): float(d[j]) for v, d in omitted.items()}
            omissions[k][name] = dict(low=min(x.values()), high=max(x.values()),
                                      low_at=min(x, key=x.get), high_at=max(x, key=x.get),
                                      improved=sum(d < 0 for d in x.values()), n=len(x))
    summary["omissions"] = omissions
    # Directly repeat each row by the product of its two draw multiplicities.
    # The ordinary median of the expanded rows includes both middle values.
    rng = np.random.default_rng(301217)
    axes = [np.unique(values(k), return_inverse=True) for k in ("group", "year")]
    samples = []
    for _ in range(10000):
        ix = np.arange(len(rows))
        for keys, code in axes:
            n = len(keys)
            draw = rng.integers(n, size=n)
            ix = np.repeat(ix, np.bincount(draw, minlength=n)[code[ix]])
        if ix.size:
            s = np.stack([ab[ix].mean(0), np.median(ab[ix], axis=0),
                          e[ix].mean(0), 100 * h[ix].mean(0)], axis=1)
            samples.append(s[0] - s)
    lo, hi = np.quantile(samples, [.025, .975], axis=0)
    summary["draws"] = len(samples)
    summary["intervals"] = {name: dict(zip(STATS, zip(lo[j].tolist(), hi[j].tolist())))
                            for j, name in enumerate(models)}
    return summary


def sensitivity(matched, unknown):
    # |f - y| - |y| is between -|f| and |f| for every unknown y.
    total = sum(abs(calls(r)["prior"] - target(r)) - abs(target(r)) for r in matched)
    radius = sum(abs(calls(r)["prior"]) for r in unknown)
    n = len(matched) + len(unknown)
    return dict(n=n, total=float(total), radius=float(radius),
                bounds=[float((total - radius) / n), float((total + radius) / n)],
                break_even_unknown_mean=float(-total / len(unknown)),
                negative_gross_prior=sum(num(r, "raw_prev_gross") < 0 for r in matched),
                negative_gross_current=sum(num(r, "raw_gross") < 0 for r in matched))


def compare_archive(results, matched):
    """Map independent results to the supplied interchange format only after scoring."""
    core = results["core"]
    audit = results["coverage"]
    renames = {"prior": "candidate", "cycle19": "fixed19", "cycle22": "history_mean",
               "swap_growth": "prior_q3", "swap_margin": "current_nine"}

    def names(k):
        return renames.get(k, k)

    def format_stats(panel):
        stats = {}
        for k, v in panel.items():
            wins, losses, ties = v["wlt"]
            stats[names(k)] = dict(mae=v["mae"], median=v["median"], bias=v["bias"],
                                   correct_sign=v["hits"], candidate_wins=wins, losses=losses,
                                   ties=ties, candidate_minus_control=panel["prior"]["mae"] - v["mae"])
        return stats

    def limits(d):
        return [d["low"], d["high"]]

    single = format_stats(core["all"])
    products = format_stats(results["product"]["all"])
    mean_stats = single.pop("history_mean")
    products.pop("history_mean")
    omissions = {key: {names(k): limits(d) for k, d in pairs.items() if k != "prior"}
                 for key, pairs in core["omissions"].items()}
    intervals = {names(k): d for k, d in core["intervals"].items() if k != "prior"}
    stability = {k: dict(count=audit["distinct"][k], omit_range=omissions[k]["flat"])
                 for k in ("year", "group", "sector")}
    stability.update(draws=core["draws"], interval=intervals["flat"]["mae"])
    fields = ("name", "id", "year", "q3_url", "q3_date", "raw_prev_gross", "raw_prev_sales",
              "c_sales_nine", "outcome", "published", "op", "prev_op", "prev_sales")
    examples = [dict({k: r[k] for k in fields}, forecast=v["prior"], actual=v["y"])
                for r, v in zip((matched[0], matched[-1]), results["examples"], strict=True)]
    excluded = audit["excluded"]
    primary = dict(attempts=audit["attempts"], matched=audit["matched"], core=single,
                   stability=stability, product_n=results["product"]["n"], product=products,
                   examples=examples, exclusions={"missing leverage input": excluded["input"],
                       "unknown outcome": excluded["outcome"], "missing benchmark": excluded["control"]})
    extra = dict(history_mean=mean_stats, intervals=intervals, omit=omissions,
                 per_year={y: format_stats(d) for y, d in core["within"].items()})

    differences = []
    exact = 0

    def check(expected, observed, where):
        nonlocal exact
        if isinstance(expected, dict):
            assert expected.keys() == observed.keys(), (where, expected.keys() ^ observed.keys())
            for key, value in expected.items():
                check(value, observed[key], f"{where}.{key}")
        elif isinstance(expected, (list, tuple)):
            for i, (a, b) in enumerate(zip(expected, observed, strict=True)):
                check(a, b, f"{where}[{i}]")
        elif isinstance(expected, float):
            assert type(observed) in (int, float) and abs(expected - observed) < 1e-10, (
                where, expected, observed
            )
            differences.append(abs(expected - observed))
        else:
            assert type(observed) is type(expected) and expected == observed, (where, expected, observed)
            exact += 1

    data = (HERE / "30-results.json").read_bytes()
    check(dict(primary=primary, extra=extra), json.loads(data), "archive")
    return dict(sha256=hashlib.sha256(data).hexdigest(), exact=exact,
                numeric=len(differences), maximum_abs_delta=max(differences))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--coverage-only", action="store_true")
    modes.add_argument("--compare-archive", action="store_true")
    args = parser.parse_args()
    audit, matched, unknown = membership()
    result = {"coverage": audit}
    if not args.coverage_only:
        result["core"] = score(matched)
        result["product"] = score([r for r in matched if r["c_profit_product"]], product=True)
        result["sensitivity"] = sensitivity(matched, unknown)
        result["examples"] = [{k: float(v) for k, v in calls(r).items()} | {"y": float(target(r))}
                              for r in (matched[0], matched[-1])]
    if args.compare_archive:
        print(json.dumps(compare_archive(result, matched), indent=2))
    else:
        print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
