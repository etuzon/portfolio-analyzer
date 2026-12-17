"""Feasibility screens on prior public filings only. No forecast or outcome input."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D
import gzip
import hashlib
from io import StringIO
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / "cycle-14"
SRC = OLD.parent / "cycle-13"
CACHE = HERE.parents[3] / ".runtime"
if not __debug__:
    raise RuntimeError("Run with assertions enabled")


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save(name, records):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    data = stream.getvalue().encode()
    target = HERE / name
    if target.exists():
        assert target.read_bytes() == data, name
    else:
        with target.open("xb") as f:
            f.write(data)


def inputs():
    attempts = {(r["cik"], int(r["year"])): r["sic"] for r in read(OLD / "roster.csv")
                if "2020" <= r["year"] <= "2024"}
    keys = set(attempts) | {(c, y-1) for c, y in attempts}
    facts = {(r["cik"], int(r["year"])): r for r in read(OLD / "facts.csv")
             if r["period"] == "Q3" and r["sample"] == "exposed"
             and (r["cik"], int(r["year"])) in keys}
    assert len(attempts) == 781 and set(facts) == keys
    for (c, y), r in facts.items():
        assert r["end"] == f"{y}-09-30" and r["cut"] == f"{y}-12-12" and r["form"] == "10-Q"
        if not r["problem"]:
            assert r["end"] < r["filed"] <= r["cut"] and r["end"] < r["accepted"][:10] <= r["cut"]
    return attempts, facts


def extract_rpo():
    """Rebuild only the eligible as-filed remaining-obligation amounts from local archives."""
    _, facts = inputs()
    by_cik = defaultdict(dict)
    for (c, y), q in facts.items():
        by_cik[c][y] = q
    files = {r["cik"]: r for r in read(SRC / "receipts.csv")
             if r["sample"] == "exposed" and "/companyfacts/" in r["url"] and r["cik"] in by_cik}
    out = []
    for c in sorted(by_cik):
        meta = files[c]
        raw = gzip.decompress((CACHE / meta["path"]).read_bytes())
        assert hashlib.sha256(raw).hexdigest() == meta["sha256"]
        doc = json.loads(raw, parse_float=D)
        assert int(doc["cik"]) == int(c)
        tag = doc["facts"]["us-gaap"].get("RevenueRemainingPerformanceObligation", {})
        for y, q in sorted(by_cik[c].items()):
            amounts = set()
            if not q["problem"]:
                for x in tag.get("units", {}).get("USD", []):
                    if (x.get("accn") == q["acc"] and x.get("end") == q["end"]
                        and not x.get("start") and x.get("form") == "10-Q"
                        and x.get("filed") == q["filed"] and x.get("fp") == "Q3"):
                        v = x["val"]
                        assert type(v) in (D, int) and D(v).is_finite()
                        amounts.add(D(v))
            value, reason = "", q["problem"] or "missing"
            if len(amounts) == 1 and min(amounts) >= 0:
                value, reason = min(amounts), ""
            elif amounts:
                reason = "negative_or_conflict"
            out.append(dict(cik=c, year=y, accession=q["acc"], rpo_usd=value, reason=reason))
    save("rpo.csv", out)


def number(row, key):
    s = row[key]
    if row["problem"] or s in ("", "conflict"):
        return None
    n = D(s)
    assert n.is_finite()
    if "operating" not in key and n < 0:
        return None
    return n


def stock(q, p):
    if q["problem"] or p["problem"]:
        return None, "filing"
    x, y = number(q, "sales"), number(p, "sales")
    if x is None or y is None or min(x, y) <= 0 or number(q, "prev_sales") != y:
        return None, "sales"
    if not set(q["sales_tags"].split()).intersection(p["sales_tags"].split(), q["prev_sales_tags"].split()):
        return None, "sales_basis"
    net = bool(q["finished_net"] or p["finished_net"])
    k = "finished_net" if net else "finished"
    i, j = number(q, k), number(p, k)
    if i is None or j is None:
        return None, "no_net_pair" if net else "no_plain_pair"
    if net and any(r["finished"] and number(r, "finished") != number(r, k) for r in (q, p)):
        return None, "inconsistent"
    return 100 * (j/y - i/x), "net" if net else "plain"


def sign(value):
    boundary = D(".5") + D("1e-10")
    return int(value > boundary) - int(value < -boundary)


def inventory():
    attempts, facts = inputs()
    rpo = {(r["cik"], int(r["year"])): r for r in read(HERE / "rpo.csv")}
    assert set(facts) == set(rpo)
    for key, r in rpo.items():
        assert r["accession"] == facts[key]["acc"]
        assert bool(r["reason"]) != bool(r["rpo_usd"])
        if r["rpo_usd"]:
            assert D(r["rpo_usd"]).is_finite() and D(r["rpo_usd"]) >= 0
    check = {(r["cik"], int(r["year"])): r for r in read(OLD / "factors.csv")
             if "2020" <= r["year"] <= "2024"}
    out, cases = [], []
    for (c, y), sic in sorted(attempts.items()):
        q, p = facts[c, y], facts[c, y-1]
        f, basis = stock(q, p)
        old = check[c, y]["finished"]
        assert (not old and f is None) or (old and D(old) == f), (c, y)
        o, b = number(q, "operating"), number(p, "operating")
        op = None
        if f is not None and o is not None and b is not None and number(q, "prev_operating") == b:
            op = 100 * (o / D(q["sales"]) - b / D(p["sales"]))
        pair_rpo = bool(rpo[c, y]["rpo_usd"] and rpo[c, y-1]["rpo_usd"])
        out.append(dict(cik=c, year=y, sic=sic, basis_or_gap=basis, stock=int(f is not None),
                        rpo_pair=int(pair_rpo), op_pair_given_stock=int(op is not None),
                        disagree="" if op is None else int(sign(f) != sign(op))))
        if y == 2023 and sic in ("3531", "3674"):
            cols = ("end", "filed", "accepted", "url", "finished", "finished_net", "sales", "operating")
            data = {f"{k}_{a}": r[k] for a, r in [(2022,p), (2023,q)] for k in cols}
            cases.append(dict(cik=c, sic=sic, **data, basis_or_gap=basis,
                              raw_pp="" if f is None else f.quantize(D(".001")),
                              q3_change_pp="" if op is None else op.quantize(D(".001")),
                              rpo_prior=rpo[c, y-1]["rpo_usd"], rpo_now=rpo[c, y]["rpo_usd"]))
    save("stock.csv", out)
    assert len(cases) == 8
    save("originals.csv", cases)
    groups = {"all": out}
    for r in out:
        g = "manufacturing" if 2000 <= int(r["sic"]) <= 3999 else "other"
        for key in [str(r["year"]), g, f"{r['year']}_{g}", "sic_" + r["sic"]]:
            groups.setdefault(key, []).append(r)
    results = []
    for key, rows in groups.items():
        paired = [r for r in rows if r["stock"]]
        op = [r for r in paired if r["op_pair_given_stock"]]
        both = [r for r in op if r["rpo_pair"]]
        results.append(dict(group=key, attempts=len(rows), issuers=len({r["cik"] for r in rows}),
            net=sum(r["basis_or_gap"] == "net" for r in rows),
            plain=sum(r["basis_or_gap"] == "plain" for r in rows), stock=len(paired),
            stock_issuers=len({r["cik"] for r in paired}),
            rpo=sum(r["rpo_pair"] for r in rows), stock_rpo=sum(r["rpo_pair"] for r in paired),
            stock_op=len(op), disagree=sum(r["disagree"] for r in op), stock_op_rpo=len(both),
            stock_op_rpo_issuers=len({r["cik"] for r in both}), disagree_rpo=sum(r["disagree"] for r in both)))
    save("coverage.csv", results)


def eps():
    root = OLD / "earnings"
    fields = "id year basis end reported adjusted rounding issue url".split()
    book = {(r["id"], int(r["year"])): {k: r[k] for k in fields}
            for r in read(root / "annual.csv") if "2012" <= r["year"] <= "2024"}
    parts = defaultdict(Counter)
    count = Counter()
    for r in read(root / "items.csv"):
        key = r["id"], int(r["year"])
        if key in book:
            count[key] += 1
            parts[key][r["family"]] += int(r["cents"])
    assert len(book) == 39
    for key, r in book.items():
        if r["issue"]:
            assert not r["adjusted"] and not count[key]
            continue
        gap = int(r["adjusted"]) - int(r["reported"]) - parts[key].total()
        assert count[key] and gap == int(r["rounding"]) and abs(2 * gap) <= count[key] + 2
    out = []
    for name, y in sorted(book):
        if y < 2013:
            continue
        p, q = book[name, y-1], book[name, y]
        reason = q["issue"] or p["issue"] or ("basis" if q["basis"] != p["basis"] else "")
        row = dict(id=name, fy=y, group="main" if y >= 2020 else "stress", gap=reason, prior=p["url"],
                   current=q["url"], G=q["reported"], A=q["adjusted"], prior_family="", now_family="",
                   max_abs_cents="", changed_direction="", added_down="", removed_down="", down_possible="")
        if not reason:
            g, a = int(q["reported"]), int(q["adjusted"])
            u, v = [parts[name, i]["restructuring"] for i in (y-1, y)]
            z = a - (v if u*v > 0 else 0)
            row.update(prior_family=u, now_family=v, max_abs_cents=abs(a-z),
                       changed_direction=int((z < g, z > g) != (a < g, a > g)),
                       added_down=int(z < g <= a), removed_down=int(a < g <= z), down_possible=int(z < g))
        out.append(row)
    save("bridges.csv", out)
    summary = []
    for group in ("main", "stress"):
        for name in ("all", "KO", "PEP", "KDP"):
            rows = [r for r in out if r["group"] == group and (name == "all" or r["id"] == name)]
            valid = [r for r in rows if not r["gap"]]
            count = len(valid)
            totals = {k: sum(r[k] for r in valid) for k in (
                "max_abs_cents", "changed_direction", "added_down", "removed_down", "down_possible")}
            summary.append(dict(group=group, id=name, attempted=len(rows), supported=count,
                         touched=sum(r["max_abs_cents"] > 0 for r in valid), **totals,
                         max_mean_cents=(D(totals["max_abs_cents"])/count).quantize(D(".0001")) if count else ""))
    save("limits.csv", summary)


if __name__ == "__main__":
    if sys.argv[1:] == ["--archives"]:
        extract_rpo()
    elif sys.argv[1:]:
        raise ValueError("Optional flag --archives verifies the original SEC input digests")
    inventory()
    eps()
    print("Finance input checks complete")
