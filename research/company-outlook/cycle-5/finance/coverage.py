"""Describe missing financial evidence among targets passing both years of the sales screen."""

from collections import Counter

from review import CAPEX, CASH, DAY, PHASES, ROOT, key, read, save, statements

DEBT = ("LongTermDebt", "LongTermDebtCurrent", "LongTermDebtNoncurrent")
GAPS = {
    "debt": "debt_to_revenue_percent",
    "cash": "free_cash_flow_margin_percent",
    "profit_growth": "net_income_growth_percent",
}


def evidence(item, tags, instant=False):
    for tag, start, end, amount in item["facts"]:
        if amount is None or tag not in tags or end != item["end"]:
            continue
        if not start and instant and amount >= 0:
            return True
        if start and not instant and 335 <= (DAY(end) - DAY(start)).days + 1 <= 395:
            return True
    return False


def missing(phase):
    counts = Counter()
    attempts = {key(r): r for r in read(ROOT / f"{phase}-attempts.csv")}
    for item in statements(ROOT / f"{phase}-baseline.jsonl.gz"):
        r = attempts.pop(key(item))
        counts["attempted"] += 1
        if r["sales_check"]:
            counts["failed_sales_or_source"] += 1
            continue
        counts["passed_sales"] += 1
        gaps = set(r["gaps"].split())
        if not gaps:
            counts["all_metrics"] += 1
            counts["forecast"] += r["reason"] == "forecast"
        for metric, tag in GAPS.items():
            counts["missing_" + metric] += tag in gaps
            counts["only_" + metric] += gaps == {tag}
        if GAPS["debt"] in gaps:
            total, current, noncurrent = (evidence(item, [t], True) for t in DEBT)
            if total or (current and noncurrent):
                label = "tags_present"
            elif current:
                label = "current_only"
            elif noncurrent:
                label = "noncurrent_only"
            else:
                label = "no_supported_amount"
            counts["debt_" + label] += 1
        if GAPS["cash"] in gaps:
            op, outlay = evidence(item, [CASH]), evidence(item, CAPEX)
            counts[
                "cash_"
                + {
                    (True, True): "tags_present",
                    (True, False): "no_outlay",
                    (False, True): "no_ocf",
                    (False, False): "neither",
                }[op, outlay]
            ] += 1
    assert not attempts
    assert counts["forecast"] == len(read(ROOT / f"{phase}-predictions.csv"))
    for metric in ("cash", "debt"):
        assert (
            sum(n for k, n in counts.items() if k.startswith(metric + "_")) == counts["missing_" + metric]
        )
    return counts


def run():
    totals = {phase: missing(phase) for phase in PHASES}
    labels = sorted(set.union(*(set(group) for group in totals.values())))
    rows = [{"measure": field, **{p: c[field] for p, c in totals.items()}} for field in labels]
    save("coverage.csv", rows)
    for row in rows:
        print(*row.values())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    run()
