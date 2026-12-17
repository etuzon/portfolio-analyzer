"""Pre-outcome historical calls. Keep every attempt, including ineligible cohorts."""
from datetime import date, timedelta
from itertools import batched, groupby
from math import log
from statistics import median

from panel import HERE, PHASES, entries, parsed, read, receipt, seal, verify, write
from engine import forecast, main
from evidence import origin
from forecast import comparable, confirm, display, hypotheses, member

CONDITIONS = {int(r["year"]): r for r in entries("conditions.csv")}
DIVISIONS = ("01-09", "10-19", "20-39", "40-49", "50-59", "70-89")
MODELS = ("v6", "cash", "neutral", "persistence", "margin", "sales", "earnings", "change",
          "leverage", "liquidity", "operating", "service", "interest", "current_debt",
          "closer_dates", "industry", "cycle", "rates", *("cash_" + k for k in DIVISIONS))


def division(sic):
    return next(name for name in DIVISIONS if name[:2] <= sic[:2] <= name[-2:])


def stress(direction, numerator, denominator):
    if numerator is None or denominator is None or denominator <= 0:
        return None, None
    call = "neutral" if direction == "positive" and numerator < denominator else direction
    return numerator / denominator, call


def alternatives(v6, companies, source):
    year, sic = source["year"], source["sic"]
    # Reuse the identical cash rule as cycle 2, including its tolerance.
    result = hypotheses(v6, companies, year, sic)
    result.pop("sector")
    result["division"] = div = division(sic)
    op = [c["operating_margin_percent"] for c in companies]
    delta = None if None in op else op[0] - median(op[1:])
    result["operating_spread"] = delta
    result["operating"] = confirm(v6, delta, 0)
    result["industry"] = (result["operating"] if "10" <= sic[:2] <= "49"
                          else result["sales"] if div == "50-59" else result["cash"])
    for d in DIVISIONS:
        result["cash_" + d] = result["cash"] if div == d else v6
    ratio = companies[0]["interest_coverage"]
    result["operating_cover"] = ratio
    result["interest"] = stress(v6, ratio, 1)[1]
    current = {v for tag, start, end, v in source["facts"]
               if tag == "LongTermDebtCurrent" and start is None and end == source["end"]}
    result["current_usd"] = current.pop() if len(current) == 1 else None
    result["fcf_usd"] = companies[0]["free_cash_flow"]
    result["cash_cover"], result["current_debt"] = stress(v6, result["fcf_usd"], result["current_usd"])
    result["unemployment"] = float(CONDITIONS[year]["may_unemployment_sa_pct"])
    result["policy_upper"] = float(CONDITIONS[year]["fed_target_upper_pct"])
    result["cycle"] = result["cash"] if result["unemployment"] >= 5 else v6
    result["rates"] = result["cash"] if result["policy_upper"] >= 4 else v6
    return result


def cohort(year, sic, records):
    rows = {r["cik"]: r for r in records}
    reports = {k: parsed(r) for k, r in rows.items()}
    companies = {k: member(data) for k, data in reports.items()}
    day = origin(year)
    for batch, targets in enumerate(batched(sorted(rows), 10), 1):
        for cik in targets:
            row, company = rows[cik], companies[cik]
            trial = dict(year=year, batch=f"{year}-{sic}-{batch}", cik=cik, name=row["name"], sic=sic,
                         accession=row["accession"], gaps=" ".join(company["gaps"]), unfiltered="",
                         unfiltered_scored=0, reason=row.get("reason", "no_comparable_baseline"))
            if not comparable(company):
                yield trial, None
                continue
            def distance(k):
                return abs(log(companies[k]["revenue"] / company["revenue"]))
            def date_distance(k):
                return abs((date.fromisoformat(rows[k]["end"]) - date.fromisoformat(row["end"])).days)
            pool = [k for k, c in companies.items() if k != cik and comparable(c)
                    and main._outlook_periods_align(company, c)]
            ordered = sorted(pool, key=lambda k: (distance(k), k))
            trial["unfiltered"] = " ".join(ordered[:3])
            complete = [k for k in ordered if not companies[k]["gaps"]]
            if company["gaps"] or len(complete) < 2:
                trial["reason"] = ("target_missing_metrics" if company["gaps"]
                                   else "too_few_comparable" if len(ordered) < 2 else "too_few_complete")
                yield trial, None
                continue
            peers = complete[:3]
            trial.update(reason="forecast", unfiltered_scored=int(ordered[:3] == peers))
            alternative = sorted(complete, key=lambda k: (date_distance(k), distance(k), k))[:3]
            base = forecast(reports, cik, peers, day)
            other = forecast(reports, cik, alternative, day) if alternative != peers else base
            for output in (base, other):
                assert output["score"] is not None and output["coverage"]["available_weight"] == 45
                assert output["coverage"]["usable_peer_count"] == len(peers)
            call = dict(year=year, batch=trial["batch"], cik=cik, name=row["name"], sic=sic,
                        as_of=display(day), deadline=display(day + timedelta(days=450)),
                        fiscal=display(row["end"]), filed=display(row["filed"]), accession=row["accession"],
                        peers=" ".join(peers), score=base["score"], confidence=base["confidence"],
                        other_group=" ".join(alternative), closer_dates=other["direction"])
            call.update(alternatives(base["direction"], [company, *(companies[k] for k in peers)], row))
            assert call["cash"] in ("neutral", call["v6"]) and all(k in call for k in MODELS)
            yield trial, call


def freeze():
    verify("protocol.sha256")
    files = ["protocol.sha256", "method.utc", "sources.csv"]
    for phase in PHASES:
        inputs = f"{phase}-baseline.jsonl.gz"
        groups = groupby(read(HERE / inputs), lambda r: (r["year"], r["sic"]))
        trials, predictions = [], []
        for (year, sic), records in groups:
            for trial, call in cohort(year, sic, records):
                trials.append(trial)
                if call:
                    predictions.append(call)
        assert len(trials) == len({(r["year"], r["cik"]) for r in trials})
        write(f"{phase}-attempts.csv", trials)
        write(f"{phase}-predictions.csv", predictions)
        files.extend([inputs, f"{phase}-attempts.csv", f"{phase}-predictions.csv"])
        print(phase, len(trials), "attempts", len(predictions), "forecasts", flush=True)
    seal("predictions.sha256", files)
    print("Both panels sealed", receipt("forecasts.utc", "predictions.sha256"))


if __name__ == "__main__":
    freeze()
