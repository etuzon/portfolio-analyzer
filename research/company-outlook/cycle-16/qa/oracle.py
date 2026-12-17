"""Independent batch acceptance from the exposed raw evidence. No imports from the study."""
import csv
import itertools
import math
import statistics as stats
from pathlib import Path
from collections import Counter,defaultdict
from datetime import datetime

BASE = Path(__file__).resolve().parents[1]
HORIZONS = dict(q1=(1,"Q1",2025),current=(0,"FY",2025),future=(1,"FY",2024),long=(2,"FY",2023))
DIRECTIONS = ('down','flat','up')
OLD = dict(negative="down",neutral="flat",positive="up")
EPS = 1e-10
errors = Counter()
examples = {}

def rows(file):
    with (BASE / (file+".csv")).open() as fp:
        yield from csv.DictReader(fp)

def index(file, *keys):
    d={}
    for row in rows(file):
        key = tuple(int(row[k]) if k=="year" else row[k] for k in keys)
        assert key not in d
        d[key] = row
    return d

def check(label, expected, actual, uid):
    if isinstance(expected,float):
        ok = actual not in ('',None) and math.isclose(expected,float(actual),abs_tol=1e-8,rel_tol=1e-10)
    else:
        ok = expected==actual
    if not ok:
        errors[label]+=1
        examples.setdefault(label,(uid,expected,actual))

prior=index("../cycle-14/roster","year","cik")
ctl={(int(i["year"]),i["cik"]):i for i in rows("../cycle-7/predictions")
     if (int(i["year"]),i["cik"]) in prior}
assert set(prior)==set(ctl)
raw=index("inputs","year","cik","period")
early=index("early","year","cik","period")
late=index("later","year","cik","period")
flags=defaultdict(set)
for e in rows("events"):
    if e["complete"]=="1": flags[int(e["year"]),e["cik"]].update(e["items"].split())
rates={}
for f in rows("../cycle-7/conditions"):
    y=int(f["year"])
    assert datetime.strptime(f["decision"],"%d/%m/%Y") <= datetime(y,12,12)
    rates[y]=float(f["fed_target_upper_pct"])

def group(y,c):
    return [c]+prior[y,c]['peers'].split()

def amount(r,k):
    x=float(r[k])
    if k.endswith("sales") and not x>0:
        raise ValueError
    return x

def ratio(r,field,p=''):
    return amount(r,p+field)/amount(r,p+'sales')

def compare(table):
    g,m=zip(*table)
    return 100*(g[0]-stats.median(g[1:])),100*(m[0]-stats.median(m[1:]))

def band(g,m):
    return tuple(int(x>t+EPS)-int(x< -t-EPS) for x,t in ((g,1),(m,.5)))

def classify(g,m):
    a,b=band(g,m)
    return DIRECTIONS[1+a] if a==b else 'flat'

def need(pred):
    if not pred:
        raise ValueError

def basis(*cols):
    need(set.intersection(*(set(r[p+"tags"].split()) for r,p in cols)))

def target(r):
    basis((r,''),(r,'prev_'))
    return amount(r,'sales')/amount(r,'prev_sales')-1,ratio(r,'net')

def own(r):
    basis((r,''),(r,'prev_'))
    return ratio(r,'op')-ratio(r,'op','prev_') < -.005-1e-12

def optional(fn):
    try:
        return fn()
    except (KeyError,ValueError,ZeroDivisionError):
        return None

def observed(h,y,c,table):
    lag,period,_=HORIZONS[h]
    def measure():
        return compare([target(table[y+lag,i,period]) for i in group(y,c)])
    return optional(measure)

def lift(r,p=''):
    return amount(r,p+'sales'),amount(r,p+'net')

def origin(y,c,p,n=0):
    r=raw[y-n,c,p]
    assert r['cut'] <= f'{y}-12-12' and (r['problem'] or r['filed'] <= r['cut'])
    return r

def projection(h,y,c):
    s=origin(y,c,'Q3')
    g=amount(s,'sales')/amount(s,'prev_sales')-1
    d=ratio(s,'net')-ratio(s,'net','prev_')
    if h=='q1':
        f=origin(y,c,'Q1')
        basis((s,''),(s,'prev_'),(f,''))
        return g,ratio(f,'net')+d
    mid=origin(y,c,'Q3',1)
    basis((s,'ytd_'),(s,'prev_ytd_'),(mid,'ytd_'))
    need(lift(s,'prev_ytd_')==lift(mid,'ytd_'))
    revenue,net=lift(s,'ytd_')
    x,w=lift(mid,'ytd_')
    if h=='long':
        u,v=lift(mid,'prev_ytd_')
        basis((mid,'ytd_'),(mid,'prev_ytd_'))
        return math.sqrt(revenue/u)-1,stats.median([net/revenue,w/x,v/u])
    a=origin(y,c,'FY',1)
    basis((a,''),(s,'ytd_'),(mid,'ytd_'))
    last,profit=lift(a)
    need(last>x)
    if h=='future':
        old=origin(y,c,'FY',2)
        basis((a,'prev_'),(old,''),(mid,'prev_ytd_'))
        basis((a,''),(old,''),(mid,'prev_ytd_'),(mid,'ytd_'),(s,'ytd_'))
        need(lift(old)==lift(a,'prev_'))
        base,_=lift(a,'prev_')
        u,_=lift(mid,'prev_ytd_')
        basis((mid,'ytd_'),(mid,'prev_ytd_'))
        need(base>u)
        return (last-x+revenue)/(base-u+x)-1,(profit-w+net)/(last-x+revenue)
    basis((s,''),(s,'prev_'))
    basis((a,''),(s,''),(s,'ytd_'),(mid,'ytd_'))
    q4=(last-x)*(1+g)
    margin=(profit-w)/(last-x)+d
    return (g,margin) if h=='q4' else ((revenue+q4)/last-1,(net+q4*margin)/(revenue+q4))

def signals(y,c):
    s=origin(y,c,'Q3')
    t=origin(y,c,'Q3',1)
    a=origin(y,c,'FY',1)
    old=origin(y,c,'FY',2)
    events=flags[y,c]
    def inv(row,pre=''):
        k=sum(sign*amount(row,pre+key) for key,sign in [('assets',1),('funds',-1),('due',-1),('debt',1)])
        need(k>0)
        return k
    def cap_return(row):
        return 2*amount(row,'op')/(inv(row)+inv(row,'prev_'))
    def returns():
        need(inv(a,'prev_')==inv(old) and amount(a,'prev_op')==amount(old,'op'))
        return cap_return(a)<cap_return(old)
    def compare_history():
        basis((a,''),(old,''),(s,''))
        return ratio(s,'net')<min(ratio(a,'net'),ratio(old,'net'))
    def margin(r,field):
        basis((r,''),(r,'prev_'))
        return ratio(r,field)-ratio(r,field,'prev_')
    def intensity(field):
        need(min(amount(t,field),amount(s,field))>=0)
        basis((s,''),(s,'prev_'),(t,''))
        need(amount(t,'sales')==amount(s,'prev_sales'))
        return ratio(s,field)-ratio(t,field)
    def peer_growth():
        return stats.median(target(origin(y,i,"Q3"))[0] for i in group(y,c)[1:])
    tests = dict(q3own=lambda:own(s),
        sustainable=compare_history,
        owner=lambda:amount(a,'cfo')-abs(amount(a,'ppe'))<amount(a,'net'),
        pricing=lambda:margin(s,'gross')<0,
        execution=lambda: max(margin(a,'op'),margin(s,'op'))<0,
        efficiency=lambda:margin(s,'sga')>0,
        acquisition=lambda:"2.01" in events,
        demand=lambda:amount(s,'sales')<amount(s,'prev_sales'),
        inventory=lambda:intensity("inventory")>0,orders=lambda:intensity("orders")<0,
        liquidity=lambda:amount(s,'liquid')<amount(s,'due'),
        leverage=lambda:amount(s,'debt')>amount(s,'funds'),
        capital=returns, peers=lambda:peer_growth()<0,
        macro=lambda:rates[y]>rates[y-1],event=lambda:bool(events&{'1.03','2.04','4.02'}))
    return {k:optional(f) for k,f in tests.items()}

def encode(b):
    return "" if b is None else str(int(b))

def classifier():
    lookup={}
    counts=defaultdict(Counter)
    for y,c in prior:
        if 2012<=y<=2017:
            i=ctl[y,c]
            cell=band(float(i['third_growth']),float(i['third_margin']))
            for h in HORIZONS:
                pair=observed(h,y,c,early)
                if pair is not None:
                    counts[h,*cell][classify(*pair)]+=1
    for r in rows("modes"):
        k=(r["h"],int(r["g"]),int(r["m"]))
        ct=counts[k]
        check("mode counts",[ct[d] for d in DIRECTIONS],[int(r[d]) for d in DIRECTIONS],k)
        label=""
        if ct.total()>=30 and list(ct.values()).count(max(ct.values()))==1:
            label=max(ct,key=ct.get)
            lookup[k]=label
        check("mode rule",label,r['mode'],k)
    return lookup

def inspect():
    lookup=classifier()
    signals_saved=index('signals','year','cik')
    calls=index('calls','h','year','cik')
    ledger=index('ledger','h','year','cik')
    implied=index('implied','h','year','cik')
    old=index('../cycle-14/peer','horizon','year','cik')
    fourth=index('../cycle-7/final-grades','year','cik')
    covered=set()
    seen=set()
    selected=set()
    for y,c in sorted(prior):
        if y<2020: continue
        a=ctl[y,c]
        assert all(prior[y,c][k]==a[k] for k in prior[y,c])
        members=group(y,c)
        assert len(set(members))==len(members)>2
        if not set(members)&seen:
            seen.update(members)
            selected.add((y,c))
        signals_now=signals(y,c)
        for k,b in signals_now.items():
            check("signal "+k,encode(b),signals_saved[y,c][k],(y,c))
        g,m=float(a["third_growth"]),float(a["third_margin"])
        ng,nm=float(a["nine_growth"]),float(a["nine_margin"])
        for prefix,expected in (("",(g,m)),("ytd_",(ng,nm))):
            table=[]
            for i,acc in zip(members,a['interim_accessions'].split(),strict=True):
                form=origin(y,i,"Q3")
                assert form["acc"]==acc
                basis((form,prefix),(form,"prev_"+prefix))
                table.append((amount(form,prefix+"sales")/amount(form,"prev_"+prefix+"sales")-1,
                              ratio(form,"net",prefix)))
            for v,w in zip(compare(table),expected):
                check("raw control "+prefix,v,w,(y,c))
        for h,(_,_,year_max) in HORIZONS.items():
            if y>year_max: continue
            uid=(h,y,c)
            row=ledger[uid]
            assert all(v==row[k] for k,v in calls[uid].items())
            assert row["peers"]==a["peers"]
            check("disjoint",encode((y,c) in selected),row["disjoint"],uid)
            expected=dict(q3=classify(g,m),nine=classify(ng,nm),v6=OLD[a["v6"]],
                          persistence=OLD[a["persistence"]],neutral="flat",
                          mode=lookup.get((h,*band(g,m)),classify(g,m)))
            for k,v in expected.items(): check(k,v,row[k],uid)
            b=observed(h,y,c,late)
            observed_dir=classify(*b) if b else ''
            check("raw actual "+h,observed_dir,row['actual'],uid)
            if h!="long":
                prev=old["year" if h=='current' else h,y,c]
                assert prev['actual']==row['actual']
            if b:
                check("actual g",b[0],row["g"],uid)
                check("actual m",b[1],row["m"],uid)
            lag,p,_=HORIZONS[h]
            own_drop=optional(lambda:own(late[y+lag,c,p]))
            check("own",encode(own_drop),row["own"],uid)
            calc=optional(lambda:compare([projection(h,y,i) for i in members]))
            check("fallback "+h,encode(calc is None),row['fallback'],uid)
            base=(ng,nm) if h=='current' else (g,m)
            if calc is not None and row['fallback']=='0':
                check("predG "+h,calc[0],row['predG'],uid)
                check("predM "+h,calc[1],row['predM'],uid)
            pg,pm=calc or base
            for k,val in dict(v7=classify(pg,pm),gOnly=classify(pg,base[1]),mOnly=classify(base[0],pm)).items():
                check(k+" "+h,val,row[k],uid)
            if h=='current' and row['fallback']=='0':
                d=implied["q4",y,c]
                q=optional(lambda:compare([projection('q4',y,i) for i in members]))
                if q: check("q4",classify(*q),d["v7"],uid)
                check("q4 observed",OLD.get(fourth[y,c]['fourth'],''),d["actual"],uid)
            covered.add(uid)
    assert set(ledger)==covered
    print(len(covered),'main attempts,',len(selected),'disjoint groups,',len(implied),'Q4 diagnostics')
    return ledger,implied

def finish():
    if errors:
        print("Deviations", dict(errors))
        for label,ex in examples.items(): print(label,ex)
        raise AssertionError("Unresolved QA deviations")

if __name__=="__main__":
    inspect()
    finish()
