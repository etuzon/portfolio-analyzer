"""Reproduce the selected, exposed disclosures exercise. No network or application access."""

import csv
from collections import Counter
from datetime import date, datetime
from decimal import Decimal as D
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
CLASSES = (-1, 0, 1)
SPEC = (
    "sales op comp_sales comp_op reported organic volume price mix fx portfolio guide_low "
    "guide_high force input_benefit"
).split()


def rows(file, columns=()):
    with (HERE / file).open(newline="") as f:
        result = list(csv.DictReader(f))
    for row in result:
        assert None not in row
        for key in columns:
            row[key] = D(row[key]) if row[key] else None
            assert row[key] is None or row[key].is_finite()
    return result


def fmt(x):
    if isinstance(x, D):
        return str(round(x, 6)) if x.as_tuple().exponent < -6 else str(x)
    return x


def save(name, items):
    import io

    b = io.StringIO()
    w = csv.DictWriter(b, list(items[0]), lineterminator="\n")
    w.writeheader()
    w.writerows({k: fmt(v) for k, v in r.items()} for r in items)
    raw = b.getvalue().encode()
    p = HERE / (name + ".csv")
    if p.exists():
        assert p.read_bytes() == raw, f"reproduction differs for {name}"
    else:
        p.write_bytes(raw)
    print(name, len(items))


def sign(x, band=0):
    return (x > band) - (x < -band) if x is not None else None


def midpoint(x):
    l, h = x["guide_low"], x["guide_high"]
    assert (l is None) == (h is None)
    if l is not None:
        assert l <= h
        return (l + h) / 2


def margin(x):
    return 100 * x["op"] / x["sales"]


def comparable(old, new):
    return (old["sales"], old["op"], old["scope"]) == (
        new["comp_sales"],
        new["comp_op"],
        new["scope"],
    )


def prediction(prior, current):
    # No outcome pointer, future comparative or reference to a later target.
    x = current
    m = midpoint(x)
    prev = midpoint(prior)
    adjust = m + x["organic"] - prev if m is not None and prev is not None else None
    portfolio = None if x["portfolio"] is None else x["reported"] - x["portfolio"]
    growth = dict(
        repeat_reported=x["reported"],
        repeat_organic=x["organic"],
        zero=D(0),
        price=x["price"],
        volume=x["volume"],
        ex_fx=x["reported"] - x["fx"],
        ex_named_ma=portfolio if x["kind"] in ("divestiture", "acquisition") else None,
        ex_portfolio_other=portfolio,
        guidance=m,
        last_miss=adjust,
    )
    prior_margin = force = None
    if comparable(prior, x):
        prior_margin = sign(margin(x) - margin(prior), D("0.5000000001"))
        if x["force"] is not None and prior["force"] is not None:
            force = sign(x["force"] / x["sales"] - prior["force"] / prior["sales"])
    operating = dict(
        repeat=prior_margin,
        flat=0,
        price=sign(x["price"]),
        volume=sign(x["volume"]),
        force=force,
        input_benefit=sign(x["input_benefit"]),
    )
    return growth, operating


def evaluate(universe, sources):
    cases = []
    for firm in ("PG", "KMB"):
        for y in range(2018, 2025):
            origin = firm + str(y)
            x = universe[origin]
            growth, operating = prediction(universe[firm + str(y - 1)], x)
            # Only now join to the next original. No FX effect inferred from residual.
            target = firm + str(y + 1)
            t = universe[target]
            assert sources[origin]["filed"] < sources[target]["filed"]
            g = t["organic"] if x["scope"] == t["scope"] else None
            delta = margin(t) - margin(x) if comparable(x, t) else None
            miss = guidance = None
            if growth["guidance"] is not None and g is not None:
                miss = growth["guidance"] - g
                guidance = (
                    "under"
                    if g < x["guide_low"]
                    else "over"
                    if g > x["guide_high"]
                    else "inside"
                )
            cases.append(
                dict(
                    source=origin,
                    issuer=firm,
                    cutoff=sources[origin]["filed"],
                    outcome=target,
                    observed=sources[target]["filed"],
                    g_actual=g,
                    op_actual=sign(delta, D("0.5000000001")),
                    op_delta=delta,
                    volume_with_price=int(x["volume"] > 0) if x["price"] > 0 else None,
                    bridge_residual=x["organic"] - x["price"] - x["volume"] - x["mix"],
                    gaap_residual=(
                        x["reported"] - x["organic"] - x["fx"] - x["portfolio"]
                        if x["portfolio"] is not None
                        else None
                    ),
                    actual_vs_guide=guidance,
                    guide_error=miss,
                    **{"g_" + k: v for k, v in growth.items()},
                    **{"op_" + k: v for k, v in operating.items()},
                )
            )
    return cases


def summarize(cases):
    compare = []
    for sub in ("all", "PG", "KMB", "sensitivity"):
        block = [
            x
            for x in cases
            if sub == "all"
            or sub == x["issuer"]
            or (
                sub == "sensitivity"
                and x["source"] not in ("PG2018", "PG2019", "KMB2018", "KMB2022")
            )
        ]
        for prefix, refs in [
            ("g_", ["repeat_reported", "repeat_organic", "zero"]),
            ("op_", ["repeat", "flat"]),
        ]:
            for k in [
                k
                for k in block[0]
                if k.startswith(prefix) and k not in ("op_delta", prefix + "actual")
            ]:
                for ref in (
                    refs
                    + (["volume"] if k == prefix + "price" else [])
                    + (["guidance"] if k == "g_last_miss" else [])
                ):
                    if k == prefix + ref:
                        continue
                    a, b, y = k, prefix + ref, prefix + "actual"
                    issued = [x for x in block if x[a] is not None]
                    valid = [x for x in issued if x[y] is not None]
                    pairs = [x for x in valid if x[b] is not None]
                    n = len(pairs)

                    def metrics(method):
                        err = [x[method] - x[y] for x in pairs]
                        if prefix == "g_":
                            return [
                                mean(err) if n else None,
                                mean(map(abs, err)) if n else None,
                            ] + [None] * 5
                        matrix = Counter((x[y], x[method]) for x in pairs)
                        counts = [
                            sum(matrix[yhat, c] for c in CLASSES) for yhat in CLASSES
                        ]
                        balanced = (
                            mean(D(matrix[c, c]) / t for c, t in zip(CLASSES, counts))
                            if all(counts)
                            else None
                        )
                        exact = err.count(0)
                        return [
                            None,
                            None,
                            exact,
                            D(exact) / n if n else None,
                            balanced,
                            sum(abs(i) == 2 for i in err),
                            " ".join(
                                str(matrix[yhat, c])
                                for yhat in CLASSES
                                for c in CLASSES
                            ),
                        ]

                    def loss(method, x):
                        return (
                            abs(x[method] - x[y])
                            if prefix == "g_"
                            else int(x[method] != x[y])
                        )

                    diff = Counter(sign(loss(b, x) - loss(a, x)) for x in pairs)
                    keys = [
                        "bias_pp",
                        "mae_pp",
                        "hits",
                        "accuracy",
                        "balanced",
                        "opposite",
                        "confusion",
                    ]
                    compare.append(
                        dict(
                            sample=sub,
                            candidate=a,
                            control=b,
                            attempts=len(block),
                            issued=len(issued),
                            graded=len(valid),
                            paired=n,
                            wins=diff[1],
                            losses=diff[-1],
                            ties=diff[0],
                            **dict(zip(keys, metrics(a))),
                            **dict(zip(["ref_" + k for k in keys], metrics(b))),
                        )
                    )
    return compare


def local_examples():
    examples = rows(
        "israel.csv",
        ("sales op raw wip finished total writeoff containerboard packaging").split(),
    )
    output = []
    for x in examples:
        inventory = x["total"]
        assert x["sales"] > 0
        if inventory is not None:
            assert sum(x[k] for k in ("raw", "wip", "finished")) == inventory > 0
        output.append(
            dict(
                source=x["source"],
                period=x["period"],
                operating_pct=margin(x),
                fg_mix_pct=100 * x["finished"] / inventory if inventory else None,
                fg_sales_pct=100 * x["finished"] / x["sales"] if inventory else None,
                total_sales_pct=100 * inventory / x["sales"] if inventory else None,
                writeoff_sales_pct=100 * x["writeoff"] / x["sales"]
                if inventory
                else None,
            )
        )
    return output


def main():
    assert __debug__
    sources = {x["source"]: x for x in rows("sources.csv")}
    result = {x["source"]: x for x in rows("commercial.csv", SPEC)}
    assert len(sources) == 20 and len(result) == 18
    for name, x in result.items():
        s = sources[name]
        assert (
            s["form"] == "8-K EX-99.1" and s["accession"].replace("-", "") in s["url"]
        )
        assert datetime.fromisoformat(s["accepted"]).date() == date.fromisoformat(
            s["filed"]
        )
        assert datetime.fromisoformat(s["received"]) > datetime.fromisoformat(
            s["accepted"]
        )
        assert (
            0
            < (
                date.fromisoformat(s["filed"]) - date.fromisoformat(s["period_end"])
            ).days
            <= 90
        )
        assert (
            date.fromisoformat(s["period_end"]) - date.fromisoformat(s["period_start"])
        ).days in (364, 365)
        assert x["sales"] > 0 and x["comp_sales"] > 0
    cases = evaluate(result, sources)
    assert len(cases) == 14
    save("cases", cases)
    save("comparisons", summarize(cases))
    save("examples", local_examples())


if __name__ == "__main__":
    main()
