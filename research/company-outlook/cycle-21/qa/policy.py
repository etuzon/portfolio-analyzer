"""Independent implementation of the locked A and C decision rules using rational arithmetic."""
from fractions import Fraction as F
from statistics import median
from collections import defaultdict,Counter
from math import asinh, fsum
import json
from common import HERE, STUDY, render, retain, rows, event, numeric, decline
from input_check import roster, amounts, PREVIOUS

METRICS=('sales','margin','profit','netmargin','net')
PARAMETERS=json.loads((PREVIOUS/'fits.json').read_text())


def values(r, k):
    current,prior = r.get('sales'),r.get('prev_sales')
    if min(current or 0,prior or 0)<=0:
        return None
    if k=='sales':
        return 100*(current-prior)/prior
    source={'margin':'op','profit':'op','netmargin':'net','net':'net','gross':'gross'}[k]
    first,second = r.get(source),r.get('prev_'+source)
    if first is None or second is None:
        return None
    if k in ('margin','netmargin','gross'):
        return 100*(first/current-second/prior)
    return 100*(first-second)/prior


def cautious(a,b):
    if a is None or b is None:
        return None
    if a*b<=0:
        return F(0)
    return min((a,b),key=abs)


def learners(x, fold, block):
    y = {'logit':None,'industry':None,'tree':None}
    if None in x:
        return y
    x=list(map(float,x))
    for name,scope in [('logit','all'),('industry',block)]:
        m=PARAMETERS[str(fold)+scope]
        if m['issuers']<30:
            assert 'coef' not in m
            continue
        c,*params=m['coef']
        terms=[(asinh(val)-mu)*coef/sd for val,coef,mu,sd in zip(x,params,m['center'],m['scale'],strict=True)]
        y[name]=int(c+fsum(terms)>=0)
        if name=='logit':
            t=m['tree']
            while 'left' in t:
                t=t['right'] if x[t['column']]>t['threshold'] else t['left']
            y['tree']=int(t['events']*2>=t['rows'])
    return y


def controls(book, peers, annual, block, fold):
    years=['q1','q2','q3','nine','fy']
    a={k:values(book[k],'margin') for k in years}
    q={k:values(book[k],'sales') for k in years}
    m={k:decline(a[k]) for k in years}
    r=book['q3']
    level=100*r['op']/r['sales'] if (r['sales'] or 0)>0 and r['op'] is not None else None
    ready=len(peers)>=2 and all(values(row,'margin') is not None for row in peers)
    peer_pp=median(values(row,'margin') for row in peers) if ready else None
    peer_sales=median(values(row,'sales') for row in peers) if ready else None
    peer=decline(peer_pp)
    quarter=tuple(m[k] for k in years[:3])
    twice=int(sum(quarter)>=2) if None not in quarter else None
    r19=book['fy']['op']
    r9=book['nine']['op']
    def strong(k):
        return a[k] is not None and a[k]>=0 and q[k]>=0 and book[k]['op']>0
    def falling(value):
        return value is not None and value<0
    complete = {k:None for k in ('base','safe','isolated','durable','demand','memory','rescue','red','split','breadth','pressure','exchange','joint')}
    complete.update(annual=m['fy'],q3=m['q3'],nine=m['nine'],peer=peer,repeat=twice,
                    peer_pp=peer_pp,peer_sales=peer_sales,proof=int(all(strong(k) for k in years[:3])),
                    op_recent=int(min(r19,r9)<=0) if None not in (r19,r9) else None,
                    op_last=int(r19<=0) if r19 is not None else None)
    for col in METRICS:
        numeric_prediction = cautious(values(book['fy'],col),values(book['q3'],col))
        complete['common_'+col]=numeric_prediction
    complete.update(learners((level,a['q3'],a['nine'],q['q3']),fold,block))
    complete['implied']=decline(complete['common_margin'])
    if m['q3'] is None or annual is None:
        return complete
    own = bool(annual or m['q3'])
    issue = own or peer==1
    gross = values(r,'gross')
    first_half = 1 in quarter[:2]
    reminder = first_half and (falling(q['q3']) or falling(gross))
    peer_cut = ready and any(values(p,'margin')>F(1,2) for p in peers)
    peer_unanimity = ready and all(decline(values(p,'margin'))==1 for p in peers)
    withdraw = issue and not own and strong('nine') and peer_cut
    urgency = (r['op']<0 or (m['q3']==1 and m['nine']==1)) and (falling(q['q3']) or falling(peer_sales))
    complete.update(base=int(issue),safe=int(issue and not complete['proof']),isolated=int(own),
                    durable=int(issue and not (strong('q2') and strong('q3'))),
                    demand=int(own or (peer==1 and falling(peer_sales))),memory=int(issue or first_half),
                    rescue=int((issue and not complete['proof']) or (first_half and level<=F(1,2))),
                    red=int(issue and urgency),split=int(issue and not withdraw),breadth=int(own or (peer==1 and peer_unanimity)),
                    pressure=int(issue or reminder),exchange=int((issue and not withdraw) or reminder),
                    joint=int(issue and not (complete['op_recent']==0 and complete['implied']==0)))
    return complete


def brazilian_calls():
    firms=roster()
    docs=amounts(firms)
    candidates=defaultdict(list)
    for c,r in firms.items():
        record=docs[c,'q3']
        if values(record,'margin') is not None:
            candidates[r['sector']].append(record)
    def signature(x):
        return tuple(x[k] for k in ('sales','op','prev_sales','prev_op'))
    result=[]
    for c,r in firms.items():
        book={k:docs[c,k] for k in ('fy','q1','q2','q3','nine')}
        distinct={signature(p):p for p in candidates[r['sector']]}
        distinct.pop(signature(book['q3']),None)
        preds=controls(book,list(distinct.values()),decline(values(book['fy'],'margin')),r['block'],r['fold'])
        result.append(dict(id=c,year=2022,new=r['new'],sector=r['sector'],**preds))
    return result


def transitions(row, q1):
    out=dict(escalation=None,recovery=None,wait=row['red'],remaining=row['base'])
    if not row['base'] or values(q1,'margin') is None:
        return out
    escalation=not row['red'] and decline(values(q1,'margin')) and (values(q1,'sales')<0 or q1['op']<0)
    recovery=values(q1,'margin')>=0 and values(q1,'sales')>=0 and q1['op']>0
    return dict(escalation=int(escalation),recovery=int(recovery),
                wait=int(escalation or row['red']),remaining=int(not recovery))


if __name__=='__main__':
    records=brazilian_calls()
    retain('br_oracle.csv',render(records))
    for k in ('base','split','breadth','pressure','exchange','joint','red'):
        print(k,dict(Counter(r[k] for r in records)))
