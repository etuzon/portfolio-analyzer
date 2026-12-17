"""Independently recalculate new calls using exact decimals and inline quarterly USD evidence."""

from collections import defaultdict
from decimal import Decimal as D
from statistics import median

from audit import amount, normalize, sign
from extracts import HERE, rows, save

F = HERE.parent / "forward"


def raw():
    d = defaultdict(lambda: defaultdict(list))
    for r in rows(F / "facts.csv"):
        key = (r["cik"], r["accession"], r["start"], r["end"])
        v = D(r["signed"]).scaleb(int(r["scale"]))
        assert v == D(r["usd"])
        d[key][r["tag"]].append(
            (int(r["decimals"]) if r["decimals"] != "INF" else 30, v)
        )
    out = defaultdict(dict)
    for key, entries in d.items():
        for tag, values in entries.items():
            _, best = max(values)
            if all(abs(v - best) * 2 <= D(10) ** (-prec) for prec, v in values):
                out[key][tag] = best
    return out


def inputs(q, member, prefix=""):
    def val(key):
        x = member[prefix + key]
        return D(x) if x else None

    s, p, n, g = map(val, ["sales", "prior_sales", "net_income", "profit_loss"])
    if prefix in ("", "nine_"):
        begin = "07-01" if not prefix else "01-01"
        a, b = [
            q[member["cik"], member["q3"], f"{yr}-{begin}", f"{yr}-09-30"]
            for yr in (2026, 2025)
        ]
        assert (
            amount(a) == s
            and amount(b) == p
            and n == a["NetIncomeLoss"]
            and g == a.get("ProfitLoss")
        ), (member["cik"], g, a)
    return 100 * (s - p) / p, 100 * n / s, 100 * (g if g is not None else n) / s


def spread(members, q, prefix=""):
    return tuple(
        col[0] - median(col[1:])
        for col in zip(*(inputs(q, r, prefix) for r in members))
    )


def audit():
    q = raw()
    groups = defaultdict(list)
    all_members = rows(F / "members.csv")
    for r in all_members:
        groups[r["target"]].append(r)
        if r["intensity"]:
            assert 0 <= D(r["ppe"]) <= D(r["assets"]) and abs(
                D(r["intensity"]) - D(r["ppe"]) / D(r["assets"])
            ) < D("1e-10")
    ids = {r["cik"] for r in all_members}
    assert len(ids) == len(all_members) and ids.isdisjoint(
        r["cik"] for r in rows(F / "checkpoint.csv")
    )
    data = []
    for f in rows(F / "forecasts.csv"):
        group = groups[f["cik"]]
        refs = group[:3]
        assert [r["cik"] for r in refs] == [f["cik"], *f["peers"].split()]
        assert all(r["sic"] == f["sic"] and r["gaps"] for r in group)
        assert f["status"] == "pending" and f["deadline"] == (
            "30/06/2027" if f["panel"].startswith("Q1") else "30/09/2027"
        )
        g, m, m2 = spread(refs, q)
        h, _, _ = spread(refs, q, "second_")
        nine = sign(*spread(refs, q, "nine_")[:2])
        fy = sign(*spread(refs, q, "fy_")[:2])
        assert all(
            abs(D(f[field]) - x) < D("1e-8")
            for field, x in zip(
                ["growth_gap", "margin_gap", "adjusted_margin_gap"], (g, m, m2)
            )
        )
        third = sign(g, m)
        tests = {
            "third": third,
            "neutral": "neutral",
            "nine": nine,
            "persistence": fy,
            "accel": sign((3 * g - h) / 2, m),
            "normalized": sign(g, m2),
            "normalized_strict": sign(g, m2)
            if all(r["profit_loss"] for r in refs)
            else "",
            "abstain": third if third == nine else "",
            "peer_count": "",
            "capital_peers": "",
            "capital": "",
            "combined": "",
        }
        if len(group) == 4:
            tests["peer_count"] = sign(*spread(group, q)[:2])
            if all(r["intensity"] for r in group):

                def dif(r, refs=refs):
                    return abs(
                        D(r["ppe"]) / D(r["assets"])
                        - D(refs[0]["ppe"]) / D(refs[0]["assets"])
                    ), r["cik"]

                alt = sorted(group[1:], key=dif)[:2]
                x, y, z = spread([refs[0], *alt], q)
                tests.update(
                    capital_peers=" ".join(r["cik"] for r in alt),
                    capital=sign(x, y),
                    combined=sign(x, z),
                )
        assert all(f[k] == v for k, v in tests.items()), (f["name"], tests)
        data.append(
            dict(
                panel=f["panel"],
                target=f["cik"],
                name=f["name"],
                growth=g,
                margin=m,
                partial_margin=m2,
                **tests,
            )
        )
    save("forward-checks.csv", map(normalize, data))
    print(len(ids), "original and alternate members")


if __name__ == "__main__":
    audit()
