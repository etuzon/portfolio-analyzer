"""Exposed replay. Every method faces the original outcome regardless of the input peers chosen."""

import collections
import itertools
from math import log
from pathlib import Path
from statistics import median

from blind.method import assign
from control_check import points
from inputs11 import dump, ids, ledger, read
from prior11 import subs

TOPICS = ["peer", "business", "customer", "geography", "recurring"]
NUMERIC = [
    "size",
    "lagSales",
    "capital",
    "structure",
    "maturity",
    "profitability",
    "trend",
    "owners",
    "two",
    "three",
    "five",
]
SIMPLE = [
    "v6",
    "third",
    "nine",
    "growth",
    "margin",
    "both",
    "persistence",
    "neutral",
    "accel",
    "net",
    "operating",
    "cash",
    "debt",
    "stability",
    "industry",
]
EXTRA = [
    "normalized",
    "strict",
    "continuing",
    "debtBasis",
    "combined",
    "accounting",
    "events",
    "floor",
    "comparable",
    "agree",
    "allChecks",
    "stable",
]
METHODS = SIMPLE + EXTRA + TOPICS + NUMERIC


def profiles():
    data = collections.defaultdict(dict)
    for r in read("inputs.csv"):
        for k in list(r)[10:-2]:
            r[k] = float(r[k]) if r[k] else None
        data[int(r["year"]), r["sic"]][r["cik"]] = r
    return data


def features(p, norm="base"):
    x, z, N, H = p["sales"], p["prior"], p["ni"], p["old"]
    if norm in ["partial", "strict"]:
        if None not in [p["group"], p["oldgroup"]]:
            N, H = p["group"], p["oldgroup"]
        elif norm == "strict":
            return
    d = p["pair"] if norm == "debtBasis" and p["pair"] != None else p["debt"]
    if (
        None in [x, z, N, H, p["cfo"], p["capex"], d, p["assets"], p["liabs"]]
        or min(H, x, z, p["liabs"]) <= 0
        or min(d, p["assets"]) < 0
    ):
        return
    return [
        100 * (x - z) / z,
        100 * (N - H) / H,
        100 * N / x,
        100 * (p["cfo"] - abs(p["capex"])) / x,
        -100 * d / x,
        p["assets"] / p["liabs"],
        100 * N / x - 100 * H / z,
    ]


def annual(group, norm="base"):
    rows = [features(p, norm) for p in group]
    if not all(rows) or len(rows) < 3:
        return None, None
    total = round(
        sum(
            points(v[0] - median(v[1:]), w, s)
            for v, w, s in zip(
                zip(*rows),
                [12, 10, 10, 5, 2, 1, 5],
                [20, 30, 20, 15, 30, 0.8, 5],
                strict=True,
            )
        ),
        1,
    )
    score = round(total / 45 * 100, 1)
    return (
        "positive" if score >= 65 else "negative" if score < 35 else "neutral"
    ), score


def third(group, norm="base"):
    values = [
        dict(
            sales=p["qs"],
            prior=p["qp"],
            ni=p["qn"],
            group=p["cont"] if norm == "continuing" else p["qg"],
        )
        for p in group
    ]
    return assign(values[0], values[1:], "partial" if norm == "continuing" else norm)


def call(mode, group, norm="base"):
    if not group or len(group) < 3:
        return None
    return annual(group, norm)[0] if mode == "annual" else third(group, norm)


def metadata():
    f = Path("contact_flags.csv")
    if not f.exists():
        by = {r["a"]: r for r in read("inputs.csv")}
        firms = collections.defaultdict(list)
        for r in subs():
            if r["adsh"] in by:
                assert r["cik"].zfill(10) == by[r["adsh"]]["cik"]
                firms[by[r["adsh"]]["year"], r["sic"].zfill(4)].append(r)
        out = []
        assert len(by) == sum(map(len, firms.values()))
        for (year, sic), values in firms.items():
            for a, b in itertools.combinations(values, 2):
                common = bool(
                    a["bas1"]
                    and a["cityba"]
                    and a["bas1"] == b["bas1"]
                    and a["cityba"] == b["cityba"]
                )
                phone = bool(a["baph"] and a["baph"] == b["baph"])
                ein = bool(a["ein"] and a["ein"].strip("0") and a["ein"] == b["ein"])
                if common or phone or ein:
                    out.append(
                        dict(
                            year=year,
                            a=a["cik"].zfill(10),
                            b=b["cik"].zfill(10),
                            address=int(common),
                            phone=int(phone),
                            ein=int(ein),
                        )
                    )
        if not out:
            f.write_text("year,a,b,address,phone,ein\n")
        else:
            dump(f, out)
    return {(int(r["year"]), *sorted([r["a"], r["b"]])) for r in read(f)}


def ratio(p, key):
    if key == "trend":
        return (
            p["prior"] / p["previous"]
            if (p["previous"] or 0) > 0 and p["priorStart"].endswith("01-01")
            else None
        )
    a, b = {
        "capital": ("ppe", "priorAssets"),
        "structure": ("liabilities", "priorAssets"),
        "maturity": ("retained", "priorAssets"),
        "profitability": ("old", "prior"),
    }[key]
    if (
        p[a] != None
        and (p[b] or 0) > 0
        and (key in ["maturity", "profitability"] or p[a] >= 0)
    ):
        return p[a] / p[b]


def select(y, pool, keys, similarity, conflicts):
    a = pool[keys[0]]

    def links(s, t):
        return (y, *sorted([s, t])) in conflicts or pool[s]["sales"] == pool[t]["sales"]

    def size(k):
        return abs(log(pool[k]["sales"] / a["sales"]))

    def distance(k, key):
        b = pool[k]
        if key in TOPICS:
            x = similarity.get((y, *sorted([keys[0], k])), {}).get(key)
            return 1 - float(x) if x else None
        if key == "lagSales":
            return abs(log(b["prior"] / a["prior"]))
        if key in ("size", "two", "three", "five", "owners"):
            return size(k)
        x, z = ratio(a, key), ratio(b, key)
        return abs(x - z) if None not in (x, z) else None

    def choose(key):
        n = {"two": 2, "three": 3, "five": 5}.get(key, len(keys) - 1)
        rank = sorted(
            (d, size(k), k)
            for k in pool
            if k != keys[0] and (d := distance(k, key)) != None
        )
        eligible = []
        for _, _, k in rank:
            if key == "owners" and any(links(k, t) for t in eligible + [keys[0]]):
                continue
            eligible.append(k)
            if len(eligible) == n:
                return eligible
        return []

    return {t: choose(t) for t in TOPICS + NUMERIC}, any(
        links(k, z) for k, z in itertools.combinations(keys, 2)
    )


def grade_inputs():
    by = profiles()
    conflicts = metadata()
    sim = {
        (int(r["year"]), *sorted([r["a"], r["b"]])): r for r in read("similarity.csv")
    }
    results = []
    choices = []
    scored = []
    for r in ledger():
        y = int(r["year"])
        k = r["cik"]
        keys = ids(r)
        pool = by[y, r["sic"]]
        members = [pool[j] for j in keys]
        assert [p["q"] for p in members] == r["interim_accessions"].split() and [
            p["a"] for p in members
        ] == r["annual_accessions"].split()
        assert third(members) == r["third"]
        if r["v6"]:
            value, score = annual(members)
            assert value == r["v6"] and abs(score - float(r["v6_score"])) < 0.001, (
                k,
                y,
                score,
                r["v6_score"],
            )
            n, s = annual(members, "partial")
            scored.append(
                dict(
                    year=y, cik=k, original=score, normalized=s, base=r["v6"], partial=n
                )
            )
        choices0, conflict = select(y, pool, keys, sim, conflicts)
        choices.append(
            dict(
                year=y,
                cik=k,
                sic=r["sic"],
                original=r["peers"],
                conflict=int(conflict),
                **{key: " ".join(v) for key, v in choices0.items()},
            )
        )
        for mode in ["annual", "q1"] if y != 2026 else ["open"]:
            isannual = mode == "annual"
            base = r["v6" if isannual else "third"]
            tier = int(r["persistence"] == base) + int(r["nine"] == base)
            issued = {name: (r[name] or None) for name in SIMPLE}
            flags = set(r["risks"].split())
            floor = all(
                min(p["sales"], p["prior"], p["qs"], p["qp"]) >= 1e6 for p in members
            )
            bridge = not flags.intersection(["missing_half", "sales_bridge"])
            event = bool(flags.intersection(["deal", "discontinued"]))
            strict = all(
                None not in (p["group"], p["oldgroup"]) if isannual else p["qg"] != None
                for p in members
            )
            attribution = any(
                any(
                    p[a] != None and p[a] != p[b]
                    for a, b in (
                        [("group", "ni"), ("oldgroup", "old")]
                        if isannual
                        else [("qg", "qn")]
                    )
                )
                for p in members
            )
            cash = all(
                None not in (p["cfo"], p["ni"])
                if isannual
                else None not in (p["cash9"], p["earn9"])
                for p in members
            )
            quality = sum((floor, bridge, strict, cash))
            sale = [p["sales"] for p in members]
            comparable = max(sale) <= 10 * min(sale) and not conflict
            stable = (
                all(third([u for u in members if u != p]) == base for p in members[1:])
                if not isannual
                else len(keys) > 3
                and all(
                    call(mode, [p for p in members if p != z]) == base
                    for z in members[1:]
                )
            )
            issued.update(
                normalized=call(mode, members, "partial"),
                strict=call(mode, members, "strict"),
                continuing=call(mode, members, "continuing") if not isannual else None,
                debtBasis=call(mode, members, "debtBasis") if isannual else None,
            )
            for key, keep in dict(
                accounting=bridge and not attribution,
                events=not event,
                floor=floor,
                comparable=comparable,
                agree=tier == 2,
                stable=stable,
                allChecks=quality == 4 and not attribution and not event and comparable,
            ).items():
                issued[key] = base if keep else None
            for method in TOPICS + NUMERIC:
                group = [pool[i] for i in [k, *choices0[method]]]
                issued[method] = call(mode, group)
                if method == "peer":
                    issued["combined"] = call(mode, group, "partial")
            results.append(
                dict(
                    mode=mode,
                    year=y,
                    cik=k,
                    name=r["name"],
                    sic=r["sic"],
                    peers=r["peers"],
                    proposed=" ".join(choices0["peer"]),
                    quality=quality,
                    tier=tier,
                    bridge=int(bridge),
                    explicit=int(strict),
                    attribution=int(attribution),
                    cfo=int(cash),
                    event=int(event),
                    contact=int(conflict),
                    size_ratio=max(sale) / min(sale),
                    **{t: issued[t] for t in METHODS},
                )
            )
    dump("selection.csv", choices)
    dump("scores.csv", scored)
    dump("calls.csv", results)


def join():
    out = {}
    for phase in ["early", "final"]:
        for code, cy, field in [("annual", 7, "annual"), ("q1", 8, "actual")]:
            for r in read(f"../cycle-{cy}/{phase}-grades.csv"):
                out[code, r["year"], r["cik"]] = (
                    r[field],
                    r["peers"],
                    r["annual_status" if cy == 7 else "reason"],
                )
    paired = []
    for r in read("calls.csv"):
        if r["mode"] == "open":
            continue
        actual, peers, reason = out.pop((r["mode"], r["year"], r["cik"]))
        assert peers == r["peers"]
        paired.append(dict(**r, actual=actual, disposition=reason))
    assert not out
    dump("replay.csv", paired)


if __name__ == "__main__":
    grade_inputs()
    join()
