"""Separate post-result challenges. Supply a folder of public originals for the optional source check."""
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from statistics import mean
import html
import re
import sys
from finance import equal, sign
from oracle import rows,index,optional,signals,prior,late,raw,own,HORIZONS

def originals(folder):
    filings={r["id"]:r for r in rows("originals")}
    ledgers={(r['source'],r['outcome']) for r in rows("ledger")}
    years=index("epd","year")
    patterns={
        "ETSY-source":["New Buyer GMS (8) %","534,395 $ 474,910"],
        "ETSY-outcome":["Goodwill impairment 1,045,022"],
        "FIRST-source":["expect to qualify for the advanced manufacturing production tax credit under Section 45X"],
        "FIRST-outcome":["decreased cost of sales by $659.7 million"],
        "RETRACTABLE-source":["absence of U.S. government orders","excess inventory"],
        "RETRACTABLE-outcome":["33,049,533","43,596,926"],
        "WESTLAKE-source":["Average sales prices for the third quarter of 2023 decreased by 20%","Sales volumes decreased slightly by 1%"],
        "WESTLAKE-outcome":["Average sales prices for the first quarter of 2024 decreased by 19%","Sales volumes increased by 8%"],
        "ASURE-source":["3,557","moratorium on processing of new ERTC claims"],
        "ASURE-outcome":["3,729","2,317"]}
    for code,ref in filings.items():
        assert re.fullmatch(r"(EPD20\d\d|[A-Z]+-(source|outcome))",code)
        if code.endswith("-source"):
            assert (ref["url"],filings[code.replace("-source","-outcome")]["url"]) in ledgers
        data=(folder / code).read_bytes()
        assert sha256(data).hexdigest()==ref['sha256']
        text=" ".join(html.unescape(re.sub('<[^>]+>'," ",data.decode(errors='replace'))).split())
        if code.startswith("EPD"):
            t=years[int(code[3:]),]
            cash=text.split("Growth capital projects (2) $ ")[1].split("Total $ ")
            for k in ("growth","sustaining","asset_acquisition_separate"):
                if t[k]: assert format(Decimal(t[k]),",") in cash[0][:160]
            assert cash[1].startswith(format(Decimal(t["capex"]),","))
            flat=text.lower().replace(',','')
            assert ("net income "+t["profit"]+" "+t["comparative"]) in flat
            assert ("provided by operating activities $ "+t["cfo"]) in flat
            assert ("sustaining capital expenditures (3) ("+t["dcf_sustaining"]) in flat
        for phrase in patterns.get(code,[]): assert phrase in text,(code,phrase)
    print(len(filings),"public document hashes and URLs, EPD tables and 5 paired examples")

def maintenance():
    annual=index("epd","year")
    observed=index("maintenance","origin","method")
    result=defaultdict(list)
    for (y,),r in sorted(annual.items()):
        value=lambda k:float(r[k]) if r[k] else 0.0
        assert abs(sum(value(k) for k in ("growth","sustaining","asset_acquisition_separate"))-value("capex"))<1e-7
        form=(late if y>=2020 else raw)[y,"0001061219","FY"]
        assert float(form["net"])/1e6==value("common_or_limited")!=value('profit')
        assert float(form["cfo"])/1e6==value("cfo")
        if y==2025:continue
        actual=float(annual[y+1,]["profit"])
        base=value("profit")
        realized=sign(actual-base)
        for method in ("repeat","sustaining","all"):
            t=observed[str(y),method]
            est=base if method=='repeat' else value("cfo")-value("sustaining" if method=="sustaining" else "capex")
            direction=sign(base-value('comparative')) if method=="repeat" else sign(est-base)
            assert t["filing"]==form["filed"] and t["source"]==form["url"]
            results=dict(base=base,estimate=est,actual=actual,abs_error=abs(est-actual),direction=direction,realized=realized,
                         matched=direction==realized,missed=direction>=0>realized,false=direction<0<=realized)
            for k,v in results.items():equal(v,t[k])
            result[method].append(results)
    for method,m in result.items():
        print(method,round(mean(x["abs_error"] for x in m),2),"USD million MAE",sum(x["matched"] for x in m),"directions")

def commercial():
    figures=index("../cycle-14/finance/commercial","source")
    sources=index("../cycle-14/finance/sources","source")
    ledger=index("commercial","source","target","method")
    def down(r):
        return int(r['op'])/int(r['sales'])+0.005<int(r['comp_op'])/int(r['comp_sales'])
    seen=set()
    for co in ("PG","KMB"):
        for y in range(2019,2026):
            a,b=co+str(y-1),co+str(y)
            latest=figures[a,]
            outcome=figures[b,]
            assert sources[a,]['filed']<sources[b,]['filed']
            for test in ("reported","organic","price","volume","guide"):
                r=ledger[a,b,test]
                seen.add((a,b,test))
                if test=='guide':
                    x=mean(float(latest['guide_'+k]) for k in ('low','high')) if latest['guide_low'] else None
                else:x=float(latest[test]) if latest[test] else None
                equal(x,r['value'])
                equal(x<0 if x is not None else None,r['warning'])
                equal(down(latest),r['repeat'])
                equal(down(outcome) if outcome['scope']==latest['scope'] else None,r['decline'])
    assert set(ledger)==seen
    print(len(seen),"single commercial readings across 14 issuer-years")

def downside():
    tests={(y,c):signals(y,c) for y,c in prior if y>=2020}
    ledger=index("ledger","h","year","cik")
    pool=defaultdict(list)
    for (h,y,c),r in ledger.items():
        lag,p,_=HORIZONS[h]
        adverse=optional(lambda:own(late[y+lag,c,p]))
        s=tests[y,c]
        if s['q3own'] is None: continue
        for k,v in {**s,"q3":r["q3"]=="down","v7":r["v7"]=="down"}.items():
            if v is not None and k!="q3own":
                pool[h,k].append((v,s['q3own'],adverse))
    details=index("downside","h","method","metric")
    for (h,method),obs in pool.items():
        for tag,adverse in (("miss",True),("false",False)):
            sub=[(v,b) for v,b,a in obs if a is adverse]
            dt=details[h,method,tag]
            errors=sum(v!=adverse for v,b in sub)
            ref=sum(b!=adverse for v,b in sub)
            for k,x in dict(eligible=len(obs),graded=sum(a is not None for v,b,a in obs),n=len(sub),
                            errors=errors,q3own=ref,delta=100*(errors-ref)/len(sub)).items():
                equal(x,dt[k])
    assert 2*len(pool)==len(details)
    for r in rows("finance/replay"):
        both=[t for (h,y,c),t in ledger.items() if h==r['h'] and t['actual'] and t['own']!='']
        equal(len(both),r["both_available"])
        equal(sum(v["own"]=='1' and v["actual"]!='down' for v in both),r["only_own_down"])
        equal(sum(v["own"]=='0' and v["actual"]=='down' for v in both),r["only_peer_down"])
    print(len(details),"own-margin error contrasts and four overlaps")

if __name__=="__main__":
    if len(sys.argv)==2: originals(Path(sys.argv[1]))
    maintenance()
    commercial()
    downside()
