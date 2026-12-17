"""Paired forecasts against the same prespecified revenue-size reference group."""
from datetime import timedelta
from itertools import batched, groupby
from math import log
from unittest.mock import patch

from records import ADDITIONAL, HERE, PHASES, entries, origin, read, recorded, seal, stamp, write
from panel import parsed
import calls
from engine import forecast, main
from forecast import comparable, display, member
from prospective import SALES

CONDITIONS = {int(r["year"]): r for r in entries("conditions.csv")}
PRIMARY = "margin_peers"
MODELS = ("v6", PRIMARY, *(m for m in calls.MODELS if m not in ("v6", "closer_dates")))


def sales(row, report):
    """Require support for both sides of growth in this particular accession."""
    if row.get("reason"):
        return row["reason"], ""
    if len(report["reports"]) < 2:
        return "missing_comparison", ""
    common = set(SALES)
    for p in report["reports"][:2]:
        matched = [(t, v) for t, s, e, v in row["facts"] if t in (*SALES, ADDITIONAL)
                   and s == p["period_start"] and e == p["fiscal_date"]]
        values = {v for t, v in matched}
        if len(values) > 1:
            return "conflicting_sales", ""
        if not p["revenue"] or p["revenue"] <= 0 or not any(t in SALES and v == p["revenue"] for t,v in matched):
            return "unsupported_sales", ""
        common.intersection_update(t for t, _ in matched)
    if not common:
        return "no_shared_sales_tag", ""
    return "", " ".join(sorted(common))


def choose(cik, candidates, companies, by_margin=False):
    def key(k):
        distance = abs(log(companies[k]["revenue"] / companies[cik]["revenue"]))
        margin = abs(companies[k]["net_margin_percent"] - companies[cik]["net_margin_percent"]) if by_margin else 0
        return margin, distance, k
    return sorted(candidates, key=key)[:3]


def cohort(year, sic, inputs):
    rows = {r["cik"]: r for r in inputs}
    reports = {k: parsed(r) for k, r in rows.items()}
    companies = {k: member(v) for k, v in reports.items()}
    support = {k: sales(r, reports[k]) for k, r in rows.items()}
    day = origin(year)
    for batch, keys in enumerate(batched(sorted(rows), 10), 1):
        for k in keys:
            row, c = rows[k], companies[k]
            problem, tags = support[k]
            trial = dict(year=year, batch=f"{year}-{sic}-{batch}", cik=k, name=row["name"], sic=sic,
                         accession=row["accession"], country=row["country"], gaps=" ".join(c["gaps"]),
                         sales_check=problem, supported_tags=tags, legacy_peers="", legacy_scored=0,
                         unfiltered="", unfiltered_scored=0, reason=problem or "no_comparable_baseline")
            if not comparable(c):
                yield trial, None
                continue
            aligned = [p for p,v in companies.items() if p != k and comparable(v) and main._outlook_periods_align(c,v)]
            old = choose(k, [p for p in aligned if not companies[p]["gaps"]], companies)
            trial.update(legacy_peers=" ".join(old), legacy_scored=int(not c["gaps"] and len(old) >= 2))
            if problem:
                yield trial, None
                continue
            usable = [p for p in aligned if not support[p][0]]
            nearest = choose(k, usable, companies)
            trial["unfiltered"] = " ".join(nearest)
            pool = [p for p in usable if not companies[p]["gaps"]]
            if c["gaps"] or len(pool) < 2:
                trial["reason"] = ("target_missing_metrics" if c["gaps"] else
                                   "too_few_comparable" if len(usable) < 2 else "too_few_complete")
                yield trial, None
                continue
            peers = choose(k, pool, companies)
            other = choose(k, pool, companies, True)
            trial.update(reason="forecast", unfiltered_scored=int(peers == nearest))
            base = forecast(reports, k, peers, day)
            alt = forecast(reports, k, other, day) if set(other) != set(peers) else base
            for result in (base, alt):
                assert result["score"] is not None and result["coverage"]["available_weight"] == 45
                assert result["coverage"]["usable_peer_count"] == len(peers)
            call = dict(year=year, batch=trial["batch"], cik=k, name=row["name"], sic=sic, country=row["country"],
                        as_of=display(day), deadline=display(day + timedelta(days=450)),
                        fiscal=display(row["end"]), filed=display(row["filed"]), accession=row["accession"],
                        pool=" ".join(sorted(pool)), peers=" ".join(peers), score=base["score"],
                        confidence=base["confidence"], other_group=" ".join(other), other_score=alt["score"],
                        margin_peers=alt["direction"], choice=int(len(pool)>3), changed_set=int(set(other)!=set(peers)),
                        screened_out_peer=int(peers != old), new_coverage=int(peers != nearest))
            call.update(calls.alternatives(base["direction"], [c, *(companies[p] for p in peers)], row))
            assert all(key in call for key in MODELS)
            yield trial, call


def freeze():
    recorded("method", "protocol.sha256")
    artifacts = ["protocol.sha256", "method.utc", "sources.csv", "sampling.csv"]
    with patch.object(calls, "CONDITIONS", CONDITIONS):
        for phase in PHASES:
            attempts, predictions = [], []
            inputs = f"{phase}-baseline.jsonl.gz"
            for (year, sic), group in groupby(read(HERE / inputs), lambda r: (r["year"], r["sic"])):
                for trial, call in cohort(year, sic, group):
                    attempts.append(trial)
                    if call:
                        predictions.append(call)
            assert len(attempts) == len({(r["year"], r["cik"]) for r in attempts})
            assert len(attempts) == sum(int(r["attempts"]) for r in entries("sampling.csv")
                                        if (int(r["year"]) < 2020) == (phase == "early"))
            write(f"{phase}-attempts.csv", attempts)
            write(f"{phase}-predictions.csv", predictions)
            artifacts.extend([inputs, f"{phase}-attempts.csv", f"{phase}-predictions.csv"])
            print(phase, len(attempts), "attempts", len(predictions), "predictions", flush=True)
    seal("predictions.sha256", artifacts)
    print("Calls locked", stamp("forecasts", "predictions.sha256"), flush=True)
