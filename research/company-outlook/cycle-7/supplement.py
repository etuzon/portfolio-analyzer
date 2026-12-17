"""Diagnostics calculated after both dated result locks. They cannot replace the primary test."""

from collections import Counter
import sys

from population import PHASES, store
from periods import MAIN, ids, amounts
from forecast7 import facts
from statistics7 import compare
from metrics import summarize
from outcomes import outcome


def audit(source):
    store.recorded("final", "final-results.sha256")
    roster = list(store.entries("predictions.csv"))
    wanted = {(int(r["year"]), k) for r in roster for k in ids(r)}
    observations = facts("seasonal", wanted, "seasonal.jsonl.gz", source)
    seasonal = {k: amounts(r, "second") for k, r in observations.items()}
    attempts = list(store.entries("attempts.csv"))
    calls = {(r["year"], r["cik"]): r for r in roster}
    before = {(r["year"], r["cik"]): r for r in store.entries("baseline.csv")}
    coverage, missing, checks, stats, contrasts, subjects, season_rows, cells = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    for phase in PHASES:
        records = list(store.entries(f"{phase}-grades.csv"))
        trials = [r for r in attempts if (int(r["year"]) < 2020) == (phase == "early")]
        eligible = [r for r in trials if not r["annual_reason"]]
        assert len(set((r["year"], r["cik"]) for r in records)) == len(records)
        assert len(records) == sum(r["reason"] == "forecast" for r in trials)
        calls_first, included = 0, 0
        for r in eligible:
            keys = [(r["year"], k) for k in [r["cik"], *r["annual_peers"].split()]]
            ok = not any(before[k]["interim"] for k in keys)
            calls_first += ok
            c = calls.get((r["year"], r["cik"]))
            if ok:
                assert c and c["regrouped"] == "0"
            if c:
                included += not ok
        assert calls_first + included == len(records)
        supported = [
            r
            for r in trials
            if r["annual_reason"] in ("", "incomplete", "under_three", "off_calendar")
        ]
        coverage.append(
            dict(
                phase=phase,
                attempts=len(trials),
                annual_supported=len(supported),
                complete_calendar=sum(r["annual_reason"] in ("", "under_three") for r in trials),
                annual_pool=len(eligible),
                control_hold=sum("control_review" in r["interim"] for r in eligible),
                valid_interim=sum(not r["interim"] for r in eligible),
                annual_peers_first=calls_first,
                added_by_regrouping=included,
                predicted=len(records),
                graded_next=sum(bool(r["next"]) for r in records),
                graded_annual=sum(bool(r["annual"]) for r in records),
                graded_fourth=sum(bool(r["fourth"]) for r in records),
            )
        )
        incomplete = [r for r in supported if r["annual_reason"] == "incomplete"]
        for name in sorted({k for r in incomplete for k in r["gaps"].split()}):
            missing.append(
                dict(
                    phase=phase,
                    gap=name,
                    missing=sum(name in r["gaps"].split() for r in incomplete),
                    sole_gap=sum(r["gaps"] == name for r in incomplete),
                )
            )
        for col in ("next", "annual", "fourth"):
            for status, n in sorted(Counter(r[col + "_status"] for r in records).items()):
                checks.append(dict(phase=phase, outcome=col, reason=status, count=n))
        for r in records:
            keys = [(int(r["year"]), k) for k in ids(r)]
            c = outcome(seasonal, keys, "seasonal")
            r.update(c)
            season_rows.append(
                dict(
                    phase=phase,
                    year=r["year"],
                    cik=r["cik"],
                    **c,
                    accessions=" ".join(observations[k].get("accession", "-") for k in keys),
                )
            )
        for scope, test in {
            "full": lambda r: True,
            "matched": lambda r: r["next"] and r["annual"] and r["fourth"],
            "seasonal": lambda r: r["seasonal"],
            "no_direct_or_later": lambda r: r["clear"] == r["unembedded"] == "1",
            "new_inputs_too": lambda r: (
                r["clear"] == r["unembedded"] == "1" and r["q3_known"] == "0"
            ),
            "excl_201": lambda r: r["asset_event"] == "0",
            "disagree": lambda r: r["nine"] != r["third"],
            "changed_peers": lambda r: r["changed_set"] == "1",
            "regrouped": lambda r: r["regrouped"] == "1",
            "absent_2026": lambda r: r["roster_2026"] == "0",
            "present_2026": lambda r: r["roster_2026"] == "1",
            "pre2025": lambda r: r["year"] < "2025",
        }.items():
            for part in ("next", "annual", "fourth") if scope in ("matched", "full") else ("next",):
                available = [dict(r, actual=r[part]) for r in records if test(r)]
                cases = [r for r in available if r["actual"]]
                subjects.append(
                    dict(
                        phase=phase,
                        scope=scope,
                        outcome=part,
                        issued=len(available),
                        graded=len(cases),
                        issuers=len({r["cik"] for r in cases}),
                        industries=len({r["sic"] for r in cases}),
                    )
                )
                if not cases:
                    continue
                models = (*MAIN, "seasonal") if scope == "seasonal" else MAIN
                for m in models:
                    stats.append(
                        dict(phase=phase, scope=scope, outcome=part, model=m, **summarize(cases, m))
                    )
                for ref in (
                    "third",
                    "v6",
                    "neutral",
                    "persistence",
                    *(["seasonal"] if scope == "seasonal" else []),
                ):
                    contrasts.append(
                        dict(phase=phase, scope=scope, outcome=part, **compare(available, ref))
                    )
                if scope in ("seasonal", "full"):
                    for ref in models:
                        if ref == "third":
                            continue
                        pairs = [dict(r, nine=r["third"], ref=r[ref]) for r in available]
                        comp = compare(pairs, "ref")
                        comp["reference"] = ref
                        cells.append(dict(phase=phase, scope=scope, outcome=part, **comp))
    for file, table in [
        ("coverage", coverage),
        ("missing", missing),
        ("outcome-gaps", checks),
        ("seasonal", season_rows),
        ("samples", subjects),
        ("sensitivity", stats),
        ("comparisons", contrasts),
        ("third-quarter", cells),
    ]:
        store.write(file + ".csv", table)
    print(coverage)


if __name__ == "__main__":
    audit("--sources" in sys.argv)
