"""Independently reconstruct the earlier-quarter challenges on already exposed inputs."""

from collections import defaultdict
from statistics import mean
from support import *


def key(r):
    return r["year"], r["cik"]


def values():
    orig = {
        key(r): r
        for r in read("../cycle-11/inputs.csv")
        if "2020" <= r["year"] <= "2025"
    }
    second = {key(r): r["acc"] for r in read("q2.csv") if key(r) in orig}
    first = {key(r): r for r in read("first_quarter.csv")}
    assert set(orig) == set(first) and len(orig) == 850
    by_cik = defaultdict(list)
    for k, r in orig.items():
        by_cik[r["cik"], r["source"], r["digest"]].append(k)
    submissions = defaultdict(list)
    for r in read("../cycle-7/submissions.csv"):
        if not any(r["cik"] == cik for cik, _, _ in by_cik):
            continue
        reg = json.loads(raw("f011-cycle7/sec/" + r["archive"] + ".gz", r["sha256"]))
        hist = reg.get("filings", {}).get("recent", reg)
        for form, d, stamp, filed, acc, doc in zip(
            *(
                hist[t]
                for t in (
                    "form",
                    "reportDate",
                    "acceptanceDateTime",
                    "filingDate",
                    "accessionNumber",
                    "primaryDocument",
                )
            )
        ):
            y = d[:4]
            k = y, r["cik"]
            if (
                k in orig
                and form == "10-Q"
                and d == y + "-03-31"
                and d < filed <= y + "-06-30"
            ):
                submissions[k].append((filed, stamp, acc, doc))
    rev = {
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
    }
    tax = "RevenueFromContractWithCustomerIncludingAssessedTax"
    net = "NetIncomeLoss"
    for (cik, src, digest), keys in by_cik.items():
        doc = json.loads(raw(src + "/" + cik + ".gz", digest))["facts"]["us-gaap"]
        amounts = defaultdict(lambda: defaultdict(set))
        for t in rev | {net, tax}:
            for unit, items in doc.get(t, {}).get("units", {}).items():
                if unit.upper() == "USD":
                    for v in items:
                        if v["form"] == "10-Q" and v["filed"] <= "2025-12-12":
                            amounts[v["accn"], v.get("start"), v["end"]][t].add(
                                Decimal(str(v["val"]))
                            )
        for k in keys:
            y, _ = k
            r = first[k]
            filed, stamp, acc, docname = min(submissions[k], default=("", "", "", ""))
            assert [
                r[t] for t in ("filed", "accepted", "accession", "source", "digest")
            ] == [filed, stamp, acc, src, digest]
            url = (
                f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{docname}"
                if acc
                else ""
            )
            assert url == r["url"] and (
                not stamp or iso(stamp).date().isoformat() <= y + "-12-12"
            )
            for a, start, end, s, p in (
                (acc, "-01-01", "-03-31", "sales", "prior"),
                (second[k], "-04-01", "-06-30", "sales2", "prior2"),
            ):
                x, z = [amounts[a, j + start, j + end] for j in (y, str(int(y) - 1))]
                u, v = [
                    {w for t, ws in d.items() if t != net for w in ws} for d in [x, z]
                ]
                keep = (
                    bool(set(x) & set(z) & rev)
                    and len(u) == len(v) == 1
                    and min(u | v) > 0
                )
                close(r[s], min(u) if keep else None)
                close(r[p], min(v) if keep else None)
                if s == "sales":
                    n = x[net]
                    close(r["owner"], min(n) if len(n) == 1 else None)
                    close(r["growth"], 100 * (min(u) / min(v) - 1) if keep else None)
                    close(
                        r["margin"],
                        100 * min(n) / min(u) if keep and len(n) == 1 else None,
                    )
                else:
                    close(
                        r["lag_change"],
                        100 * (num(orig[k]["qp"]) / min(v) - 1) if keep else None,
                    )
    return first


def compare(data):
    first = values()
    base = {key(r): r for r in read("../cycle-10/known-predictions.csv")}
    lag = {(x["horizon"], *key(x)): x for x in read("lag_calls.csv")}
    assert len(lag) == 2550
    for h, rs in data.items():
        if h == "annual":
            continue
        for r in rs:
            if key(r) not in first:
                continue
            l = lag.pop((h, *key(r)))
            assert all(l[t] == r[t] for t in ("peers", "actual", "reference"))
            c = base[key(r)]
            assert c["peers"] == l["peers"]

            def delta(v):
                values = [
                    num(first[r["year"], j][v]) for j in [r["cik"], *r["peers"].split()]
                ]
                return gap(values) if None not in values else None

            g, m, p = map(delta, ["growth", "margin", "lag_change"])
            for t, v in zip(("lag_growth", "lag_margin", "prior_change"), (g, m, p)):
                close(l[t], v)
            g2, m2, g3, m3 = [num(c["input_" + s]) for s in ("g2", "m2", "g3", "m3")]

            def avg(*xs):
                return mean(xs) if None not in xs else None

            def rule(a, b):
                return label(a, b) if None not in (a, b) else ""

            seq = num(r["seq_gap"])
            guesses = {
                "first": rule(g, m),
                "previous": rule(g2, m2),
                "lag_mean": rule(avg(g, g2), avg(m, m2)),
                "three_mean": rule(avg(g, g2, g3), avg(m, m2, m3)),
                "deseason": rule(seq - p if None not in (seq, p) else None, m3),
                "financing_switch": r["nine" if r["financing"] == "high" else "third"],
                "labor_switch": r["nine" if r["labor"] == "slack" else "third"],
            }
            for t, v in guesses.items():
                assert l[t] == v, (h, key(r), t, l[t], v)
            r.update(guesses)
    assert not lag
    print(
        "850 earlier-quarter filing lookups, two sales pairs, owner net, relative changes and 2,550 rows of seven lag or regime rules."
    )
