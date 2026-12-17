"""Join archived outcomes only after checking the locked calls. Keep each original label."""

from files14 import read, save, verify, PREV, lock
from factors import aliases, pos, amount, Absent, require, direction
from forecast import RECODE, D, median
from collections import Counter


def calls(panel):
    for u, v in zip(read(panel + "_calls.csv"), read(panel + "_mix.csv"), strict=True):
        assert all(v[k] == u[k] for k in ["year", "horizon", "cik"])
        yield u | v


def following(a, b):
    require(set(a["sales_tags"].split()) & set(a["prev_sales_tags"].split()), "basis")
    s, t = pos(a, "sales"), pos(a, "prev_sales")
    try:
        aliases(a, b)
        strict = True
    except Absent:
        strict = False
    return 100 * (s / t - 1), 100 * amount(a, "net") / s, strict


def future(book, y, members):
    failures = []
    vals = []
    for c in members:
        try:
            vals.append(following(book[y + 1, c], book[y, c]))
        except Absent as e:
            failures.append(c + "=" + (book[y + 1, c]["problem"] or str(e)))
    if failures:
        return "", " ".join(failures), "", "", ""
    g, m, st = zip(*vals, strict=True)
    x, z = [v[0] - median(v[1:]) for v in (g, m)]
    return direction(x, z), "", int(all(st)), x, z


def run():
    verify("calls")
    verify("mixes")
    book = {
        (int(r["year"]), r["cik"]): r
        for r in read(PREV / "amounts.csv")
        if r["period"] == "FY" and r["sample"] == "exposed"
    }
    p7 = {(r["year"], r["cik"]): r for r in read("../cycle-7/final-grades.csv")}
    p8 = {(r["year"], r["cik"]): r for r in read("../cycle-8/final-grades.csv")}
    p12 = {(r["year"], r["cik"]): r for r in read("../cycle-12/following.csv")}
    p13 = {
        (r["year"], r["cik"], r["horizon"]): r
        for r in read(PREV / "history.csv")
        if r["indicator"] == "operating"
    }
    peer = []
    own = []
    for r in calls("peer"):
        y, c, h = r["year"], r["cik"], r["horizon"]
        a, b = p7[y, c], p8[y, c]
        assert a["peers"] == b["peers"] == r["peers"]
        strict = old = ""
        if h == "q1":
            label, reason, g, m = (
                RECODE[b["actual"]],
                b["reason"],
                b["actual_growth"],
                b["actual_margin"],
            )
        if h == "year":
            label, reason, g, m = (
                RECODE[a["annual"]],
                a["annual_status"],
                a["annual_growth"],
                a["annual_margin"],
            )
        if h == "future":
            label, reason, strict, g, m = future(book, int(y), [c] + r["peers"].split())
            earlier = p12[y, c]
            assert r["peers"] == earlier["peers"]
            old = int(bool(earlier["actual"]))
            if old:
                assert label == RECODE[earlier["actual"]]
        peer.append(
            dict(
                r,
                actual=label,
                reason="" if label else reason,
                strict=strict,
                previous_sample=old,
                growth_gap=g,
                margin_gap=m,
            )
        )
    for r in calls("own"):
        u = p13.pop((r["year"], r["cik"], r["horizon"]))
        assert u["call"] == r["q3"] and u["season"] == r["season"]
        own.append(
            dict(
                r,
                actual=u["actual"],
                reason=u["actual_reason"],
                change=u["actual_change"],
                source=u["actual_source"],
                strict=u["actual_corroborated"],
            )
        )
    assert not p13
    for tag, rows in [("own", own), ("peer", peer)]:
        save(tag + ".csv", rows)
        print(tag, Counter((r["horizon"], r["actual"]) for r in rows))
    lock("scored", ["calls.sha256", "mixes.sha256", "score.py", "own.csv", "peer.csv"])


if __name__ == "__main__":
    run()
