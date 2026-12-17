"""Additional known lag disclosures. Every comparison uses the original Cycle 7/8 target."""

import gzip
import json
from collections import defaultdict

from checkpoint12 import OLD, D, read, sha, write
from experiments12 import gap, index, key, sign, val
from inline12 import NET, REV
from originals12 import R
from stats12 import measure


def inputs():
    want = defaultdict(list)
    for r in read(OLD.parent / "inputs.csv"):
        if "2020" <= r["year"] <= "2025":
            want[r["cik"]].append(r)
    second = index(D / "q2.csv")
    first = defaultdict(set)
    for src in read(D.parent / "cycle-7/submissions.csv"):
        k = src["cik"]
        if k not in want:
            continue
        raw = gzip.decompress((R / "f011-cycle7/sec" / (src["archive"] + ".gz")).read_bytes())
        assert sha(raw) == src["sha256"]
        hist = json.loads(raw)
        h = hist.get("filings", {}).get("recent", hist)
        for j, form in enumerate(h["form"]):
            date = h["reportDate"][j]
            y = date[:4]
            if (
                form == "10-Q"
                and date == y + "-03-31"
                and y + "-04-01" <= h["filingDate"][j] <= y + "-06-30"
            ):
                first[y, k].add(
                    (
                        h["filingDate"][j],
                        h["acceptanceDateTime"][j],
                        h["accessionNumber"][j],
                        h["primaryDocument"][j],
                    )
                )
    for c, rows in sorted(want.items()):
        for src in sorted(set(x["source"] for x in rows)):
            raw = gzip.decompress((R / src / (c + ".gz")).read_bytes())
            amounts = defaultdict(set)
            for tag, t in json.loads(raw)["facts"]["us-gaap"].items():
                if tag not in (*REV, NET):
                    continue
                for v in t["units"].get("USD", []) or t["units"].get("usd", []):
                    if v["form"] == "10-Q" and v["filed"] <= "2025-12-12":
                        amounts[v["accn"], v.get("start"), v["end"], tag].add(v["val"])
            for r in rows:
                if r["source"] != src:
                    continue
                assert sha(raw) == r["digest"]
                y = r["year"]
                filed, stamp, a, doc = min(first[y, c], default=("", "", "", ""))
                link = (
                    f"https://www.sec.gov/Archives/edgar/data/{int(c)}/{a.replace('-', '')}/{doc}"
                    if a
                    else ""
                )

                def sales(ident, s, e):
                    facts = [
                        {
                            t: amounts[ident, str(year) + s, str(year) + e, t]
                            for t in REV
                            if (ident, str(year) + s, str(year) + e, t) in amounts
                        }
                        for year in [int(y), int(y) - 1]
                    ]
                    if not set(facts[0]) & set(facts[1]) & set(REV[:3]):
                        return None, None
                    vv = [set().union(*values.values()) for values in facts]
                    return (
                        [v.pop() for v in vv]
                        if all(len(v) == 1 and min(v) > 0 for v in vv)
                        else [None, None]
                    )

                u, v = sales(a, "-01-01", "-03-31")
                z, w = sales(second[y, c]["acc"], "-04-01", "-06-30")
                ns = amounts[a, y + "-01-01", y + "-03-31", NET]
                n = next(iter(ns)) if len(ns) == 1 else None
                yield dict(
                    cik=c,
                    year=y,
                    url=link,
                    accession=a,
                    filed=filed,
                    accepted=stamp,
                    sales=u,
                    prior=v,
                    owner=n,
                    sales2=z,
                    prior2=w,
                    growth=100 * (u / v - 1) if u else None,
                    margin=100 * n / u if u and n is not None else None,
                    lag_change=100 * (float(r["qp"]) / w - 1) if w else None,
                    source=src,
                    digest=r["digest"],
                )


def run():
    rec = list(inputs())
    assert len(rec) == 850
    write(D / "first_quarter.csv", rec)
    q = index(D / "first_quarter.csv")
    k = index(D.parent / "cycle-10/known-predictions.csv")
    rows = []
    summary = []
    for h in ["fourth", "q1", "q2"]:
        dataset = []
        for r in read(D / "experiments.csv"):
            if r["horizon"] != h or r["year"] < "2020":
                continue
            a = k[key(r)]
            ids = [r["cik"], *r["peers"].split()]

            def diff(col):
                return gap([val(q[(r["year"], i)][col]) for i in ids])

            g, m, base = diff("growth"), diff("margin"), diff("lag_change")
            g2, m2, g3, m3 = (val(a["input_" + x]) for x in ["g2", "m2", "g3", "m3"])

            def smooth(*items):
                return sum(items) / len(items) if None not in items else None

            seq = val(r["seq_gap"])
            methods = dict(
                first=sign(g, m),
                previous=sign(g2, m2),
                lag_mean=sign(smooth(g, g2), smooth(m, m2)),
                three_mean=sign(smooth(g, g2, g3), smooth(m, m2, m3)),
                deseason=sign(seq - base, m3) if None not in (seq, base) else None,
                financing_switch=r["nine"] if r["financing"] == "high" else r["third"],
                labor_switch=r["nine"] if r["labor"] == "slack" else r["third"],
            )
            rows.append(
                {
                    **{v: r[v] for v in ["horizon", "year", "cik", "peers", "actual", "reference"]},
                    "lag_growth": g,
                    "lag_margin": m,
                    "prior_change": base,
                    **methods,
                }
            )
            dataset.append({**r, **methods})
        summary.extend(measure(h, m, dataset) for m in methods)
    write(D / "lag_calls.csv", rows)
    write(D / "lag_metrics.csv", summary)
    for r in summary:
        if r["horizon"] == "q1":
            print(
                *(
                    r[k]
                    for k in ("method", "n", "hits", "reference_hits", "severe", "reference_severe")
                )
            )


if __name__ == "__main__":
    run()
