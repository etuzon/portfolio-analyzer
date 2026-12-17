"""Grade the sealed diagnostic and trace financial results."""
from datetime import datetime
from pathlib import Path
from hashlib import sha256
from predict import inputs, load, save, metrics, F

def check():
    for manifest in ('protocol.sha256','freeze.sha256'):
        for line in Path(manifest).read_text().splitlines():
            digest,fn=line.split()
            assert digest==sha256(Path(fn).read_bytes()).hexdigest(),fn
    return True

def d(s):
    return datetime.strptime(s,"%d/%m/%Y").date()

def annuals(name):
    return {int(x["year"]):{k:int(x[k])*{"thousand":1,"million":1000}[x["unit"]] for k in ("R","G","O","N","CFO","capex")} for x in load("outcomes.csv") if x["issuer"]==name}

def run():
    assert check()
    grades=[];quality=[];errors=[];actuals=[];quarter_results=[];delta_errors=[];q4=[]
    for name,s in inputs().items():
        a=annuals(name)
        at=d('12/12/2022')
        yearly=next(d(x["date"]) for x in load('outcomes.csv') if x["issuer"]==name and x["year"]=="2023")
        assert all(d(row["date"])<at for row in s.values())
        q={x['period']:x for x in load("quarters.csv") if x["issuer"]==name}
        for field in "RGON":
            assert int(q["Q4_22"][field])+int(s["9M"][field+"1"])==a[2022][field]+(5426 if field=="G" and name=="NVMI" else 0)
            assert sum(int(q[p][field]) for p in ("Q1","Q2","Q3","Q4"))==a[2023][field],(name,field)
        for p in ("Q1","Q2","Q3","Q4"):
            amounts={k+i:r for k in "RON" for i,r in [('0',s[p][k+'1'] if p!='Q4' else q['Q4_22'][k]),('1',q[p][k])]}
            m=metrics({**amounts,"G0":0,"G1":0})
            quarter_results.append(dict(issuer=name,quarter=p,date=q[p]["date"],days=(d(q[p]['date'])-at).days,source=q[p]['source'],**amounts,change_pp=m['O_pp'],event=int(m['O_pp']<F(-1,2))))
        for yr in (2023,2024):
            e,f=a[yr-1],a[yr]
            m=metrics({k+i:v for k in "RGON" for i,v in [('0',e[k]),('1',f[k])]})
            event=200*(f['O']*e['R']-e['O']*f['R']) < -e['R']*f['R']
            assert event==(m['O_pp']<F(-1,2))
            gp_sales=F((f['R']-e['R'])*e['G'],e['R'])
            other=f['O']-f['G']-(e['O']-e['G'])
            rate=f['G']-e['G']-gp_sales
            assert gp_sales+other+rate==f['O']-e['O']
            actuals.append(dict(issuer=name,year=yr,**m,event=int(event),severe=int(event and e['O']>0>f['O']),op_down=int(f['O']<e['O']),net_down=int(f['N']<e['N']),cfo_fall5=int(20*(e['CFO']-f['CFO'])>=e['R']),gross_sales=gp_sales,gross_rate=rate,overhead_effect=other,delta_O=f['O']-e['O'],profit_shortfall=(F(e['O'],e['R'])-F(1,200))*f['R']-f['O']))
            if yr!=2023: continue
            for c in load("predictions.csv"):
                if c["issuer"]!=name: continue
                for label in ['event','sales_down','gross_down']:
                    if not c[label]:continue
                    hit=int(c[label])
                    grades.append(dict(issuer=name,rule=c["rule"],signal=label,flag=hit,event=int(event),outcome=('TP' if hit else 'FN') if event else ('FP' if hit else 'TN'),days_to_report=(yearly-at).days))
                for label,actual in m.items():
                    if not c[label]:continue
                    est=F(c[label])
                    errors.append(dict(issuer=name,metric=label,method=c['rule'],projection=est,actual=actual,error=est-actual,abs_error=abs(est-actual)))
        for k in load('quality.csv'):
            if k['issuer']!=name:continue
            v=[a[y]['O'] if k['measure']=='O' else a[y]['CFO']-a[y]['capex'] for y in (2023,2024)]
            fail=int(min(v)<=0)
            quality.append(dict(**k,FY23=v[0],FY24=v[1],failed=fail,one_year_correct=int(fail==int(k['one_year_failure'])),two_year_correct=int(fail==int(k['two_year_failure']))))
        for row in load('scenarios.csv'):
            if row['issuer']!=name:continue
            g=next(t for t in load('guidance.csv') if t['issuer']==name and t['quarter']=='Q4')
            basis=int(q['Q4_22']['R'])+(4300 if name=='KRNT' else 0)
            q4.append(dict(issuer=name,initial_low=g['lower'],initial_high=g['upper'],actual_on_basis=basis,in_range=int(int(g['lower'])<=basis<=int(g['upper'])) if name!='CAMT' else None,estimated_reported=row['q4'],reported=q['Q4_22']['R'],error=F(row['q4'])-int(q['Q4_22']['R'])))
            for k in 'RON':
                delta=a[2023][k]-a[2022][k]; est=F(row[k+'1'])-F(row[k+'0'])
                delta_errors.append(dict(issuer=name,field=k,projected_22=row[k+"0"],projected_23=row[k+"1"],actual_22=a[2022][k],actual_23=a[2023][k],error_23=F(row[k+'1'])-a[2023][k],est_delta=est,delta=delta,delta_error=est-delta,no_change_error=-delta))
    for file,rows in [('grades',grades),('results',actuals),('track',quarter_results),('growth_errors',errors),('bridge_errors',delta_errors),('q4',q4),('quality_grades',quality)]:save(file+'.csv',rows)
if __name__=='__main__':run()
