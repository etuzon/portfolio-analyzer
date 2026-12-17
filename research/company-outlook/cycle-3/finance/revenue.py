"""Post hoc scope checks. Preserve the predeclared scores, groups and grades."""

from collections import Counter, defaultdict
from functools import lru_cache
import gzip
import json
import sys

from review import D, DAY, HERE, OLD, ROOT, audit, claims, fmt, keyed, np, rows, sha256, verify, write


SALES = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet")
OTHER = ("GrossInvestmentIncomeOperating", "InvestmentIncomeNet")
SOURCE = {r["cik_or_quarter"]: r for r in rows(ROOT / "sources.csv")}


def selected(r, prior):
    get, rev, _ = audit["from_usd"](r, prior)
    tag = next((s for s in SALES + OTHER if get(s)[2] is not None), "combined")
    return tag, rev


@lru_cache(maxsize=5)
def company(cik):
    path = ROOT.parents[2] / ".runtime" / "f011-cycle3" / (cik + ".gz")
    raw = gzip.decompress(path.read_bytes())
    assert sha256(raw).hexdigest() == SOURCE[cik]["sha256_raw_json_or_sub_txt"]
    issuer = json.loads(raw)
    assert int(cik) == int(issuer["cik"])
    return issuer["facts"]["us-gaap"]


def extract(flagged):
    # Retain two annual facts per concept and accession. No amendments or later filings.
    out = []
    for key, r in sorted(flagged.items()):
        cik, accession = key
        gaap = company(cik)
        alt = ("HealthCareOrganizationRevenueNetOfPatientServiceRevenueProvisions"
               if cik == "0001108109" else "RevenueFromContractWithCustomerIncludingAssessedTax")
        for prior in (False, True):
            tag, (start, stop, value) = selected(r, prior)

            def annual(t):
                values = {i["val"] for i in gaap[t]["units"]["USD"]
                          if i["form"] == "10-K" and i["fp"] == "FY" and i["accn"] == accession
                          and i["filed"] == r["filed"] and i.get("start") == start and i["end"] == stop}
                assert len(values) == 1
                return values.pop()

            assert annual(tag) == value
            out.append(dict(cik=cik, accession=accession, filed=fmt(DAY(r["filed"])),
                            start=fmt(DAY(start)), end=fmt(DAY(stop)), comparison=int(prior), tag=tag,
                            selected_usd=value, alternative=alt, alternative_usd=annual(alt),
                            source=SOURCE[cik]["url"]))
    write("revenue-facts.csv", out)


def summary(phase, variant, items):
    hits = {k: claims(items, k) for k in ("v6", "cash", "neutral", "persistence")}
    groups = defaultdict(list)
    for r in items:
        groups[r["cik"]].append(int(r["cash"] == r["actual"]) - int(r["v6"] == r["actual"]))
    n = len(items)
    w = np.array([len(groups[k]) for k in sorted(groups)])
    diff = np.array([sum(groups[k]) for k in sorted(groups)])
    draw = np.random.default_rng(1102).choice(len(w), size=(5000, len(w)))
    bounds = np.percentile(diff[draw].sum(axis=1) / w[draw].sum(axis=1), [2.5, 97.5])
    return dict(phase=phase, sample=variant, n=n, **{k: v["hits"] for k, v in hits.items()},
                cash_gain_pp=round(100 * sum(diff) / n, 6), issuer_lo_pp=round(100 * bounds[0], 6),
                issuer_hi_pp=round(100 * bounds[1], 6))


def scan(phase):
    forward = phase == "forward"
    folder = OLD if forward else ROOT
    calls = keyed(rows(folder / f"{phase}-predictions.csv"))
    scored = {} if forward else keyed(rows(folder / f"{phase}-comparisons.csv"))
    observed, counts, flags, evidence, conflicts = {}, [], {}, {}, {}
    for part in (("baseline",) if forward else ("baseline", "actual")):
        reports = audit["records"](folder / f"{phase}-{part}.jsonl.gz")
        groups = calls if part == "baseline" else scored
        used = {(y, p) for (y, c), call in groups.items() for p in [c, *call["peers"].split()]}
        selected_tags = Counter()
        flags[part] = set()
        conflicts[part] = set()
        for k in used:
            r = reports[k]
            for prior in (False, True):
                tag, rev = selected(r, prior)
                selected_tags[tag] += 1
                if tag not in SALES:
                    flags[part].add(k)
                    evidence[r["cik"], r["accession"]] = r
                if len({v for t, a, b, v in r["facts"] if t in SALES and (a, b) == rev[:2]}) > 1:
                    conflicts[part].add(k)
        counts.append(dict(phase=phase, part=part, members=len(used), flagged=len(flags[part]),
                           multiple_sales_amounts=len(conflicts[part]),
                           **{k: selected_tags[k] for k in (*SALES, *OTHER, "combined")}))
        observed[part] = reports
    return calls, scored, observed, flags, conflicts, evidence, counts


def perturb(where, r, alternatives):
    base = where == "baseline"
    key = (r["cik"], r["accession"])
    original = audit["metrics"](r, base)[0]
    if key not in alternatives:
        return original
    changed = []
    for tag, start, stop, amount in r["facts"]:
        if tag == "InvestmentIncomeNet" and (start, stop) in alternatives[key]:
            amount = alternatives[key][start, stop]
            tag = "Revenues"
        changed.append([tag, start, stop, amount])
    return audit["metrics"](dict(r, facts=changed), base)[0]


def test(phase, inputs, alternatives):
    calls, scored, observed, flags, conflicts, _, _ = inputs
    direct, cells, exposures, updated = set(), set(), [], []
    for (y, c), call in calls.items():
        keys = [(y, p) for p in [c, *call["peers"].split()]]
        affected = {part: " ".join(k[1] for k in keys if k in flags[part])
                    for part in ("baseline", "actual")}
        row = scored.get((y, c))
        if not row:
            if affected["baseline"]:
                exposures.append(dict(phase=phase, year=y, cik=c, name=call["name"], **affected,
                                      score=call["score"], v6=call["v6"], cash=call["cash"], observed="",
                                      score_alt="", v6_alt="", cash_alt="", observed_alt=""))
                cells.add((y, call["sic"]))
            continue
        if not any(affected.values()):
            updated.append(row)
            continue
        direct.add((y, c))
        cells.add((y, call["sic"]))
        spreads = {}
        for part in ("baseline", "actual"):
            group = [perturb(part, observed[part][k], alternatives) for k in keys]
            spreads[part] = audit["spreads"](group)
        score, v6 = audit["score"](spreads["baseline"])
        cash = v6 if audit["sign"](spreads["baseline"]["cash"], D(0)) == v6 else "neutral"
        actual = audit["joint_direction"](spreads["actual"])
        persistence = audit["joint_direction"](spreads["baseline"])
        updated.append(dict(row, v6=v6, cash=cash, actual=actual, persistence=persistence))
        exposures.append(dict(phase=phase, year=y, cik=c, name=call["name"], **affected, score=call["score"],
                              v6=call["v6"], cash=call["cash"], observed=row["actual"], score_alt=score,
                              v6_alt=v6, cash_alt=cash, observed_alt=actual))
    direct_excluded = [r for k, r in scored.items() if k not in direct]
    cells_excluded = [r for (y, c), r in scored.items() if (y, r["sic"]) not in cells]
    conflict_keys = set().union(*conflicts.values())
    strict = [r for r in direct_excluded if all((int(r["year"]), k) not in conflict_keys
                                              for k in [r["cik"], *r["peers"].split()])]
    alternatives_summary = []
    for model in ("operating", "industry", "current_debt", "interest", "service"):
        subset = [r for r in direct_excluded if r[model]]
        alternatives_summary.append(dict(
            phase=phase, rule=model, n=len(subset), hits=claims(subset, model)["hits"],
            **{m: claims(subset, m)["hits"] for m in ("v6", "neutral", "persistence")}))
    return exposures, [summary(phase, name, cases) for name, cases in (
        ("as_frozen", list(scored.values())), ("omit_affected_groups", direct_excluded),
        ("omit_affected_year_sic", cells_excluded), ("same_groups_alternate_sales", updated),
        ("also_omit_conflicting_sales", strict))], alternatives_summary


def main():
    for seal in ("protocol", "predictions", "early-results", "final-results"):
        verify(ROOT / (seal + ".sha256"))
    verify(OLD / "forward.sha256")
    panels = {phase: scan(phase) for phase in ("early", "final", "forward")}
    assert not panels["forward"][-2]
    forward = panels["forward"]
    conflict = forward[4]["baseline"]
    print("Old forward calls with a sales scope difference",
          sum(any((y, p) in conflict for p in [c, *call["peers"].split()])
              for (y, c), call in forward[0].items()))
    write("revenue-concepts.csv", [r for p in panels.values() for r in p[-1]])
    flagged = {key: r for p in panels.values() for key, r in p[-2].items()}
    if "--sources" in sys.argv:
        extract(flagged)
    alternatives = defaultdict(dict)
    for item in rows(HERE / "revenue-facts.csv"):
        key = item["cik"], item["accession"]
        r = flagged[key]
        tag, (start, end, val) = selected(r, int(item["comparison"]))
        assert tag == item["tag"] == "InvestmentIncomeNet" and val == D(item["selected_usd"])
        assert (fmt(DAY(start)), fmt(DAY(end)), fmt(DAY(r["filed"]))) == (
            item["start"], item["end"], item["filed"])
        alternatives[key][start, end] = int(item["alternative_usd"])
    assert alternatives.keys() == flagged.keys() and all(len(v) == 2 for v in alternatives.values())
    results = [test(phase, panels[phase], alternatives) for phase in ("early", "final")]
    write("revenue-groups.csv", [r for p in results for r in p[0]])
    write("revenue-sensitivity.csv", [r for p in results for r in p[1]])
    write("revenue-alternatives.csv", [r for p in results for r in p[2]])


if __name__ == "__main__":
    main()
