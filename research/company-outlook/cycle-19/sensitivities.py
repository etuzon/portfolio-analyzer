"""Post-result scope challenges. No change to historical issuance or stored controls."""
from score import *
def apply():
    b=makebook();changes=read('finance/scope_changes.csv')
    for r in changes:
        u=b.get(key(r))
        if not u:continue
        assert u[r['field']]==r['before'] and u['url']==r['source'],key(r)
        u[r['field']]=r['after']
    ledger=read('ledger.csv');notes=take('notes.csv',key)
    changed=[];out=[];results=[]
    for r in ledger:
        c,y=key(r);q=b[c,y];p=b.get((c,str(int(y)-1)),{})
        f,_=calculate(r,q,p,[b.get((i,y),{}) for i in r['members'].split()])
        z=r.copy()
        for k in ['provision','reserve']:
            if r[k]:
                z[k]=f[k]
        if key(r) in notes:
            scope=notes[key(r)]['scope']
            if scope not in ('gross','separate'):z['wrate']=z['baddebt']=''
            if scope!='gross':z['netwrite']=''
        for k in ['provision','reserve','wrate','baddebt','netwrite']:
            if r[k]!=z[k]:
                changed.append(dict(horizon=r['horizon'],cik=c,year=y,method=k,before=r[k],after=z[k],url=r['url'],scope=notes.get(key(r),{}).get('scope','field sensitivity')))
        out.append(z)
    save('field_effects.csv',changed)
    for ver,rows in [('locked',ledger),('note_scope',out)]:
        for h,a in groupby(rows,'horizon').items():
            for k in ['provision','reserve','wrate','baddebt','netwrite']:
                for base in bench:
                    results.append(dict(version=ver,horizon=h,**measure(a,k,base)))
    save('field_scores.csv',results)
    # Same rights and evidence? Compare confirmed cases to unresolved scope, and underlying account movements.
    a=[r for r in ledger if r['horizon']=='future']
    groups=[]
    for k in ['wrate','baddebt','crate','wrtyrate','absorption','arload','sectorcall','salesdown','overhead','intrate','early','v7','stream','annual','nineown','fixed']:
        for r in a:
            q=b[key(r)];p=b.get((r['cik'],str(int(r['year'])-1)),{})
            r['both']=max(r['q3own'],r['v6']) if r['q3own'] and r['v6'] else ''
            r['confirm']=min(r['both'],r[k]) if r[k] and r['both'] else ''
            r['add']=max(r['both'],r[k]) if r[k] and r['both'] else ''
            for nm,cond in [('absorption',lambda:num(q,'drain',True)>0),('arload',lambda:num(q,'ar')>num(p,'ar'))]:
                r[nm+'_rises']=str(int(cond())) if r[nm]=='1' else r[nm]
        quiet=[r for r in a if r['both']=='0']
        for nm in ([k,k+'_rises'] if k in ['absorption','arload'] else [k]):
            for state in ['1','0','']:
                s=[r for r in quiet if r[nm]==state]
                known=match(s,['actual'])
                groups.append(dict(factor=nm,call=state or 'abstain',total=len(quiet),issued=len(s),n=len(known),events=sum(r['actual']=='1' for r in known),severe=sum(r['severe']=='1' for r in known)))
    save('silent.csv',groups)
    # Heterogeneity, economic groups and matched leave-outs for the primary rate and two wider collection measures
    checks=[]
    for k in ['wrate','crate','wrtyrate','arload','absorption','salesdown','sectorcall']:
        for axis in ['none','year','cluster','sector','macro','manufacturing','strict','disjoint']:
            for r in quiet:r.update(none='all',manufacturing=str(int(2000<=int(r['sector'])<4000)))
            for level,subset in groupby(quiet,axis).items():
                for which,rows in [('only',subset),('remove',[r for r in quiet if r[axis]!=level])]:
                    if axis=='none' and which=='remove' or not any(r[k] for r in subset):continue
                    d=measure(rows,k,'never',ci=(axis in ['none','macro','manufacturing'] and which=='only'))
                    checks.append(dict(axis=axis,value=level,sample=which,**d))
    save('robustness.csv',checks)
    # Preserve all plausible per-case accounting bases without overwriting the locked endpoint.
    docs=take('locations.csv',lambda r:r['url'])
    log=[]
    for r in a:
        if r['outcome'] not in docs or not (r['wrate'] or r['severe']=='1' and r['v6']==r['q3own']=='0'):continue
        z=docs[r['outcome']]
        log.append(dict(cik=r['cik'],name=r['name'],year=r['year'],filed=r['published'],accepted=r['outcome_accepted'],**z,
            **{k:str(D(r['reported_'+k])/D(z['scale_usd'])) if r['reported_'+k] else '' for k in ['sales','prev_sales','op','prev_op']},event=r['actual'],severe=r['severe']))
    assert len(log)==58
    save('statements.csv',log)
if __name__=='__main__':apply()
