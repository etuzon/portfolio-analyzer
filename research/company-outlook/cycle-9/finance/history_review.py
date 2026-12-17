"""Read-only audit from previous grades, independent of the metric and report generators."""
from collections import Counter
from itertools import product
from math import isclose
import json

import numpy as np

from filings import HERE, ROOT, read
from q2 import links

MODELS = ("v6", "growth", "margin", "both", "third", "nine", "persistence", "neutral")
LABELS = ("negative", "neutral", "positive")
AREAS = ("q1", "q2", "fy")


def key(row):
    return row["year"], row["cik"]


def historical():
    previous = {key(r): r for r in read(ROOT / "cycle-7/final-grades.csv")}
    items = read(ROOT / "cycle-8/final-grades.csv")
    for r in items:
        other = previous.pop(key(r))
        assert all(r[k] == other[k] for k in ("v6", "peers", "third", "nine", "sic"))
        r.update(q1=r["actual"], q2=other["next"], fy=other["annual"])
    assert not previous and len(items) == 850
    return items


def table(name, *columns):
    rows = read(HERE.parent / ("historical" + name + ".csv"))
    indexed = {tuple(r[c] for c in columns): r for r in rows}
    assert len(indexed) == len(rows)
    return indexed


def check(row, **fields):
    for field, expected in fields.items():
        assert isclose(float(row[field]), expected, rel_tol=0, abs_tol=1e-12), (field, row, expected)


def metrics(data, h, m, row, ref="v6"):
    result = [r for r in data if r[h]]
    outcomes = np.array([r[h] for r in result])
    forecasts = np.array([r[m] for r in result])
    controls = np.array([r[ref] for r in result])
    hit, base = forecasts == outcomes, controls == outcomes
    win, loss = (hit & ~base).sum(), (base & ~hit).sum()
    check(row, n=len(result), hits=hit.sum(), changed=(forecasts != controls).sum(),
          corrected=win, spoiled=loss, gain=(win-loss)/len(result))
    if "missing_disagreements" in row:
        extra = sum(r[m] != r[ref] for r in data if not r[h])
        check(row, missing_disagreements=extra, reference_hits=base.sum(),
              worst_gain=(win-loss-extra)/len(data), best_gain=(win-loss+extra)/len(data))
        return
    matrix = np.array([[((outcomes == a) & (forecasts == b)).sum() for b in LABELS] for a in LABELS])
    actual, predicted, correct = matrix.sum(1), matrix.sum(0), matrix.diagonal()
    errors = matrix[0, 2] + matrix[2, 0]
    assert actual.min() > 0 and matrix.sum() == len(result)
    check(row, accuracy=hit.mean(), v6_hits=base.sum(), v6_accuracy=base.mean(),
          balanced_accuracy=(correct/actual).mean(), macro_f1=(2*correct/(actual+predicted)).mean(),
          reversals=errors, reversal_rate=errors/len(result))
    for i, a in enumerate(LABELS):
        check(row, **{a+"_actual":actual[i], a+"_fp":predicted[i]-correct[i], a+"_fn":actual[i]-correct[i]})
        check(row, **{a+"_as_"+b: matrix[i,j] for j, b in enumerate(LABELS)})


def intervals(valid, h):
    # Collapse repeated observations within each draw before applying the same
    # resampling frequencies to all eight methods and their paired differences.
    connected = links(valid)
    hits = np.array([[r[m] == r[h] for m in MODELS] for r in valid], dtype=np.int64)
    for unit in ("cik", "sic", "year", "linked"):
        labels = [connected[r["cik"]] if unit == "linked" else r[unit] for r in valid]
        unique, ids, sizes = np.unique(labels, return_inverse=True, return_counts=True)
        n = len(unique)
        draw = np.random.default_rng(1102).choice(n, size=(5000, n))
        freq = np.bincount((draw + n*np.arange(5000)[:,None]).ravel(), minlength=5000*n).reshape(5000,n)
        totals = np.zeros((n,len(MODELS)), dtype=np.int64)
        np.add.at(totals, ids, hits)
        denom = freq @ sizes
        scores = dict(zip(MODELS, (freq @ totals).T, strict=True))
        for m, ref in product(MODELS, ("v6", "third", "nine")):
            if m == ref:
                continue
            pct = [2.5,97.5]
            lo, hi = np.percentile((scores[m]-scores[ref])/denom, pct)
            if unit == "linked":
                fields = dict(linked=n, largest=sizes.max(), linked_low=lo, linked_high=hi)
            else:
                a, b = np.percentile(scores[m]/denom, pct)
                fields = {unit+"_clusters":n, unit+"_accuracy_low":a, unit+"_accuracy_high":b,
                          unit+"_gain_low":lo, unit+"_gain_high":hi}
            yield m, ref, unit, fields, [n,lo,hi]


def report_history(data, history):
    main = table("", "horizon", "sample", "model")
    pairs = table("-paired", "horizon", "sample", "model", "reference")
    for h, sample in product(AREAS, ("all", "matched")):
        pool = [r for r in data if sample == "all" or all(r[x] for x in AREAS)]
        graded = [r for r in pool if r[h]]
        view = history[h+"-"+sample]
        assert len(pool) == (850 if sample == "all" else 611) and view["n"] == len(graded)
        for m in MODELS:
            row = main.pop((h,sample,m))
            check(row, calls=len(pool))
            metrics(pool, h, m, row)
            widget = view["models"][m]
            check(row, hits=widget["hits"], reversals=widget["severe"],
                  balanced_accuracy=widget["balanced"], macro_f1=widget["f1"])
            for a in LABELS:
                assert widget["errors"][a] == [int(row[a+"_"+k]) for k in ("actual","fp","fn")]
        for m, ref, unit, fields, values in intervals(graded, h):
            k = h,sample,m,ref
            row = pairs[k]
            if unit == "cik":
                metrics(pool, h, m, row, ref)
            check(row, **fields)
            window = view["intervals"][m][ref]
            check(row, corrected=window["won"], spoiled=window["lost"], gain=window["gain"])
            np.testing.assert_allclose(window[unit], values, rtol=0, atol=1e-12)
            if unit == "linked":
                del pairs[k]
    assert not main and not pairs


def details(data):
    by_condition = table("-conditions", "horizon", "model", "measure", "at_or_above")
    for h, m, (field, limit), high in product(AREAS, MODELS, (("unemployment",5),("policy_upper",4)), (0,1)):
        row = by_condition.pop((h,m,field,str(high)))
        group = [r for r in data if (float(r[field]) >= limit) == high]
        check(row, frozen=len(group), cutoff_pct=limit)
        assert set(row["years"].split()) == {r["year"] for r in group}
        metrics(group, h, m, row)
    reverse = table("-reversals", "year", "cik")
    transitions = table("-transitions", "model", "q1")
    labels = ("match", "other_miss", "opposite")
    paired = [r for r in data if r["q1"] and r["q2"]]
    for r in data:
        if r["q1"] and any(abs(LABELS.index(r["q1"])-LABELS.index(r[m])) == 2 for m in MODELS):
            row = reverse.pop(key(r))
            assert all(row[k] == r[k] for k in (*MODELS, "peers", "q1", "q2", "name", "asset_event"))
            assert row["q1_filings"] == r["q1_accessions"] and row["q3_filings"] == r["interim_accessions"]
            check(row, q1_growth_pp=float(r["actual_growth"]), q1_margin_pp=float(r["actual_margin"]),
                  subsequent_event_flag=int(r["flag"]))
    for m in MODELS:
        counts = Counter(tuple(abs(LABELS.index(r[m])-LABELS.index(r[h])) for h in AREAS[:2]) for r in paired)
        for i, label in enumerate(labels):
            row = transitions.pop((m,label))
            check(row, paired=len(paired), **{"q2_"+k:counts[i,j] for j,k in enumerate(labels)})
    assert not reverse and not transitions and not by_condition


def report_forecasts(payload):
    firms = payload["issuers"]
    panels = payload["panels"]
    assert len(firms) == 145 and sum(map(len, panels.values())) == 271
    for panel, source in (("original", "cycle-2/forward"), ("screened", "cycle-3/prospective")):
        annual = read(ROOT / (source + "-predictions.csv"))
        assert panels["annual-" + panel] == [r["cik"] for r in annual]
        for r in annual:
            firm = firms[r["cik"]]
            assert firm["peers"] == r["peers"].split()
            assert all(firm[k] == r[k] for k in ("score", "name", "accession", "sic"))
            for k, val in firm["annual"].items():
                if k not in ("repeatCash", "repeatMargin"):
                    assert val == r["margin" if k == "annualMargin" else k]
        for cycle, name, column in ((5, "repeatCash", "cash"), (6, "repeatMargin", "change")):
            for r in read(ROOT / f"cycle-{cycle}/shadow-{panel}.csv"):
                assert firms[r["cik"]]["annual"][name] == r[column + "_persistence"]
        for period in ("q1", "q2", "annual"):
            calls = read(ROOT / f"cycle-8/{period}-{panel}.csv")
            if period != "annual":
                assert panels[period + "-" + panel] == [r["cik"] for r in calls]
            for r in calls:
                quarter = firms[r["cik"]]["quarter"]
                assert set(MODELS) <= set(quarter)
                assert all(r[k] == val for k, val in quarter.items())
    for name, cycle in (("software", 4), ("holiday", 6)):
        origin = read(ROOT / f"cycle-{cycle}/events/forward/forecasts.csv")
        for r, display in zip(origin, panels[name], strict=True):
            assert r["cik"] == display["cik"] and r["symbol"] == display["symbol"]
            check(r, **{k+"_m":v for k,v in display["amounts"].items()})
            assert all(v == r[k+"_direction"] for k,v in display["directions"].items())
            assert display["tie"] == (float(r["adjusted_m"]) + float(r["raw_m"])) / 2
    for r in read(HERE / "statements.csv") + read(HERE / "q2-statements.csv"):
        assert payload["sources"][r["cik"] + "-" + r["quarter_end"]] == r["url"]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    html = (HERE.parent/"report/index.html").read_text()
    payload = json.loads(html.split('<script id="data" type="application/json">')[1].split("</script>")[0])
    data = historical()
    report_history(data, payload["history"])
    report_forecasts(payload)
    details(data)
    print("Reproduced historical methods, paired intervals, conditions, reversals, transitions and report results.")
