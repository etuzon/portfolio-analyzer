"""Dated observation grid, separate from prediction. Annual and interim operating disclosures."""
from issue import *
from datetime import date,timedelta
sys.path.insert(0,'../cycle-16')
import archive
def days(a,b):return (date.fromisoformat(a)-date.fromisoformat(b)).days if a and b else ''
def session(d):
    x=date.fromisoformat(d)+timedelta(days=1)
    while x.weekday()>4:x+=timedelta(days=1)
    return x.isoformat()
def build():
    led=read('ledger.csv')
    l={k3(r):r for r in led};raw=take('../cycle-16/inputs.csv',basis)
    orig={(r['cik'],r['period'],int(r['year'])):r for r in raw.values() if not r['problem']}
    p=take('../cycle-17/printed_sources.csv',basis)
    for r in orig.values():
        if basis(r) in p:
            for k in ('sales','prev_sales'):
                if r[k] not in ('','conflict'):r[k]=str(int(p[basis(r)][k+'_thousands'])*1000)
    sw=take('../cycle-18/switches.csv',key)
    ref=groupby_sources()
    rows=[];hist={};out=[]
    for r in led:
        if r['horizon']!='future':continue
        c,y=key(r);j=int(y)
        if c not in hist:hist[c]=archive.history(c,ref[c])
        a=hist[c]
        x=l['current',c,y];v=l['q1',c,y]
        o={k:r[k] for k in 'cik name year decision filed url q3own v6 early stream wrate arload absorption actual severe published outcome'.split()}
        o.update(in69=int((c,y) in sw),both_quiet=int(r['q3own']==r['v6']=='0') if r['q3own'] and r['v6'] else '',
                 next_weekday=session(r['filed']),to_annual=days(r['published'],r['filed']),from_decision=days(r['published'],r['decision']))
        events=[]
        for k,t,z in [('priorQ3','Q3',j-1),('priorFY','FY',j-1),('origQ1','Q1',j),('origQ3','Q3',j),('laterQ3','Q3',j+1)]:
            b=orig.get((c,t,z),{})
            try:diff=delta(b)
            except Missing:diff=None
            o[k]=int(flag(diff)) if diff!=None else ''
            o[k+'_pp']=diff
            o[k+'_date']=b.get('filed','')
            o[k+'_source']=b.get('url','')
            if o[k]==1:events.append((b['filed'],k))
        assert str(o['origQ3'])==r['q3own']
        for k,b,field in [('q4',x,'q4'),('current',x,'actual'),('nextQ1',v,'actual')]:
            o[k]=b[field];o[k+'_date']=b['published'];o[k+'_source']=b['outcome']
            if b[field]=='1':events.append((b['published'],k))
        for name,choose in [('first_grid',lambda e:True),('first_later',lambda e:e[0]>r['decision']),('first_target',lambda e:e[1] in ('nextQ1','laterQ3'))]:
            d,kind=min((e for e in events if choose(e)),default=('',''))
            o[name]=d;o[name+'_basis']=kind;o[name+'_days']=days(d,r['filed'])
        if r['actual']=='1' and r['severe']=='1' or o['in69'] or r['wrate']:
            for cy in [j,j+1]:
                for form,code in [('10-Q',str(cy)+'-06-30'),('8-K','event')]:
                    for d,accepted,acc,file,items in sorted(a[0][form,code]):
                        if not (str(cy)+'-01-01'<=d<=str(cy)+'-12-31') or not archive.valid(accepted,str(cy-1)+'-12-31',str(cy)+'-12-31'):continue
                        if form=='8-K' and not set(items.replace(' ','').split(','))&{'2.02','2.06','1.01','1.03','2.04'}:continue
                        out.append(dict(cik=c,name=r['name'],year=y,form=form,period=code,items=items,date=d,accepted=accepted,acc=acc,url=archive.url(c,acc,file)))
        rows.append(o)
    save('timeline.csv',rows)
    save('filing_index.csv',out)
    save('blindspots.csv',[r for r in led if r['horizon']=='future' and r['severe']=='1' and r['v6']==r['q3own']=='0'])
def groupby_sources():
    refs=defaultdict(list)
    for v in read('../cycle-16/sources.csv'):
        if v['kind']=='filings':refs[v['cik']].append(v)
    return refs
if __name__=='__main__':build()
