"""Rebuild both languages offline from the checked ledgers. No live URLs are fetched."""

import json, csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
C = HERE.parent


def rows(file):
    with (C / (file + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def compress(a, columns=""):
    keys = columns.split() if columns else list(a[0])
    return [keys] + [[r[k] for k in keys] for r in a]


def generate():
    d = {
        name: compress(rows(name))
        for name in [
            "benchmarks",
            "metrics",
            "q3",
            "regressions",
            "loss",
            "mechanisms",
            "quality_stats",
        ]
    }
    d["sectors"] = compress(
        [r for r in rows("groups") if r["group"] != "sic" or int(r["graded"]) >= 10]
    )
    d["years"] = compress(
        [
            r
            for r in rows("q3_groups")
            if r["sample"] == "all" and r["control"] == "nine" and r["group"] == "year"
        ]
    )
    d["eps"] = compress(rows("earnings/results"))
    d["epscases"] = compress(rows("earnings/evaluated"))
    d["organic"] = compress(rows("finance/cases"))
    d["windows"] = compress(rows("../cycle-12/forward/panels"), "open deadline calls")
    src = {
        r["source"]: r["url"]
        for n in ["finance/sources", "finance/checks"]
        for r in rows(n)
    }
    src.update(
        {r["id"] + r["year"]: r["url"] for r in rows("earnings/annual") if r["url"]}
    )
    src.update({r["key"]: r["url"] for r in rows("links/reports")})
    d["sources"] = src
    ix = lambda fname: {(r["year"], r["cik"]): r for r in rows(fname)}
    companies = ix("../cycle-13/population")
    f = ix("factors")
    cases = []
    a = {
        (int(r["year"]), r["cik"], r["period"]): r
        for r in rows("../cycle-13/amounts")
        if r["sample"] == "exposed"
    }
    for n, h, method, ctrl in [
        ("own", "q1", "finished", "q3"),
        ("peer", "future", "smooth", "persistence"),
    ]:
        for r in rows(n):
            if r["horizon"] != h:
                continue
            y, c = r["year"], r["cik"]
            yr = int(y)
            t = "Q3" if n == "own" else "FY"
            cutoff = yr if n == "own" else yr - 1
            filing = lambda y, t: a[y, c, t]["url"]
            z = f[y, c][method]
            cases.append(
                dict(
                    h=h,
                    y=y,
                    cik=c,
                    name=companies[y, c]["name"],
                    sic=r["sic"],
                    x=round(float(z), 4) if z else None,
                    call=r[method],
                    ref=r[ctrl],
                    actual=r["actual"],
                    common=int(
                        bool(
                            r[method]
                            and r[ctrl]
                            and r["actual"]
                            and (n == "peer" or r["season"])
                        )
                    ),
                    source=filing(cutoff, t),
                    prior=filing(cutoff - 1, t),
                    outcome=filing(yr + 1, "Q1" if n == "own" else "FY"),
                )
            )
    d["cases"] = compress(cases)
    parts = [
        "shared",
        "home",
        "evidence",
        "methods",
        "investors",
        "study",
        "audit",
        "history",
        "render",
    ]
    code = "\n".join((HERE / (n + ".js")).read_text() for n in parts)
    payload = json.dumps(
        d, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).replace("<", r"\u003c")
    assert "</script" not in code.lower()
    return (
        (HERE / "base.html")
        .read_text()
        .replace("/*CODE*/", code)
        .replace("/*DATA*/", payload)
    )


if __name__ == "__main__":
    out = generate()
    (HERE / "index.html").write_text(out)
    print(len(out.encode("utf8")), "bytes")
