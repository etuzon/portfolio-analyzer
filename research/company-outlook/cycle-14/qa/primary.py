"""Independent rational reconstruction of the two primary hypotheses and their nearest controls."""

from sources import *
from statistics import median
from math import fsum
from statistics import mean

TOL = F("1e-10")
NAMES = {
    t + ext
    for t in (
        "InventoryRawMaterials",
        "InventoryWorkInProcess",
        "InventoryFinishedGoods",
    )
    for ext in ("NetOfReserves", "")
} | {"InventoryNet", "InventoryGross"}
DI = {"up": "positive", "down": "negative", "flat": "neutral", "": ""}
IDX = {
    (r["cik"], r["period"], int(r["year"])): r
    for r in read(P / "cycle-13/amounts.csv")
    if r["sample"] == "exposed"
}


def joint(g, m):
    return (
        "positive"
        if g > 1 + TOL and m > F(1, 2) + TOL
        else ("negative" if g < -1 - TOL and m < -F(1, 2) - TOL else "neutral")
    )


def gap(v):
    return v[0] - median(v[1:])


class No(ValueError):
    pass


def sales_basis(a, b=None):
    if a["problem"] or (b and b["problem"]):
        raise No()
    sameconcept = set(a["sales_tags"].split()) & set(a["prev_sales_tags"].split())
    if b:
        sameconcept &= set(b["sales_tags"].split())
        if F(a["prev_sales"]) != F(b["sales"]):
            raise No()
    if not sameconcept or min(F(a["sales"]), F(a["prev_sales"])) <= 0:
        raise No()
    return sameconcept


def profile(c, y):
    row = IDX[c, "FY", y]
    sales_basis(row)
    return 100 * (F(row["sales"]) / F(row["prev_sales"]) - 1), 100 * F(row["net"]) / F(
        row["sales"]
    )


def median_margin(c, y, name="net"):
    a, b = IDX[c, "FY", y - 1], IDX[c, "FY", y - 2]
    if not sales_basis(a, b) & sales_basis(b):
        raise No()
    if F(a["prev_" + name]) != F(b[name]):
        raise No()
    values = [
        100 * F(row[p + name]) / F(row[p + "sales"])
        for row, p in [(a, ""), (b, ""), (b, "prev_")]
    ]
    return median(values), values[0]


def future(cs, y):
    try:
        g, m = zip(*(profile(c, y + 1) for c in cs))
    except ValueError:
        return "", False
    strict = True
    for c in cs:
        a, b = IDX[c, "FY", y + 1], IDX[c, "FY", y]
        try:
            sales_basis(a, b)
        except ValueError:
            strict = False
    return joint(gap(g), gap(m)), strict


def finished(inputs, c, y, kind="FinishedGoods"):
    a, b = IDX[c, "Q3", y], IDX[c, "Q3", y - 1]
    try:
        sales_basis(a, b)
    except ValueError:
        return None, "sales"
    current, old = [inputs.get((r["acc"], "", r["end"]), {}) for r in (a, b)]
    if kind == "Net":
        tag = "InventoryNet"
    else:
        tag = "Inventory" + kind + "NetOfReserves"
        if tag not in current and tag not in old:
            tag = "Inventory" + kind
    try:
        p, q = [
            next(iter(vals[tag])) if len(vals[tag]) == 1 else None
            for vals in (current, old)
        ]
    except KeyError:
        return None, "missing"
    if p is None or q is None or min(p, q) < 0:
        return None, "conflict"
    return (1 if kind in ("RawMaterials", "WorkInProcess") else -1) * 100 * (
        F(p) / F(a["sales"]) - F(q) / F(b["sales"])
    ), tag


def veto(third, signal):
    return "neutral" if {third, DI[signal]} == {"negative", "positive"} else third


def grades():
    byh = {}
    for i, label in [(7, "annual"), (8, "q1")]:
        d = {}
        for part in ["early", "final"]:
            for r in read(P / f"cycle-{i}/{part}-grades.csv"):
                if r["year"] != "2019":
                    d[int(r["year"]), r["cik"]] = r
        byh[label] = d
    return byh


def expected(values):
    base = grades()
    out = {}
    for r in read(P / "cycle-13/population.csv"):
        if r["sample"] != "exposed":
            continue
        y, c = int(r["year"]), r["cik"]
        annual = base["annual"][y, c]
        q1 = base["q1"][y, c]
        same(annual, peers=r["peers"])
        same(q1, peers=r["peers"], third=r["third"])
        third = r["third"]
        g = F(annual["sales_spread"])
        assert joint(g, F(annual["margin_spread"])) == annual["persistence"]
        members = [c, *r["peers"].split()]
        d = dict(
            year=y,
            cik=c,
            sic=r["sic"],
            peers=r["peers"],
            q3=third,
            ann=annual["annual"],
            q1=q1["actual"],
            persistence=annual["persistence"],
            v6=annual["v6"],
            nine=q1["nine"],
        )
        try:
            robust, latest = zip(*(median_margin(t, y) for t in members))
            d.update(robust=joint(g, gap(robust)), latest=joint(g, gap(latest)))
        except ValueError:
            d.update(robust="", latest="")
        if y < 2025:
            d["fy"], d["strict"] = future(members, y)
        for p in ("Q1", "FY"):
            if p == "FY" and y == 2025:
                continue
            sea = class_of(operating(c, p, y - (p == "FY"), IDX))
            d[p + "_season"] = sea
            d[p + "_reverse"] = {"up": "down", "flat": "flat", "down": "up", "": ""}[
                sea
            ]
            d[p + "_oper"] = class_of(operating(c, p, y + 1, IDX))
        d["Q3_oper"] = class_of(operating(c, "Q3", y, IDX))
        for name, short in [
            ("RawMaterials", "raw"),
            ("WorkInProcess", "wip"),
            ("FinishedGoods", "fg"),
            ("Net", "total"),
        ]:
            signal, d[short + "_tag"] = finished(values, c, y, name)
            d[short + "_value"] = signal
            d[short] = class_of(signal)
            d[short + "_veto"] = veto(third, d[short]) if signal is not None else ""
        out[y, c] = d
    assert len(out) == 1559
    return out


def full_stats(actual, pred, ctrl):
    symbols = (
        ("positive", "neutral", "negative")
        if "negative" in set(actual) | set(pred) | set(ctrl)
        else ("up", "flat", "down")
    )

    def score(calls):
        hits = sum(a == p for a, p in zip(actual, calls))
        severe = sum({a, p} == {symbols[0], symbols[2]} for a, p in zip(actual, calls))
        recall = []
        f1 = []
        for z in symbols:
            tp = sum(a == p == z for a, p in zip(actual, calls))
            n = actual.count(z)
            m = calls.count(z)
            if n:
                recall.append(tp / n)
            if n + m:
                f1.append(2 * tp / (n + m))
        return (
            hits,
            severe,
            mean(recall) if len(recall) == 3 else None,
            mean(f1) if len(f1) == 3 else None,
        )

    sa, sb = score(pred), score(ctrl)
    return dict(
        hits=sa[0],
        severe=sa[1],
        balanced=sa[2],
        macro_f1=sa[3],
        control_hits=sb[0],
        control_severe=sb[1],
        control_balanced=sb[2],
        control_macro_f1=sb[3],
    )


def summarize(d, t, p, b, req=()):
    pool = [v for v in d.values() if v["year"] >= 2020 and t in v]
    issued = [v for v in pool if v[p]]
    paired = [v for v in issued if v[b] and all(v[k] for k in req)]
    g = [v for v in paired if v[t]]
    wins = sum(v[p] == v[t] != v[b] for v in g)
    losses = sum(v[b] == v[t] != v[p] for v in g)
    unknown = sum(not v[t] and v[b] != v[p] for v in paired)
    stats = full_stats(*([v[k] for v in g] for k in (t, p, b)))
    return dict(
        attempted=len(pool),
        issued=len(issued),
        paired=len(paired),
        graded=len(g),
        wins=wins,
        losses=losses,
        unknown=unknown,
        **stats,
    )


def report(d):
    overlap = Counter()
    for r in read(P / "cycle-12/following.csv"):
        x = d[int(r["year"]), r["cik"]]
        if r["actual"]:
            overlap[
                "identical"
                if r["actual"] == x["fy"]
                else ("withheld" if not x["fy"] else "different")
            ] += 1
        elif x["fy"]:
            overlap["additional"] += 1
    print("Previous 133 overlap", dict(overlap))
    print(
        "Future year grades",
        Counter(r["fy"] for r in d.values() if r["year"] >= 2020 and "fy" in r),
        "strict",
        sum(r.get("strict", False) for r in d.values() if r["year"] >= 2020),
    )
    print(
        "Matched latest vs original persistence disagreement",
        sum(
            r["persistence"] != r["latest"]
            for r in d.values()
            if r["year"] >= 2020 and r["latest"]
        ),
    )
    for t, p, b in [
        ("fy", "robust", "persistence"),
        ("ann", "robust", "persistence"),
        ("Q1_oper", "fg", "Q3_oper"),
        ("Q1_oper", "fg", "Q1_reverse"),
        ("q1", "fg_veto", "q3"),
    ]:
        print(
            t,
            p,
            b,
            summarize(d, t, p, b, ["Q3_oper", "Q1_season"] if t == "Q1_oper" else []),
        )


if __name__ == "__main__":
    verify_history()
    results = expected(raw(NAMES))
    report(results)
