"""Independent F-011 replay from the sealed portable USD statements, without application imports."""

from collections import defaultdict
from datetime import date, datetime, timedelta
from math import log
from statistics import median

from archive import PHASES, read_panel
from checks import DAY, ROOT, hash_file, records, same, verify

REVENUE = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "GrossInvestmentIncomeOperating",
    "InvestmentIncomeNet",
)
EARNINGS = ("NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic")
DIMS = ("sales", "earnings", "margin", "cash", "leverage", "liquidity", "change")
METRICS = (
    "revenue_growth_percent",
    "net_income_growth_percent",
    "profit_margin_percent",
    "free_cash_flow_margin_percent",
    "debt_to_revenue_percent",
    "current_ratio",
    "net_margin_change_percent",
)
DIVISIONS = ("01-09", "10-19", "20-39", "40-49", "50-59", "70-89")
LABELS = ("negative", "neutral", "positive")
MACRO = {int(r["year"]): r for r in records(ROOT / "conditions.csv")}


def percent(x, y):
    if None not in (x, y) and y > 0:
        return x / y * 100


def growth(x, y):
    return percent(x - y, y) if None not in (x, y) else None


def data(row):
    empty = dict.fromkeys(DIMS)
    if "facts" not in row:
        return empty
    obs = defaultdict(dict)
    for tag, start, end, val in row["facts"]:
        if (start is None) != (
            tag
            in {
                "LongTermDebt",
                "LongTermDebtCurrent",
                "LongTermDebtNoncurrent",
                "AssetsCurrent",
                "LiabilitiesCurrent",
            }
        ):
            continue
        if end > row["filed"] or (start and not 335 <= (DAY(end) - DAY(start)).days + 1 <= 395):
            continue
        obs[end].setdefault(tag, (start, val))
    periods = {}
    for end, tags in obs.items():
        first = next((tags[k] for k in REVENUE if k in tags), None)
        if not first and "InterestIncomeExpenseNet" in tags:
            a = tags["InterestIncomeExpenseNet"]
            b = next(
                (
                    tags[k]
                    for k in ("NoninterestIncome", "NonoperatingIncomeExpense")
                    if k in tags and tags[k][0] == a[0]
                ),
                None,
            )
            if b:
                first = (a[0], a[1] + b[1])
        income = next((tags[k] for k in EARNINGS if k in tags), None)
        if not first and not income:
            continue
        start = (first or income)[0]
        assert start
        periods[end] = (
            start,
            first[1] if first else None,
            income[1] if income and income[0] == start else None,
        )
    if not periods:
        assert row.get("reason") == "missing_original_annual"
        return empty
    end = max(periods)
    if abs((DAY(end) - DAY(row["roster_end"])).days) > 16:
        assert row.get("reason") == "inconsistent_annual_end"
        return empty
    assert end == row["end"]
    start, sales, earnings = periods.pop(end)
    older = max(periods, default=None)
    old_sales = old_earn = None
    if older and 335 <= (DAY(end) - DAY(older)).days <= 395:
        _, old_sales, old_earn = periods[older]
    tags = obs[end]

    def pick(*names, instant=False):
        return next(
            (tags[k][1] for k in names if k in tags and tags[k][0] == (None if instant else start)), None
        )

    margin, prev = percent(earnings, sales), percent(old_earn, old_sales)
    cf = pick("NetCashProvidedByUsedInOperatingActivities")
    capex = pick("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
    op = pick("OperatingIncomeLoss")
    interest = pick("InterestExpenseNonoperating", "InterestExpenseDebt")
    fcf = cf - abs(capex) if None not in (cf, capex) else None
    total, cur, long, ca, cl = (
        pick(k, instant=True)
        for k in (
            "LongTermDebt",
            "LongTermDebtCurrent",
            "LongTermDebtNoncurrent",
            "AssetsCurrent",
            "LiabilitiesCurrent",
        )
    )
    if total is None and None not in (cur, long) and min(cur, long) >= 0:
        total = cur + long
    current = {v for t, s, e, v in row["facts"] if t == "LongTermDebtCurrent" and s is None and e == end}
    return dict(
        rev=sales,
        prior=old_sales,
        end=DAY(end),
        older=older,
        margin=margin,
        sales=growth(sales, old_sales),
        earnings=growth(earnings, old_earn),
        cash=percent(fcf, sales),
        leverage=percent(total, sales) if total is not None and total >= 0 else None,
        liquidity=ca / cl if None not in (ca, cl) and ca >= 0 and cl > 0 else None,
        change=margin - prev if None not in (margin, prev) else None,
        service=op / interest if None not in (op, interest) and interest > 0 else None,
        operating=percent(op, sales),
        fcf=fcf,
        current=next(iter(current)) if len(current) == 1 else None,
    )


def spread(group, k):
    vals = [r[k] for r in group]
    if None not in vals:
        return (vals[0] - median(vals[1:])) * (-1 if k == "leverage" else 1)


def label(group):
    g, m = spread(group, "sales"), spread(group, "margin")
    if g > 1 + 1e-10 and m > 0.5 + 1e-10:
        return "positive"
    if g < -1 - 1e-10 and m < -0.5 - 1e-10:
        return "negative"
    return "neutral"


def score(group):
    raw = 0
    for k, w, s in zip(DIMS, [12, 10, 10, 5, 2, 1, 5], [20, 30, 20, 15, 30, 0.8, 5]):
        d = spread(group, k)
        raw += round(max(0, min(w, w / 2 + d / s * w / 2)), 1)
    result = round(100 * round(raw, 1) / 45, 1)
    return result, ("positive" if result >= 65 else "negative" if result < 35 else "neutral")


def variants(c, group, alt):
    v, mode = score(group)
    assert float(c["score"]) == v and c["v6"] == mode
    assert (
        c["closer_dates"] == score(alt)[1] and c["neutral"] == "neutral" and c["persistence"] == label(group)
    )
    for name in (*DIMS, "service", "operating"):
        diff = spread(group, name)
        if diff is None:
            assert not c[name] and not c[name + "_spread"]
            continue
        same(c[name + "_spread"], diff)
        threshold = {"sales": 1, "margin": 0.5}.get(name, 0)
        agrees = diff * {"positive": 1, "neutral": 0, "negative": -1}[mode] > threshold + 1e-10
        assert c[name] == (mode if agrees else "neutral")
    t = group[0]
    assert float(c["fcf_usd"]) == t["fcf"]
    service = t["service"]
    debt = t["current"]
    assert (float(c["current_usd"]) if c["current_usd"] else None) == debt
    for name, field, ratio in [
        ("interest", "operating_cover", service),
        ("current_debt", "cash_cover", t["fcf"] / debt if debt and debt > 0 else None),
    ]:
        if ratio is None:
            assert not c[name] and not c[field]
        else:
            same(c[field], ratio)
            assert c[name] == ("neutral" if mode == "positive" and ratio < 1 else mode)
    d = c["sic"][:2]
    for div in DIVISIONS:
        active = div[:2] <= d <= div[-2:]
        assert c["cash_" + div] == (c["cash"] if active else mode)
        assert (div == c["division"]) == active
    assert c["industry"] == c["operating" if "10" <= d <= "49" else "sales" if "50" <= d <= "59" else "cash"]
    macro = MACRO[int(c["year"])]
    for key, indicator, limit in [
        ("cycle", "may_unemployment_sa_pct", 5),
        ("rates", "fed_target_upper_pct", 4),
    ]:
        assert c[key] == (c["cash"] if float(macro[indicator]) >= limit else mode)


def audit(phase):
    baseline = read_panel(phase, "baseline")
    actual = read_panel(phase, "actual")
    history = {k: data(r) for k, r in baseline.items()}
    observations = {k: data(r) for k, r in actual.items()}

    def keyed(kind):
        return {(int(r["year"]), r["cik"]): r for r in records(ROOT / f"{phase}-{kind}.csv")}

    trials, calls, results, pairs = map(keyed, ["attempts", "predictions", "grades", "comparisons"])
    assert set(trials) == set(baseline)
    assert set(calls) == set(results)
    assert set(actual) == {(y, k) for (y, cik), c in calls.items() for k in (cik, *c["peers"].split())}
    assert set(pairs) == {k for k, r in results.items() if r["status"] == "graded"}
    eligible = defaultdict(list)
    for key, v in history.items():
        missing = " ".join(tag for field, tag in zip(DIMS, METRICS) if v[field] is None)
        assert trials[key]["gaps"] == missing, (key, missing, trials[key]["gaps"])
        if None not in (v["sales"], v["margin"]):
            eligible[key[0], trials[key]["sic"]].append(key)
    for key, t in trials.items():
        y, cik = key
        day = date(y, 6, 30)
        cohort = eligible[y, t["sic"]]
        target = history[key]
        if key not in cohort:
            assert key not in calls
            continue

        def gap(k):
            return abs((history[k]["end"] - target["end"]).days)

        def dist(k):
            return abs(log(history[k]["rev"] / target["rev"]))

        choices = sorted((k for k in cohort if k != key and gap(k) <= 120), key=lambda k: (dist(k), k))

        def ids(keys):
            return [k[1] for k in keys[:3]]

        assert t["unfiltered"].split() == ids(choices)
        complete = [k for k in choices if not trials[k]["gaps"]]
        if t["gaps"] or len(complete) < 2:
            assert key not in calls
            continue
        assert t["reason"] == "forecast" and int(t["unfiltered_scored"]) == (choices[:3] == complete[:3])
        c = calls[key]
        assert c["peers"].split() == ids(complete)
        alternative = sorted(complete, key=lambda k: (gap(k), dist(k), k))
        assert c["other_group"].split() == ids(alternative)
        assert c["as_of"] == day.strftime("%d/%m/%Y") and c["deadline"] == (
            day + timedelta(days=450)
        ).strftime("%d/%m/%Y")
        group = [key, *complete[:3]]
        variants(c, [history[k] for k in group], [target] + [history[k] for k in alternative[:3]])
        result = results[key]
        first = None
        dates = []
        changed = []
        for k in group:
            r, v, previous = actual[k], observations[k], history[k]
            assert DAY(baseline[k]["filed"]) <= day
            assert (day - previous["end"]).days <= 550 and previous["end"] == DAY(r["baseline_end"])
            if "filed" in r:
                assert day < DAY(r["filed"]) <= day + timedelta(days=450)
            problem = r.get("reason")
            if not problem:
                if not 335 <= (v["end"] - previous["end"]).days <= 395:
                    problem = "wrong_period"
                elif None in (v["sales"], v["margin"]):
                    problem = "missing_metrics"
                elif v["older"] != baseline[k]["end"]:
                    problem = "mismatched_comparison"
                elif first and abs((first - v["end"]).days) > 120:
                    problem = "misaligned_period"
            if problem:
                assert not result["actual"] and result["unavailable"] == k[1] and not result["outcome"]
                assert result["status"] == ("target_" if k == key else "peer_") + problem
                break
            first = first or v["end"]
            dates.append(DAY(r["filed"]).strftime("%d/%m/%Y"))
            if previous["rev"] != v["prior"]:
                changed.append(k[1])
        else:
            group = [observations[k] for k in group]
            assert result["actual"] == label(group)
            same(result["growth_pp"], spread(group, "sales"))
            same(result["margin_pp"], spread(group, "margin"))
            assert result["outcome"] == first.strftime("%d/%m/%Y")
            assert result["cohort_filed"].split() == dates
            assert result["comparison_recast"].split() == changed
            assert all(
                pairs[key][k] == value
                for source in (c, result)
                for k, value in source.items()
                if k != "unavailable"
            )
            assert int(pairs[key]["new_coverage"]) == 1 - int(t["unfiltered_scored"])
    print(
        phase,
        len(trials),
        "attempts",
        len(calls),
        "calls",
        len(pairs),
        "grades",
        flush=True,
    )
    return list(pairs.values())


def chronology():
    stamps = []
    for stem in ("method", "forecasts", "early", "final"):
        utc, digest, manifest = (ROOT / f"{stem}.utc").read_text().split()
        assert hash_file(ROOT / manifest) == digest
        verify(ROOT / manifest)
        stamps.append(utc)
    assert stamps == sorted(set(stamps))
    early, final = (records(ROOT / f"{phase}-predictions.csv") for phase in PHASES)

    def todate(s):
        return datetime.strptime(s, "%d/%m/%Y")

    assert max(todate(c["deadline"]) for c in early) < min(todate(c["as_of"]) for c in final)
    assert all(
        todate(r[k]) <= datetime(int(r["year"]), 6, 30)
        for r in MACRO.values()
        for k in ("released_et_0830", "decision")
    )


if __name__ == "__main__":
    chronology()
    for phase in PHASES:
        audit(phase)
