"""Reconstruct untouched Q1 coverage and diagnostic Q3 grades only after the registration."""

from collections import defaultdict, Counter
from sources10 import HERE, SEVEN, assemble, rows, ids, TAGS, compare, store, MON
from model10 import period


def exposure(paths):
    explicit = set()
    aggregate = set()
    parts = defaultdict(set)
    accessions = set()
    for path in paths:
        for r in store.read(path):
            if r.get("accession"):
                accessions.add(r["accession"])
            for t, s, e, v in r.get("facts", []):
                if not s or not e or t not in (*TAGS, "NetIncomeLoss"):
                    continue
                y = int(e[:4])
                for q in (1, 3):
                    b, f, _ = MON[q]
                    key = (y, q, r["cik"])
                    if s == f"{y}-{b}" and e == f"{y}-{f}":
                        explicit.add(key)
                    elif s <= f"{y}-{b}" and e >= f"{y}-{f}":
                        aggregate.add(key)
                if s[:4] == e[:4]:
                    parts[y, r["cik"], t].add((s[5:], e[5:]))
    derived = set()
    h = ("01-01", "06-30")
    n = ("01-01", "09-30")
    a = ("01-01", "12-31")
    z = [(MON[i][0], MON[i][1]) for i in (1, 2, 3)] + [("10-01", "12-31")]
    for (y, k, t), p in parts.items():
        if z[1] in p and (h in p or {n, z[2]} <= p or {a, z[2], z[3]} <= p):
            derived.add((y, 1, k))
        if (h in p or {z[0], z[1]} <= p) and (n in p or {a, z[3]} <= p):
            derived.add((y, 3, k))
    return explicit, aggregate, derived, accessions


def exposures():
    old = sorted(HERE.parent.glob("cycle-[2-9]/**/*.jsonl.gz"))
    here = sorted(HERE.glob("*inputs.jsonl.gz")) + sorted(
        (HERE / "recruit").glob("**/*.jsonl.gz")
    )
    return exposure(old), exposure(here)


def label(row, observations, seen, roster):
    q = int(row["quarter"])
    year = int(row["year"]) + 1
    keys = [(year, q, k) for k in ids(row)]
    records = [observations[k] for k in keys]
    values = [period(r, "first" if q == 1 else "third") for r in records]
    missing = [
        k[-1] + " " + v for k, v in zip(keys, values, strict=True) if isinstance(v, str)
    ]
    actual, g, m = compare(values) or ("", None, None)
    accs = [r.get("accession", "-") for r in records]
    result = dict(
        **row,
        actual=actual,
        actual_g=g,
        actual_m=m,
        outcome_accessions=" ".join(accs),
        missing=" | ".join(missing),
        roster2026=int(row["cik"] in roster),
    )
    for prefix, (explicit, aggregate, derived, accessions) in zip(
        ("prior_", "input_"), seen, strict=True
    ):
        for kind, group in [
            ("explicit", explicit),
            ("aggregate", aggregate),
            ("derived", derived),
        ]:
            result[prefix + kind] = int(not group.isdisjoint(keys))
        result[prefix + "target"] = int(keys[0] in explicit)
        result[prefix + "accession"] = int(not accessions.isdisjoint(accs))
    result["clear"] = 1 - result["prior_explicit"]
    result["strict"] = int(
        not any(
            result[p + s]
            for p in ("prior_", "input_")
            for s in ("explicit", "derived", "aggregate", "accession")
        )
    )
    return result


def evaluate(phase, source, seen):
    assert phase in ("early", "final")
    store.ready(phase)
    src = {r["cik_or_quarter"]: r for r in store.entries("archives.csv")}
    roster = {r["cik"] for r in rows(HERE.parent / "cycle-6/roster-2026.csv")}
    calls = [
        r
        for r in store.entries("predictions.csv")
        if r["sample"] in (phase, "q3" + phase)
    ]
    assert all((int(r["year"]) < 2020) == (phase == "early") for r in calls)
    needed = {(int(c["year"]) + 1, int(c["quarter"]), k) for c in calls for k in ids(c)}
    observed = assemble(
        needed, src, phase + "-outcomes.jsonl.gz", source, observed=True
    )
    out = [label(c, observed, seen, roster) for c in calls]
    store.write(phase + "-grades.csv", out)
    print(
        "Graded",
        Counter((c["sample"], c["clear"], c["strict"]) for c in out if c["actual"]),
        flush=True,
    )
    return out


def known():
    prior = {
        (r["year"], r["cik"]): r
        for p in ("early", "final")
        for r in rows(HERE.parent / f"cycle-8/{p}-grades.csv")
    }
    out = []
    for c in store.entries("known-predictions.csv"):
        old = prior[c["year"], c["cik"]]
        assert all(
            c[k] == old[k]
            for k in (
                "peers",
                "v6",
                "persistence",
                "annual_accessions",
                "interim_accessions",
                "third",
                "nine",
                "growth",
                "margin",
                "both",
            )
        )
        out.append(
            dict(
                **c,
                actual=old["actual"],
                actual_g=old["actual_growth"],
                actual_m=old["actual_margin"],
                outcome_accessions=old["q1_accessions"],
                missing=old["missing"],
                clear=0,
                strict=0,
                prior_explicit=1,
                roster2026=old["roster_2026"],
            )
        )
    assert len(out) == 1680 and sum(bool(c["actual"]) for c in out) == 1381
    store.write("known-grades.csv", out)
    return out
