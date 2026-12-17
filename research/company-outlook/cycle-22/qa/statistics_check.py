"""Independent support sets, sign, numerical errors, timing and crossed confidence checks."""
from outcomes import *
from statistics import mean
import numpy as np

def have(x):
    return x not in ('',None)
def pct(x,n):
    return 100*x/n if n else None

def wilson(x,n):
    if not n:return
    z=1.959963984540054
    return 100*(2*x+z*z-z*math.sqrt(z*z+4*x*(1-x/n)))/(2*(n+z*z))
def sign(x):
    return int(x>0)-int(x<0)
def midpoint(v):
    return median(v) if v else None
def check(x,expected,where):
    for field,val in expected.items():
        if field in x and not equal(val,x[field]):
            raise AssertionError((where,field,val,x[field]))

def assess(allrows,m,k,t='actual'):
    issued=[r for r in allrows if have(r.get(m))]
    shared=[r for r in issued if have(r.get(k))]
    known=[r for r in shared if have(r.get(t))]
    confusion=Counter((int(r[m]),int(r[t])) for r in known)
    a,b,c,d=(confusion[ix] for ix in ((1,1),(1,0),(0,1),(0,0)))
    n=len(known)
    switches=Counter((int(r[m])-int(r[k]),int(r[t])) for r in known)
    ref_tp=a+switches[-1,1]-switches[1,1]
    ref_fp=b+switches[-1,0]-switches[1,0]
    nref=ref_tp+b+d-ref_fp
    unknown=sum(not have(r[t]) and int(r[m])!=int(r[k]) for r in shared)
    report=dict(attempts=len(allrows),issued=len(issued),paired=len(shared),unresolved=len(shared)-n,n=n,
                issuers=len({r['id'] for r in known}),groups=len({r['group'] for r in known}),years=len({r['year'] for r in known}),
                correct=a+d,tp=a,tn=d,fp=b,fn=c,accuracy=pct(a+d,n),wilson=wilson(a+d,n),recall=pct(a,a+c),precision=pct(a,a+b),
                fpr=pct(b,b+d),specificity=pct(d,b+d),balanced=50*(a/(a+c)+d/(b+d)) if a+c and b+d else None,
                gained=switches[1,1],lost=switches[-1,1],added=switches[1,0],removed=switches[-1,0],unknown_switches=unknown,
                ref_tp=ref_tp,ref_fp=ref_fp,ref_correct=nref,delta=pct(a+d-nref,n),
                worst=pct(a+d-nref-unknown,len(shared)),best=pct(a+d-nref+unknown,len(shared)),
                reviews=a+b,all_reviews=sum(int(r[m]) for r in issued),n_events=a+c,n_neg=b+d,issuance=pct(len(issued),len(allrows)),coverage=pct(n,len(allrows)))
    if t=='actual':
        severe=[r for r in known if int(r['severe'])]
        ours={order(r) for r in severe if int(r[m])}
        kept={order(r) for r in severe if int(r[k])}
        hits=[r for r in known if int(r[t])==int(r[m])==1]
        def days_left(r,field):
            offset=0
            if (m=='follow_alarm' and r['pressure_up']==1) or (m=='staged' and r['escalate']==1):offset=r['wait_days']
            return r[field]-offset
        report.update(severe=len(severe),hit_severe=len(ours),miss_severe=len(severe)-len(ours),severe_recall=pct(len(ours),len(severe)),
                      severe_gained=len(ours-kept),severe_lost=len(kept-ours),ref_hit_severe=len(kept),first_n=sum(have(r['first_days']) for r in hits),
                      unknown_severe_at_risk=sum(not have(r[t]) and int(r[m])==0 and int(r[k])==1 for r in shared),
                      timed_complete=sum(r['full_grid'] for r in hits))
        for fld in ['lead','first_days']:
            report[fld]=midpoint([days_left(r,fld) for r in hits if have(r[fld])])
            if m in ('release','pressure_release','follow_alarm'):
                report['reassessment_'+fld]=midpoint([r[fld]-r['wait_days'] for r in hits if have(r[fld]) and have(r['wait_days'])])
    return report,known

def cross(allrows,known,m,k):
    # Reproduce deterministic draws on every enrolled year/group. Score by direct
    # observation weighting, no grouped score table or imported study routines.
    if min(len({r[a] for r in known}) for a in ('group','year'))<2:return {}
    rng=np.random.default_rng(2112)
    counts=[]
    for axis in ['group','year']:
        levels=sorted({r[axis] for r in allrows})
        count=len(levels)
        counts.append(rng.multinomial(count,[1/count]*count,5000)[:,[levels.index(r[axis]) for r in known]])
    w=counts[0]*counts[1]
    x=np.array([int(r[m]) for r in known])
    y=np.array([int(r[k]) for r in known])
    z=np.array([int(r['actual']) for r in known])
    s=np.array([int(r['severe']) for r in known])
    def interval(numer,denom,alpha=.05):
        a=w@numer
        b=w@denom
        if not np.any(b):return None,None
        return tuple(map(float,np.percentile(100*a[b>0]/b[b>0],[50*alpha,100-50*alpha])))
    out={}
    for key,num,den in [('',x==z,np.ones_like(z)),('delta_',(x-y)*(2*z-1),np.ones_like(z)),('recall_delta_',(x-y)*z,z),('fpr_delta_',(x-y)*(1-z),1-z),('severe_',x*s,s),('severe_delta_',(x-y)*s,s)]:
        out[key+'lo'],out[key+'hi']=interval(num,den)
    out['family22_lo'],out['family22_hi']=interval((x-y)*(2*z-1),np.ones_like(z),.05/3)
    return out

def forecasts(bundles):
    allstats=list(read('growth.csv'))
    for x in allstats:
        key=x['sample'],x['metric'],x['panel'],x['method']
        rs=bundles[x['sample']]
        needed=['q3','nine','annual','median','flat','shared']
        prefix='c_'+x['metric']+'_'
        actual='out_'+x['metric']
        if x['panel']=='product':needed+=['product']
        if x['panel']=='sector':needed+=['sector','product']
        if x['panel']=='mean':
            needed+=['history_mean']
            for r in rs:
                q=[r[prefix+v] for v in ['q1','q2','q3']]
                r[prefix+'history_mean']=mean(q) if all(map(have,q)) else None
        cases=[r for r in rs if have(r[actual]) and all(have(r[prefix+k]) for k in needed)]
        assert x['method'] in needed
        p=[r[prefix+x['method']] for r in cases]
        y=[r[actual] for r in cases]
        err=[float(pred-real) for pred,real in zip(p,y)]
        ae=list(map(abs,err))
        stats=dict(n=len(cases),available=sum(have(r[prefix+x['method']]) for r in rs),
                   mae=mean(ae),medae=median(ae),bias=mean(err),direction=pct(sum(sign(a)==sign(b) for a,b in zip(p,y)),len(cases)),
                   vs_flat=mean(ae)-float(mean(map(abs,y))))
        check(x,stats,key)
    print('Continuous matched tests',len(allstats))

def main():
    calls,obs=expected()
    sets={s:[{**d,**obs[i]} for i,d in calls.items() if d['sample']==s] for s in ('CN','US')}
    results=[]
    for table in ['pairs','quality','summary','omit','checks','quality_checks']:
        ncheck=0
        names=set()
        for x in read(table+'.csv'):
            m=x['method']
            k=x.get('ref','pressure')
            t=x.get('target','actual')
            rs=sets[x['sample']]
            if t!='actual' and x['sample']=='US':rs=[r for r in rs if r['year']<2024]
            if table=='omit':rs=[r for r in rs if str(r[x['axis']])!=x['level']]
            if table in ('checks','quality_checks'):
                p=x['panel']
                old={r['id'] for r in rs if r['year']==2015}
                if p in ('no_repeat','once'):rs=[r for r in rs if r['id'] not in old or r['year']==2015]
                elif p in ('2015','2019'):rs=[r for r in rs if r['year']==int(p)]
                elif p=='fresh_codes':rs=[r for r in rs if r['id'] not in old]
                elif p=='both_peers':rs=[r for r in rs if r['both_peers']==1]
                elif p=='q2_present':rs=[r for r in rs if r['q2_pp']!=None]
                elif p=='no_q2':rs=[r for r in rs if r['pressure']==r['no_q2']]
                elif p=='stable':rs=[r for r in rs if r['second_stable']==1]
                else:assert p=='all',p
            calc,matched=assess(rs,m,k,t)
            if table=='summary' and m in ('product_rule','earned','collected'):
                calc.update(cross(rs,matched,m,k))
                results.append(dict(sample=x['sample'],method=m,**calc))
            check(x,calc,(table,x['sample'],m,k,t,x.get('panel')))
            ncheck+=1
            if table=='pairs':names.add((x['sample'],m,k))
        if table=='pairs':assert len(names)==ncheck==2*51**2
        print(table,ncheck)
    forecasts(sets)
    write('contrasts',results)
    for s,rs in sets.items():
        print(s,'Pressure',assess(rs,'pressure','base')[0])
        for m in ['product_rule','earned','collected']:
            a,_=assess(rs,m,'pressure')
            if a['n']:print(s,m,{k:a[k] for k in ['n','gained','lost','added','removed','severe_gained','severe_lost']})
    for name,pred in [('errors',lambda r:r['initial_flag'] in ('fp','severe_miss')),('switches',lambda r:r['disagree'] or r['economic_switch'])]:
        assert {order(r) for r in read(name+'.csv')}=={k for k,r in obs.items() if pred(r)}
    assert wilson(27,30)<75<wilson(28,30)
    assert signal({k:D(v) for k,v in dict(sales='100',prev_sales='100',op='4.5',prev_op='5').items()})==0
    assert signal({k:D(v) for k,v in dict(sales='100',prev_sales='100',op='4.49999',prev_op='5').items()})==1
    assert signal(dict(sales=0))==None

if __name__=='__main__':main()
