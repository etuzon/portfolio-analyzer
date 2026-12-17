"""Independent release arithmetic, scope screens and case checks from the public research extracts."""
from datetime import datetime
from statistics import mean,median
from oracle import rows,index,classify,late

def sign(x):
    return int(x>0)-int(x<0)

def amount(r):
    return int(r["usd_thousands"])/1000

def guide(r):
    if r['low_millions']:
        return (float(r["low_millions"])+float(r["high_millions"]))/2

def equal(a,b):
    assert (a is None and not b) or (a is not None and b!='' and abs(float(a)-float(b))<0.00000051), (a,b)

def date(r):
    return datetime.strptime(r['release'],'%d/%m/%Y')

def guidance():
    annual={r['code']:r for r in rows('finance/annual')}
    sources={r['source']:r['link'] for r in rows('finance/sources')}
    attempts=index("finance/cases","company","year")
    allcases={}
    for name in ("g","o"):
        for year in range(2017,2025):
            key=name,year
            t=attempts[key]
            a,b,c=[annual[name+str(y)[-2:]] for y in (year-2,year-1,year)]
            assert all(sources[i["code"]].startswith('https://') for i in (a,b,c))
            assert date(a)<date(b)<date(c) and date(b).year==year
            assert t["cut"]==b["release"] and t["actual_release"]==c["release"]
            initial=amount(b)
            actual=amount(c)
            # Repeat last growth as the ratio of annual originals. Withhold recasts.
            mid=guide(b)
            corrected=(mid+initial*(initial-guide(a))/amount(a)
                       if mid and guide(a) else None)
            predictions=dict(level=initial,compound=initial**2/amount(a),
                             midpoint=mid,adjusted=corrected)
            ok_level=c["comparative"]==b["usd_thousands"]
            ok_compound=ok_level and b["comparative"]==a["usd_thousands"]
            ok_midpoint=ok_level and mid is not None and "US Geothermal" not in b["condition"]
            ok_adj=ok_midpoint and ok_compound and corrected is not None and "US Geothermal" not in a["condition"]
            check=dict(level=ok_level,compound=ok_compound,midpoint=ok_midpoint,adjusted=ok_adj)
            equal(initial,t["base"])
            equal(actual,t["actual"])
            for k,v in predictions.items():
                equal(v,t[k])
                equal(v-actual if v is not None else None,t[k+"_error"])
                equal(check[k],t[k+"_ok"])
            inside=mid is not None and float(b["low_millions"])<=actual<=float(b["high_millions"])
            equal(inside if mid is not None else None,t["inside"])
            allcases[key]=(predictions,check,initial,actual,inside)
    checks=0
    for record in rows("finance/comparisons"):
        section,company,method=[record[x] for x in ("panel","company","model")]
        ok=lambda c: (all(c[1][k] for k in ["level","compound"]) if section=="control" else
            all(c[1][k] for k in ["level","compound","midpoint"]) if section=="guidance" else
            all(c[1].values()) if section=="history" else
            c[0]["midpoint"] is not None if section=="release_only" else c[0]["adjusted"] is not None)
        p=[v for (name,_),v in allcases.items() if company in ("all",name) and ok(v)]
        errors=[abs(f[method]-x)/b*100 for f,_,b,x,_ in p]
        signs=[(sign(f[method]-b),sign(x-b)) for f,_,b,x,_ in p]
        results=dict(n=len(p),average_error_pct_base=mean(errors),median_error_pct_base=median(errors),
                     direction_hits=sum(a==b for a,b in signs),declines=sum(b<0 for a,b in signs),
                     misses=sum(b<0 and a>=0 for a,b in signs),false=sum(a<0 and b>=0 for a,b in signs),
                     opposite=sum(a*b<0 for a,b in signs))
        if company!="all":
            results["mean_dollar_abs_error_m"]=mean(abs(f[method]-x) for f,_,_,x,_ in p)
        if method=="midpoint": results['in_range']=sum(v[-1] for v in p)
        for k,v in results.items(): equal(v,record[k])
        checks+=1
    available=0
    for r in rows("finance/backlog"):
        a,b,c=[annual[r[k]] for k in ("prior","origin","outcome")]
        x,y,z=[float(t["product_thousands"]) for t in (a,b,c)]
        for k,v in dict(last=sign(y-x),realized=sign(z-y),base=y/1000,sales=z/1000).items():
            equal(v,r[k])
        if a["backlog_m"] and b["backlog_m"]:
            available+=1
            movement=sign(float(b["backlog_m"])-float(a["backlog_m"]))
            equal(movement,r["naive"])
            assert movement==sign(y-x)
        assert r['comparable']=='0' and not (a['backlog_ytd'] and b['backlog_ytd'])
    assert available==5
    print(len(allcases),"release pairs,",checks,"comparison rows, 8 product backlog attempts")

def cases():
    ledger=index('ledger','h','year','cik')
    for ex in rows("finance/counterexamples"):
        test=next(r for (h,y,c),r in ledger.items() if y==int(ex["year"]) and h=="future" and r['name']==ex['name'])
        source=late[int(ex["year"])+1,test["cik"],"FY"]
        adjusted=100*(float(source['net'])+float(ex["isolated_item_usd_m"])*1e6)/float(source["sales"])
        equal(adjusted,ex["adjusted_margin"])
        gap=adjusted-float(ex["peer_margin"])
        equal(gap,ex["adjusted_margin_gap"])
        assert classify(float(test['g']),gap)==ex['sensitivity_only']
        assert test['actual']==ex['actual']
    assert round((5170/(4074+793)-1)*100,1)==6.2
    assert round((5170/4074-1)*100,1)==26.9
    assert 18001-14983==3018<3245 and 37611-53633==-16022
    print('Two item sensitivities and arithmetic of the Israeli examples checked')

if __name__=="__main__":
    guidance()
    cases()
