"""Post-result checks as defined in diagnostics.md. No refitting or joint warning."""
from study import *
from statistics import mean,median

def numeric():
    rows=read(OUT/'ledger.csv')
    for t in rows:
        for k in ALL+['actual','severe','op_last','op_both','fcf_last','fcf_both','op_failure','fcf_failure']+OTHER:
            if t[k]!='': t[k]=int(t[k])
    return rows

def backlog(rows):
    def near(b):
        x=D(b['amount_usdm'])
        if b['after_usdm']:
            diff=x-D(b['after_usdm'])
            if b['near_usdm']:assert diff==D(b['near_usdm'])
            return diff
        if b['near_pct']:return x*D(b['near_pct'])/100*D(b['consolidated_pct'] or 100)/100
        if b['near_usdm']:return D(b['near_usdm'])
        return ''
    notes={(r['cik'],int(r['year'])):r for r in read('backlog_notes.csv')}
    inp=detail('inputs')
    study=[]
    for r in rows:
        if not r['sector'].startswith('16'):continue
        c,y=r['cik'],int(r['year'])
        a,b=notes.get((c,y)),notes.get((c,y-1))
        assert bool(a and b) or c=='0000080035'
        if a:assert a['definition']==b['definition']
        q,old=inp[c,'Q3',y],inp[c,'Q3',y-1]
        assert q['url']==r['url'] and old['url']==r['prev_url']
        at,bt=(D(a['amount_usdm']),D(b['amount_usdm'])) if a else ('','')
        an,bn=(near(a),near(b)) if a else ('','')
        for v,w in [(at,an),(bt,bn)]:
            if w!='':assert v>=w>=0
        study.append({k:r[k] for k in ['year','cik','name','sector','cluster','url','prev_url','outcome','q3own','annual','v6','v7','early','never','actual','severe','delta']}|
            dict(filed=q['filed'],prior_filed=old['filed'],basis=a['definition'] if a else 'no_comparable_total',prior=bt,total=at,prior12=bn,near12=an,
            total_down=int(at<bt) if at!='' else '',near_down=int(an<bn) if '' not in [an,bn] else '',horizon='future'))
    assert len(study)==25
    save('backlog.csv',study)
    report=[]
    for key in ['total_down','near_down']:
        for control in ['q3own','annual','v6','v7','early','never']:
            z=compare(study,key,control,ci=True)
            report.append(dict(reference=control,**z))
    save('backlog_metrics.csv',report)

def probe(rows):
    out=[]
    for title,subset in [('all',rows),('strict',[t for t in rows if t['strict']=='1']),
                          ('disjoint',[t for t in rows if t['disjoint']=='1']),
                          ('manufacturing',[t for t in rows if 2000<=int(t['sector'])<=3999]),
                          ('other',[t for t in rows if not 2000<=int(t['sector'])<=3999]),
                          ('fresh',[t for t in rows if t['fresh']=='1'])]:
        stages='raw wip finished inventory stockup annual q3own v6 v7'.split()
        full=[t for t in subset if all(t[k]!='' for k in stages)]
        for kind,ref,part,methods in [
            ('matched','q3own',full,stages),('stage','inventory',subset,['raw','wip','finished','stockup']),
            ('annual','annual',subset,['early','inventory','orders','finished','accrual','q3own','never']),
            ('silence','never',subset,['accrual','inventory','orders','early','annual','finished','q3own'])]:
            for m in methods:
                if not part:continue
                p=compare(part,m,ref,ci=True)
                changes=Counter((t['actual'],t[m]) for t in part if t['actual']!='' and '' not in (t[m],t[ref]) and t[m]!=t[ref])
                out.append(dict(slice=title,kind=kind,reference=ref,new_tp=changes[1,1],lost_tp=changes[1,0],
                        new_fp=changes[0,1],removed_fp=changes[0,0],**p))
    save('probes.csv',out)

def other(rows):
    # Extra common-support controls. Indicators are still evaluated separately.
    output=[]
    for target,methods,h,ref in [*( (k,CORE,'future','q3own') for k in OTHER),
        *((k+'_failure',[k+'_last',k+'_both','q3own','annual','v6','v7','never','always'],'long',k+'_last') for k in ['op','fcf'])]:
        z=[r for r in rows if r['horizon']==h and all(r[m]!='' for m in methods)]
        for m in methods:
            output.append(dict(target=target,**compare(z,m,ref,target,True)))
    save('other_common.csv',output)
    save('nowcast.csv',[compare([t for t in rows if t['horizon']=='current' and all(t[k]!='' for k in CORE)],'early','nineown',ci=True)])

def losses(rows):
    # A no-change numerical control and descriptive outlier influence.
    checks=[]
    for h in H:
        for k in ['sales','opmargin','netmargin']:
            methods=[k+'_trend',k+'_q3',k+'_annual','never']
            col=k+'_out'
            g=[t for t in rows if t['horizon']==h and all(t[j]!='' for j in methods+[col])]
            for m in methods:
                e=[abs(D(t[m])-D(t[col])) for t in g]
                ref=[abs(D(t[methods[1]])-D(t[col])) for t in g]
                biggest=g[e.index(max(e))]
                checks.append(dict(horizon=h,target=k,method=m,n=len(g),mae=mean(e),median=median(e),
                    biggest=biggest['name'],year=biggest['year'],peak=max(e),share_pct=100*max(e)/sum(e),
                    predicted=biggest[m],actual=biggest[col],better=sum(a<b for a,b in zip(e,ref)),
                    worse=sum(a>b for a,b in zip(e,ref)),source=biggest['url'],result=biggest['outcome']))
    save('outliers.csv',checks)

if __name__=='__main__':
    verify('diagnostics.sha256')
    allrows=numeric()
    rows=[r for r in allrows if r['horizon']=='future']
    backlog(rows)
    probe(rows)
    other(allrows)
    losses(allrows)
