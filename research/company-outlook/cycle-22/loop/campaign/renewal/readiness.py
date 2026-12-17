"""Coverage and incumbent headroom only. No challenger errors or fitted choices."""
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit import rows


def quality():
    us = rows()
    eligible = [r for r in us if int(r["year"]) <= 2023 and
                r["id"] not in {"0000916076", "0001396009"}]
    common = [r for r in eligible if r["op_last"] and r["op_check"]]
    matched = [r for r in common if r["op_failure"]]
    for r in matched:
        assert int(r["op_last"]) == (int(r["fy_op"]) <= 0)
        assert int(r["op_check"]) == (min(int(r["fy_op"]), int(r["m9_op"])) <= 0)
        if r["second_op"] and r["op"]:
            assert int(r["op_failure"]) == (min(int(r["op"]), int(r["second_op"])) <= 0)
    print("US 2020–23 excluding both former issuers at every origin. Attempts, both screens, stored two-year labels",
          len(eligible), len(common), len(matched))
    print("With both raw future amounts in this ledger",sum(bool(r["second_op"] and r["op"]) for r in matched))
    print("Matched issuers, sectors, groups, origins", *(len({r[k] for r in matched}) for k in ("id","sector","group","year")))
    for k in ("op_last", "op_check"):
        print(k, "TP FP FN TN", *(sum(r[k]+r["op_failure"]==v for r in matched) for v in ("11","10","01","00")))
    print("No ledger columns for constant-mix realized price and unit costs, maintenance/expansion split or opening operating capital bridge. Zero complete challenger inputs from ledger alone.")
    docs = sorted((r for r in eligible if r["sector"]=="2621" and r["year"]=="2020"),key=lambda r:r["id"])
    print("Document checks only. First and last by CIK of", len(docs), "paper issuers (SIC 2621) at earliest origin, physical output and input costs economically relevant.")
    for r in [docs[0],docs[-1]]:
        print(*(r[k] for k in "name id annual_date annual_url q3_date q3_url".split()))


def sensitivity():
    from sensitivity import collect
    from statistics import mean, median
    pairs, exclusions = collect(rows())
    print("US 2020–24, attempts 781, matched",len(pairs),"excluded",dict(exclusions))
    for k in ("id","year","group","sector"):
        c = Counter(r[k] for r,_,_ in pairs)
        print(k,len(c),"max repeats",max(c.values()),dict(sorted(c.items())) if k=="year" else "")
    print("Flat mean and median absolute errors",mean(abs(y) for _,_,y in pairs),median(abs(y) for _,_,y in pairs))
    print("No measured capacity utilization or fixed/variable split in ledger. Gross sensitivity only.")


if __name__=="__main__":
    {"29":quality, "30":sensitivity}[sys.argv[1]]()
