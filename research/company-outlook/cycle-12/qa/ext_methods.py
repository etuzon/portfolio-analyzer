"""Arithmetic and alternative attribution in the separate post-registration review."""

from support import *


def ratios(members, edits):
    claims = {(r["cik"], r["period"]): r for r in read("finance/extension/claims.csv")}
    assert len(claims) == 321

    def fraction(a, b):
        return a / b if a is not None and b is not None and b > 0 else None

    for (k, p), r in claims.items():
        m = members[k]
        s, prior, n, g = [
            num(m[p + "_" + t])
            for t in ("sales", "prior_sales", "net_income", "profit_loss")
        ]
        for field, v in zip(
            ("sales", "prior_sales", "parent", "consolidated"), (s, prior, n, g)
        ):
            close(r[field], v)
        corrected = edits.get((k, p), n)
        group = n if (k, p) in edits else g
        close(r["growth"], 100 * (s / prior - 1))
        close(r["alternate_owner"], corrected)
        close(r["alternate_group"], group)
        close(r["margin"], 100 * n / s)
        close(r["alternate_margin"], 100 * corrected / s)
        close(r["group_margin"], 100 * g / s if g is not None else None)
        close(r["owner_changed"], int(n != corrected))
        nci = num(r["face_minority"])
        residual = (
            group - corrected - nci + (num(r["redemption_addback"]) or 0)
            if None not in (group, nci)
            else None
        )
        assert residual in (None, 0)
        close(r["residual"], residual)
    group_rows = read("finance/extension/groups.csv")
    for r in group_rows:
        ids = [r["target"], *r["peers"].split()]
        rows = [claims[k, r["period"]] for k in ids]
        assert len({i["currency"] for i in rows}) == 1

        def d(tag):
            return gap([num(x[tag]) for x in rows])

        g, m, n = d("growth"), d("margin"), d("alternate_margin")
        close(r["growth_gap"], g)
        close(r["margin_gap"], m)
        close(r["adjusted_gap"], n)
        assert label(g, m) == r["call"] == r["other"] == label(g, n)
    bridges = 0
    for r in read("finance/extension/companies.csv"):
        k = r["cik"]

        def value(t):
            return num(r[t])

        y = claims[k, r["flow_period"]]
        ocf, cap, group = value("ocf"), value("capex"), num(y["alternate_group"])
        close(r["fcf"], ocf - cap if None not in (ocf, cap) and cap >= 0 else None)
        close(
            r["cash_gap_pct"],
            100 * (ocf - group) / num(y["sales"]) if None not in (ocf, group) else None,
        )
        close(
            r["current_ratio"],
            fraction(value("current_assets"), value("current_liabilities")),
        )
        close(r["interest_cover"], fraction(num(y["operating"]), value("interest")))
        if r["debt_status"] == "conflict":
            bridges += 1
            adjustment = {
                1005516: 0,
                1772253: -12401000,
                1289877: -17655000,
                1166663: 0,
                1640043: -614000,
                1513845: 24500000,
                1315257: -7600000,
                2020795: 2000000,
                2068577: -951000,
                1866581: -1898000,
            }
            current = {1005516: 148000, 1166663: 292693000}.get(
                int(k), value("current")
            )
            assert (
                value("debt_tag") + adjustment[int(k)]
                == current + value("noncurrent")
                == value("debt_alternative")
            )
    assert bridges == 10
    print(
        len(claims),
        "owner claims,",
        len(group_rows),
        "period groups, supplementary cash and coverage,",
        bridges,
        "additional debt bridges.",
    )
