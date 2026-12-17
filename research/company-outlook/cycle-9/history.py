"""Use only known final-period historical results. Zero new validation observations."""
from collections import Counter
from math import isclose
import sys

from checkpoint import BASE, save, rows
from design import MODELS

sys.path.insert(0, str(BASE / "cycle-8"))
from measure8 import contrast
from metrics import paired, LABELS


def prior():
    old = {(r["year"], r["cik"]): r for r in rows(BASE / "cycle-7/final-grades.csv")}
    data = rows(BASE / "cycle-8/final-grades.csv")
    assert len(data) == len(old) == 850
    for r in data:
        y = r["year"]
        base = old.pop((y, r["cik"]))
        assert 2020 <= int(y) <= 2025
        assert all(r[k] == base[k] for k in (
            "v6", "persistence", "neutral", "third", "nine", "peers", "accession",
            "interim_accessions", "unemployment", "policy_upper"
        ))
        r.update(q1=r["actual"], q2=base["next"], fy=base["annual"])
        assert all(r[k] in LABELS for k in MODELS)
        assert all(r[h] in [*LABELS, ""] for h in ("q1", "q2", "fy"))
    return data


def verdict(p, a):
    assert p in LABELS and a in LABELS
    return "match" if p == a else "opposite" if "neutral" not in (p, a) else "other_miss"


def review(data):
    previous = {(x["sample"], x["horizon"], x["model"]): x
                for x in rows(BASE / "cycle-8/horizons.csv") if x["phase"] == "final"}
    metrics, deltas, environment = [], [], []
    for h in ("q1", "q2", "fy"):
        for sample in ("all", "matched"):
            pooled = [dict(r, actual=r[h]) for r in data
                      if sample == "all" or all(r[k] for k in ("q1", "q2", "fy"))]
            valid = [r for r in pooled if r[h]]
            assert len(pooled) == (850 if sample == "all" else 611)
            for method in MODELS:
                stats = paired(valid, method)
                original = previous[sample, h, method]
                for k, v in stats.items():
                    assert isclose(v, float(original[k]), abs_tol=1e-14), (h, method, k)
                metrics.append(dict(horizon=h, sample=sample, calls=len(pooled), model=method,
                                    **stats))
                for reference in ("v6", "third", "nine"):
                    if method == reference:
                        continue
                    comparison = contrast(pooled, method, reference)
                    deltas.append(dict(horizon=h, sample=sample, **comparison))
                if sample == "all":
                    for dim, threshold in (("unemployment", 5), ("policy_upper", 4)):
                        for condition in (False, True):
                            group = [r for r in pooled if (float(r[dim]) >= threshold) == condition]
                            grades = [r for r in group if r[h]]
                            environment.append(dict(horizon=h, model=method, measure=dim,
                                                    cutoff_pct=threshold, at_or_above=int(condition),
                                                    years=" ".join(sorted({r["year"] for r in group})),
                                                    frozen=len(group), **paired(grades, method)))
    save("historical.csv", metrics)
    save("historical-paired.csv", deltas)
    save("historical-conditions.csv", environment)


def paths(data):
    # Every case with both future quarter results, irrespective of annual availability.
    group = [r for r in data if r["q1"] and r["q2"]]
    transitions = []
    for m in MODELS:
        table = Counter((verdict(r[m], r["q1"]), verdict(r[m], r["q2"])) for r in group)
        for k in ("match", "other_miss", "opposite"):
            result = dict(model=m, q1=k, paired=len(group))
            for key in ("match", "other_miss", "opposite"):
                result["q2_" + key] = table[k, key]
            transitions.append(result)
    save("historical-transitions.csv", transitions)
    save("historical-reversals.csv", [
        dict(year=r["year"], cik=r["cik"], name=r["name"], peers=r["peers"],
             **{m: r[m] for m in MODELS}, q1=r["q1"], q2=r["q2"],
             q1_filings=r["q1_accessions"], q3_filings=r["interim_accessions"],
             q1_growth_pp=r["actual_growth"], q1_margin_pp=r["actual_margin"],
             asset_event=r["asset_event"], subsequent_event_flag=r["flag"])
        for r in data if r["q1"] and any(verdict(r[m], r["q1"]) == "opposite" for m in MODELS)
    ])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    data = prior()
    paths(data)
    review(data)
