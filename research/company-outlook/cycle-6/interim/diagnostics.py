"""Post-study sensitivities. Keep each group of forecasts that share an issuer intact."""

from collections import Counter

from study import HERE, PHASES, db, intervals, members


def grouped(cases):
    # Collapse transitive links, including comparisons sharing only a peer.
    graph = {}
    for r in cases:
        ids = members(r)
        for k in ids:
            graph.setdefault(k, set()).update(ids)
    component = {}
    for k in sorted(graph):
        if k in component:
            continue
        frontier = {k}
        while frontier:
            child = frontier.pop()
            if child not in component:
                component[child] = k
                frontier.update(graph[child] - component.keys())
    return [dict(r, cik=component[r["cik"]]) for r in cases]


def diagnostic(phase, target, cases, benchmark):
    graded = [dict(r, v6=r[benchmark]) for r in cases if r["actual"]]
    corrected = sum(r["first_quarter"] == r["actual"] != r["v6"] for r in graded)
    spoiled = sum(r["v6"] == r["actual"] != r["first_quarter"] for r in graded)
    missing = sum(not r["actual"] and r["first_quarter"] != r[benchmark] for r in cases)
    connected = grouped(graded)
    sizes = Counter(r["cik"] for r in connected)
    ci = intervals(connected, "first_quarter")
    return {
        "phase": phase,
        "target": target,
        "reference": benchmark,
        "graded": len(graded),
        "corrected": corrected,
        "spoiled": spoiled,
        "ungraded_disagreements": missing,
        "minimum_gain_pp": 100 * (corrected - spoiled - missing) / len(cases),
        "maximum_gain_pp": 100 * (corrected - spoiled + missing) / len(cases),
        "groups": len(sizes),
        "largest": max(sizes.values()),
        "linked_lower_pp": 100 * ci["cik_gain_low"],
        "linked_upper_pp": 100 * ci["cik_gain_high"],
    }


if __name__ == "__main__":
    db.HERE = HERE
    output = []
    for phase in PHASES:
        subset = [r for r in db.entries("transfer.csv") if r["phase"] == phase and r["remainder"]]
        panels = {
            "third_quarter": list(db.entries(phase + "-grades.csv")),
            **{k: [dict(r, actual=r[k]) for r in subset] for k in ("known_annual", "remainder")},
        }
        for target, group in panels.items():
            for m in ("seasonal", "persistence", "neutral", "v6"):
                output.append(diagnostic(phase, target, group, m))
    db.write("diagnostics.csv", output)
