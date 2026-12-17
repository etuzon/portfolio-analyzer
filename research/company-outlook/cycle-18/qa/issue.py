"""Read only predecision records. Print frozen warning ledger to stdout."""
import csv
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
METHODS = "firm reported mw q3 m9 fy old_fy trailing always never".split()

def rows(file):
    with (HERE / file).open(newline='') as fh:
        return list(csv.DictReader(fh))

def day(value):
    return datetime.strptime(value, "%d/%m/%Y").date()

def change(nums):
    s, t, p, q = nums
    assert s > 0 and t > 0 and all(n.is_finite() for n in nums)
    return (p/s-q/t)*100

def flag(value):
    return int(value < D('-0.5000000001'))

def issue():
    docs={d["id"]:d for d in rows("input_sources.csv")}
    for s in rows("sample.csv"):
        ident=s["id"]
        valid=int(s["use"])
        values={}
        for d in s["sources"].split():
            if valid:
                assert day(docs[d]["document_date"]) <= day(s["cutoff"])
        for rec in rows("amounts.csv"):
            if rec["id"] != ident:
                continue
            assert valid and set(rec["source"].split()) <= set(s["sources"].split())
            nums=tuple(D(rec[f]) for f in ("current","prior","profit_current","profit_prior") if rec[f])
            assert rec["kind"] not in values
            values[rec["kind"]] = nums
        if {"fy","old_fy","old_m9","m9"} <= values.keys() and values["fy"] == values["old_fy"]:
            f,g,o,p = values["fy"]
            s0,s1,x0,x1 = values["m9"]
            s2,s3,x2,x3 = values["old_m9"]
            assert (s1,x1)==(s2,x2)
            values["trailing"] = (f-s1+s0,g-s3+s2,o-x1+x0,p-x3+x2)
        out=dict(id=ident)
        for k in METHODS:
            result = None
            if k in values:
                nums=values[k]
                if k in ("reported","firm","mw"):
                    assert len(nums)==2 and all(v.is_finite() and v>=0 for v in nums)
                    result=int(nums[0] < nums[1])
                else:
                    spread=change(nums)
                    result=flag(spread)
                    out[k+"_pp"]=round(spread,6)
            elif valid and k in ("always","never"):
                result=int(k=="always")
            out[k]=result
        yield out

if __name__=="__main__":
    assert flag(change((D(1000),D(1000),D(95),D(100))))==0
    assert flag(change((D(1000),D(1000),D(94),D(100))))==1
    writer=csv.DictWriter(sys.stdout, ["id",*METHODS,*(k+"_pp" for k in METHODS[3:8])],lineterminator="\n")
    writer.writeheader()
    writer.writerows(issue())
