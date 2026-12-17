"""Check company reuse without a solver. Recompute the latent-shock illustrations."""

from collections import Counter, defaultdict
from itertools import combinations
from support import *


def disjoint(groups):
    # Small connected blocks can be enumerated independently.
    remaining = set(groups)
    result = 0
    components = 0
    while remaining:
        connected = [remaining.pop()]
        used = set(connected[0])
        while True:
            overlap = {x for x in remaining if x & used}
            if not overlap:
                break
            remaining -= overlap
            connected.extend(overlap)
            used.update(*overlap)
        components += 1
        for n in range(len(connected), 0, -1):
            if any(
                sum(map(len, c)) == len(set().union(*c))
                for c in combinations(connected, n)
            ):
                result += n
                break
    return components, result


def shared(values):
    # Incremental union of previous observations carrying any feature.
    bits = defaultdict(int)
    weight = defaultdict(float)
    pairs = 0
    cov = 0.0
    for i, group in enumerate(values):
        links = 0
        for label in group:
            links |= bits[label]
            bits[label] |= 1 << i
            v = len(group) ** -0.5
            cov += 2 * v * weight[label]
            weight[label] += v
        pairs += links.bit_count()
    return pairs, cov


def exposure():
    old, new = read("prior_calls.csv"), read("forward/forecasts.csv")
    summaries = read("group_screen.csv")
    topics = {r["cik"]: r for r in read("exposures.csv")}
    companies = {r["cik"]: r for r in read("coverage.csv")}
    assert len(topics) == len(companies) == 784 and set(topics) == set(companies)
    levels = ["checked", "unavailable", "review", "exceptional"]
    grades = {
        (r["target"], r["candidate"]): r["grade"]
        for r in json.loads((C / "peers/review.json").read_text())["pairs"]
    }
    for r, t in zip(old + new, summaries, strict=True):
        assert (r["panel"], r["cik"]) == (t["panel"], t["cik"])
        r["horizon"] = t["horizon"]
        ids = [r["cik"], *r["peers"].split()]
        assert t["members"].split() == ids
        for d in "source accounting period revenue earnings cash stability event peers".split():
            v = max((companies[i][d] for i in ids), key=levels.index)
            if d == "peers" and ids[1:] and all((ids[0], i) in grades for i in ids[1:]):
                v = (
                    "checked"
                    if all(grades[ids[0], i] in ["A", "B"] for i in ids[1:])
                    else "review"
                )
            assert t[d] == v
    samples = {
        "old": old,
        "new": new,
        "combined": old + new,
        "first_time": [v for v in new if v["cohort"] in ["foreign", "new"]],
    }
    samples.update(
        {
            "new_" + h: [q for q in new if q["horizon"] == h]
            for h in {v["horizon"] for v in new}
        }
    )
    sics = {k: v["sic"] or k for k, v in companies.items()}
    sics.update((r["cik"], r["sic"]) for r in old + new if r["sic"])
    for s in read("overlap.csv"):
        rows = samples[s["sample"]]
        n = len(rows)
        ids = [
            frozenset([r["cik"], *r["peers"].split(), *r.get("alternate", "").split()])
            for r in rows
        ]
        owners = [
            frozenset("0001276187" if k == "0001522727" else k for k in g) for g in ids
        ]
        assert disjoint(ids) == (
            int(s["connected"]),
            int(s["max_without_company_reuse"]),
        )
        assert disjoint(owners)[1] == int(s["max_ownership"])
        assert len(set(ids)) == int(s["unique_sets"])
        assert n == int(s["rows"]) and len(set().union(*ids)) == int(s["companies"])
        sets = dict(
            owner=owners,
            industry=[{sics[r["cik"]]} for r in rows],
            period=[
                {r["panel"] if r["horizon"] == "guidance" else r["horizon"]}
                for r in rows
            ],
            year=[
                {r["panel"] if r["horizon"] == "guidance" else r["horizon"][-4:]}
                for r in rows
            ],
            origin=[{"December"}] * len(rows),
            company=ids,
            target=[{r["cik"]} for r in rows],
            peers=[group - {r["cik"]} for group, r in zip(ids, rows)],
        )
        for dim in ("customers", "geo"):
            sets[dim] = [
                {z for k in group for z in topics[k][dim].split()} for group in ids
            ]
        weights = dict(
            owner=0.18,
            industry=0.04,
            period=0.03,
            year=0.015,
            customers=0.01,
            geo=0.005,
            origin=0.005,
        )
        expected = 0.0
        for dim, q in sets.items():
            count, cov = shared(q)
            assert count == int(s[dim + "_pairs"]) and sum(not v for v in q) == int(
                s[dim + "_unknown"]
            )
            if dim == "owner":
                close(s["ess_owner_only"], n * n / (n + 0.18 * cov), tol=1e-7)
            expected += weights.get(dim, 0) * cov
        for title, multiple in [("low", 0.25), ("medium", 1), ("high", 2)]:
            close(s["ess_" + title], n * n / (n + multiple * expected), tol=1e-7)
        if s["sample"] in ("old", "new", "combined", "first_time"):
            print(
                s["sample"],
                n,
                "distinct companies",
                s["companies"],
                "disjoint ceiling",
                s["max_without_company_reuse"],
                "middle sensitivity",
                round(float(s["ess_medium"]), 2),
            )
    print(
        "Verified",
        len(summaries),
        "screens by nine dimensions and",
        len(samples),
        "dependence panels.",
    )


def reserve():
    r = read("reserve_source.csv")[0]
    i = json.loads(raw("f011-cycle12-int/index2023", r["sha256"]))
    assert len(i["data"]) == int(r["records"])
    data = read("reserve.csv")
    assert sum(a["attributes"]["period_end"] == "2023-12-31" for a in i["data"]) == len(
        data
    )
    for s in read("capacity.csv"):
        scope = [
            v for v in data if s["country"] == "all" or s["country"] == v["country"]
        ]
        assert len(scope) == int(s["records"])
        for group, keys in [
            ("unique", []),
            ("authority", ["publication"]),
            ("indexed", ["indexed"]),
            ("both", ["publication", "indexed"]),
        ]:
            entities = {
                x["lei"]
                for x in scope
                if all("2024-01-01" <= x[t][:10] <= "2024-06-30" for t in keys)
            }
            assert len(entities) == int(s[group]) and len(entities) // 3 == int(
                s[group + "_triples"]
            )
    print("ESEF date and entity counts reproduced from index metadata.")


if __name__ == "__main__":
    reserve()
    exposure()
