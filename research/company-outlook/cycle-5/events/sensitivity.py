"""Post hoc checks of shared annual evidence and dependence. Keep the original decision."""

import gzip
import json
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from predict import check
from sources import ROOT, CIKS, read, save


def earlier_studies():
    used = defaultdict(list)
    names = {f"{cik:010d}" for cik in CIKS.values()}
    for number in (2, 3, 4):
        directory = ROOT.parents[1] / f"cycle-{number}"
        for name in sorted(directory.glob("*.jsonl.gz")):
            with gzip.open(name, "rt") as data:
                for line in data:
                    if not any(cik in line for cik in names):
                        continue
                    r = json.loads(line)
                    if r["cik"] in names and r.get("accession"):
                        used[r["accession"]].append(f"{directory.name}/{name.name}")
        assert not names.intersection(r["cik"].zfill(10) for r in read(directory / "events/inputs/filings.csv"))
    return used


def exposure(cases):
    known = earlier_studies()
    reports = {r["accession"]: r for r in read(ROOT / "reconciliation.csv")}
    calls = {r["accession"]: r for r in read(ROOT / "predictions.csv")}
    dated = {(r["symbol"], r["released"]): r["report"] for r in reports.values()}
    for case in cases:
        current = reports[case["accession"]]
        result = reports[case["release"]]
        inputs = (current["report"], current["prior_report"], result["prior_report"])
        source = result["report"]
        lagged = {dated[case["symbol"], day] for day in calls[case["accession"]]["past_results"].split()}
        yield dict(
            symbol=case["symbol"], issued=case["issued"], phase=case["phase"],
            result=source, previously_seen_in=" ".join(known.get(source, [])),
            input_reports_previously_seen=" ".join(sorted(set(inputs).intersection(known))),
            lagged_results_previously_seen=" ".join(sorted(lagged.intersection(known))),
        )


def effects(rows):
    for group, cases in rows.items():
        raw = [abs(float(c["raw_error_pct"])) for c in cases]
        adj = [abs(float(c["adjusted_error_pct"])) for c in cases]
        yield dict(
            group=group, n=len(cases),
            raw_mape=mean(raw), adjusted_mape=mean(adj),
            gain_pp=mean(raw)-mean(adj), wins=sum(x > y for x, y in zip(raw, adj, strict=True)),
            raw_median_ape=median(raw), adjusted_median_ape=median(adj),
        )


def diagnostics(cases, reuse):
    by_release = {c["accession"]: c for c in cases if c["phase"] == "final"}
    final = list(by_release.values())
    rows = {"full": final}
    for flag in ("previously_seen_in", "input_reports_previously_seen"):
        data = {r["issued"] + r["symbol"] for r in reuse if r[flag]}
        rows["exclude " + flag] = [r for r in final if r["issued"] + r["symbol"] not in data]
    seen = {(r["symbol"], r["issued"]) for r in reuse if r["previously_seen_in"] or r["input_reports_previously_seen"]}
    rows["exclude either overlap"] = [r for r in final if (r["symbol"], r["issued"]) not in seen]
    seen.update((r["symbol"], r["issued"]) for r in reuse if r["lagged_results_previously_seen"])
    rows["exclude all overlap including lagged results"] = [
        r for r in final if (r["symbol"], r["issued"]) not in seen
    ]
    rows["exclude all fiscal fourth quarter results"] = [
        c for c in final if c["release"] not in {r["accession"] for r in read(ROOT / "reconciliation.csv") if r["deduct_9m"]}
    ]
    for acc in by_release:
        rows["omit " + acc] = [r for k, r in by_release.items() if k != acc]
    for dimension in ("symbol", "issued"):
        groups = defaultdict(list)
        for row in final:
            key = row[dimension] if dimension == "symbol" else row[dimension][:4]
            groups[key].append(row)
        for draw in product(sorted(groups), repeat=len(groups)):
            rows["draw " + " ".join(draw)] = [c for k in draw for c in groups[k]]
    return list(effects(rows))


if __name__ == "__main__":
    check("results.sha256")
    check("predictions.sha256")
    cases = read(ROOT / "cases.csv")
    reuse = list(exposure(cases))
    samples = diagnostics(cases, reuse)
    with TemporaryDirectory() as temp:
        for name, data in (("overlap", reuse), ("sensitivity", samples)):
            path = ROOT / (name + ".csv")
            output = Path(temp) / path.name
            save(output, data)
            if not path.exists():
                with path.open("xb") as f:
                    f.write(output.read_bytes())
            assert path.read_bytes() == output.read_bytes()
    print("Overlap and robustness checks reproduced.")
