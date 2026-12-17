"""Replay both historical panels against the frozen calls, then verify attachment and transitions."""
from collections import Counter,defaultdict
from statistics import median
from datetime import date
from common import HERE, STUDY, numeric, verify, rows, event, render, retain, metrics
from policy import controls, values, METRICS, transitions
from grades import translated
from us import get, readkey, key, build, fill_printed

CELLS=Counter()


def check(record, data):
    for col,val in data.items():
        seen=record[col]
        if val is None:
            ok=seen==''
        elif type(val) is str:
            ok=seen==val
        else:
            ok=seen!='' and abs(numeric(seen)-val)<1e-9
        assert ok,(key(record),col,val,seen)
        CELLS[col]+=1


def convert(r,k=''):
    out={p+f:numeric(r.get(p+k+f)) for p in ('','prev_') for f in ('sales','net','op','gross','cfo','ppe')}
    if not set(r.get(k+'tags','').split())&set(r.get('prev_'+k+'tags','').split()):
        out['sales']=out['prev_sales']=None
    return out


def loss(*amounts):
    if None not in amounts:
        return int(min(amounts)<=0)


def cash(r):
    if r['cfo'] is not None and r['ppe'] is not None and r['ppe']>=0:
        return r['cfo']-r['ppe']


def cross_us():
    baseline={key(r):r for r in build()}
    earlier = {(r['cik'],int(r['year']),r['period']):r for r in get(16,'inputs')}
    extra={r['acc']:r for r in get(17,'inputs_facts') if r['acc']}
    fix={r['acc']:r for r in get(17,'printed_sources')}
    late={(r['cik'],int(r['year']),r['period']):r for r in get(18,'later')}
    peerlist=defaultdict(list)
    for r in get(19,'sector_inputs'):
        peerlist[r['target'],int(r['origin'])].append(r)
    june=readkey(20,'us_june_input')
    next_june=readkey(20,'us_june_target')
    history=readkey(19,'timeline')
    us=readkey(20,'calls_us')
    annual=readkey(19,'ledger',future=True)
    def form(c,y,p):
        r=earlier[c,y,p]
        if r['acc'] in fix:
            for k in ('ytd_sales','prev_ytd_sales'):
                amount=fix[r['acc']][k+'_thousands']
                if amount and numeric(r.get(k)) is not None:
                    r[k]=int(amount)*1000
        return fill_printed(r,fix)|extra.get(r['acc'],{})
    def out(c,y,p):
        r=late.get((c,y,p))
        return convert(fill_printed(r,fix) if r else {})
    def second(r):
        recorded=convert(r)
        if r['cik'] in {'0000099250','0000110019'}:
            recorded['sales']=recorded['prev_sales']=None
        return recorded
    for (c,y),ref in baseline.items():
        raw=form(c,y,'Q3')
        docs={'q1':convert(form(c,y,'Q1')),'q2':second(june[c,y]),'q3':convert(raw),
              'nine':convert(raw,'ytd_'),'fy':convert(form(c,y-1,'FY')),'prev':convert(form(c,y-2,'FY'))}
        peer_rows=peerlist[c,y]
        peer_data=[convert(r) for r in peer_rows] if len({r['acc'] for r in peer_rows+[raw]})==len(peer_rows)+1 else []
        sic=int(ref['sector'])
        family='I' if 4000<=sic<=4999 else 'M' if sic<4000 and sic//100 not in (20,21,23,27) and sic//10!=283 else 'C'
        o=controls(docs,peer_data,ref['v6'],family,-1)
        yield c,y,ref,o,docs,out(c,y+1,'FY'),out(c,y+2,'FY'),out(c,y+1,'Q1'),second(next_june[c,y+1]),history[c,y],us[c,y],annual[c,y]


def us_oracle(allrows):
    n=0
    for c,y,before,tests,docs,year,second_year,q1,q2,time,params,old in cross_us():
        record=allrows[c,y]
        check(record,{k:v for k,v in before.items() if k not in ('name','published')})
        check(record,{translated(k):v for k,v in tests.items()})
        check(record,{k:params[k] for k in params})
        for k in METRICS:
            z={p:values(docs[p],k) for p in ('q1','q2','q3','nine','fy')}
            levels=tuple(z[p] for p in ('q1','q2','q3'))
            z['annual']=z.pop('fy')
            z['median']=median(levels) if None not in levels else None
            z['flat']=0
            check(record,{'c_'+k+'_'+p:v for p,v in z.items()}|{'out_'+k:values(year,k)})
        for k in ('sales','margin'):
            check(record,{'c_'+k+'_sector':tests['peer_pp' if k=='margin' else 'peer_sales']})
        h=docs['fy']
        nine=docs['nine']
        past=docs['prev']
        q=docs['q3']
        check(record,{'raw_'+k:q[k] for k in ('op','sales','gross','prev_op','prev_sales','prev_gross')})
        check(record,{p+'_'+k:d[k] for k in ('op','cfo','ppe') for p,d in [('m9',nine),('fy',h)]})
        f=loss(cash(h),cash(nine))
        o=loss(h['op'],nine['op'])
        both=dict(op_check=o,fcf_check=f,cross=max(f,o) if None not in (f,o) else None,
                  gross_pp=values(q,'gross'),op_both=loss(past['op'],h['op']),
                  op_persistent=loss(past['op'],h['op'],*[docs[k]['op'] for k in ('q1','q2','q3')]),
                  fcf_last=loss(cash(h)),fcf_both=loss(cash(past),cash(h)),
                  fcf_persistent=loss(cash(past),cash(h),cash(nine)),
                  op_failure=loss(year['op'],second_year['op']) if y<=2023 else None,
                  fcf_failure=loss(cash(year),cash(second_year)) if y<=2023 else None)
        check(record,both)
        cross_later(record,q1)
        q2flag=event(*(q2[k] for k in ('op','sales','prev_op','prev_sales')))[0]
        check(record,dict(next1_date=time['nextQ1_date'],next3_date=time['laterQ3_date'],
                          next1_event=time['nextQ1'],next2_event=q2flag,next3_event=time['laterQ3'],
                          previous_color=allrows.get((c,y-1),{}).get('color'),
                          next_december=allrows.get((c,y+1),{}).get('color')))
        dates=[record['next'+str(j)+'_date'] for j in range(1,4) if record['next'+str(j)+'_event']=='1']
        first=min(dates) if dates else None
        check(record,dict(first_date=first,first_days=dd(first,record['decision']) if first else None,
                          lead=dd(old['published'],record['decision']) if before['actual'] is not None else None))
        n+=1
    assert n==781


def dd(first,before):
    return (date.fromisoformat(first)-date.fromisoformat(before)).days


def cross_later(r,q):
    raw={k:numeric(r[k]) for k in ['base','red']}
    p=transitions(raw,q)
    ev,_,delta=event(*(q[k] for k in ('op','sales','prev_op','prev_sales')))
    if raw['base']==0 and ev is not None:
        p.update(escalation=0,recovery=0)
    state=None
    if ev is not None and raw['base'] is not None:
        state='R' if p['escalation'] else 'G' if p['recovery'] else r['color']
    check(r,dict(next1_event=ev,q1_next_pp=delta,q1_next_sales=values(q,'sales') if ev is not None else None,
                 q1_next_margin=100*q['op']/q['sales'] if ev is not None else None,after_q1=state,
                 wait_days=dd(r['next1_date'],r['decision']) if ev is not None else None,
                 escalate=p['escalation'],recover=p['recovery'],staged=p['wait'],release=p['remaining']))


def br_oracle(allrows):
    q1={r['id']:r for r in rows(HERE/'targets.csv') if r['period']=='q1'}
    full={r['id']:r for r in rows(HERE/'targets.csv') if r['period']=='fy' and r['year']=='2023'}
    for r in rows(HERE/'br_grades.csv'):
        c=r['id']
        record=allrows[c,2022]
        q=q1[c]
        vals={k:numeric(q[k]) for k in ('op','sales','prev_op','prev_sales')}
        cross_later(record,vals)
        check(record,{k:numeric(r[k]) for k in ('actual','severe','delta','strict','lead',*('out_'+m for m in METRICS))})
        check(record,dict(published=full[c]['filed'],outcome=full[c]['url'],next1_date=q['filed'],next1_url=q['url'],
                          missing=full[c]['problem']))


def base_checks():
    verify(STUDY/'freeze.sha256')
    verify(HERE/'sealed.sha256')
    records=list(rows(STUDY/'ledger.csv'))
    predictions=list(rows(STUDY/'predictions.csv'))
    assert len(records)==len(predictions)==1073
    assert len({key(r) for r in records})==1073
    for r,pred in zip(records,predictions,strict=True):
        assert not {'actual','severe','lead','published','next1_event','outcome'}&pred.keys()
        check(r,pred)
        base=r['base']
        y=r['actual']
        severe=r['severe']
        color='' if not base else 'R' if r['red']=='1' else 'Y' if base=='1' else 'G'
        status='unclassified' if not base else 'unknown' if not y else 'miss_severe' if severe=='1' and base=='0' else ('t' if y==base else 'f')+('p' if base=='1' else 'n')
        check(r,dict(color=color,status=status))
    us_oracle({key(r):r for r in records if r['sample']=='US'})
    br_oracle({key(r):r for r in records if r['sample']=='BR'})
    errors={key(r) for r in rows(HERE/'us_errors.csv')}
    assert {key(r) for r in records if r['sample']=='US' and r['status'] in ('fp','miss_severe')}==errors
    print('Matched',len(records),'locked predictions and grades. Checks',sum(CELLS.values()),'across',len(CELLS),'columns.')
    for sample in ('US','BR'):
        data=[{k:numeric(r[k]) for k in ('base','split','breadth','pressure','exchange','joint','red','staged','release','actual','severe')}
              for r in records if r['sample']==sample]
        print(sample,'graded base',len([r for r in data if None not in (r['base'],r['actual'])]))
        for k in list(data[0])[:-2]:
            m=metrics(data,k,'base')
            print(k,*(name+'='+str(m[name]) for name in ('tp','fp','severe_hits','severe_lost','ungraded_changes')))


if __name__=='__main__':
    base_checks()
