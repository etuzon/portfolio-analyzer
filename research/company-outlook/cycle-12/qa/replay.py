"""Independent mathematical reconstruction of controls and exposed historical calls."""

from collections import Counter, defaultdict
from support import *


def controls():
    allrows = read("controls.csv") + read("extra_controls.csv")
    fixtures = set()
    flags = {
        "scope": "limited",
        "preferred": "limited",
        "clean": "limited",
        "unrelated": "peers",
        "affiliates": "peers",
        "zero_prior": "insufficient",
        "liquidity": "insufficient",
        "missing": "insufficient",
        "contradiction": "reduced",
        "event": "event",
    }
    for x, y in zip(allrows, read("simulation_results.csv"), strict=True):
        fixtures.add(
            tuple(
                x[k]
                for k in "regime fault sales prior parent group nci preferred ocf capex cash due".split()
            )
        )
        s, p, n, z, minority, preference, cfo, cap, cash, due = [
            num(x[k])
            for k in "sales prior parent group nci preferred ocf capex cash due".split()
        ]
        assert x["case"] == y["case"] and n + minority + preference == z
        state = flags.get(x["fault"], "accounting")
        assert state == y["status"] == x["expected_status"]
        close(y["cash_gap"], int(due > cash) if due is not None else None)
        close(y["fcf"], cfo - cap if cap >= 0 else None)
        assert int(y["thin"]) == int(0 < p < 10**6 or s < 10**6)
        for amount, key, ref in [
            (n, "call", "expected"),
            (z, "alternative", "alternative"),
        ]:
            call = (
                label(100 * (s - p) / p, 100 * amount / s - 5)
                if state in ("reduced", "limited")
                else ""
            )
            assert call == y[key] == x[ref]
    assert len(fixtures) >= 10000
    print(
        len(allrows),
        "simulations,",
        len(fixtures),
        "distinct inputs, including fault and regime. Regimes",
        dict(Counter(x["regime"] for x in allrows)),
    )


def v6(firms, mode="parent", debts=None):
    values = []
    for m in firms:
        sales, prior, ni, old, cfo, capex, debt, current, due = [
            num(m[t]) for t in "sales prior ni old cfo capex debt assets liabs".split()
        ]
        if mode != "parent":
            if m["group"] and m["oldgroup"]:
                ni, old = num(m["group"]), num(m["oldgroup"])
            elif mode == "strict":
                return "", None
        if debts and m["cik"] in debts:
            debt = debts[m["cik"]]
        if (
            None in [sales, prior, ni, old, cfo, capex, debt, current, due]
            or min(sales, prior, old, due) <= 0
        ):
            return "", None
        values.append(
            [
                100 * (sales / prior - 1),
                100 * (ni / old - 1),
                100 * ni / sales,
                100 * (cfo - abs(capex)) / sales,
                -100 * debt / sales,
                current / due,
                100 * (ni / sales - old / prior),
            ]
        )
    weights = [12, 10, 10, 5, 2, 1, 5]
    bands = [20, 30, 20, 15, 30, Decimal("0.8"), 5]
    points = [
        round(min(w, max(0, (1 + gap(v) / s) * w / 2)), 1)
        for v, w, s in zip(zip(*values), weights, bands, strict=True)
    ]
    score = round(sum(points) * Decimal(100) / 45, 1)
    return (
        "positive" if score >= 65 else "neutral" if score >= 35 else "negative"
    ), score


def q3(group, mode="parent"):
    def net(m):
        if mode == "strict" or mode == "partial" and m["qg"]:
            return num(m["qg"])
        return num(m["qn"])

    return group_label([(num(m["qs"]), num(m["qp"]), net(m)) for m in group])


def key(r):
    return r["year"], r["cik"]


def historical():
    inputs = {key(i): i for i in read("../cycle-11/inputs.csv")}
    filings = {
        mode: {key(v): v for v in read(mode + "_match.csv")}
        for mode in ("annual", "quarter")
    }
    source = {
        i: {
            key(x): x
            for chunk in ("early", "final")
            for x in read(f"../cycle-{i}/{chunk}-grades.csv")
        }
        for i in (7, 8)
    }
    calls = {key(x): x for x in read("../cycle-10/known-predictions.csv")}
    assert set(source[7]) == set(source[8]) == set(calls)
    checked = {}
    experts = {i["cik"]: i for i in read("peers/historical.csv")}
    later = read("expert_recheck.csv")
    details = {(row["horizon"], row["cik"]): row for row in later}
    debt = {
        "0001062231": 2768900000,
        "0001411207": 2503000000,
        "0001881487": 1068500000,
    }
    for r in read("experiments.csv"):
        k = year, cik = key(r)
        h = r["horizon"]
        fy = h == "annual"
        v, c, b = source[7][k], source[8][k], calls[k]
        assert r["peers"] == v["peers"] == c["peers"] == b["peers"]
        ids = [cik] + r["peers"].split()
        g = [inputs[year, i] for i in ids]
        assert 3 <= len(g) <= 4 and all(x["sic"] == r["sic"] for x in g)
        assert all(
            z["afiled"] <= year + "-06-30" and z["qfiled"] <= year + "-12-12" for z in g
        )
        actual = c["actual"] if h == "q1" else v["next" if h == "q2" else h]
        assert r["actual"] == actual and (r["disposition"] == "graded") == bool(actual)
        if actual:
            gapname = "actual" if h == "q1" else "next" if h == "q2" else h
            src = c if h == "q1" else v
            assert actual == label(
                num(src[gapname + "_growth"]), num(src[gapname + "_margin"])
            )

        def predict(gg, mode="parent", debts=None):
            return v6(gg, mode, debts)[0] if fy else q3(gg, mode)

        if k not in checked:
            call, score = v6(g)
            close(b["v6_score"], score)
            assert call == r["v6"] and q3(g) == r["third"]
            checked[k] = call, q3(g)
        assert r["reference"] == checked[k][int(not fy)]
        assert r["normalized"] == predict(g, "partial") and r["strict"] == predict(
            g, "strict"
        )
        if year >= "2020":
            matched = [filings["annual" if fy else "quarter"][year, i] for i in ids]
            assert r["verified"] == (
                r["reference"] if all(x["matched"] == "1" for x in matched) else ""
            )
            assert r["verified_group"] == (
                predict(g, "partial")
                if all(x["normalized_ok"] == "1" for x in matched)
                else ""
            )
        tier = int(r["nine"] == r["reference"]) + int(
            r["persistence"] == r["reference"]
        )
        assert int(r["tier"]) == tier
        stable = (
            all(predict([x for x in g if x != j]) == r["reference"] for j in g[1:])
            if len(g) > 3
            else None
        )
        assert (
            r["delete"]
            == {True: "stable", False: "unstable", None: "unavailable"}[stable]
        )
        G, M, A, B = [num(b["input_" + z]) for z in ("g3", "m3", "g2", "m2")]
        if A is not None and B is not None:
            assert r["previous"] == label(A, B)
            assert r["two_avg"] == label((G + A) / 2, (M + B) / 2)
            assert r["smooth_growth"] == label((G + A) / 2, M)
            assert r["smooth_margin"] == label(G, (M + B) / 2)
        if year == "2024" and cik in experts:
            p = experts[cik]
            peers = sorted(
                (
                    z
                    for z, t in experts.items()
                    if z != cik
                    and t["grade"] in ("A", "B")
                    and p["grade"] in ("A", "B")
                    and p["cluster"]
                    and t["cluster"] == p["cluster"]
                    and inputs[year, z]["sic"] == r["sic"]
                ),
                key=lambda z: (
                    abs(
                        math.log(float(inputs[year, z]["sales"]) / float(g[0]["sales"]))
                    ),
                    z,
                ),
            )
            assert peers == r["eligible"].split()
            if len(peers) >= 2:
                assert r["proposed"].split() == peers[:2]
                alt = [g[0]] + [inputs[year, i] for i in peers[:2]]
                assert predict(alt) == r["expert"]
                if r["expert"]:
                    block = details[h, cik]
                    assert block["base"] == r["reference"] and block["actual"] == actual
                    assert block["expert"] == r["expert"]
                    for path, gg in [("checked", g), ("both", alt)]:
                        if block[path]:
                            assert block[path] == predict(gg, debts=debt)
                            assert block[path + "_partial"] == predict(
                                gg, "partial", debt
                            )
            else:
                assert not r["proposed"] and not r["expert"]
    assert len(checked) == 1680
    print(
        "v6 and Q3 original groups",
        len(checked),
        "frozen outcomes",
        len(checked) * 4,
        "reviewed expert rows",
        len(details),
    )
    for h in ("annual", "fourth", "q1", "q2"):
        rows = [
            z
            for z in later
            if z["horizon"] == h and z["actual"] and z["checked"] and z["both"]
        ]
        print(
            h,
            len(rows),
            "common matches and opposite errors",
            [
                (
                    k,
                    sum(x[k] == x["actual"] for x in rows),
                    sum({x["actual"], x[k]} == {"positive", "negative"} for x in rows),
                )
                for k in ("base", "checked", "expert", "both")
            ],
        )


if __name__ == "__main__":
    controls()
    historical()
