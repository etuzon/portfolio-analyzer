"""Post hoc checks. Hold the frozen outcomes, decision and both ledgers unchanged."""
from collections import Counter
from decimal import Decimal as D
from statistics import median

from filings import GENERIC, MILLION, output, prior, read
from review import DAY, EXTRA, MAIN, PHASES, ROOT, WEIGHTS, fmt, indexed, parse, score

RBI = ("0001618755", "0001618756")
EDGAR = "https://www.sec.gov/Archives/edgar/data/"
# Year, CIK, primary document, annual and prior sales, parser amounts and net income, USD millions.
CASES = [
    (2021, "0001037868", "ame-20201231.htm", "4540.029", "5158.557", "2.7", "4.6", "872.439"),
    (2021, "0000788329", "jout-20201002.htm", "594.209", "562.419", "1.413", "2.109", "55.233"),
    (2022, "0000909494", "tcx20211231_10k.htm", "304.337", "311.202", "10.426", "0.232", "3.364"),
]


def link(r, file):
    return f'{EDGAR}{int(r["cik"])}/{r["accession"].replace("-", "")}/{file}'


def unsupported():
    raw = prior["records"](ROOT / "final-baseline.jsonl.gz")
    attempts = indexed(ROOT / "final-attempts.csv")
    affected = {k for k, r in attempts.items() if r["legacy_scored"] == "1" and r["sales_check"] == "unsupported_sales"}
    assert affected == {tuple(r[:2]) for r in CASES}
    rows = []
    for y, c, document, *amounts in CASES:
        r = raw[y, c]
        sales, comp, unverified, prev, profit = map(D, amounts)
        v, d, _ = prior["metrics"](r)
        assert (unverified, prev) == (d / MILLION, prior["from_usd"](r, True)[1][-1] / MILLION)
        assert profit == prior["from_usd"](r)[2][-1] / MILLION
        if c == "0000909494":
            assert D("20.030") - D("4.617") - D("0.370") == D("15.043")
            assert D("15.043") - D("4.617") == unverified
            assert D("7.612") - D("3.611") - D("0.158") == D("3.843")
            assert D("3.843") - D("3.611") == prev
        substituted = dict(r, facts=[[GENERIC if t == EXTRA else t, a, b, x] for t, a, b, x in r["facts"]])
        fixed, verified, _ = prior["metrics"](substituted)
        assert verified / MILLION == sales and prior["from_usd"](substituted, True)[1][-1] / MILLION == comp
        peers = attempts[y, c]["legacy_peers"].split()
        identities = [(yr, k) for (yr, k), item in attempts.items() if yr == y and k != c and
                      item["sic"] == r["sic"] and not item["gaps"] and "end" in raw[yr, k] and
                      abs((DAY(raw[yr,k]["end"]) - DAY(r["end"])).days) <= 120]
        candidates = {k: prior["metrics"](raw[y, k])[:2] for _, k in identities}
        def choose(amount):
            return sorted(candidates, key=lambda k: (abs((candidates[k][1] / amount).ln()), k))[:3]
        def evaluate(m, group):
            return prior["score"](prior["spreads"]([m, *(candidates[k][0] for k in group)]))
        assert choose(d) == peers
        reselected = choose(verified)
        old, old_direction = evaluate(v, peers)
        corrected, fixed_direction = evaluate(fixed, peers)
        reordered, reorder_direction = evaluate(fixed, reselected)
        rows.append(dict(year=y, cik=c, name=r["name"], filed=fmt(DAY(r["filed"])), fiscal=fmt(DAY(r["end"])),
                         accession=r["accession"], url=link(r, document), sales=sales, prior_sales=comp,
                         fallback=unverified, prior_fallback=prev, earnings=profit,
                         reported_growth=round(fixed["sales"], 5), fallback_growth=round(v["sales"], 5),
                         reported_margin=round(fixed["margin"], 5), fallback_margin=round(v["margin"], 5),
                         peers=" ".join(peers), old_score=old, old_direction=old_direction,
                         fixed_score=corrected, fixed_direction=fixed_direction,
                         new_peers=" ".join(reselected), new_score=reordered, new_direction=reorder_direction))
    output("unsupported.csv", rows)


def restaurant_example():
    raw = prior["records"](ROOT / "final-baseline.jsonl.gz")
    next_rows = prior["records"](ROOT / "final-actual.jsonl.gz")
    calls = indexed(ROOT / "final-comparisons.csv")
    for c in RBI:
        original = raw[2025, c]
        resolved = next_rows[2025, c]
        for i, record in enumerate((original, resolved)):
            code = parse(record)
            assert code["sales"] == MILLION * [8406, 9434][i]
            assert code["net"] == MILLION * [1445, 1075][i]
            assert code["fcf"] == MILLION * [1302, 1449][i]
            common = (1442, 1074) if c == RBI[0] else (1021, 776)
            assert any(t == "NetIncomeLossAvailableToCommonStockholdersBasic" and b == record["end"]
                       and n == MILLION * common[i] for t, a, b, n in record["facts"])
        assert calls[2025, c]["actual"] == "positive"
    assert parse(raw[2025, RBI[0]]) == parse(raw[2025, RBI[1]])
    assert parse(next_rows[2025, RBI[0]]) == parse(next_rows[2025, RBI[1]])
    target = RBI[1]
    r = calls[2025, target]
    members = [target, *r["peers"].split()]
    alternative = [target, *r["other_group"].split()]
    all_ciks = list(dict.fromkeys(members + alternative))
    info = {(kind, c): parse(rows[2025, c]) for kind, rows in (("baseline", raw), ("outcome", next_rows))
            for c in (all_ciks if kind == "baseline" else members)}
    details = []
    for (kind, c), item in info.items():
        row = (raw if kind == "baseline" else next_rows)[2025, c]
        details.append(dict(period=kind, cik=c, name=raw[2025, c]["name"], fiscal=fmt(DAY(row["end"])),
                            filed=fmt(DAY(row["filed"])), accession=row["accession"],
                            original=link(row, f'qsr-{row["end"].replace("-", "")}.htm') if c in RBI else "",
                            size=int(c in members[1:]), margin_peer=int(c in alternative[1:]),
                            sales=item["sales"] / MILLION, previous=item["previous"] / MILLION,
                            income=item["net"] / MILLION, growth=round(item["m"]["sales"], 6),
                            margin=round(item["m"]["margin"], 6)))
    outcome = prior["spreads"]([info["outcome", k]["m"] for k in members])
    assert prior["joint_direction"](outcome) == "positive"
    pieces = []
    for order, group in (("size", members), ("margin", alternative)):
        m = [info["baseline", k]["m"] for k in group]
        val, prediction, points, d = score(m)
        assert val == D(r["other_score" if order == "margin" else "score"])
        for t, w in WEIGHTS.items():
            sign = -1 if t == "leverage" else 1
            pieces.append(dict(group=order, score=val, direction=prediction, metric=t,
                               target=round(sign * m[0][t], 6),
                               peer_median=round(sign * median(x[t] for x in m[1:]), 6),
                               max_points=w[0], points=points[t]))
    output("restaurant-inputs.csv", details)
    output("restaurant-points.csv", pieces)


def check_sensitivities():
    """Verify the effects of removing whole groups, without changing a component or a prediction."""
    for phase in PHASES:
        calls = indexed(ROOT / f"{phase}-comparisons.csv").values()
        eligible = [r for r in calls if set(RBI).isdisjoint([r["cik"], *r["pool"].split()])]
        selected = [r for r in calls if set(RBI).isdisjoint(
            [r["cik"], *r["peers"].split(), *r["other_group"].split()])]
        subsets = dict(all=calls, no_RBI_selected=selected, no_RBI_pool=eligible,
                       no_comparative_change=[r for r in calls if not r["comparison_recast"]],
                       no_tag_change=[r for r in calls if not r["changed_concepts"]],
                       unseen_no_RBI_pool=[r for r in eligible if r["unseen_group"] == "1"])
        for summary in read(ROOT / "robustness.csv"):
            if summary["phase"] == phase and summary["sample"] in subsets:
                group = subsets[summary["sample"]]
                assert len(group) == int(summary["n"])
                assert sum(r[summary["model"]] == r["actual"] for r in group) == int(summary["hits"])


def debt_test():
    rows = []
    for phase in PHASES:
        raw = prior["records"](ROOT / f"{phase}-baseline.jsonl.gz")
        calls = indexed(ROOT / f"{phase}-predictions.csv")
        grades = indexed(ROOT / f"{phase}-grades.csv")
        inputs = {k: parse(raw[k]) for k in {(year, p) for (year,c), r in calls.items() for p in [c, *r["pool"].split()]}}
        other = {}
        for k, item in inputs.items():
            other[k] = m = dict(item["m"])
            gap = item["checked_debt"]
            if gap:
                m["leverage"] += 100 * gap / item["sales"]
        for model, peers, label in (("v6", "peers", "score"), (MAIN, "other_group", "other_score")):
            counts = Counter()
            for (y, c), call in calls.items():
                counts["forecasts"] += 1
                counts["both_paths"] += inputs[y, c]["checked_debt"] is not None
                counts["differ"] += bool(inputs[y, c]["checked_debt"])
                all_keys = [(y, p) for p in [c, *call[peers].split()]]
                counts["affected_groups"] += any(inputs[k]["checked_debt"] for k in all_keys)
                alt, estimate, _, _ = score([other[k] for k in all_keys])
                counts["changed_score"] += alt != D(call[label])
                counts["changed_call"] += estimate != call[model]
                result = grades[y, c]["actual"]
                if result:
                    counts["grades"] += 1
                    counts["original_hits"] += call[model] == result
                    counts["alternative_hits"] += estimate == result
            rows.append(dict(phase=phase, model=model, **counts))
    output("debt-sensitivity.csv", rows)


if __name__ == "__main__":
    unsupported()
    restaurant_example()
    check_sensitivities()
    debt_test()
