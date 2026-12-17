"""Sensitivity only. Subtract original Q1 amounts from previously tested annual results."""

from collections import Counter
from itertools import groupby
from interim import (
    AREA,
    METHODS,
    PHASES,
    HERE,
    SCOPE,
    by_key,
    csv_rows,
    indexed,
    inputs,
    label,
    records,
    scores,
    intervals,
    compare,
)


def extract(year, quarter, annual, prior):
    if annual.get("end") != f"{year}-12-31":
        return "period"

    def amounts(raw, y, end, names):
        return {
            (t, v)
            for t, s, e, v in raw["facts"]
            if t in names and (s, e) == (f"{y}-01-01", f"{y}-{end}")
        }

    def values(pairs):
        return {v for _, v in pairs}

    common = set(SCOPE[:3])
    rows = {}
    for prefix, source, end in [("fy", annual, "12-31"), ("q1", quarter, "03-31")]:
        for name, y in (("sales", year), ("prior", year - 1), ("net", year)):
            tags = ("NetIncomeLoss",) if name == "net" else SCOPE
            selected = amounts(source, y, end, tags)
            v = values(selected)
            if len(v) != 1 or (name != "net" and min(v) <= 0):
                return "amounts_or_concepts"
            if name != "net":
                common.intersection_update(t for t, _ in selected)
            rows[prefix + "_" + name] = v.pop()
    if not common:
        return "amounts_or_concepts"
    if values(amounts(prior, year - 1, "12-31", SCOPE)) != {rows["fy_prior"]}:
        return "baseline_or_recast"
    # An issuer can recast both comparison years. Check the first reported mismatch.
    conflicts = []
    for name, y in (("sales", year), ("net", year), ("prior", year - 1)):
        tags = SCOPE if name != "net" else ("NetIncomeLoss",)
        if values(amounts(annual, y, "03-31", tags)) - {rows["q1_" + name]}:
            for i, (tag, s, e, v) in enumerate(annual["facts"]):
                if (
                    tag in tags
                    and s == f"{y}-01-01"
                    and e == f"{y}-03-31"
                    and v != rows["q1_" + name]
                ):
                    conflicts.append(
                        (i, "q1_comparison_recast" if name == "prior" else "q1_recast")
                    )
        rows["remainder_" + name] = rows["fy_" + name] - rows["q1_" + name]
    if conflicts:
        return min(conflicts)[1]
    if min(rows["remainder_sales"], rows["remainder_prior"]) <= 0:
        return "residual_denominator"
    return dict(
        rows,
        year=year,
        cik=annual["cik"],
        quarter=quarter["accession"],
        annual=annual["accession"],
        concepts=" ".join(sorted(common)),
    )


def direction(rows, prefix):
    group = []
    for r in rows:
        sales, prior, net = (r[prefix + "_" + k] for k in ("sales", "prior", "net"))
        group.append(dict(sales=100 * (sales / prior - 1), margin=100 * net / sales))
    return label(group)


def check():
    evidence = by_key("inputs")
    saved = indexed(csv_rows("transfer"))
    verified = {}
    cross_checks = {}
    calls = csv_rows("predictions")
    assert len(saved) == len(calls)
    for (n, stage), items in groupby(calls, lambda r: (r["cycle"], r["origin"])):
        base = HERE.parent / f"cycle-{n}"
        graded = indexed(records(base / f"{stage}-grades.csv"))
        sources = [
            indexed(inputs(base / f"{stage}-{part}.jsonl.gz"))
            for part in ("baseline", "actual")
        ]
        before, after = sources
        for call in items:
            y, k = key = int(call["year"]), call["cik"]
            r = saved[key]
            assert all(
                call[x] == r[x]
                for x in (*METHODS, "year", "cik", "peers", "cycle", "phase", "sic")
            )
            assert r["known_annual"] == graded[key]["actual"]
            assert bool(r["reason"]) != bool(r["remainder"])
            if not r["known_annual"]:
                assert r["reason"] == "no_annual_grade"
                continue
            group = []
            for member in [k, *r["peers"].split()]:
                row = extract(
                    y, evidence[y, 1, member], after[y, member], before[y, member]
                )
                if isinstance(row, str):
                    assert r["reason"] == row and r["unavailable"] == member, (
                        key,
                        member,
                        row,
                        r,
                    )
                    break
                group.append(row)
            else:
                assert direction(group, "fy") == r["known_annual"]
                assert direction(group, "q1") == r["first_quarter"]
                assert direction(group, "remainder") == r["remainder"]
                for row in group:
                    identity = y, row["cik"]
                    entry = {k: str(v) for k, v in row.items()}
                    assert verified.setdefault(identity, entry) == entry
                    repeated = {
                        t
                        for t, a, b, v in after[identity]["facts"]
                        if (a, b) == (f"{y}-01-01", f"{y}-03-31")
                    }
                    cross_checks[identity] = (
                        bool(repeated.intersection(SCOPE)),
                        "NetIncomeLoss" in repeated,
                    )
    assert tuple(map(sum, zip(*cross_checks.values()))) == (63, 62)
    assert verified == indexed(csv_rows("transfer-inputs"))
    summary = {
        (r["phase"], r["measure"], r["model"]): r for r in csv_rows("transfer-summary")
    }
    for phase in PHASES:
        for name in ("known_annual", "remainder"):
            rows = [
                dict(r, actual=r[name])
                for r in saved.values()
                if r["phase"] == phase and r["remainder"]
            ]
            for m in METHODS:
                compare(
                    summary.pop((phase, name, m)), scores(rows, m) | intervals(rows, m)
                )
            print(phase, name, len(rows), {m: scores(rows, m)["hits"] for m in METHODS})
    assert not summary
    print(
        len(verified),
        "filing pairs and exclusion reasons",
        Counter(r["reason"] for r in saved.values()),
    )


if __name__ == "__main__":
    check()
