"""Post hoc sales-coverage diagnostics. Never change a forecast, grade or peer."""

from prospective import sales_check
from panel import HERE, OLD, PHASES, entries, parsed, read, verify, write
from metrics import intervals, paired

COMPARATORS = ("v6", "cash", "neutral", "persistence")


def flags(phase, rows):
    folder = OLD if phase == "forward" else HERE
    issues = {}
    for stage in (("baseline",) if phase == "forward" else ("baseline", "actual")):
        wanted = {(r["year"], k) for r in rows for k in (r["cik"], *r["peers"].split())}
        for record in read(folder / f"{phase}-{stage}.jsonl.gz"):
            key = str(record["year"]), record["cik"]
            if key not in wanted:
                continue
            data = parsed(record)
            reason = sales_check(record, data)
            assert reason in ("", "conflicting_sales", "unsupported_sales")
            if reason == "unsupported_sales":
                for r in data["reports"][:2]:
                    assert ["InvestmentIncomeNet", r["period_start"], r["fiscal_date"], r["revenue"]] in record["facts"]
            issues[key + (stage,)] = reason
    for row in rows:
        risk = {"unsupported_sales": [], "conflicting_sales": []}
        for cik in [row["cik"], *row["peers"].split()]:
            for part in ("baseline", "actual") if phase != "forward" else ("baseline",):
                issue = issues[row["year"], cik, part]
                if issue:
                    risk[issue].append(f"{cik}/{part}")
        fields = ("year", "cik", "name", "sic", "fiscal", "peers", "score", *COMPARATORS)
        yield dict(phase=phase, **{k: row[k] for k in fields}, actual=row.get("actual", ""),
                   **{k:" ".join(v) for k,v in risk.items()})


def run():
    metrics, observations = [], []
    reference = {(r["phase"], r["sample"]): r for r in entries("finance/revenue-sensitivity.csv")}
    for phase in PHASES:
        verify(f"{phase}-results.sha256")
        audited = list(flags(phase, list(entries(f"{phase}-comparisons.csv"))))
        observations.extend(audited)
        screened = [r for r in audited if not r["unsupported_sales"]]
        narrower = [r for r in screened if not r["conflicting_sales"]]
        for name, group in (("as_frozen", audited), ("omit_affected_groups", screened),
                            ("also_omit_conflicting_sales", narrower)):
            for key in COMPARATORS:
                stat = paired(group, key)
                assert stat["hits"] == int(reference[phase, name][key])
                metrics.append(dict(phase=phase, sample=name, model=key, **stat, **intervals(group, key)))
    write("annual-review.csv", observations)
    write("review-metrics.csv", metrics)
    prior = list(flags("forward", list(entries("../cycle-2/forward-predictions.csv"))))
    assert not any(r["unsupported_sales"] for r in prior)
    write("prior-ledger-sales.csv", prior)
    print(len(observations), "historical groups", sum(bool(r["unsupported_sales"]) for r in observations),
          "fallbacks,", sum(bool(r["conflicting_sales"]) for r in prior), "prior forward groups with varying sales")


if __name__ == "__main__":
    run()
