"""Coverage, attrition and incomplete comparisons. Verify no pooling of the annual panels."""

from collections import Counter
from review6 import HERE, MAIN, PHASES, PRIMARY, records, report, same, table


def audit(row, **expected):
    for k, v in expected.items():
        same(row[k], v, "1e-11")


def checks(phase):
    trials = table(phase, "attempts")
    calls, grades = table(phase, "predictions"), table(phase, "comparisons")
    extra, more = table(phase, "extra-predictions"), table(phase, "extra-comparisons")
    registered = {r["cik"] for r in records(HERE / "roster-2026.csv")}
    for season in ("all", "December", "June"):

        def scoped(name, chosen=season):
            return [
                r
                for r in records(HERE / (name + ".csv"))
                if r["phase"] == phase and r["season"] == chosen
            ]

        ids = {
            k
            for k in trials
            if season == "all" or (k[0] % 100 == 12) == (season == "December")
        }
        selected = [t for k, t in trials.items() if k in ids]
        qualified = [t for t in selected if not t["sales_check"]]
        available = ids & grades.keys()
        issued = ids & calls.keys()
        (row,) = scoped("coverage")
        audit(
            row,
            attempts=len(ids),
            potential_duplicates=sum(bool(t["matching_ciks"]) for t in selected),
            supported_sales=len(qualified),
            complete_targets=sum(not t["gaps"] for t in qualified),
            before_screen=sum(int(r["legacy_scored"]) for r in selected),
            issued=len(issued),
            screened_peer_change=sum(
                int(calls[k]["screened_out_peer"]) for k in issued
            ),
            graded=len(available),
            grade_rate=len(available) / len(ids),
            ungraded=len(issued - available),
            issuers=len({k[1] for k in available}),
            industries=len({trials[k]["sic"] for k in available}),
            before_completeness=sum(int(r["unfiltered_scored"]) for r in selected),
            graded_before_completeness=sum(
                calls[k]["new_coverage"] == "0" for k in available
            ),
            extra_issued=len(ids & extra.keys()),
            extra_graded=len(ids & more.keys()),
        )
        gaps = Counter(col for r in qualified for col in r["gaps"].split())
        for r in scoped("missing"):
            field = r["metric"]
            audit(
                r,
                sales_pass=len(qualified),
                missing=gaps.pop(field, 0),
                only_gap=sum(t["gaps"] == field for t in qualified),
            )
        assert not gaps
    for tag, book, graded, ledger in (
        (phase, calls, grades, "annual-review"),
        (phase + "-extra", extra, more, "additional-review"),
    ):
        assert [dict(r, phase=phase) for r in graded.values()] == [
            r for r in records(HERE / (ledger + ".csv")) if r["phase"] == phase
        ]

        def rows(name, current=tag):
            return [r for r in records(HERE / (name + ".csv")) if r["panel"] == current]

        for r in rows("attrition"):
            for k, c in book.items():
                c["roster_2026"] = str(int(k[1] in registered))
            subset = {k for k, c in book.items() if c[r["field"]] == r["value"]}
            valid = [graded[k] for k in subset if k in graded]
            audit(
                r,
                issued=len(subset),
                graded=len(valid),
                **{m: sum(t[m] == t["actual"] for t in valid) for m in MAIN},
            )
        assert Counter(r["status"] for r in report(tag, "grades")) == {
            r["reason"]: int(r["count"]) for r in rows("exclusions")
        }
        for r in rows("bounds"):
            ref = r["reference"]
            net = sum(
                (t[PRIMARY] == t["actual"]) - (t[ref] == t["actual"])
                for t in graded.values()
            )
            n = sum(
                book[k][PRIMARY] != book[k][ref] for k in book.keys() - graded.keys()
            )
            audit(
                r,
                issued=len(book),
                graded=len(graded),
                graded_net=net,
                unresolved_disagreements=n,
                lower_pp=100 * (net - n) / len(book),
                upper_pp=100 * (net + n) / len(book),
            )
        print(tag, len(book), "forecasts", len(graded), "graded")


if __name__ == "__main__":
    for phase in PHASES:
        checks(phase)
