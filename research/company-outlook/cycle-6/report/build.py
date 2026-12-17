"""Embed only aggregate statistics, never issuer names, raw filings or live requests."""

import csv
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
STATS = ("n", "hits", "accuracy", "positive_actual", "positive_fn", "negative_actual", "negative_fn",
         "neutral_actual", "neutral_fn", "reversals", "balanced_accuracy", "macro_f1")
PRIMARY = "change_persistence"
METHODS = {"v6", PRIMARY, "neutral", "persistence"}
SAMPLES = ("all", "change_conflict", "unseen_group", "off_calendar")


def rows(filename):
    with (HERE.parent / filename).open() as f:
        return list(csv.DictReader(f))


def effect(records):
    issuers = sorted({r["cik"] for r in records})
    delta = {k: [0, 0] for k in issuers}
    changed = won = lost = 0
    for r in records:
        a, b, actual = r[PRIMARY], r["persistence"], r["actual"]
        changed += a != b
        won += a == actual != b
        lost += b == actual != a
        delta[r["cik"]][0] += 1
        delta[r["cik"]][1] += (a == actual) - (b == actual)
    size = len(issuers)
    assert size > 1
    draws = np.random.default_rng(1102).integers(0, size, (5000, size))
    n, change = np.array(list(delta.values()), dtype=np.int64)[draws].sum(axis=1).T
    lo, hi = np.quantile(change/n, [.025, .975])
    return dict(changed=changed, corrected=won, spoiled=lost, cik_clusters=size,
                gain=(won-lost)/len(records), cik_gain_low=float(lo), cik_gain_high=float(hi))


def load():
    data, summaries = {}, {}
    for phase in ("early", "final"):
        observations = rows(phase+"-comparisons.csv")
        overview = rows(phase+"-metrics.csv")
        slices = rows(phase+"-sensitivity.csv")
        for sample in SAMPLES:
            selected = [r for r in observations if sample == "all" or r[sample] == "1"]
            metrics = overview if sample == "all" else [
                r for r in slices if r["dimension"] == sample and r["value"] == "1"]
            group = data.setdefault(phase, {}).setdefault(sample, {})
            for r in metrics:
                model = r["model"]
                if model not in METHODS:
                    continue
                record = {k: json.loads(r[k]) if r[k] else None for k in STATS}
                assert record["n"] == len(selected)
                assert record["hits"] == sum(o[model] == o["actual"] for o in selected)
                if model == PRIMARY:
                    record.update(effect(selected))
                group[model] = summaries[phase, sample, model] = record
            assert set(group) == METHODS
        all_cases = data[phase]["all"]
        all_cases["v6"]["issued"] = len(rows(phase+"-grades.csv"))
        check = next(r for r in rows(phase+"-contrasts.csv") if r["reference"] == "persistence")
        for name in ("gain", "cik_gain_low", "cik_gain_high"):
            assert abs(all_cases[PRIMARY][name] - float(check[name])) < 1e-12
    return data, summaries


def build():
    data, _ = load()
    page = HERE / "index.html"
    text = page.read_text()
    marker = '<script type="application/json" id="data">'
    header, content = text.split(marker)
    body = json.dumps(data, separators=(",", ":"), allow_nan=False, sort_keys=True)
    result = header + marker + body + "</script>" + content.split("</script>", 1)[1]
    if "--check" in sys.argv:
        assert result == text
    else:
        page.write_text(result)


if __name__ == "__main__":
    build()
