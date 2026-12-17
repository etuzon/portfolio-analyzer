"""Cross-check following the scored quarterly sample. No changes to the original tests."""

from collections import defaultdict
from itertools import product
from statistics import mean, median

from review6 import C5, C2, C3, C4, inputs, records, same
from quarterly import EVENTS, ISSUERS, indexed


def check():
    historical = defaultdict(set)
    for folder in (C2, C3, C4, C5):
        assert not {
            r["cik"].zfill(10) for r in records(folder / "events/inputs/filings.csv")
        } & set(ISSUERS.values())
        for filename in folder.glob("*.jsonl.gz"):
            for entry in inputs(filename):
                if entry["cik"] in ISSUERS.values() and entry.get("accession"):
                    historical[entry["accession"]].add(f"{folder.name}/{filename.name}")
    report = indexed("reconciliation")
    calls = indexed("predictions")
    dates = {(r["symbol"], r["released"]): r["report"] for r in report.values()}
    index = {(r["symbol"], r["issued"]): r for r in records(EVENTS / "overlap.csv")}
    cases = indexed("cases")
    assert len(cases) == len(index)
    for acc, c in cases.items():
        name, day = c["symbol"], c["issued"]
        r = index[name, day]
        now, after = report[acc], report[c["release"]]
        known = {now["report"], now["prior_report"], after["prior_report"]}
        earlier = {dates[name, d] for d in calls[acc]["past_results"].split()}
        assert r["result"] == after["report"] and r["phase"] == c["phase"]
        assert set(r["previously_seen_in"].split()) == historical.get(
            after["report"], set()
        )
        assert set(r["input_reports_previously_seen"].split()) == (
            known & historical.keys()
        )
        assert set(r["lagged_results_previously_seen"].split()) == (
            earlier & historical.keys()
        )

    def select(a):
        return index[a["symbol"], a["issued"]]

    final = [r for r in cases.values() if r["phase"] == "final"]
    contrasts = {"full": final}
    columns = (
        "previously_seen_in",
        "input_reports_previously_seen",
        "lagged_results_previously_seen",
    )
    for group, keys in (
        ("either overlap", columns[:2]),
        ("all overlap including lagged results", columns),
        (columns[0], columns[:1]),
        (columns[1], columns[1:2]),
    ):
        contrasts["exclude " + group] = [
            r for r in final if not any(select(r)[k] for k in keys)
        ]
    contrasts["exclude all fiscal fourth quarter results"] = [
        r for r in final if not report[r["release"]]["deduct_9m"]
    ]
    for r in final:
        contrasts["omit " + r["accession"]] = [x for x in final if x != r]
    for names, field in ((ISSUERS, "symbol"), (("2024", "2025", "2026"), "issued")):
        for draw in product(names, repeat=len(names)):
            contrasts["draw " + " ".join(draw)] = [
                r for name in draw for r in final if r[field].startswith(name)
            ]
    for row in records(EVENTS / "sensitivity.csv"):
        sample = contrasts.pop(row["group"])
        assert int(row["n"]) == len(sample)
        raw, adjusted = [
            [abs(float(c[key + "_error_pct"])) for c in sample]
            for key in ("raw", "adjusted")
        ]
        same(mean(raw) - mean(adjusted), row["gain_pp"], "1e-11")
        assert int(row["wins"]) == sum(x > y for x, y in zip(raw, adjusted))
        for k, errors in [("raw", raw), ("adjusted", adjusted)]:
            same(mean(errors), row[k + "_mape"], "1e-11")
            same(median(errors), row[k + "_median_ape"], "1e-11")
    assert not contrasts
    print(
        "Verified",
        len(index),
        "filing overlaps and",
        len(records(EVENTS / "sensitivity.csv")),
        "post hoc samples",
    )


if __name__ == "__main__":
    check()
