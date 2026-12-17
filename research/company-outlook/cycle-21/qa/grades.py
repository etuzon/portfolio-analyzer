"""Independent BR grading and QA summary for frozen 12/12/2022 decisions."""
from datetime import date
from collections import Counter
from common import HERE, STUDY, numeric, verify, rows, event, render, retain, metrics
from policy import brazilian_calls, transitions, values, METRICS

BASE_METHODS = 'base split breadth pressure exchange joint red wait remaining implied safe isolated durable repeat demand memory rescue logit industry tree q3 nine annual peer'.split()


def translated(k):
    if k=='op_recent':
        return 'op_check'
    if k=='implied':
        return 'consensus'
    if k.startswith('common_'):
        return 'c_'+k[7:]+'_shared'
    return k


def check_calls(o,actual):
    checked=0
    for col,v in o.items():
        if col in ('id','sector'):
            assert v==actual[col]
        else:
            recorded=numeric(actual[translated(col)])
            if v is None or recorded is None or v in (0,1):
                assert recorded==v,(o['id'],col,v,recorded)
            else:
                assert abs(recorded-v)<1e-11,(o['id'],col,v,recorded)
        checked+=1
    color='' if o['base'] is None else 'R' if o['red'] else 'Y' if o['base'] else 'G'
    assert color==actual['color'],(o['id'],color,actual['color'])
    return checked+1


def record(r):
    return {k:numeric(r[k]) for k in ('op','sales','prev_op','prev_sales','net','prev_net')}


def grade():
    verify(HERE/'sealed.sha256')
    verify(HERE/'capture.sha256')
    verify(STUDY/'freeze.sha256')
    calls={r['id']:r for r in rows(STUDY/'predictions.csv') if r['sample']=='BR'}
    target={(r['id'],int(r['year']),r['period']):r for r in rows(HERE/'targets.csv')}
    tests=0
    origin=date(2022,12,12)
    final=[]
    for o in brazilian_calls():
        c=o['id']
        tests+=check_calls(o,calls[c])
        d=target[c,2023,'fy']
        q=target[c,2023,'q1']
        fi=record(d)
        qi=record(q)
        b=record(target[c,2022,'fy'])
        event_fields=('op','sales','prev_op','prev_sales')
        actual,severe,delta=event(*(fi[k] for k in event_fields))
        first,_,q1pp=event(*(qi[k] for k in event_fields))
        strict=None
        if None not in [fi['prev_op'],fi['prev_sales'],b['op'],b['sales']]:
            strict=int(fi['prev_op']==b['op'] and fi['prev_sales']==b['sales'])
        assert (actual is not None)==(not d['problem']) and (first is not None)==(not q['problem'])
        lead=(date.fromisoformat(d['filed'])-origin).days if actual is not None else None
        cost=(date.fromisoformat(q['filed'])-origin).days if first is not None else None
        p=transitions(o,qi)
        if o['base']==0 and first is not None:
            p.update(escalation=0,recovery=0)
        for metric in METRICS:
            o['out_'+metric]=values(fi,metric)
        final.append(dict(**o,actual=actual,severe=severe,delta=delta,strict=strict,first=first,first_pp=q1pp,
                          lead=lead,q1_days=cost,**p))
    assert len(final)==len(calls)==292
    print('BR prediction cells including issuer, sector and classification',tests)
    return final


if __name__=='__main__':
    final=grade()
    retain('br_grades.csv',render(final))
    print('BR all annual labels',dict(Counter((r['actual'],r['severe']) for r in final)))
    summaries=[]
    for subgroup,condition in [('all',lambda r:True),('new',lambda r:r['new']),('matched_prior',lambda r:r['strict']==1),
                                ('q1',lambda r:r['first'] is not None)]:
        group=[r for r in final if condition(r)]
        for method in BASE_METHODS:
            res=metrics(group,method,'base')
            summaries.append(dict(sample=subgroup,**res))
            if subgroup=='all' or method=='base':
                print(subgroup,method,*(f'{k}={res[k]}' for k in ['n','tp','fp','fn','tn','severe_hits','severe','severe_lost','ungraded_changes']))
    retain('br_scores.csv',render(summaries))
    print('BR annual severe cases')
    for r in final:
        if r['severe']:
            print(r['id'],*(f'{k}={r[k]}' for k in ('base','split','breadth','pressure','joint','red','escalation','recovery')))
