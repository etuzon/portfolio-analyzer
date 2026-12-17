"""Feasibility only. Recover prior exposed Q3 and EPS inputs, never join outcomes."""

import gzip
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal as D
from fractions import Fraction as F

from preserve import ROOT, C, P, check_manifest, digest, rows

FIN = C / "finance"
PRIOR = P / "cycle-14"
RT = ROOT / ".runtime"


def sign(x):
    return (x > 0) - (x < 0)


def restore(a, previous, current):
    return a - (current if previous * current > 0 else 0)


def per_share():
    assert [restore(240, *case) for case in [(3, 8), (-3, -8), (3, -8), (0, 8), (1, 0)]] == [
        232,
        248,
        240,
        240,
        240,
    ]
    amounts = defaultdict(list)
    for line in rows(PRIOR / "earnings/items.csv"):
        if int(line["year"]) <= 2024:
            amounts[line["id"], int(line["year"])].append((line["family"], int(line["cents"])))
    data = {}
    for rec in rows(PRIOR / "earnings/annual.csv"):
        k = rec["id"], int(rec["year"])
        if k[1] > 2024:
            continue
        if rec["url"]:
            path = RT / "f011-cycle14-earnings" / f"{k[0]}{k[1]}-ex0.gz"
            assert digest(gzip.decompress(path.read_bytes())) == rec["sha256"]
            assert rec["end"] < rec["filed"] <= f"{k[1] + 1}-03-31"
        data[k] = rec
        if rec["adjusted"]:
            diff = int(rec["adjusted"]) - int(rec["reported"]) - sum(n for _, n in amounts[k])
            assert diff == int(rec["rounding"]) and 2 * abs(diff) <= 2 + len(amounts[k])
    out = {(r["id"], int(r["fy"])): r for r in rows(FIN / "bridges.csv")}
    aggregate = defaultdict(Counter)
    additions = []
    for (ticker, y), item in sorted(data.items()):
        if y < 2013:
            continue
        x = out.pop((ticker, y))
        history = data[ticker, y - 1]
        category = "main" if y >= 2020 else "stress"
        assert (x["prior"], x["current"], x["G"], x["A"], x["group"]) == (
            history["url"],
            item["url"],
            item["reported"],
            item["adjusted"],
            category,
        )
        totals = [aggregate[category, idx] for idx in (ticker, "all")]
        for values in totals:
            values["attempted"] += 1
        keys = [
            "prior_family",
            "now_family",
            "max_abs_cents",
            "changed_direction",
            "added_down",
            "removed_down",
            "down_possible",
        ]
        if not item["adjusted"] or not history["adjusted"] or item["basis"] != history["basis"]:
            assert x["gap"] and all(x[k] == "" for k in keys)
            continue
        assert not x["gap"]
        g, a = int(item["reported"]), int(item["adjusted"])
        p, q = [
            sum(value for family, value in amounts[ticker, j] if family == "restructuring")
            for j in (y - 1, y)
        ]
        r = restore(a, p, q)
        numerics = [
            p,
            q,
            abs(a - r),
            int(sign(a - g) != sign(r - g)),
            int(r < g <= a),
            int(a < g <= r),
            int(r < g),
        ]
        assert [int(x[k]) for k in keys] == numerics
        if numerics[4]:
            additions.append((ticker, y, g, a, r))
        for values in totals:
            values.update(supported=1, touched=int(a != r))
            values.update(dict(zip(keys[2:], numerics[2:])))
    assert not out and len(aggregate) == 8
    for x in rows(FIN / "limits.csv"):
        values = aggregate.pop((x["group"], x["id"]))
        assert all(int(x[k]) == v for k, v in values.items())
        assert round(F(values["max_abs_cents"], values["supported"]), 4) == F(x["max_mean_cents"])
    assert not aggregate and additions == [
        ("KDP", 2021, 150, 160, 140),
        ("PEP", 2013, 432, 437, 429),
    ]
    print(
        "36 distinct annual opportunities, 30 supported, 6 explicit gaps. Added decline warnings (issuer, origin, reported, adjusted, repeat in cents):",
        additions,
    )


INSTANTS = {
    "InventoryFinishedGoods": "finished",
    "InventoryFinishedGoodsNetOfReserves": "finished_net",
    "RevenueRemainingPerformanceObligation": "rpo",
}
SALES = {"SalesRevenueNet", "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"}
INCL = "RevenueFromContractWithCustomerIncludingAssessedTax"


def recover(job):
    c, receipt, quarters = job
    assert receipt["sample"] == "exposed"
    blob = gzip.decompress((RT / receipt["path"]).read_bytes())
    assert digest(blob) == receipt["sha256"]
    sec = json.loads(blob, parse_float=D)
    assert int(sec["cik"]) == int(c)
    index = defaultdict(lambda: defaultdict(set))
    for name in SALES | {INCL, "OperatingIncomeLoss"} | set(INSTANTS):
        for fact in sec["facts"]["us-gaap"].get(name, {}).get("units", {}).get("USD", []):
            acc = fact["accn"]
            if acc not in quarters:
                continue
            y, src = quarters[acc]
            if fact["form"] != "10-Q" or fact["filed"] != src["filed"] or fact.get("fp") != "Q3":
                continue
            if name in INSTANTS:
                if fact.get("start") or fact["end"] != f"{y}-09-30":
                    continue
                field = INSTANTS[name]
            else:
                candidates = {f"{y}-07-01": "", f"{y - 1}-07-01": "prev_"}
                if (
                    fact.get("start") not in candidates
                    or fact["end"] != fact["start"][:4] + "-09-30"
                ):
                    continue
                prefix = candidates[fact["start"]]
                if name in SALES:
                    index[y][prefix + "sales_tags"].add(name)
                field = prefix + ("operating" if name == "OperatingIncomeLoss" else "sales")
            num = fact["val"]
            assert type(num) in (int, D) and D(num).is_finite()
            index[y][field].add(D(num))
    recovered = {}
    for y, src in quarters.values():
        for name in [
            "finished",
            "finished_net",
            "sales",
            "prev_sales",
            "operating",
            "prev_operating",
            "sales_tags",
            "prev_sales_tags",
        ]:
            v = index[y][name]
            if name.endswith("tags"):
                assert set(src[name].split()) == v
            elif len(v) == 1:
                assert D(src[name]) in v, (c, y, name, v, src[name])
            else:
                assert src[name] == ("conflict" if v else "")
        r = index[y]["rpo"]
        recovered[c, y] = next(iter(r)) if len(r) == 1 and min(r) >= 0 else None
    return recovered


def q3_fields():
    targets = {
        (r["cik"], int(r["year"])): r["sic"]
        for r in rows(PRIOR / "roster.csv")
        if "2020" <= r["year"] <= "2024"
    }
    keys = set(targets) | {(c, y - 1) for c, y in targets}
    q = {
        (r["cik"], int(r["year"])): r
        for r in rows(PRIOR / "facts.csv")
        if r["sample"] == "exposed" and r["period"] == "Q3" and (r["cik"], int(r["year"])) in keys
    }
    assert len(targets) == 781 and set(q) == keys
    receipt = {
        r["cik"]: r
        for r in rows(P / "cycle-13/receipts.csv")
        if r["sample"] == "exposed" and "/companyfacts/" in r["url"]
    }
    by = defaultdict(dict)
    recovered = {}
    for (c, y), r in q.items():
        if r["problem"]:
            assert r["problem"] == "missing_filing" and not r["acc"]
            recovered[c, y] = None
            continue
        assert r["form"] == "10-Q" and r["end"] == f"{y}-09-30"
        for date in (r["filed"], r["accepted"][:10]):
            assert r["end"] < date <= f"{y}-12-12"
        by[c][r["acc"]] = (y, r)
    with ProcessPoolExecutor(3) as pool:
        for part in pool.map(recover, [(c, receipt[c], v) for c, v in by.items()], chunksize=4):
            recovered.update(part)
    assert set(recovered) == keys
    output = rows(FIN / "rpo.csv")
    for r in output:
        k = r["cik"], int(r["year"])
        result = recovered[k]
        assert r["accession"] == q[k]["acc"]
        if result is not None:
            assert D(r["rpo_usd"]) == result and not r["reason"]
        else:
            assert not r["rpo_usd"] and r["reason"] == (q[k]["problem"] or "missing")
    assert {(r["cik"], int(r["year"])) for r in output} == keys and len(output) == len(keys)
    print(
        f"Exposed raw Q3 inputs verified from {len(by)} previously archived SEC Company Facts receipts across {len(keys)} filing slots. RPO amounts present in {sum(v is not None for v in recovered.values())}."
    )
    return targets, q, recovered


def band(x):
    return sign(x) if abs(x) > F(".5000000001") else 0


def concept(r, key):
    value = r[key]
    return None if value in ("", "conflict") else F(value)


def compare(p, q):
    if p["problem"] or q["problem"]:
        return "filing", None, None
    s0, s1 = concept(p, "sales"), concept(q, "sales")
    if not (s0 and s1 and min(s0, s1) > 0 and s0 == concept(q, "prev_sales")):
        return "sales", None, None
    if (
        not set(p["sales_tags"].split())
        & set(q["sales_tags"].split())
        & set(q["prev_sales_tags"].split())
    ):
        return "sales_basis", None, None
    explicit = bool(p["finished_net"] or q["finished_net"])
    basis = "net" if explicit else "plain"
    a, b = [concept(r, "finished_net" if explicit else "finished") for r in (p, q)]
    if None in (a, b) or min(a, b) < 0:
        return "no_" + basis + "_pair", None, None
    if explicit and any(
        row["finished"] and concept(row, "finished") != v for row, v in zip((p, q), (a, b))
    ):
        return "inconsistent", None, None
    diff = 100 * (a * s1 - b * s0) / (s0 * s1)
    op0, op1 = concept(p, "operating"), concept(q, "operating")
    shift = None
    if None not in (op0, op1) and concept(q, "prev_operating") == op0:
        shift = 100 * (op1 * s0 - op0 * s1) / (s0 * s1)
    return basis, diff, shift


def inventory():
    assert [band(F(x)) for x in ("0.5", "-0.5", "0.5000000001", "-0.75")] == [0, 0, 0, -1]
    targets, q, obligations = q3_fields()
    details = {(r["cik"], int(r["year"])): r for r in rows(FIN / "stock.csv")}
    sample = {r["cik"]: r for r in rows(FIN / "originals.csv")}
    totals, ids = defaultdict(Counter), defaultdict(set)
    for (c, y), sic in targets.items():
        p0, p1 = q[c, y - 1], q[c, y]
        why, x, z = compare(p0, p1)
        rpo0, rpo1 = obligations[c, y - 1], obligations[c, y]
        rpo = None not in (rpo0, rpo1)
        issued = x is not None
        op = z is not None
        diff = op and band(x) != band(z)
        row = details.pop((c, y))
        assert (row["sic"], row["basis_or_gap"]) == (sic, why)
        assert list(map(int, [row["stock"], row["rpo_pair"], row["op_pair_given_stock"]])) == [
            issued,
            rpo,
            op,
        ]
        assert row["disagree"] == (str(int(diff)) if op else "")
        if y == 2023 and sic in ("3531", "3674"):
            ex = sample.pop(c)
            for i, f in enumerate((p0, p1)):
                for key in (
                    "end",
                    "filed",
                    "accepted",
                    "url",
                    "finished",
                    "finished_net",
                    "sales",
                    "operating",
                ):
                    assert ex[key + "_" + str(2022 + i)] == f[key]
            assert why == ex["basis_or_gap"]
            for k, v in [
                ("raw_pp", x),
                ("q3_change_pp", z),
                ("rpo_prior", rpo0),
                ("rpo_now", rpo1),
            ]:
                assert ex[k] == "" if v is None else F(ex[k]) == round(v, 3)
        label = "manufacturing" if 2000 <= int(sic) < 4000 else "other"
        for key in ("all", label, str(y), str(y) + "_" + label, "sic_" + sic):
            totals[key].update(
                attempts=1,
                net=why == "net",
                plain=why == "plain",
                stock=issued,
                rpo=rpo,
                stock_rpo=rpo and issued,
                stock_op=op,
                disagree=diff,
                stock_op_rpo=op and rpo,
                disagree_rpo=diff and rpo,
            )
            for prefix, yes in [("", True), ("stock_", issued), ("stock_op_rpo_", op and rpo)]:
                if yes:
                    ids[key, prefix + "issuers"].add(c)
    assert not details and not sample
    for (key, field), companies in ids.items():
        totals[key][field] = len(companies)
    total = totals["all"]
    output = rows(FIN / "coverage.csv")
    for r in output:
        counter = totals.pop(r.pop("group"))
        assert all(counter[k] == int(v) for k, v in r.items()) and not counter.keys() - r.keys()
    assert not totals
    print(
        f"{len(output)} coverage rows reconstructed. {total['stock']} matched stocks, {total['stock_op']} with margins, {total['disagree']} direction differences. With tagged remaining obligations {total['stock_op_rpo']} on {total['stock_op_rpo_issuers']} issuers, {total['disagree_rpo']} direction differences. No grading."
    )


if __name__ == "__main__":
    check_manifest(C / "protocol.sha256")
    check_manifest(FIN / "design.sha256")
    per_share()
    inventory()
