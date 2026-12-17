"""Independent commercial, pricing, guidance and selected inventory bridge checks."""

from primary import *
from eps import lines
import html, re


def finance(name):
    return read("finance/" + name + ".csv")


def signed(x):
    return (x > 0) - (x < 0) if x is not None else None


def rounded(x):
    return float(round(x, 6)) if x is not None else None


def relevant(body, val):
    return f"{int(val):,}" in body or f"{int(val)}" in body


def growth_sources(data, k, r):
    """Read the consolidated fiscal-year growth bridge, including stated zeros."""

    def number(t):
        return F(t.strip("%").replace("—", "0").replace("(", "-").replace(")", ""))

    rows = list(lines(data))
    if r["guide_low"]:
        if k.startswith("PG"):
            label = f"FY {int(k[-4:]) + 1} (Estimate)"
            forecast = next(x[-1] for x in rows if len(x) == 4 and x[0] == label)
            amounts = [number(t) for t in forecast.split(" to ")]
        else:
            body = " ".join(
                html.unescape(
                    re.sub("<[^>]*>", " ", data.decode("utf8", "ignore"))
                ).split()
            )
            message = re.findall(
                r"• Organic sales (?:are expected to increase approximately|increase(?: of)?|growth of) (\d+(?: to \d+)?) percent",
                body,
                flags=re.I,
            )
            amounts = [F(t) for t in message[-1].split(" to ")]
        same(r, guide_low=amounts[0], guide_high=amounts[-1])
    if k.startswith("PG"):
        rows = [
            s
            for s in rows
            if s[0].lower() in ("total", "total company", "fy " + k[-4:])
        ]
        drivers = [s[1:] for s in rows if len(s) == 8 and s[1].endswith("%")][-1]
        _volume, volume, fx, price, mix, _other, reported = map(number, drivers)
        bridge = [s[1:] for s in rows if len(s) == 5 and s[1].endswith("%")][-1]
        current, currency, ad, organic = map(number, bridge)
        assert current == reported and currency == -fx
        portfolio = -ad
    else:
        body = [
            s[1:]
            for s in rows
            if s[0].lower() in ("total consolidated", "consolidated") and len(s) >= 7
        ][-1]
        if k <= "KMB2022":
            reported, volume, price, mix, *deal, fx, organic = map(number, body)
            portfolio = deal[0] if deal else None
        elif k == "KMB2023":
            volume, price, mix, portfolio, fx, reported, organic = map(number, body)
        else:
            volume, mix, price, portfolio, fx, reported, organic = map(number, body)
    same(
        r,
        reported=reported,
        organic=organic,
        volume=volume,
        price=price,
        mix=mix,
        fx=fx,
        portfolio=portfolio,
    )


def audit():
    verify(C / "finance/design.sha256")
    src = {r["source"]: r for r in finance("sources") + finance("checks")}
    bodies = {}
    bysrc = {r["source"]: r for r in finance("commercial")}
    for k, r in src.items():
        blob = gzip.decompress(
            (R / "f011-cycle14-finance" / (k + ".rel.gz")).read_bytes()
        )
        assert digest(blob) == r["sha256"]
        if k in bysrc:
            growth_sources(blob, k, bysrc[k])
        assert (
            "/data/"
            + str(int(r["cik"]))
            + "/"
            + r.get("acc", r.get("accession")).replace("-", "")
            + "/"
        ) in r["url"]
        bodies[k] = " ".join(
            html.unescape(re.sub("<[^>]*>", " ", blob.decode("utf8", "ignore"))).split()
        )
    assert len(bodies) == 34
    t = finance("israel")
    for x, z in zip(t, finance("examples"), strict=True):
        same(
            z,
            source=x["source"],
            period=x["period"],
            operating_pct=rounded(100 * F(x["op"]) / F(x["sales"])),
        )
        if x["total"]:
            assert sum(int(x[k]) for k in ("raw", "wip", "finished")) == int(x["total"])
            for k in ["raw", "wip", "finished", "total", "writeoff", "sales", "op"]:
                assert relevant(bodies[x["source"]], abs(int(x[k]))), (x, k)
            same(
                z,
                fg_mix_pct=rounded(100 * F(x["finished"]) / F(x["total"])),
                fg_sales_pct=rounded(100 * F(x["finished"]) / F(x["sales"])),
                total_sales_pct=rounded(100 * F(x["total"]) / F(x["sales"])),
                writeoff_sales_pct=rounded(100 * F(x["writeoff"]) / F(x["sales"])),
            )
    statements = {r["source"]: r for r in finance("statements")}
    for k, r in statements.items():
        a = src[k]
        atom = IDX[a["cik"], a["period"], int(a["year"])]
        assert atom["acc"] == a["acc"]
        for key, stat in [("sales", "sales"), ("op", "operating")]:
            assert F(r[key]) * 1000 == F(atom[stat])
        if r["subtotal"]:
            assert int(r["subtotal"]) == sum(
                int(r[key]) for key in ["raw", "wip", "finished"]
            )
            if r["lifo"]:
                assert int(r["balance"]) == int(r["subtotal"]) - int(r["lifo"]) - int(
                    r["noncurrent"]
                )
            else:
                assert r["subtotal"] == r["balance"]
    for z in finance("statement_tests"):
        c = str(int(z["cik"]))

        def change(q, y, col="op", den="sales"):
            v = [statements[f"{c}-Q{q}-{p}"] for p in (y, y - 1)]
            return 100 * (F(v[0][col]) / F(v[0][den]) - F(v[1][col]) / F(v[1][den]))

        signal = -change(3, 2020, "finished")
        q1 = change(1, 2021)
        mix = (
            -change(3, 2020, "finished", "subtotal")
            if statements[c + "-Q3-2020"]["subtotal"]
            else None
        )
        same(
            z,
            fg_signal_pp=rounded(signal),
            q1_op_delta_pp=rounded(q1),
            q3_op_delta_pp=rounded(change(3, 2020)),
            mix_signal_pp=rounded(mix),
            fg=class_of(signal),
            q1=class_of(q1),
        )
    for k, r in bysrc.items():
        meta = src[k]
        assert (
            0
            < (
                datetime.fromisoformat(meta["filed"])
                - datetime.fromisoformat(meta["period_end"])
            ).days
            <= 90
        )
        assert meta["accepted"][:10] == meta["filed"]
        for x in ("sales", "op", "comp_sales", "comp_op"):
            assert relevant(bodies[k], r[x]), (k, x)
    print(
        "Commercial audit",
        len(bodies),
        "SEC receipts, three underlying inventory bridges, Tefron amounts, commercial statements, all 18 original annual sales bridges and 14 numeric targets including two prior years.",
    )
    return bysrc, src


def commercial():
    inputs, src = audit()

    def raw(r, k):
        return F(r[k]) if r[k] else None

    def midpoint(t):
        return (F(t["guide_low"]) + F(t["guide_high"])) / 2 if t["guide_low"] else None

    def match(a, b):
        return (
            a["sales"] == b["comp_sales"]
            and a["op"] == b["comp_op"]
            and a["scope"] == b["scope"]
        )

    def margin(a):
        return 100 * F(a["op"]) / F(a["sales"])

    def direction(d):
        return {"up": 1, "down": -1, "flat": 0, "": None}[class_of(d)]

    cases = finance("cases")
    for row in cases:
        sym = row["issuer"]
        y = int(row["source"][-4:])
        a, b, c = [inputs[sym + str(k)] for k in [y - 1, y, y + 1]]
        g = raw(c, "organic") if b["scope"] == c["scope"] else None
        delta = margin(c) - margin(b) if match(b, c) else None
        prior = direction(margin(b) - margin(a)) if match(a, b) else None
        f = (
            signed(F(b["force"]) / F(b["sales"]) - F(a["force"]) / F(a["sales"]))
            if match(a, b) and a["force"] and b["force"]
            else None
        )
        adjusted = raw(b, "reported") - raw(b, "portfolio") if b["portfolio"] else None
        guide = midpoint(b)
        bias = guide - g if guide is not None and g is not None else None
        pos = (
            "under"
            if bias is not None and g < F(b["guide_low"])
            else "over"
            if bias is not None and g > F(b["guide_high"])
            else "inside"
            if bias is not None
            else None
        )
        assert (
            row["source"] == b["source"]
            and row["outcome"] == c["source"]
            and row["cutoff"] < row["observed"]
        )
        same(
            row,
            cutoff=src[b["source"]]["filed"],
            observed=src[c["source"]]["filed"],
            g_actual=g,
            op_actual=direction(delta),
            op_delta=rounded(delta),
            g_guidance=guide,
            g_last_miss=guide + F(b["organic"]) - midpoint(a)
            if guide is not None and midpoint(a) is not None
            else None,
            guide_error=bias,
            actual_vs_guide=pos,
            op_repeat=prior,
            op_force=f,
            op_price=signed(F(b["price"])),
            op_volume=signed(F(b["volume"])),
            op_input_benefit=signed(raw(b, "input_benefit")),
            g_repeat_organic=b["organic"],
            g_repeat_reported=b["reported"],
            g_price=b["price"],
            g_volume=b["volume"],
            g_ex_fx=F(b["reported"]) - F(b["fx"]),
            g_ex_portfolio_other=adjusted,
            g_ex_named_ma=adjusted
            if b["kind"] in ("acquisition", "divestiture")
            else None,
            g_zero=0,
            op_flat=0,
        )
    vals = [-1, 0, 1]
    for m in finance("comparisons"):
        a, b, s = m["candidate"], m["control"], m["sample"]
        t = a.split("_")[0] + "_actual"
        rows = [
            r
            for r in cases
            if s == "all"
            or s == r["issuer"]
            or s == "sensitivity"
            and r["source"] not in ("PG2018", "PG2019", "KMB2018", "KMB2022")
        ]
        issued = [r for r in rows if r[a]]
        valid = [r for r in issued if r[t]]
        pairs = [r for r in valid if r[b]]
        n = len(pairs)
        same(m, attempts=len(rows), issued=len(issued), graded=len(valid), paired=n)
        loss = {}
        for k, prefix in [(a, ""), (b, "ref_")]:
            errors = [F(r[k]) - F(r[t]) for r in pairs]
            if t == "g_actual":
                loss[k] = list(map(abs, errors))
                data = dict(
                    mae_pp=rounded(mean(loss[k])) if n else None,
                    bias_pp=rounded(mean(errors)) if n else None,
                )
            else:
                loss[k] = [int(e != 0) for e in errors]
                counts = Counter((int(r[t]), int(r[k])) for r in pairs)
                grid = " ".join(str(counts[i, j]) for i in vals for j in vals)
                recalls = [
                    F(counts[i, i], sum(counts[i, z] for z in vals))
                    for i in vals
                    if any(r[t] == str(i) for r in pairs)
                ]
                data = dict(
                    confusion=grid,
                    hits=errors.count(0),
                    opposite=sum(abs(e) == 2 for e in errors),
                    accuracy=rounded(F(errors.count(0), n)) if n else None,
                    balanced=rounded(mean(recalls)) if len(recalls) == 3 else None,
                )
            same(m, **{prefix + k: v for k, v in data.items()})
        signs = Counter(signed(y - x) for x, y in zip(loss[a], loss[b]))
        same(m, wins=signs[1], losses=signs[-1], ties=signs[0])
    print(
        "14 commercial attempts and 160 comparisons checked. Guided ranges",
        dict(Counter(r["actual_vs_guide"] or "unavailable" for r in cases)),
    )


if __name__ == "__main__":
    commercial()
