"""Verify the observed input disclosures. Optional folder of originals named {source}.rel or {source}.rel.gz."""

import csv
import gzip
import hashlib
import html
import re
import sys
from statistics import median
from pathlib import Path
from collections import Counter
from analyze import (
    D,
    rows,
    save,
    sign,
    margin,
    SPEC,
    evaluate,
    HERE,
)


def verify_main():
    fields = "sales op raw wip finished subtotal lifo noncurrent balance net common restructuring tax_benefit".split()
    stated = {r["source"]: r for r in rows("statements.csv", fields)}
    records = {r["source"]: r for r in rows("checks.csv")}
    assert len(records) == 14 and set(stated) == set(records)
    with (HERE.parent / "facts.csv").open() as f:
        facts = {r["acc"]: r for r in csv.DictReader(f) if r["acc"]}
    with (HERE.parents[1] / "cycle-13/amounts.csv").open() as f:
        facts.update(
            {
                r["acc"]: r
                for r in csv.DictReader(f)
                if r["period"] == "Q1" and r["acc"] and r["sample"] == "exposed"
            }
        )
    for source, r in records.items():
        s = stated[source]
        a = facts[r["acc"]]
        assert all(
            a[k] == r[k] for k in ["cik", "url", "filed", "end", "accepted", "form"]
        )
        for key in [
            "sales",
            "op",
            "balance",
            "raw",
            "wip",
            "finished",
            "net",
            "restructuring",
        ]:
            if s[key] is None:
                continue
            col = {"balance": "inventory", "op": "operating"}.get(key, key)
            if source.startswith("29002") and key in ("raw", "wip", "finished"):
                col += "_net"
            assert s[key] * 1000 == D(a[col]), (source, key, s[key], a[col])
        if s["subtotal"] is not None:
            assert s["raw"] + s["wip"] + s["finished"] == s["subtotal"]
            if source.startswith("80035"):
                assert s["subtotal"] - s["lifo"] - s["noncurrent"] == s["balance"]
                assert D(a["gross_stock"]) == s["subtotal"] * 1000
            else:
                assert s["subtotal"] == s["balance"]
    own = {
        int(r["cik"]): r
        for r in rows("../own.csv")
        if r["year"] == "2020" and r["horizon"] == "q1"
    }
    factors = {int(r["cik"]): r for r in rows("../factors.csv") if r["year"] == "2020"}
    out = []
    for firm in [29002, 80035, 67716]:
        q, p, u, v = [
            stated[f"{firm}-{period}"]
            for period in ("Q3-2020", "Q3-2019", "Q1-2021", "Q1-2020")
        ]
        d = 100 * (p["finished"] / p["sales"] - q["finished"] / q["sales"])
        mix = (
            100 * (p["finished"] / p["subtotal"] - q["finished"] / q["subtotal"])
            if q["subtotal"]
            else None
        )
        y = margin(u) - margin(v)
        klass = lambda x: {-1: "down", 0: "flat", 1: "up"}[sign(x, D("0.5000000001"))]
        assert d == D(factors[firm]["finished"])
        assert own[firm]["finished"] == klass(d) and own[firm]["actual"] == klass(y)
        if mix is not None:
            assert own[firm]["mix_all"] == klass(mix)
        out.append(
            dict(
                cik=str(firm).zfill(10),
                fg_signal_pp=d,
                mix_signal_pp=mix,
                q3_op_delta_pp=margin(q) - margin(p),
                q1_op_delta_pp=y,
                fg=klass(d),
                q1=klass(y),
            )
        )
    save("statement_tests", out)
    a, b = stated["7332-FY-2019"], stated["7332-FY-2018"]
    # 2017 comparative in FY2018 and FY2019 annual income statements, USD millions.
    smooth = median(
        [100 * a["net"] / a["sales"], 100 * b["net"] / b["sales"], D(104600) / 3203]
    )
    assert smooth == D(factors[7332]["smooth"]) == D(factors[7332]["latest"])
    assert D(factors[7332]["repeat"]) == 100 * (
        b["restructuring"] / b["sales"] - a["restructuring"] / a["sales"]
    )
    print("Southwestern", smooth, "charge change", factors[7332]["repeat"])


def flatten(raw):
    text = re.sub(
        r"(?is)<(?:script|style|head)\b.*?</(?:script|style|head)>",
        "",
        raw.decode("utf-8", "replace"),
    )

    def cell(m):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]*?>", "", m.group(1))).strip() + " | "

    text = re.sub("(?is)<td[^>]*>(.*?)</td>", cell, text)
    text = re.sub(r"(?i)</(?:p|div|tr|table|li)>|<br[^>]*>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]*>", "", text))
    return [" ".join(l.split()).strip("| ") for l in text.splitlines() if l.strip()]


def link_evidence(path):
    releases = {r["source"]: r for r in rows("commercial.csv", SPEC)}
    for r in rows("sources.csv") + rows("checks.csv"):
        k = r["source"]
        file = path / (k + ".rel")
        raw = (
            file.read_bytes()
            if file.exists()
            else gzip.decompress((path / (k + ".rel.gz")).read_bytes())
        )
        assert hashlib.sha256(raw).hexdigest() == r["sha256"], k
        if k not in releases:
            continue
        s = releases[k]
        lines = flatten(raw)
        assert "EX-99.1" in lines[0]

        def containing(pattern):
            return [x for x in lines if re.match(pattern, x, re.I)]

        def amounts(row):
            m = re.sub(r"\s*\|\s*\)", ")", row)
            m = re.sub(r"\(([0-9.]+)\)", r"-\1", m).replace("—", "0").replace(",", "")
            return [D(n) for n in re.findall(r"[-+]?\d+(?:\.\d+)?", m)]

        pg = k.startswith("PG")
        for field, pattern in [
            ("sales", r"^NET SALES \| \$ \|"),
            ("op", r"^OPERATING (INCOME|PROFIT)"),
        ]:
            line = next(
                x
                for x in containing(pattern)
                if "{:,}".format(s[field]) in x
                and "{:,}".format(s["comp_" + field]) in x
            )
            assert s[field] in amounts(line) and s["comp_" + field] in amounts(line)
        if pg:
            bridge = amounts(
                [l for l in containing(r"^Total( Company)? \|") if l.count("%") == 7][
                    -1
                ]
            )
            assert bridge[1:5] == [s["volume"], s["fx"], s["price"], s["mix"]], (
                k,
                bridge,
            )
            assert bridge[-1] == s["reported"]
            org = [
                l
                for l in containing(r"^(Total Company|FY \d{4}) \|")
                if l.count("%") == 4
            ][-1]
            assert amounts(org)[-4:] == [
                s["reported"],
                -s["fx"],
                -s["portfolio"],
                s["organic"],
            ], (k, org)
        else:
            bridge = amounts(containing(r"^(TOTAL )?CONSOLIDATED \|")[-1])
            if k < "KMB2023":
                order = "reported volume price mix portfolio fx organic"
            elif k == "KMB2023":
                order = "volume price mix portfolio fx reported organic"
            else:
                order = "volume mix price portfolio fx reported organic"
            assert bridge == [s[z] for z in order.split() if s[z] is not None], (
                k,
                bridge,
            )
    print("34 original document digests and 18 annual results and bridges verified")


def stability():
    data = {r["source"]: r for r in rows("commercial.csv", SPEC)}
    source = {r["source"]: r for r in rows("sources.csv")}
    cases = evaluate(data, source)
    assert Counter(x["actual_vs_guide"] for x in cases) == {
        "under": 2,
        "over": 9,
        "inside": 1,
        None: 2,
    }
    for x in cases:
        # Altering next year's amounts cannot move predictions made this year.
        modified = {k: dict(v) for k, v in data.items()}
        modified[x["outcome"]].update(
            sales=D(1234), op=D(-9999), organic=D(-99), price=D(100)
        )
        z = next(z for z in evaluate(modified, source) if z["source"] == x["source"])
        assert all(
            x[k] == z[k]
            for k in x
            if k.startswith(("g_", "op_"))
            and k not in ("op_actual", "g_actual", "op_delta")
        )
    # Check attribution of fallbacks and errors without applying the aggregation function.
    for r in rows("comparisons.csv"):
        assert int(r["wins"]) + int(r["losses"]) + int(r["ties"]) == int(r["paired"])
        if r["candidate"].startswith("op_"):
            m = list(map(int, r["confusion"].split()))
            assert (
                sum(m) == int(r["paired"])
                and sum(m[::4]) == int(r["hits"])
                and m[2] + m[6] == int(r["opposite"])
            )
    print("14 origin perturbations and 160 comparisons reconciled")


def quality():
    q = rows("../quality.csv")
    assert len(q) == 781
    issued = [r for r in q if r["signal"]]
    assert len(issued) == 314 and sum(r["signal"] == "up" for r in q) == 74
    graded = [r for r in issued if all(r[k] for k in ("relative", "own", "joint"))]
    high = [r for r in graded if r["signal"] == "up"]
    assert (
        len(graded) == 193 and len(high) == 43 and len({r["cik"] for r in high}) == 33
    )
    early = {
        (r["year"], r["cik"]): r for r in rows("../facts.csv") if r["period"] == "FY"
    }
    annual = {
        (r["year"], r["cik"]): r
        for r in rows("../../cycle-13/amounts.csv")
        if r["period"] == "FY" and r["sample"] == "exposed"
    }

    def relative(rows, prefix=""):
        values = [
            100 * D(x[prefix + "operating"]) / D(x[prefix + "sales"]) for x in rows
        ]
        return values[0] - median(values[1:])

    def klass(x):
        return {-1: "down", 0: "flat", 1: "up"}[sign(x, D("0.5000000001"))]

    for r in graded:
        c = [r["cik"]] + r["peers"].split()
        y = int(r["year"])
        years = [
            relative([early[str(y - i), k] for k in c], p)
            for i, p in [(1, ""), (2, ""), (2, "prev_")]
        ]
        expected = (
            "up"
            if klass(min(years)) == "up"
            else "down"
            if klass(max(years)) == "down"
            else "flat"
        )
        assert expected == r["signal"]
        future = [annual[str(y + 1), k] for k in c]
        assert klass(relative(future)) == r["relative"]
        x = future[0]
        assert (
            klass(
                100
                * (
                    D(x["operating"]) / D(x["sales"])
                    - D(x["prev_operating"]) / D(x["prev_sales"])
                )
            )
            == r["own"]
        )
        growth = [100 * (D(a["sales"]) / D(a["prev_sales"]) - 1) for a in future]
        net = [100 * D(a["net"]) / D(a["sales"]) for a in future]
        p = sign(growth[0] - median(growth[1:]), D("1.0000000001"))
        z = sign(net[0] - median(net[1:]), D("0.5000000001"))
        assert ("up" if p == z == 1 else "down" if p == z == -1 else "flat") == r[
            "joint"
        ]
    assert [sum(r[k] == "up" for r in high) for k in ("relative", "own", "joint")] == [
        36,
        20,
        17,
    ]
    assert sum(r["relative"] == "up" and r["own"] == "down" for r in high) == 13
    assert sum(r["relative"] == r["own"] == r["joint"] == "up" for r in high) == 7
    print("193 common comparison outcomes reconstructed, including 43 high")


if __name__ == "__main__":
    assert __debug__
    verify_main()
    stability()
    quality()
    if len(sys.argv) > 1:
        link_evidence(Path(sys.argv[1]))
