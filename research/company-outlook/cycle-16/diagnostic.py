"""Exploratory post-result tests of the operating question and spending definitions."""
from model import *
from study import linked,paired
from statistics import mean
from common import HERE
from pathlib import Path
import sys,hashlib,html,re

def verify_originals(folder):
    # Optional verification of the researcher's downloads, kept outside the repo.
    for r in read("originals.csv"):
        raw=(Path(folder)/r["id"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r["sha256"]
        if not r["id"].startswith("EPD"):continue
        idx=int(r["id"][3:])-2018
        t=read("epd.csv")[idx]
        plain=' '.join(html.unescape(re.sub(r'<[^>]+>'," ",raw.decode("utf-8","replace"))).split())
        def fmt(k):return format(D(t[k]),",")
        for pat in (r"Growth capital projects \(2\) \$ "+fmt("growth")+r".{0,50}Sustaining capital projects \(3\) "+fmt("sustaining")+r".{0,80}Total \$ "+fmt("capex"),
            r"Net income "+fmt("profit")+" "+fmt("comparative")+r".{0,30}Net income attributable to noncontrolling",
            r"Net cash flows? provided by operating activities \$ "+fmt("cfo"),
            r"Sustaining capital expenditures \(3\) \("+fmt("dcf_sustaining")):
            assert re.search(pat,plain,re.I),(idx,pat)
def epd():
    b=book("inputs.csv")|book("later.csv")
    rows=read("epd.csv")
    out=[]
    for i,r in enumerate(rows):
        y=int(r["year"])
        f=b["0001061219","FY",y]
        num=lambda k:D(r[k])
        assert num("growth")+num("sustaining")+(num("asset_acquisition_separate") if y==2025 else 0)==num("capex")
        assert D(f["cfo"])==num("cfo")*1000000 and D(f["net"])==num("common_or_limited")*1000000
        assert not f["ppe"] or D(f["ppe"])==num("capex")*1000000
        if y==2025:break
        target=D(rows[i+1]["profit"])
        p=num("profit")
        for m,x in [("repeat",p),("sustaining",num("cfo")-num("sustaining")),("all",num("cfo")-num("capex"))]:
            delta=(p-num("comparative")) if m=="repeat" else x-p
            actual=target-p
            def sign(t):return (t>0)-(t<0)
            out.append(dict(origin=y,filing=f["filed"],method=m,base=p,estimate=x,actual=target,
                abs_error=abs(x-target),direction=sign(delta),realized=sign(actual),
                matched=int(sign(delta)==sign(actual)),missed=int(delta>=0 and actual<0),
                false=int(delta<0 and actual>=0),source=f["url"],result=b["0001061219","FY",y+1]["url"]))
    save("maintenance.csv",out)
    for m in ("repeat","sustaining","all"):
        z=[r for r in out if r["method"]==m]
        print("EPD",m,round(mean(r["abs_error"] for r in z),2),[sum(r[k] for r in z) for k in ("matched","missed","false")])
def commerce():
    b={r["source"]:r for r in read("../cycle-14/finance/commercial.csv")}
    changes=[]
    def down(t):
        return int(side(100*(D(t["op"])/D(t["sales"])-D(t["comp_op"])/D(t["comp_sales"])),D("0.5"))<0)
    for c in ("PG","KMB"):
        for y in range(2019,2026):
            r=b[c+str(y-1)]
            s=b[c+str(y)]
            for k in ("reported","organic","price","volume","guide"):
                v=(D(r["guide_high"])+D(r["guide_low"]))/2 if k=="guide" and r["guide_low"] and r["guide_high"] else (D(r[k]) if k!="guide" and r[k] else None)
                a=down(s) if s["scope"]=="full" else None
                changes.append(dict(issuer=c,source=r["source"],target=s["source"],year=y,
                    method=k,value=v,warning=int(v<0) if v is not None else "",repeat=down(r),decline=a))
    save("commercial.csv",changes)
    for k in ("reported","organic","price","volume","guide"):
        b=[t for t in changes if t["method"]==k and t["decline"] is not None and t["value"] is not None]
        print(k,len(b),sum(t['decline'] for t in b),[(sum(t[m]==0 and t["decline"] for t in b),sum(t[m]==1 and not t["decline"] for t in b)) for m in ("warning","repeat")])
def downside():
    grades=read(OUT/"ledger.csv")
    s={(r["year"],r["cik"]):r for r in read(OUT/"signals.csv")}
    out=[]
    for h in H:
        rows=[r for r in grades if r["h"]==h]
        for t in rows:
            t["base"]=s[t["year"],t["cik"]]["q3own"]
        for m in ("v7","q3",*FLAGS):
            valid=[]
            for t in rows:
                value=str(int(t[m]=="down")) if m in ("v7","q3") else s[t["year"],t["cik"]][m]
                if not t["base"] or value=="":continue
                valid.append(dict(t,actual=t["own"],test=value))
            for a in ("1","0"):
                # Credit 1 means correct. Invert to obtain model minus reference error.
                g=[v for v in valid if v["own"]==a]
                if not g:continue
                ci=paired(g,("year","linked","cross"),["base","test"])[0]
                errors=lambda k:sum(t[k]!=a for t in g)
                out.append(dict(h=h,method=m,metric="miss" if a=="1" else "false",eligible=len(valid),
                   graded=sum(bool(v["own"]) for v in valid),n=len(g),errors=errors("test"),
                   q3own=errors("base"),delta=100*(errors("test")-errors("base"))/len(g),**ci))
    save("downside.csv",out)
if __name__=="__main__":
    check("diagnostics.sha256")
    if len(sys.argv)>1:verify_originals(sys.argv[1])
    epd()
    commerce()
    downside()
