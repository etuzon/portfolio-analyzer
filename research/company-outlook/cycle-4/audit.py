"""Descriptive coverage, sales input and related-issuer checks after the frozen decision."""

from collections import Counter, defaultdict
from universe import HERE, PHASES, annual
from records import entries, read, recorded, write
from predictions import PRIMARY, SALES
from assessment import MAIN
from panel import parsed
from metrics import intervals, paired

RBI = {"0001618755", "0001618756"}
INVESTMENT = {"GrossInvestmentIncomeOperating", "InvestmentIncomeNet"}


def key(row):
    return str(row["year"]), row["cik"]


def review_filings(phase):
    """Trace parser selection for each rejected amount. Missing is not a fallback."""
    flags, matches = {}, defaultdict(list)
    for raw in read(HERE / f"{phase}-baseline.jsonl.gz"):
        reports = parsed(raw)["reports"][:2]
        parts = set()
        for i, r in enumerate(reports):
            if not r["revenue"] or r["revenue"] < 0:
                continue
            tags = {
                t
                for t, s, e, v in raw["facts"]
                if s == r["period_start"] and e == r["fiscal_date"] and v == r["revenue"]
            }
            if tags.intersection(INVESTMENT) and tags.isdisjoint(SALES):
                parts.add("comparison" if i else "latest")
        if parts:
            flags[key(raw)] = " ".join(sorted(parts))
        if reports:
            r = reports[0]
            if r["revenue"] and r["revenue"] > 0 and r["operating_cash_flow"]:
                identity = r["fiscal_date"], r["revenue"], r["operating_cash_flow"]
                matches[identity].append(
                    dict(
                        phase=phase,
                        year=raw["year"],
                        cik=raw["cik"],
                        name=raw["name"],
                        accession=raw["accession"],
                        end=r["fiscal_date"],
                        sales=r["revenue"],
                        operating_cash=r["operating_cash_flow"],
                        income=r["net_income"],
                    )
                )
    same = [r for group in matches.values() if len(group) > 1 for r in group]
    return flags, same


def diagnostics(archive=False):
    if archive:
        write("roster-2026.csv", ({k: r[k] for k in ("cik", "sic", "accession")} for r in annual(2026)))
    present = {r["cik"] for r in entries("roster-2026.csv")}
    screening, evidence, coverage, missing, excluded, robust, impacts = [], [], [], [], [], [], []
    grades = []
    for phase in PHASES:
        recorded(phase, f"{phase}-results.sha256")
        attempted = {key(r): r for r in entries(f"{phase}-attempts.csv")}
        calls = {key(r): r for r in entries(f"{phase}-predictions.csv")}
        comparisons = {key(r): r for r in entries(f"{phase}-comparisons.csv")}
        outcomes = {key(r): r for r in entries(f"{phase}-grades.csv")}
        assert set(outcomes) == set(calls) and comparisons.keys() <= calls.keys() <= attempted.keys()
        flags, matches = review_filings(phase)
        evidence.extend(matches)
        for k, row in attempted.items():
            if k in flags:
                excluded.append(
                    dict(
                        phase=phase,
                        year=k[0],
                        cik=k[1],
                        name=row["name"],
                        accession=row["accession"],
                        period=flags[k],
                        check=row["sales_check"],
                        could_score=row["legacy_scored"],
                    )
                )
                assert k not in calls
            if row["legacy_scored"] != "1":
                assert k not in calls
                continue
            members = [k, *((k[0], p) for p in row["legacy_peers"].split())]
            failures = [p for p in members if attempted[p]["sales_check"]]
            new = calls[k]["peers"] if k in calls else ""
            status = "lost" if not new else "reselected" if new != row["legacy_peers"] else "same"
            assert bool(failures) == (status != "same")
            screening.append(
                dict(
                    phase=phase,
                    year=k[0],
                    cik=k[1],
                    name=row["name"],
                    old=row["legacy_peers"],
                    screened=new,
                    status=status,
                    reason=" ".join(f"{p[1]}/{attempted[p]['sales_check']}" for p in failures),
                    investment=" ".join(p[1] for p in failures if p in flags),
                )
            )
        for column in ("sales_check", "reason", "gaps"):
            counts = Counter(v for r in attempted.values() for v in r[column].split())
            for value, n in sorted(counts.items()):
                missing.append(dict(phase=phase, field=column, value=value, n=n))
        for name, keys in [
            ("all", set(attempted)),
            ("present_2026", {k for k in attempted if k[1] in present}),
            ("absent_2026", {k for k in attempted if k[1] not in present}),
            ("nearest_first", {k for k in calls if attempted[k]["unfiltered_scored"] == "1"}),
            ("additional", {k for k in calls if attempted[k]["unfiltered_scored"] == "0"}),
        ]:
            issued = keys & calls.keys()
            completed = keys & comparisons.keys()
            unresolved = issued - completed
            changed = sum(calls[k]["v6"] != calls[k][PRIMARY] for k in unresolved)
            hits = {m: sum(comparisons[k][m] == comparisons[k]["actual"] for k in completed) for m in MAIN}
            net = hits[PRIMARY] - hits["v6"]
            coverage.append(
                dict(
                    phase=phase,
                    sample=name,
                    rows=len(keys),
                    legacy=sum(int(attempted[k]["legacy_scored"]) for k in keys),
                    forecasts=len(issued),
                    graded=len(completed),
                    unresolved=len(unresolved),
                    missing_target=sum(outcomes[k]["status"].startswith("target_") for k in unresolved),
                    missing_peer=sum(outcomes[k]["status"].startswith("peer_") for k in unresolved),
                    unresolved_changes=changed,
                    **hits,
                    lower_gain_pp=100 * (net - changed) / len(issued) if issued else None,
                    upper_gain_pp=100 * (net + changed) / len(issued) if issued else None,
                )
            )
        filters = defaultdict(list)
        for k, r in comparisons.items():
            ref = set(r["peers"].split()) | {k[1]}
            alt = set(r["other_group"].split()) | {k[1]}
            all_candidates = set(r["pool"].split()) | {k[1]}
            flags = dict(
                in_ref=int(not RBI.isdisjoint(ref)),
                in_alternative=int(not RBI.isdisjoint(alt)),
                in_pool=int(not RBI.isdisjoint(all_candidates)),
            )
            if flags["in_pool"]:
                impacts.append(
                    dict(
                        phase=phase,
                        year=k[0],
                        cik=k[1],
                        name=r["name"],
                        **flags,
                        v6=r["v6"],
                        margin_peers=r[PRIMARY],
                        actual=r["actual"],
                    )
                )
            for name, ok in [
                ("all", True),
                ("no_RBI_selected", not (flags["in_ref"] or flags["in_alternative"])),
                ("no_RBI_pool", not flags["in_pool"]),
                ("no_tag_change", r["other_tag"] == "0"),
                ("no_comparative_change", r["recast"] == "0"),
                ("unseen_no_RBI_pool", r["unseen_group"] == "1" and not flags["in_pool"]),
            ]:
                if ok:
                    filters[name].append(r)
            grades.append(
                dict(
                    phase=phase,
                    **{
                        f: r[f]
                        for f in (
                            "year",
                            "cik",
                            "name",
                            "sic",
                            "as_of",
                            "deadline",
                            "filed",
                            "fiscal",
                            "accession",
                            "peers",
                            "score",
                            "other_group",
                            "other_score",
                            *MAIN,
                            "outcome",
                            "first_filed",
                            "actual",
                            "growth_pp",
                            "margin_pp",
                            "comparison_recast",
                            "changed_concepts",
                            "unseen_group",
                            "unused_group",
                            "outcome_accessions",
                        )
                    },
                    **flags,
                )
            )
        for sample, rows in filters.items():
            for model in MAIN:
                robust.append(
                    dict(
                        phase=phase,
                        sample=sample,
                        model=model,
                        **paired(rows, model),
                        **intervals(rows, model),
                    )
                )
    assert len(grades) == len({(r["cik"], r["outcome"]) for r in grades})
    for name, rows in [
        ("coverage", coverage),
        ("missing", missing),
        ("sales-screen", screening),
        ("investment-fallback", excluded),
        ("matched-statements", evidence),
        ("related-groups", impacts),
        ("robustness", robust),
        ("annual-review", grades),
    ]:
        write(name + ".csv", rows)
    print(
        "Issuer-years, CIKs, SICs",
        len(grades),
        len({r["cik"] for r in grades}),
        len({r["sic"] for r in grades}),
    )
    print("Screen", Counter((r["phase"], r["status"]) for r in screening))
    print("Investment", Counter((r["phase"], r["could_score"]) for r in excluded))
    print("Same reported sales and operating cash", Counter(r["name"] for r in evidence))


if __name__ == "__main__":
    import sys

    diagnostics("--archives" in sys.argv)
