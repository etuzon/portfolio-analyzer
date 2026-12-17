"""Post-decision search for non-sales revenue in original reference groups, both fiscal years."""

from collections import Counter
from universe import HERE, C2, C3, PHASES, csv_rows
from records import read, write
from panel import parsed
from prospective import SALES

INVESTMENT = ("GrossInvestmentIncomeOperating", "InvestmentIncomeNet")
INTEREST = "InterestIncomeExpenseNet"


def inspect(row):
    latest = parsed(row)["reports"][:2]
    assert len(latest) == 2
    for i, report in enumerate(latest):
        start, end, value = report["period_start"], report["fiscal_date"], report["revenue"]
        assert value and value > 0
        facts = {}
        for tag, a, b, x in row["facts"]:
            if a == start and b == end:
                facts.setdefault(tag, x)
        first = next((tag for tag in (*SALES, *INVESTMENT) if tag in facts), None)
        if first:
            assert facts[first] == value
            category = "investment" if first in INVESTMENT else "sales"
        else:
            other = next(tag for tag in ("NoninterestIncome", "NonoperatingIncomeExpense") if tag in facts)
            assert facts[INTEREST] + facts[other] == value
            first, category = INTEREST + "+" + other, "financial_sum"
        conflict = len({facts[k] for k in SALES if k in facts}) > 1
        yield dict(
            accession=row["accession"],
            cik=row["cik"],
            role="current" if i == 0 else "comparison",
            start=start,
            end=end,
            filed=row["filed"],
            selected_usd=value,
            source=first,
            category=category,
            sales_conflict=int(conflict),
        )


def review(folder, stage, counts, flags):
    calls = list(csv_rows(folder / f"{stage}-predictions.csv"))
    historical = stage in PHASES
    cycle = folder.name[-1]
    if historical:
        graded = {(r["year"], r["cik"]) for r in csv_rows(folder / f"{stage}-grades.csv") if r["actual"]}
        calls = [c for c in calls if (c["year"], c["cik"]) in graded]
        assert len(graded) == len(calls)
    else:
        assert len(calls) == (95 if cycle == "2" else 50)
    keys = {(int(c["year"]), k) for c in calls for k in [c["cik"], *c["peers"].split()]}
    by_key = {}
    for label in ["baseline", "actual"] if historical else ["baseline"]:
        for r in read(folder / f"{stage}-{label}.jsonl.gz"):
            k = r["year"], r["cik"]
            if k in keys:
                assert (k, label) not in by_key
                by_key[k, label] = list(inspect(r))
                for report in by_key[k, label]:
                    if report["category"] != "sales":
                        flags.append(dict(cycle=cycle, stage=stage, origin=k[0], filing=label, **report))
    assert len(by_key) == len(keys) * (2 if historical else 1)
    kind, amounts = Counter(), Counter()
    for c in calls:
        exposure = set()
        for k in [c["cik"], *c["peers"].split()]:
            for label in ["baseline", "actual"] if historical else ["baseline"]:
                for report in by_key[(int(c["year"]), k), label]:
                    exposure.add(report["category"])
                    if report["sales_conflict"]:
                        exposure.add("different_sales")
        kind.update(exposure)
    for reports in by_key.values():
        amounts.update(report["category"] for report in reports)
    counts.append(
        dict(
            cycle=cycle,
            stage=stage,
            status="graded" if historical else "pending",
            groups=len(calls),
            member_years=len(keys),
            checked_fields=sum(amounts.values()),
            investment_fields=amounts["investment"],
            financial_sum_fields=amounts["financial_sum"],
            investment_groups=kind["investment"],
            financial_sum_groups=kind["financial_sum"],
            different_sales_groups=kind["different_sales"],
        )
    )


if __name__ == "__main__":
    counts, flags = [], []
    for folder, extra in [(C2, ["forward"]), (C3, ["prospective"]), (HERE, [])]:
        for phase in (*PHASES, *extra):
            review(folder, phase, counts, flags)
    write("lineage.csv", counts)
    write("non-sales.csv", flags)
    print(len(counts), "separate checks", len(flags), "flagged amounts")
