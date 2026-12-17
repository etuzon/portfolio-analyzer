"""Test disclosed units and arithmetic independently of Cycle 15 generation code."""

import gzip
import html
import json
import re
from fractions import Fraction as F

from preserve import ROOT, C, P, check_manifest, digest, rows


def israel():
    # Read from the issuer originals and the rendered RTL text. USD thousands
    # except the indicated percentages, days and dates.
    a, b = "2018", "2019"
    source = {}
    out = {}

    def add(company, y, field, unit, n):
        source[company, y, field] = unit, F(str(n))

    for y, values in (
        (a, [182423, 19859, 12989, 40030, 72878, 59730, 17872, 3770, 3338]),
        (b, [187804, 21587, 13462, 46159, 81208, 51634, 7767, 6595, 14713]),
    ):
        for k, v in zip(
            [
                "sales",
                "raw",
                "wip",
                "finished",
                "total_stock",
                "gross_profit",
                "op_profit",
                "finance_expense",
                "op_cash",
            ],
            values,
            strict=True,
        ):
            add("Ham-Let", y, k, "USD_000", v)
        assert sum(values[1:4]) == values[4]
        add("Ham-Let", y, "finished_days", "days", 119 if y == a else 124)
    for key, val in [
        ("op_cash_no_ifrs16", 11125),
        ("op_profit_no_ifrs16", 7388),
        ("receivables_sold_outstanding_approx", 6500),
    ]:
        add("Ham-Let", b, key, "USD_000", val)
    for y, k, unit, num in [
        ("2014", "op_profit", "USD_000", 5037),
        ("2015", "op_profit", "USD_000", 44088 - 87789),
        ("2015", "restructuring", "USD_000", 1508),
        ("2015", "peru_expected", "USD_m", 393),
        ("2015", "project_term_approx", "years", 11),
    ]:
        add("Gilat", y, k, unit, num)
    for y, vals in [("2016", (40, 42.5, 40.9)), ("2017", (41.9, 32.2, 38.7))]:
        for key, val in zip(("electricity_gp", "product_gp", "group_gp"), vals):
            add("Ormat Technologies", y, key, "pct", val)
    for y, num in [("27/02/2017", 251), ("26/02/2018", 243)]:
        add("Ormat Technologies", y, "product_backlog_including_ytd", "USD_m", num)
    add("ISCAR group", "05/07/2006", "stake", "pct", 80)
    add("ISCAR group", "05/07/2006", "cost", "USD_bn", 4)
    raw = rows("israel_inputs.csv")
    assert len(raw) == len(source)
    assert {
        (r["company"], r["period"], r["field"]): (r["units"], F(r["value"])) for r in raw
    } == source

    def ham(y, k):
        return source["Ham-Let", y, k][1]

    periods = "2019 vs 2018"
    for k in ("gross_profit", "op_profit", "finished"):
        title = k + "_to_annual_sales"
        pct = {y: 100 * ham(y, k) / ham(y, "sales") for y in [a, b]}
        for y, n in pct.items():
            out["Ham-Let", y, title] = "pct", n
        out["Ham-Let", periods, title + "_change"] = "pp", pct[b] - pct[a]
    for k in ("sales", "finished", "op_profit"):
        out["Ham-Let", periods, k + "_change"] = "pct", 100 * (ham(b, k) / ham(a, k) - 1)
    for k in ("finance_expense", "op_cash"):
        out["Ham-Let", periods, k + "_change"] = "USD_m", (ham(b, k) - ham(a, k)) / 1000
    for r in rows("leases.csv"):
        key = r["metric"]
        v, w, z = ham(a, key), ham(b, key), ham(b, key + "_no_ifrs16")
        assert r["unit"] == "USD_000" and list(map(int, list(r.values())[2:])) == [
            v,
            w,
            z,
            w - z,
            w - v,
            z - v,
        ]
    out["Gilat", "2015", "op_profit_before_restructuring_only"] = (
        "USD_m",
        F(44088 - 87789 + 1508, 1000),
    )
    for k in ("electricity_gp", "product_gp", "group_gp"):
        out["Ormat Technologies", "2017 vs 2016", k + "_change"] = (
            "pp",
            source["Ormat Technologies", "2017", k][1] - source["Ormat Technologies", "2016", k][1],
        )
    out[
        "Ormat Technologies", "26/02/2018 vs 27/02/2017", "reported_backlog_change_unequal_dates"
    ] = "USD_m", 243 - 251
    out["ISCAR group", "05/07/2006", "implied_equity_at_same_terms"] = "USD_bn", F(400, 80)
    for r in rows("israel_results.csv"):
        u, v = out.pop((r["company"], r["period"], r["measure"]))
        assert (u, round(v, 4)) == (r["unit"], F(r["value"]))
    assert not out
    investor = json.loads((C / "investors.json").read_text())
    for language in ("en", "he"):
        assert re.search(r"119\D+124", investor[0][language]["test"])
    print(
        "Israel evidence:",
        len(source),
        "source amounts, 20 results and two lease bridges. 119 days in 2018 and 124 in 2019 confirmed.",
    )


def eps():
    # Annual, after-tax reconciliation and parent allocation, from the
    # original exhibit tables, not later comparative columns.
    family = {
        ("KO", "2022"): (117, 30, 0, 2),
        ("KO", "2023"): (191, 48, 0, 3),
        ("PEP", "2022"): (380 + 31, 77, 1, 24),
        ("PEP", "2023"): (446 - 1, 96, 1, 25),
        ("KDP", "2022"): (172 + 230, 41 + 56, 0, 9 + 12),
        ("KDP", "2023"): (35 + 259, 9 + 63, 0, 2 + 14),
    }
    original = {(r["id"], r["year"]): r for r in rows(P / "cycle-14/earnings/annual.csv")}
    data = rows("finance/shares.csv")
    assert len(data) == 6
    for r in data:
        name, year = key = r["id"], r["fy"]
        release = original[key]
        doc = gzip.decompress(
            (ROOT / ".runtime/f011-cycle14-earnings" / (name + year + "-ex0.gz")).read_bytes()
        )
        assert digest(doc) == r["sha256"] == release["sha256"] and r["original"] == release["url"]
        assert [r[k] for k in ("fiscal_end", "sec_filed", "accepted", "retrieved")] == [
            release[k] for k in ("end", "filed", "accepted", "received")
        ]
        text = " ".join(
            html.unescape(re.sub("<[^>]*>", " ", doc.decode("utf-8", "replace")))
            .replace(",", "")
            .split()
        )
        for k in ["reported_net_m", "adjusted_net_m", "diluted_shares_m"]:
            assert r[k] in text
        pretax, tax, outside, cents = family.pop(key)
        owner = pretax - tax - outside
        assert [
            int(r[k])
            for k in ("pretax_family_m", "tax_m", "nci_m", "owner_family_m", "issuer_family_cents")
        ] == [pretax, tax, outside, owner, cents]
        for field, compare in (
            ("reported_net", "G"),
            ("adjusted_net", "A"),
            ("owner_family", "issuer_family_cents"),
        ):
            implied = 100 * F(r[field + "_m"]) / F(r["diluted_shares_m"])
            assert round(implied, 3) == F(r[field + "_implied_cents"]) and abs(
                implied - int(r[compare])
            ) <= F(1, 2)
        assert int(r["gap_after_reinstatement"]) == int(release["adjusted"]) - cents - int(
            release["reported"]
        )
    assert not family
    for x in rows("finance/scale.csv"):
        records = [
            r
            for r in rows("finance/bridges.csv")
            if r["group"] == "main" and x["id"] in ("all", r["id"])
        ]
        cap = sum(
            abs(int(r["now_family"])) if int(r["now_family"]) * int(r["prior_family"]) > 0 else 0
            for r in records
        )
        target = len(records) * int(x["target_cents"])
        assert (
            len(records),
            cap,
            F(cap, len(records)),
            int(target <= cap),
            round(F(100 * target, cap), 2),
        ) == (
            int(x["attempts"]),
            int(x["total_cap"]),
            F(x["mean_cap"]),
            int(x["possible"]),
            F(x["fraction_of_cap_pct"]),
        )
    print(
        "Six first annual releases, owner adjustments, share denominators and 12 materiality sensitivities verified."
    )


def contracts():
    check_manifest(C / "finance/extension.sha256")
    src = {
        (r["cik"], int(r["year"])): r
        for r in rows(P / "cycle-14/facts.csv")
        if r["sample"] == "exposed" and r["period"] == "Q3"
    }
    included = {
        (r["cik"], int(r["year"])): r
        for r in rows("finance/stock.csv")
        if r["rpo_pair"] == r["stock"] == "1"
    }
    rpo = {(r["cik"], int(r["year"])): r for r in rows("finance/rpo.csv")}
    detail = rows("finance/contracts.csv")
    assert len(detail) == len(included) == 32
    for x in detail:
        c, y = x["cik"], int(x["year"])
        record = included.pop((c, y))
        assert record["op_pair_given_stock"] == "1" and record["basis_or_gap"] == x["basis"]
        raw = src[c, y]
        assert [raw[k] for k in ("end", "filed", "accepted", "acc", "url")] == [
            x[k] for k in ("period", "filed", "accepted", "accession", "url")
        ]
        assert src[c, y - 1]["url"] == x["prior_url"]
        assert (
            F(raw["finished_net" if x["basis"] == "net" else "finished"])
            == F(x["finished_usd_m"]) * 10**6
        )
        for period, prefix in [(y - 1, "prior_"), (y, "")]:
            assert F(x[prefix + "rpo_usd_m"]) * 10**6 == F(rpo[c, period]["rpo_usd"])
        assert x["q1_stock_allocated"] == x["annual_stock_allocated"] == "unknown"
    assert not included
    originals = {r["cik"]: r for r in rows("finance/originals.csv")}
    for x in rows("finance/ratios.csv"):
        r = originals.pop(x["cik"])
        tag = "finished_net" if r["basis_or_gap"] == "net" else "finished"
        f, g, s, t = [F(r[k + "_" + year]) for k in [tag, "sales"] for year in ("2022", "2023")]
        change = 100 * (f / s - g / t)
        mix = 100 * (f - g) / s
        expect = [
            round(mix, 3),
            round(change - mix, 3),
            (g - f) / 10**6,
            (t - s) / 10**6,
            round(change, 3),
        ]
        assert list(map(F, list(x.values())[1:])) == expect
    assert list(originals) == ["0001831651"] and not originals["0001831651"]["raw_pp"]
    print(
        "All 32 note rows agree with both dated amounts, periods and original URLs. Seven ratio decompositions and one unresolved case preserved."
    )


if __name__ == "__main__":
    israel()
    eps()
    contracts()
