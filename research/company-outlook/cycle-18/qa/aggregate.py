"""Rebuild all comparisons from QA-checked record-level evidence, including paired uncertainty."""
from audit import *
from statistics import median,mean
from functools import lru_cache
import numpy as np

factors='stream rawflow repeat opening fraction balance remaining asset assetcur unbilled passed obligation cost stockloss warranty loss baddebt catchup invoices partial'.split()
controls='early q3own nineown annual v6 v7 frequency always never'.split()
endpoints='turn cashflip stress2 stress5 stress10 lower_net lower_op shortfall insolvent trigger'.split()
def accepted(g,keys):
    return [x for x in g if all(x[k]!='' for k in keys)]
def share(a,b):
    return 100*a/b if b else None

@lru_cache(maxsize=18)
def draws(ng,ny):
    rng=np.random.default_rng(1812)
    return tuple(rng.multinomial(n,np.ones(n)/n,5000).astype(float) for n in (ng,ny))

def interval(rows,k,b,v):
    fields=('','d','miss','fp')
    ci={a+s:None for a in fields for s in ('lo','hi')}
    ng,ny=({s:i for i,s in enumerate(sorted({r[axis] for r in rows}))} for axis in ('cluster','year'))
    if min(len(ng),len(ny))<2:return ci
    # Sufficient statistics by distinct group-year cell, aggregated by resampling groups then years.
    cells=np.zeros((len(ng),len(ny),6))
    for r in rows:
        true=int(r[v])
        hit=int(r[v]==r[k])
        ref=int(r[v]==r[b])
        cells[ng[r['cluster']],ny[r['year']]] += [1,hit,hit-ref,true,(ref-hit)*true,(ref-hit)*(1-true)]
    g,t=draws(len(ng),len(ny))
    all_values=(g@cells.reshape((len(ng),-1))).reshape((len(g),len(ny),6))
    n,correct,net,positive,missed,added=np.einsum('nr,nrt->tn',t,all_values)
    for prefix,num,den,label in [('',correct,n,None),('d',net,n,None),('miss',missed,positive,'1'),('fp',added,n-positive,'0')]:
        if label and min(len({r[k] for r in rows if r[v]==label}) for k in ('cluster','year')) < 2:continue
        arr=(100*num[den>0])/den[den>0]
        ci[prefix+'lo'],ci[prefix+'hi']=np.quantile(arr,[.025,.975])
    SEEN['limits']+=sum(q is not None for q in ci.values())
    return ci

def measure(study,rows,ci=False):
    m,b,target=(study[n] for n in ['method','reference','target'])
    issued=accepted(rows,[m])
    pair=accepted(issued,[b])
    outcomes=accepted(pair,[target])
    n=len(outcomes)
    cn=Counter((r[target],r[m],r[b]) for r in outcomes)
    ct=Counter((r[target],r[m]) for r in outcomes)
    tp,tn,fn,fp=(ct[u,v] for u,v in ('11','00','10','01'))
    won,missed,added,removed=(cn[u,v,w] for u,v,w in ('110','101','010','001'))
    net=sum((r[m]==r[target])-(r[b]==r[target]) for r in outcomes)
    assert won-missed-added+removed==net
    ungraded=sum(not r[target] and r[b]!=r[m] for r in pair)
    serious=lead=None
    if target=='actual':
        serious=sum(r['severe']=='1' and r[m]=='0' for r in outcomes)
        days=[int(r['lead']) for r in outcomes if r[m]==r[target]=='1']
        if days:lead=median(days)
    check(study,attempts=len(rows),issued=len(issued),paired=len(pair),n=n,
          issuers=len({r['cik'] for r in outcomes}),groups=len({r['cluster'] for r in outcomes}),
          years=len({r['year'] for r in outcomes}),tp=tp,fp=fp,fn=fn,tn=tn,
          severe=serious,correct=tp+tn,accuracy=share(tp+tn,n),
          balanced=50*(tp/(tp+fn)+tn/(tn+fp)) if (tp+fn and tn+fp) else None,
          precision=share(tp,tp+fp),recall=share(tp,tp+fn),gained=won,lost=missed,added=added,removed=removed,
          delta=share(net,n),unknown_switches=ungraded,worst=share(net-ungraded,len(pair)),best=share(net+ungraded,len(pair)),
          median_days=lead)
    if ci:check(study,**interval(outcomes,m,b,target))
    else:assert not study.get('lo')
    SEEN['summary_rows']+=1

def main():
    ledger=load('ledger')
    samples={h:[x for x in ledger if x['horizon']==h] for h in ('current','q1','future','long')}
    corrected={x['cluster'] for x in ledger if x['printed']=='1'}
    assert len(corrected)==1
    slices=defaultdict(list)
    for h,sample in samples.items():
        for row in sample:
            for tag,field in [('industry','sector'),('year','year'),('macro','macro'),('fresh','fresh'),('disjoint','disjoint'),('stable','strict')]:
                slices[h,tag+row[field]].append(row)
            slices[h,'manufacturing'+str(int(row['sector'][:2].zfill(2) in {str(n) for n in range(20,40)} and len(row['sector'])==4))].append(row)
            slices[h,'exposed'+str(int(row['cluster'] in corrected))].append(row)
    common={}
    for h,g in samples.items():
        for f in factors+['base']:
            common[h,f]=accepted(g,controls+([] if f=='base' else [f]))
    tables={n:load(n) for n in ['matched','pairs','subsets','secondary','risks','quality','growth','growth_excluding','growth_original','selective','note_metrics']}
    assert len(index(tables['matched'],'horizon panel method'))==4*(len(controls)+len(factors)*(1+len(controls)))
    assert len(index(tables['pairs'],'horizon method reference'))==4*len(controls)*len(factors)
    assert len(index(tables['subsets'],'horizon slice method reference'))==sum(2*(len(factors) if h=='future' else 1) for h,k in slices)
    assert len(index(tables['secondary'],'method reference target'))==len(factors)*2*len(endpoints)+5
    assert len(index(tables['risks'],'target method'))==len(endpoints)*(len(controls)+1)
    assert len(index(tables['quality'],'panel target method'))==3*2*5
    assert len(index(tables['growth'],'horizon panel variable rule'))==4*8*5
    assert len(index(tables['selective'],'horizon method call'))==4*2*3
    assert len(index(tables['note_metrics'],'scope method'))==7*11
    for r in tables['matched']:measure(r,common[r['horizon'],r['panel']],True)
    for r in tables['pairs']:measure(r,samples[r['horizon']],r['reference'] in ('early','annual','q3own'))
    for r in tables['subsets']:measure(r,slices[r['horizon'],r['slice']])
    for r in tables['secondary']:
        g='current' if r['target']=='q4' else 'future'
        measure(r,samples[g],g=='current' or r['method']=='stream')
    for r in tables['risks']:measure(r,common['future','stream'],True)
    for r in tables['quality']:
        k=r['target'].split('_')[0]
        measure(r,accepted(samples['long'],[k+'_last',k+'_both',r['panel']]),True)
    historic=index(load('ledger',PREV),'horizon year cik')
    excluded={h:[r for r in rr if r['cluster'] not in corrected] for h,rr in samples.items()}
    original={}
    for h,rr in samples.items():
        original[h]=[]
        for r in rr:
            record=historic[h,r['year'],r['cik']]
            fields={k:value for k,value in record.items() if k.endswith(('_q3','_annual','_trend','_out'))}
            original[h].append(r|fields)
    for study,universe in [('growth',samples),('growth_excluding',excluded),('growth_original',original)]:
        out_table=tables[study]
        assert len(index(out_table,'horizon panel variable rule'))==160
        for r in out_table:
            h,p,v,m=(r[k] for k in ('horizon','panel','variable','rule'))
            rows=accepted(universe[h],[p]+[v+'_'+suffix for suffix in ('annual','q3','trend','out')])
            tests=[]
            err=[]
            for x in rows:
                value=D(x[v+'_out'])
                if m=='stream':warning=x['stream']
                else:
                    guess=D(0) if m=='flat' else D(x[m+'_pct'] if m in ('invoices','partial') else x[m])
                    err.append(abs(guess-value))
                    warning=str(int(guess<0))
                tests.append(dict(cik=x['cik'],cluster=x['cluster'],year=x['year'],pred=warning,
                                  naive=str(int(D(x[v+'_q3'])<0)),real=str(int(value<0))))
            measure(r,tests)
            check(r,mae=mean(err) if err else None,median=median(err) if err else None)
    for r in tables['selective']:
        rows=samples[r['horizon']]
        issued=[x for x in rows if (x[r['method']] or 'abstain')==r['call']]
        sel=accepted(issued,['actual'])
        check(r,attempts=len(rows),emitted=len(issued),known=len(accepted(rows,['actual'])),n=len(sel),
              events=sum(int(x['actual']) for x in sel),severe=sum(int(x['severe']) for x in sel),issuers=len({x['cik'] for x in sel}))
    link={r['url']:r for r in load('locators')}
    notes={r['url']:r for r in load('notes')}
    assert len(link)==len(notes)==len(accepted(samples['future'],['stream']))==87
    cases=defaultdict(list)
    for x in accepted(samples['future'],['stream']):
        s=notes[x['url']]
        check(s,**link[x['url']],**{k:x[k] for k in x if k in s and k!='url'},tie=D(x['convert'])==D(x['prior']),common=all(x[k] for k in controls))
        if s['common']=='0':continue
        cases['mechanical'].append(x)
        if 'ALLISON' not in x['name']:cases['no_allison'].append(x)
        if s['scope']!='movement':cases['plus_runoff'].append(x)
        if s['scope'] in ('opening','limited'):cases['explicit'].append(x)
        if s['scope']=='opening':
            cases['whole'].append(x)
            if D(x['convert'])!=D(x['prior']):
                cases['distinct'].append(x)
                if x['repeat']!='' and x['strict']=='1':cases['rechecked'].append(x)
    for r in tables['note_metrics']:measure(r,cases[r['scope']],True)
    print('Independent summaries', {k:len(v) for k,v in tables.items()},SEEN)
if __name__=='__main__':main()
