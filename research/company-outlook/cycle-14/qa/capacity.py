"""Metadata only. Keep every reserve unopened. Count CIK and LEI at most once."""

from baseline import *
import numpy as np
from scipy.optimize import milp, LinearConstraint


def allowed(rows):
    sets = sorted(
        {e for cell in rows if len(cell) >= 3 for e in combinations(sorted(cell), 3)}
    )
    ids = sorted(set().union(*sets))
    if not sets:
        return 0, 0, 0
    A = np.array([[int(k in s) for s in sets] for k in ids])
    sol = milp(
        -np.ones(len(sets)),
        integrality=np.ones(len(sets)),
        constraints=LinearConstraint(A, 0, 1),
        options={"mip_rel_gap": 0},
    )
    assert sol.success and sol.mip_gap < 1e-8 and np.all(A @ np.rint(sol.x) <= 1)
    return len(ids), len(sets), int(round(-sol.fun))


def sec():
    files = {}
    for j in range(7, 3, -1):
        for src in read(P / f"cycle-{j}/sources.csv"):
            key = src["cik_or_quarter"]
            if "q" in key:
                files[key] = src
    assert len(files) == 61
    excluded = set((P / "cycle-11/excluded.txt").read_text().split())
    for p in ["quarter", "blind"]:
        excluded.update(t["k"] for t in read(P / f"cycle-11/{p}/population.csv"))
    cells = defaultdict(set)
    eligible = defaultdict(set)
    for key, src in files.items():
        data = gzip.decompress((R / src["archive"] / (key + ".gz")).read_bytes())
        assert digest(data) == src["sha256_raw_json_or_sub_txt"]
        for row in csv.DictReader(
            data.decode().splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
        ):
            cik = row["cik"].zfill(10)
            sic = row["sic"].zfill(4)
            fp = row["fp"]
            dt = row["period"]
            form = row["form"]
            if (
                cik in excluded
                or row["nciks"] != "1"
                or not ("0100" <= sic < "6000" or "7000" <= sic < "9000")
            ):
                continue
            if len(dt) != 8 or dt >= row["filed"]:
                continue
            k = int(dt[:4])
            if (
                form == "10-Q"
                and fp == "Q3"
                and dt.endswith("0930")
                and 2011 <= k <= 2025
                and row["filed"] <= f"{k}1212"
            ):
                eligible["q3"].add((k, cik))
            if (
                form == "10-Q"
                and fp == "Q1"
                and dt.endswith("0331")
                and 2012 <= k <= 2025
                and row["filed"] <= f"{k}0630"
            ):
                eligible["q1"].add((k, cik))
            if (
                form == "10-K"
                and fp == "FY"
                and dt.endswith("1231")
                and 2011 <= k <= 2024
                and row["filed"] <= f"{k + 1}0630"
            ):
                eligible["fy"].add((k + 1, cik))
            if form == "10-Q" and fp in ("Q1", "Q2") and dt <= "20260630":
                cells[form, fp, dt, sic].add(cik)
            if form in ("10-K", "40-F", "20-F") and fp == "FY" and dt <= "20250613":
                cells["US" if form == "10-K" else "foreign", fp, dt, sic].add(cik)
    # Historical metadata envelope only, ignoring actual report coverage.
    a = allowed(cells.values())
    assert a == (170, 805, 50)
    print(
        "Historical SEC screen over",
        len(files),
        "filing indexes. Distinct CIK, distinct possible triples, maximum disjoint =",
        a,
    )
    exposure = {
        r["cik"]
        for r in read(P / "cycle-12/forward/sources.csv")
        if r["status"] == "ok" and r["kind"] == "facts"
    }
    exposure.update(
        r["cik"]
        for r in read(P / "cycle-13/receipts.csv")
        if "companyfacts" in r["url"]
    )
    reserve = {
        r["cik"]
        for r in read(P / "cycle-12/forward/attempts.csv")
        if r["reason"] == "reserved"
    }
    assert len(reserve) == 312
    for label, skip in [
        ("less successful Cycle 12-13 fact receipts", exposure),
        ("also protecting reserves", exposure | reserve),
    ]:
        test = [v - skip for v in cells.values()]
        print(
            "Same SEC frame",
            label,
            allowed(test),
            "issuer-only before matching",
            len(set().union(*test)),
        )
    skip = reserve | exposure
    q3 = {(y, c) for y, c in eligible["q3"] if y >= 2012 and c not in skip}
    fy = {(y, c) for y, c in eligible["fy"] if c not in skip}
    rows = [
        ("Q3", q3),
        ("Q3 × matching prior Q3", q3 & {(y + 1, c) for y, c in eligible["q3"]}),
        ("Q3 × same-year Q1", q3 & eligible["q1"]),
        ("previous FY annual", fy),
        ("previous FY annual × preceding FY", fy & {(y + 1, c) for y, c in fy}),
        ("Q3 × FY where following year aged", {t for t in q3 & fy if t[0] <= 2024}),
    ]
    print(
        "Company-only date screen before reading amounts or outcomes. Origin x issuer and distinct issuers"
    )
    for label, matches in rows:
        print(label, len(matches), len({c for y, c in matches}))
    return a[-1]


def international():
    selectors = [set(), set(), set()]
    for r in read(P / "cycle-12/international_sources.csv"):
        year = int(r["year"])
        data = (R / "f011-cycle12-int" / f"index{year}").read_bytes()
        assert digest(data) == r["sha256"]
        obj = json.loads(data)
        codes = {v["id"]: v["attributes"]["identifier"] for v in obj["included"]}
        for v in obj["data"]:
            attr = v["attributes"]
            origin = f"{year}-12-31"
            if (
                attr["period_end"] != origin
                or not origin < (attr["published"] or "")[:10] <= f"{year + 1}-06-30"
            ):
                continue
            ident = codes[v["relationships"]["entity"]["data"]["id"]]
            selectors[0].add(ident)
            if attr["error_count"] or attr["inconsistency_count"]:
                continue
            selectors[1].add(ident)
            if origin < attr["date_added"][:10] <= f"{year + 1}-06-30":
                selectors[2].add(ident)
    assert [len(s) for s in selectors] == [1547, 1091, 830]
    print(
        "International disclosure date, plus no recorded error, plus index date. Issuers and triple ceilings",
        [(len(s), len(s) // 3) for s in selectors],
    )
    return [len(v) // 3 for v in selectors]


if __name__ == "__main__":
    n = sec()
    count = international()
    print(
        "Optimistic ceilings if SEC and international screens do not overlap",
        [n + x for x in count],
    )
