"""Freeze 2022 historical diagnostics. Python standard library only."""
from pathlib import Path
from statistics import median
from fractions import Fraction as F
import csv

def load(file):
    with open(file) as src: return list(csv.DictReader(src))

def save(file,rows):
    with open(file,"w",newline="") as out:
        w=csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator="\n");w.writeheader()
        for r in rows:w.writerow({k:float(v) if isinstance(v,F) else v for k,v in r.items()})

def metrics(r):
    R1,R0=(int(r["R"+i]) for i in ('1','0'))
    assert R1>0 and R0>0
    return dict(sales_pct=100*(F(R1,R0)-1),**{t+"_pp":100*(F(int(r[t+'1']),R1)-F(int(r[t+'0']),R0)) for t in "GON"})

def mg(s):
    return {k:int(v) for k,v in s.items() if k[0] in "RGON" and k[1:] in ("0","1")}

def inputs():
    d={}
    for r in load("inputs.csv"):
        d.setdefault(r["issuer"],{})[r['window']]=r
    return d

def run():
    calls=[]; models=[]; quality=[]; past=[]
    for name,s in inputs().items():
        m={period:metrics(r) for period,r in s.items()}
        q=['Q1','Q2','Q3']
        delta={k:sum(int(s[p][k]) for p in q)-v for k,v in mg(s['9M']).items()}
        assert {k:v for k,v in delta.items() if v}==({'G1':216} if name=='KRNT' else {})
        m['median']={k:median(m[p][k] for p in q) for k in m['Q3']}
        m['flat']={k:F(0) for k in m['Q3']}
        for p,r in m.items():
            calls.append(dict(issuer=name,rule=p,**r,event=int(r['O_pp']<F(-1,2)),sales_down=int(r['sales_pct']<0),gross_down=int(r['G_pp']<0)))
            if p=='9M' and name=='KRNT':
                calls[-1]['G_pp']=None
                calls[-1]['gross_down']=None
        for p,flag in [('any_Q1_Q2',any(m[p]['O_pp']<F(-1,2) for p in q[:2])),
                       ('any_Q1_Q3',any(m[p]['O_pp']<F(-1,2) for p in q)),
                       ('lacks_resilience',not all(int(s[p]['O1'])>0 and m[p]['O_pp']>=0 and m[p]['sales_pct']>=0 for p in q))]:
            calls.append(dict(issuer=name,rule=p,event=int(flag)))
        a=s['FY21']
        for label,terms in [('O',('O',)),('cash',('CFO','capex'))]:
            l,h=[int(a[terms[0]+i])-(int(a[terms[1]+i]) if len(terms)>1 else 0) for i in ("0","1")]
            quality.append(dict(issuer=name,measure=label,FY20=l,FY21=h,one_year_failure=int(h<=0),two_year_failure=int(min(l,h)<=0)))
        for g in load("guidance.csv"):
            if g['issuer']!=name: continue
            l,h=int(g['lower']),int(g['upper']); point=F(l+h,2)
            if g['quarter']!='Q4':
                r=int(s[g['quarter']]['R1'])+int(g['actual_exclusion'] or 0)
                past.append(dict(issuer=name,quarter=g['quarter'],low=l,high=h,actual_on_basis=r,inside=int(l<=r<=h),mid_error=point-r))
                continue
            r=point-int(g['contra'])
            gross=F(int(s["Q3"]["G1"]),int(s["Q3"]["R1"]))
            overhead=int(s["Q3"]["G1"])-int(s["Q3"]["O1"])
            op=r*gross-overhead
            net=op+int(s["Q3"]["N1"])-int(s["Q3"]["O1"])
            f={k+j:v for k,amt in zip("RGON",[r,r*gross,op,net]) for j,v in [('0',int(s['9M'][k+'1'])+amt),('1',4*amt)]}
            rate=f["O0"]/f["R0"]-F(1,200)
            models.append(dict(issuer=name,q4=r,gross=gross,overhead=overhead,breakeven=overhead/gross,avoid=overhead/(gross-rate) if gross>rate else None,**f))
            d=metrics(f)
            calls.append(dict(issuer=name,rule='Q4_run',**d,event=int(d['O_pp']<F(-1,2)),sales_down=int(d['sales_pct']<0),gross_down=int(d['G_pp']<0)))
    rows=[]
    for label,unhedged in [('prior',F('5.7')),('high',F('19.5'))]:
        net=F('.8')*unhedged+F('.2')*12
        barrels=F(305000)/F('5.5')
        dx=(net-14)*barrels
        change=100*dx/8357847
        rows.append(dict(label=label,unhedged=unhedged,net=net,kbbl=barrels,change=dx,adjusted_op=501000+dx,pp=change))
        calls.append(dict(issuer='ORL',rule='spread_'+label,event=int(change<F(-1,2))))
    for name,r in [('predictions',calls),('scenarios',models),('quality',quality),('history',past),('spread',rows)]:save(name+'.csv',r)
if __name__=='__main__':run()
