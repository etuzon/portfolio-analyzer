"""Independent membership-only post hoc limits. No regrading or profile changes."""

import csv, pathlib, gzip, hashlib, collections, itertools, json
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
import numpy as np

P = pathlib.Path(__file__).resolve().parents[1]
R = P.parents[2] / ".runtime"


def rows(f):
    return list(csv.DictReader((P / f).open()))


bounds = {
    r["sample"]: [int(v) for v in list(r.values())[1:]]
    for r in rows("independence.csv")
}
print("Sample, rows, sets, issuers, connected components, maximum disjoint count")


def verify(name, records):
    distinct = sorted(set(tuple(sorted(s)) for s in records))
    entities = sorted(set.union(*records))
    n = len(entities)
    I = np.array([[int(c in s) for c in entities] for s in distinct], dtype=int)
    links = connected_components(
        csr_matrix(I @ I.T), directed=False, return_labels=False
    )
    result = milp(
        -np.ones(len(distinct)),
        integrality=1,
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(I.T, 0, 1),
        options={"mip_rel_gap": 0},
    )
    assert result.success and result.mip_gap < 1e-10
    assert np.max(I.T @ np.round(result.x)) == 1
    computed = [len(records), len(distinct), n, links, round(-result.fun)]
    assert bounds.pop(name) == computed, (name, computed)
    print(name, *computed)


def groups(rs, proposed=False):
    return [
        {r["cik"], *r["peers"].split(), *(r["proposed"].split() if proposed else [])}
        for r in rs
        if r["actual"] and (not proposed or r["peer"])
    ]


q = rows("replay.csv")
items = {
    x: [r for r in q if r["mode"] == x and int(r["year"]) >= 2020]
    for x in ["annual", "q1"]
}
for y in (2018, 2021, 2024):
    items["f" + str(y)] = rows(f"blind/grades-{y}.csv")
for y in (2011, 2026):
    items["q" + str(y)] = json.load(gzip.open(P / f"quarter/outcome-{y}.json.gz"))[
        "rows"
    ]
for name, r in items.items():
    verify(name, groups(r))
    verify(name + "-including-proposed", groups(r, True))
verify(
    "foreign-across-years",
    sum([groups(v) for k, v in items.items() if k.startswith("f")], []),
)
verify(
    "standalone-across-years",
    sum([groups(v) for k, v in items.items() if k in ["q2011", "q2026"]], []),
)
pending = collections.defaultdict(list)
added = {r["cik"]: r for r in rows("forward/forecasts.csv")}
for r in rows("forward/pending.csv") + list(added.values()):
    assert r["status"] == "pending"
    p = r["panel"].lower()
    h = (
        "annual"
        if p.startswith("annual")
        else "guidance"
        if p.startswith("guidance")
        else "q2"
        if p.startswith("q2")
        else "q1"
    )
    pending[h].append({r["cik"], *r["peers"].split(), *r.get("alternate", "").split()})
alternates = {r["alternate"] for r in added.values() if r["alternate"]}
for h, g in pending.items():
    verify("pending-" + h, [s - alternates for s in g])
verify("pending-all", sum(pending.values(), []))
blocked = set((P / "excluded.txt").read_text().split())
for d in ("blind", "quarter"):
    blocked |= {r["k"] for r in rows(d + "/population.csv")}
archives = {}
for i in range(2, 8):
    for row in rows(f"../cycle-{i}/sources.csv"):
        name = row.get("cik_or_quarter", "")
        if len(name) == 6 and name[4] == "q" and row.get("archive"):
            h = row["sha256_raw_json_or_sub_txt"]
            archives[name] = (R / row["archive"] / (name + ".gz"), h)
cells = collections.defaultdict(set)
for year, (p, h) in archives.items():
    raw = gzip.decompress(p.read_bytes())
    assert hashlib.sha256(raw).hexdigest() == h
    for r in csv.DictReader(
        raw.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        form, fp = r["form"], r["fp"]
        k = r["cik"].zfill(10)
        if (
            form not in {"10-K", "10-Q", "40-F", "20-F"}
            or k in blocked
            or r["nciks"] != "1"
            or not r["period"].isdigit()
            or not r["sic"].isdigit()
        ):
            continue
        sic = int(r["sic"])
        period = int(r["period"])
        if not (100 <= sic <= 5999 or 7000 <= sic <= 8999) or not (
            10_000_000 <= period < int(r["filed"])
        ):
            continue
        if form == "10-Q":
            if fp not in {"Q1", "Q2"} or period > 20260630:
                continue
        elif fp != "FY" or period > 20250613:
            continue
        cells[(form if form.startswith("10-") else "foreign", fp, period, sic)].add(k)
verify(
    "possible-index-triples",
    [set(s) for g in cells.values() for s in itertools.combinations(g, 3)],
)
assert not bounds
print("Verified all 22 rows with no re-use of issuer identifiers")
