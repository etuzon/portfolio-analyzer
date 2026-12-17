"""After grading, test whether Q1 amounts could be reconstructed from older studies."""

import gzip
import json
from collections import defaultdict, deque
from datetime import date, timedelta
from decimal import Decimal as D

from archive import HERE, STUDIES, members, output, read
from inline import SALES

BASE = HERE.parent
TAGS = sorted(SALES | {"NetIncomeLoss"})
ONE = timedelta(days=1)


def entries(path):
    with gzip.open(path) as stream:
        yield from map(json.loads, stream)


def graph(need):
    # Flows on [s,e] relate cumulative amounts at s and e+1. Traverse an
    # edge backwards to subtract a flow. Restrict to exact calendar quarters
    # and years and the very same tag even across different accessions.
    spans = defaultdict(lambda: defaultdict(set))
    for path in sorted(STUDIES.glob("cycle-[2-7]/**/*.jsonl.gz")):
        for r in entries(path):
            for t, s, e, v in r.get("facts", ()):
                if t not in TAGS or not s or not e or s[:4] != e[:4]:
                    continue
                key = (int(s[:4]), r["cik"])
                if key not in need:
                    continue
                a = date.fromisoformat(s)
                b = date.fromisoformat(e) + ONE
                if a.day == b.day == 1 and a.month % 3 == b.month % 3 == 1 and a < b:
                    spans[key, t][(a, b)].add((D(str(v)), r["accession"]))
    return spans


def infer(y, edges):
    start, finish = date(y, 1, 1), date(y, 4, 1)
    graph = defaultdict(list)
    for (a, b), values in sorted(edges.items()):
        amounts = {value for value, _ in values}
        if (a, b) == (start, finish) or len(amounts) != 1:
            continue
        v, acc = min(values)
        graph[a].append((b, v, acc))
        graph[b].append((a, -v, acc))
    answers = {}
    q = deque([([start], D(0), [])])
    while q:
        route, total, refs = q.popleft()
        for b, amount, ref in graph[route[-1]]:
            if b in route:
                continue
            legs = refs + [(route[-1], b, amount, ref)]
            if b == finish:
                answers.setdefault(total + amount, legs)
            else:
                q.append((route + [b], total + amount, legs))
    return next(iter(answers.items())) if len(answers) == 1 else (None, [])


def audit():
    assert (BASE / "final.utc").exists(), (
        "Do not open outcomes before the final result is locked"
    )
    calls = {p: read(BASE / (p + "-grades.csv")) for p in ("early", "final")}
    need = {
        (int(r["year"]) + 1, k)
        for rows in calls.values()
        for r in rows
        for k in members(r)
    }
    prior = graph(need)
    observed = {
        (r["fiscal_year"], r["cik"]): r
        for p in calls
        for r in entries(BASE / (p + "-first.jsonl.gz"))
    }
    evidence = []
    flags = defaultdict(set)
    for (y, k), report in sorted(observed.items()):
        for t in TAGS:
            edges = prior[(y, k), t]
            direct = edges.get((date(y, 1, 1), date(y, 4, 1)))
            flag = "income" if t == "NetIncomeLoss" else "sales"
            if direct:
                flags[y, k].add("explicit")
            derived, legs = infer(y, edges)
            if not legs:
                continue
            flags[y, k].add("derived")
            own = {
                D(str(v))
                for name, a, b, v in report["facts"]
                if name == t and a == f"{y}-01-01" and b == f"{y}-03-31"
            }
            same = own == {derived}
            if same:
                flags[y, k].add(flag)
            evidence.append(
                {
                    "year": y,
                    "cik": k,
                    "tag": t,
                    "explicit": int(bool(direct)),
                    "value": derived,
                    "own_value": " ".join(map(str, sorted(own))),
                    "matches": int(same),
                    "accession": report.get("accession"),
                    "old_accessions": " ".join(r[3] for r in legs),
                    "signed_usd": " ".join(str(r[2]) for r in legs),
                    "boundaries": " ".join(
                        [legs[0][0].isoformat(), *[r[1].isoformat() for r in legs]]
                    ),
                }
            )
    output("derived", evidence)
    groups = []
    for phase, rows in calls.items():
        for r in rows:
            ids = members(r)
            y = int(r["year"]) + 1
            vectors = [flags[y, k] for k in ids]
            assert bool(int(r["clear"])) == all("explicit" not in u for u in vectors)
            groups.append(
                {
                    "phase": phase,
                    "year": y,
                    "cik": r["cik"],
                    "peers": r["peers"],
                    "graded": int(bool(r["actual"])),
                    "clear": r["clear"],
                    "any_route": int(any("derived" in u for u in vectors)),
                    "any_match": int(any({"sales", "income"} & u for u in vectors)),
                    "complete_pair_all": int(
                        all({"sales", "income"} <= u for u in vectors)
                    ),
                }
            )
    output("exposure", groups)
    for phase in calls:
        sample = [
            r
            for r in groups
            if r["phase"] == phase and r["graded"] and r["clear"] == "1"
        ]
        print(
            phase,
            len(sample),
            *(
                sum(r[k] for r in sample)
                for k in ("any_route", "any_match", "complete_pair_all")
            ),
        )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    audit()
