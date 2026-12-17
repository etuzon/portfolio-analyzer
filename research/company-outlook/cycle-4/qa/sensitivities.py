"""Independent checks of sales-scope, eligibility, related issuers and peer selection diagnostics."""
from collections import defaultdict
from datetime import date
from itertools import combinations
from math import comb, log
from random import Random
from statistics import mean

from spec import C2, C4, DAY, PHASES, evidence, history, inputs, records, same, table
from annual import DIMS, EARNINGS, REVENUE, data, label, score, spread
from outcomes import MAIN, key, phase_rows
from statistics_check import intervals, scores

FIN = C4 / "finance"
USD = 1_000_000
ISO = date.fromisoformat


def forward():
    prior = {r["cik"]: r for r in records(C2 / "forward-predictions.csv")}
    raw = {r["cik"]: dict(r, roster_end=r["end"]) for r in inputs(C2 / "forward-baseline.jsonl.gz") if r["cik"] in prior}
    filings, values, groups = [{r["cik"]: r for r in records(FIN / f"{name}.csv")} for name in ("filings", "amounts", "groups")]
    assert len(raw) == 95 and len(filings) == len(values) == 10
    current = {k: data(r) for k, r in raw.items()}
    modes = {name: dict(current) for name in ("", "total_", "swap_", "debt_", "fuel_")}
    for k, filing in filings.items():
        r = raw[k]
        assert ISO(r["filed"]) == DAY(filing["filed"]) and r["accession"].replace("-", "") in filing["url"]
        v = current[k]
        for year in ("2025", "2024"):
            sold = {val/USD for tag, a, b, val in r["facts"] if tag in REVENUE[:3]
                    and a == year+"-01-01" and b == year+"-12-31"}
            assert sold == {float(filing[col + year]) for col in ("total_", "other_scope_")}
        same(v["fcf"]/USD, float(filing["operating_cash"])-float(filing["capex"]))
        same(v["leverage"], 100*float(filing["tag_debt"])*USD/v["rev"])
        alt = data(dict(r, facts=[fact for fact in r["facts"] if fact[0] != "Revenues"]))
        modes["swap_"][k] = alt
        modes["total_"][k] = v if v["rev"]/USD == float(filing["total_2025"]) else alt
        modes["debt_"][k] = dict(v, leverage=100*float(filing["statement_debt"])*USD/v["rev"])
        if k == "0001622536":
            modes["fuel_"][k] = dict(v, cash=100*(v["fcf"]-108*USD)/v["rev"])
            same(values[k]["fcf_including_nuclear_fuel_pct"], modes["fuel_"][k]["cash"], "0.0000051")
        expected = dict(v6_sales=v["rev"]/USD, alternative_sales=alt["rev"]/USD,
                        v6_growth_pct=v["sales"], alternative_growth_pct=alt["sales"],
                        fcf=v["fcf"]/USD, fcf_margin_pct=v["cash"], debt_ratio_pct=v["leverage"],
                        other_debt_ratio_pct=modes["debt_"][k]["leverage"])
        for name, value in expected.items():
            same(values[k][name], value, "0.0000051")
    affected = {k for k, r in prior.items() if set(filings).intersection({k, *r["peers"].split()})}
    assert len(affected) == 30 and affected == groups.keys()
    for k in affected:
        r = groups[k]
        assert prior[k]["peers"] == r["peers"]
        for prefix, amounts in modes.items():
            members = [amounts[i] for i in (k, *r["peers"].split())]
            points, mode = score(members)
            cash = mode if spread(members, "cash") * ((mode=="positive")-(mode=="negative")) > 1e-10 else "neutral"
            assert points == float(r[prefix + "score"]) and mode == r[prefix + "v6"]
            assert r[prefix+"persistence"] == label(members) and r[prefix+"cash"] == cash
    print("Forward sensitivities", {p: [sum(r[k]!=r[p+k] for r in groups.values())
           for k in ("score", "v6", "cash", "persistence")] for p in modes if p})


def repeated_and_investment(phase, baseline):
    overlaps = defaultdict(list)
    fallback = {}
    for k, r in baseline.items():
        if "end" not in r:
            continue
        by_end = defaultdict(dict)
        for tag, start, end, amount in r["facts"]:
            if start and end <= r["filed"] and 335 <= (ISO(end)-ISO(start)).days + 1 <= 395:
                by_end[end].setdefault(tag, (start, amount))
        ends = sorted([e for e, tags in by_end.items() if tags.keys() & set((*REVENUE, *EARNINGS))], reverse=True)
        flags = []
        for i, e in enumerate(ends[:2]):
            tags = by_end[e]
            source = next((tag for tag in REVENUE if tag in tags), None)
            if not source:
                continue
            start, amount = tags[source]
            if amount <= 0:
                continue
            if source in REVENUE[3:]:
                flags.append("comparison" if i else "latest")
            operating = tags.get("NetCashProvidedByUsedInOperatingActivities")
            if i == 0 and operating and operating[0] == start and operating[1]:
                overlaps[e, amount, operating[1]].append(k)
        if flags:
            fallback[k] = sorted(flags)
    assert fallback == {key(r): r["period"].split() for r in phase_rows(phase, "investment-fallback")}
    repeated = {k: identity for identity, records_for_id in overlaps.items() if len(records_for_id) > 1 for k in records_for_id}
    assert repeated == {key(r): (r["end"], float(r["sales"]), float(r["operating_cash"]))
                        for r in phase_rows(phase, "matched-statements")}
    print(phase, len(fallback), "investment amount fallbacks", len(repeated), "same date/sales/cash")


def diagnostics(phase, old, current):
    attempts = evidence(phase, "baseline")
    repeated_and_investment(phase, attempts)
    predictions, grades = table(phase, "predictions"), table(phase, "grades")
    details = {key(r): r for r in phase_rows(phase, "finance/peer-details")}
    assert predictions.keys() == details.keys()
    needed = {(year, k) for (year, cik), r in predictions.items() for k in (cik, *r["pool"].split())}
    measures = {key: data(attempts[key]) for key in needed}
    outcomes = evidence(phase, "actual")
    for k, c in predictions.items():
        year, cik = k
        target = measures[k]
        pool = c["pool"].split()
        result, actual = details[k], grades[k]["actual"]
        assert result["actual"] == actual
        assert result["set_changed"] == c["changed_set"]
        assert int(result["eligible"]) == len(pool)
        assert int(result["direction_changed"]) == (c["v6"] != c["margin_peers"])
        contributions = {}
        for prefix, col in (("size", "peers"), ("alt", "other_group")):
            peers = [measures[year, m] for m in c[col].split()]
            same(result[prefix+"_gap_pp"], mean(abs(p["margin"]-target["margin"]) for p in peers), "0.00000051")
            same(result[prefix+"_log_gap"], mean(abs(log(p["rev"]/target["rev"])) for p in peers), "0.00000051")
            contributions[prefix] = {}
            for name, w, s in zip(DIMS, (12,10,10,5,2,1,5), (20,30,20,15,30,.8,5)):
                diff = spread([target, *peers], name)
                points = round(min(w, max(0, w/2 + diff/s*w/2)), 1)
                contributions[prefix][name] = 100*points/45
        for name in DIMS:
            same(result["delta_"+name], contributions["alt"][name]-contributions["size"][name], "0.00000051")
        if actual:
            files = {outcomes[year, t]["accession"] for t in (cik, *c["peers"].split())}
            assert int(result["prior_exposure"]) == len(files & old)
            assert int(result["all_exposure"]) == len(files & current)
        if actual and len(pool) > 3:
            n = comb(len(pool), 3)
            triples = list(combinations(sorted(pool), 3))
            if n > 512:
                triples = Random(f"{year}-{cik}").sample(triples, 512)
            hits = sum(score([target, *(measures[year, t] for t in triple)])[1] == actual for triple in triples)
            assert (n, len(triples), hits) == tuple(int(result[j]) for j in ("triples", "sampled", "hits"))
        else:
            assert not any(result[j] for j in ("triples", "sampled", "hits"))
    for summary in phase_rows(phase, "finance/peer-summary"):
        keys = {"all": lambda r: True, "choice": lambda r: int(r["eligible"]) > 3,
                "set_changed": lambda r: int(r["set_changed"]), "direction_changed": lambda r: int(r["direction_changed"]),
                "no_prior_baseline": lambda r: int(r["prior_exposure"]) == 0,
                "no_baseline": lambda r: int(r["all_exposure"]) == 0}
        rows = [r for r in details.values() if r["actual"] and keys[summary["subset"]](r)]
        assert len(rows) == int(summary["n"]) and len({r["cik"] for r in rows}) == int(summary["issuers"])
        for model in MAIN:
            assert int(summary[model]) == sum(r["actual"] == r.get(model, "neutral") for r in rows)
        stats = scores(rows, "margin_peers")
        assert int(summary["corrected"]) == stats["corrected"] and int(summary["lost"]) == stats["spoiled"]
        bounds = intervals(rows, "margin_peers")
        for side in ("low", "high"):
            same(summary["issuer_"+side+"_pp"], 100*bounds["cik_gain_"+side], "1e-9")
        for name in ("size_gap_pp", "alt_gap_pp", "size_log_gap", "alt_log_gap"):
            same(summary[name], mean(float(r[name]) for r in rows), "0.0000051")
        for name in DIMS:
            same(summary["mean_abs_"+name], mean(abs(float(r["delta_"+name])) for r in rows), "0.0000051")
        if summary["subset"] == "choice":
            same(summary["expected_hits"], sum(int(r["hits"])/int(r["sampled"]) for r in rows), "0.00000051")
            assert int(summary["subsets_checked"]) == sum(int(r["sampled"]) for r in rows)
            print(phase, len(rows), "choice", summary["subsets_checked"], "triples", summary["expected_hits"], "expected hits")


if __name__ == "__main__":
    forward()
    old = history()[2]
    all_baselines = old | {r["accession"] for p in PHASES for r in table(p, "attempts").values()}
    for p in PHASES:
        diagnostics(p, old, all_baselines)
