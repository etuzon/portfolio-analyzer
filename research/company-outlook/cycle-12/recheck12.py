"""Post-result diagnostic only. Never change an original input or grade."""

from checkpoint12 import OLD, D, read, write
from experiments12 import annual, index, key, third, val

# Face, full consolidated carrying amount and notes are separately documented.
DEBT = {
    "0001062231": (2751900000, 2768900000),
    "0001411207": (2518000000, 2503000000),
    "0001881487": (923500000, 1068500000),
}


def run():
    data = index(OLD.parent / "inputs.csv")
    for r in data.values():
        for f in list(r)[10:-2]:
            r[f] = val(r[f])
    out = []
    recon = []
    for per in ["annual", "quarter"]:
        j = index(D / (per + "_match.csv"))
        fy = per == "annual"

        def eligible(p):
            r = j[key(p)]
            issues = r["issues"].split()
            # A debt alert remains material to v6 and is never an input to standalone sales/margin.
            if "debt_conflict" in issues and (not fy or p["cik"] in DEBT):
                issues.remove("debt_conflict")
            if fy and p["cik"] == "0001693256":
                # Select Water FY23 states no outstanding debt. Lease obligations remain separate.
                assert p["debt"] == 0 and issues == ["absent_or_conflicting_debt"]
                issues = []
            if p["cik"] == "0001175454":
                assert (p["sales"], p["prior"], p["qs"], p["qp"]) == (
                    3757719000,
                    3427129000,
                    1029197000,
                    970892000,
                )
                issues = [
                    i
                    for i in issues
                    if i not in ["absent_or_conflicting_sales", "absent_or_conflicting_prior"]
                ]
            return not issues and not r["scope"]

        def calc(g, alt=False, partial=False):
            if alt and not all(eligible(p) for p in g):
                return ""
            mode = "partial" if partial else "base"
            if not fy:
                return third(g, mode) or ""
            items = []
            for p in g:
                d = p["debt"]
                if alt and p["cik"] in DEBT:
                    orig, d = DEBT[p["cik"]]
                    assert orig == p["debt"]
                items.append({**p, "debt": d})
            return annual(items, mode)[0] or ""

        for r in read(D / "experiments.csv"):
            if (r["horizon"] == "annual") != fy or not r["expert"]:
                continue
            old = [data["2024", v] for v in [r["cik"], *r["peers"].split()]]
            new = [data["2024", v] for v in [r["cik"], *r["proposed"].split()]]
            assert calc(old) == r["reference"] and calc(new) == r["expert"]
            out.append(
                dict(
                    horizon=r["horizon"],
                    cik=r["cik"],
                    name=r["name"],
                    peers=r["peers"],
                    proposed=r["proposed"],
                    base=calc(old),
                    checked=calc(old, True),
                    expert=calc(new),
                    both=calc(new, True),
                    checked_partial=calc(old, True, True),
                    both_partial=calc(new, True, True),
                    actual=r["actual"],
                    unsupported=" ".join(sorted({p["cik"] for p in old + new if not eligible(p)})),
                )
            )
        for c in [*DEBT, "0001175454", "0001693256"]:
            r = j["2024", c]
            p = data["2024", c]
            recon.append(
                dict(
                    annual=int(fy),
                    cik=c,
                    name=p["name"],
                    url=r["url"],
                    source=r["sha256"],
                    issues=r["issues"],
                    matched=int(eligible(p)),
                    original_debt=p["debt"] if fy else "",
                    carrying_alternative=DEBT[c][1] if c in DEBT and fy else "",
                    original_sales=p["sales" if fy else "qs"],
                    prior=p["prior" if fy else "qp"],
                )
            )
    write(D / "expert_recheck.csv", out)
    write(D / "expert_bridges.csv", recon)
    for h in ["annual", "fourth", "q1", "q2"]:
        rows = [r for r in out if r["horizon"] == h and r["actual"] and r["both"] and r["checked"]]
        print(
            h,
            len(rows),
            [
                sum(r[x] == r["actual"] for r in rows)
                for x in ["base", "checked", "expert", "both", "checked_partial", "both_partial"]
            ],
        )


if __name__ == "__main__":
    run()
