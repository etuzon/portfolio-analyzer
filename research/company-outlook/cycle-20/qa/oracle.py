"""Independent arithmetic from the source extracts checked in lineage.py."""
from collections import defaultdict
from datetime import date
from fractions import Fraction as F
from statistics import median
import json
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from lineage import ROOT, US16, US17, US18, US19, book, check, checks, rows

MEASURES = ['sales','profit','net','margin','netmargin']
PERIODS = ['q1','q2','q3','nine','annual']
FIELDS = ('sales','op','net','cfo','ppe')

def num(s):
    return F(s) if s not in ('',None,'conflict') else None

def strict_flag(delta):
    if delta is not None:
        assert (delta < F(-1,2)) == (delta < F('-0.5000000001'))
        return int(delta < F(-1,2))

def midpoint(data):
    return median(data) if data and None not in data else None

def first_source(data):
    return {(r['cik'],int(r['year'])):r for r in data if r['horizon']=='future'}

def sign(*observations):
    return int(min(observations)<=0) if None not in observations else None

def ts(d):
    return date.fromisoformat(d)

def pair(doc, ytd=False, forbid_sales=False):
    ix = 'ytd_' if ytd else ''
    if 'tags' in doc:
        common = set(doc.get(ix+'tags','').split()) & set(doc.get('prev_'+ix+'tags','').split())
        forbid_sales |= not common
    amounts = []
    for prefix in ['', 'prev_']:
        values = [num(doc.get(prefix+ix+k)) for k in FIELDS]
        if forbid_sales: values[0] = None
        amounts.append(tuple(values))
    return tuple(amounts)

def variations(amounts):
    (r,o,n,*_), (s,p,m,*_) = amounts
    vals = dict.fromkeys(MEASURES)
    if r and s and r>0 and s>0:
        vals['sales'] = 100*(r/s-1)
        for k,margin,x,y in [('profit','margin',o,p),('net','netmargin',n,m)]:
            if x is not None and y is not None:
                vals[k] = 100*(x-y)/s
                vals[margin] = 100*(x/r-y/s)
    if vals['margin'] is not None:
        assert strict_flag(vals['margin']) == (200*(o*s-p*r)<-r*s)
    return vals

def fcf(amt):
    c,p = amt[0][3:]
    if c is not None and p is not None and p>=0: return c-p

def us_controls(row, k, raw, old, native, legacy, written, prints):
    out = {'v6':int(native['v6']=='down'), 'v7':int(native['v7']=='down'), 'stream':legacy['stream'],
           'remaining':legacy['remaining'],'early':written['early']}
    if k in prints and out['early']!='': out['early']=prints[k]['early_printed']
    for field in ('stream','remaining','early'): out[field]=int(out[field]) if out[field] else None
    def two(f1,f2):
        a,b = num(raw[f1]),num(raw[f2])
        return (a,b) if None not in (a,b) and min(a,b)>=0 else (None,None)
    for label,field,prior,ytd,reverse in [('arload','ar',True,True,False),('absorption','drain',False,True,False),
                                          ('wrate','baddebt',False,True,False),('gross','gross',False,False,True),
                                          ('overhead','sga',False,False,False)]:
        now = num(raw[field])
        then = num(old.get(field) if prior else raw['prev_'+field])
        (s,*_),(t,*_) = pair(raw,ytd)
        out[label] = None
        if None in (now,then,s,t) or min(s,t)<=0: continue
        if field not in ('gross','drain') and min(now,then)<0: continue
        if prior and (t!=num(old.get('ytd_sales')) or not set(old.get('ytd_tags','').split()).intersection(raw['ytd_tags'].split(),raw['prev_ytd_tags'].split())): continue
        out[label] = int((now/s-then/t)*(-1 if reverse else 1)>0)
    debt,cash = two('debt','funds')
    line = num(raw['line'])
    out['debtgap'] = None if debt is None else int(debt>cash)
    out['creditgap'] = None if debt is None or line is None or line<0 else int(debt>cash+line)
    return out

def br_trailing(a,b,nine,prior):
    years = [a[0][:2],b[0][:2],nine[0][:2],prior[0][:2],prior[1][:2]]
    if None in b[1][:2] or any(None in x for x in years) or a[1][:2]!=years[1] or nine[1][:2]!=years[3]: return
    if min(x[0] for x in years[2:])<=0: return
    margins = []
    for total, add, sub in [(years[0],years[2],years[3]),(years[1],years[3],years[4])]:
        if total[0]<=sub[0]: return
        margins.append((total[1]+add[1]-sub[1])/(total[0]+add[0]-sub[0]))
    return strict_flag(100*(margins[0]-margins[1]))

def forecast(k, row, info, amounts, peers, controls):
    c,y = k
    answer = dict(decision=f'{y}-12-12',always=1,never=0)
    us = row['sample']=='US'
    ctrls = ('arload','absorption','wrate','gross','overhead','remaining','debtgap','creditgap','v6','v7','stream')
    answer.update(dict.fromkeys(ctrls))
    answer.update(controls)
    votes, healthy, data = [], [], {}
    for horizon in PERIODS:
        doc = info[horizon]
        amt = amounts[horizon]
        out = data[horizon] = variations(amt)
        r,o,*_ = amt[0]
        margin = 100*o/r if r and r>0 and o is not None else None
        if any(x is not None for x in out.values()) or margin is not None:
            assert doc['filed'] <= answer['decision'] and doc.get('accepted','')[:10]<=answer['decision']
        for suffix,val in [('date',doc.get('filed','')),('url',doc.get('url','')),('pp',out['margin']),
                           ('sales',out['sales']),('margin',margin)]:
            answer[horizon+'_'+suffix] = val
        for m in MEASURES: answer[f'c_{m}_{horizon}']=out[m]
        if horizon in PERIODS[:3]:
            votes.append(strict_flag(out['margin']))
            healthy.append(o is not None and o>0 and out['margin'] is not None and min(out['margin'],out['sales'])>=0)
        if horizon in PERIODS[2:]: answer[horizon] = strict_flag(out['margin'])
    for m in MEASURES:
        answer[f'c_{m}_median'] = midpoint([data[p][m] for p in PERIODS[:3]])
        answer[f'c_{m}_flat'] = 0
    answer['central'] = strict_flag(answer['c_margin_median'])
    for metric in ('op','fcf'):
        fp = lambda p: amounts[p][0][1] if metric=='op' else fcf(amounts[p])
        past = [fp('annual'),fp('previous')]
        additional = [fp(q) for q in PERIODS[:3]] if metric=='op' else [fp('nine')]
        answer[metric+'_last'] = sign(past[0])
        answer[metric+'_both'] = sign(*past)
        answer[metric+'_persistent'] = sign(*past,*additional)
    if not us:
        answer['early'] = br_trailing(*(amounts[p] for p in ['annual','previous','nine','oldnine']))
    answer['peer_n'] = len(peers)
    answer['peer_ids'] = ' '.join(i for i,_ in peers)
    pp = [variations(pair(d)) for _,d in peers]
    ppvalue = midpoint([v['margin'] for v in pp]) if len(pp)>=2 else None
    answer['peer_pp'] = ppvalue
    answer['peer_sales'] = midpoint([v['sales'] for v in pp]) if ppvalue is not None else None
    answer['peer_date'] = max(d['filed'] for _,d in peers) if ppvalue is not None else ''
    assert answer['peer_date']<=answer['decision']
    answer['peer'] = strict_flag(ppvalue)
    answer['path'] = ''.join('?' if x is None else str(x) for x in votes)
    answer['proof'] = int(all(healthy))
    answer['complete'] = int(None not in votes)
    answer['repeat'] = int(votes.count(1)>=2) if None not in votes else None
    answer.update(dict.fromkeys(['base','demand','prior','isolated','safe','durable','market','memory','rescue']))
    primary = answer['v6'] if us else answer['annual']
    q3 = answer['q3']
    if q3 is not None:
        answer['market'] = int(bool(q3 or answer['peer']))
        if primary is not None:
            two = int(bool(primary or q3))
            incumbent = int(bool(two or answer['peer']))
            memory = 1 in votes[:2]
            cleared = int(incumbent and not all(healthy))
            answer.update(base=incumbent,prior=two,isolated=two,safe=cleared,
                          durable=int(incumbent and not all(healthy[1:])),
                          demand=int(bool(two or answer['peer'] and answer['peer_sales']<0)),
                          memory=int(incumbent or memory),
                          rescue=int(cleared or memory and answer['q3_margin']<=F(1,2)))
    for f,val in answer.items(): check(row,f,val,k)
    return answer

def grade(k, row, first, second, interim, original, events, train=False):
    c,y=k
    us = row['sample']=='US'
    now = pair(first)
    delta = variations(now)
    (r,o,n,cash,_),(s,p,m,prior,_) = now
    label = strict_flag(delta['margin'])
    bad = int(label and p>0>o) if label is not None else None
    answer = dict(actual=label,severe=bad,delta=delta['margin'])
    if train:
        assert not label or first['filed']<='2017-06-30'
    else:
        decision = date(y,12,12)
        when = first.get('filed','')
        if label is not None: assert f'{y+1}-12-31'<when<=f'{y+2}-06-30'
        for name,val in delta.items(): answer['out_'+name] = val
        for field,value in zip(('sales','op','net','prev_sales','prev_op','prev_net'), (r,o,n,s,p,m)):
            check(row,field,value,k)
        answer.update(published=when, outcome=first.get('url',''),second_date=second.get('filed',''),
                      second_url=second.get('url',''),lead=(ts(when)-decision).days if label is not None else None,
                      lower_op=int(o<p) if None not in (o,p) else None, lower_net=int(n<m) if None not in (n,m) else None,
                      turn=int(o<0) if o is not None and p and p>0 else None,
                      op_failure=sign(o,pair(second)[0][1]),
                      fcf_failure=sign(fcf(now),fcf(pair(second))))
        days = []
        present = 0
        for i,d in enumerate(interim,1):
            periods = pair(d,forbid_sales=us and i==2 and c in ('0000099250','0000110019'))
            warning = strict_flag(variations(periods)['margin'])
            answer[f'next{i}_event']=warning
            answer[f'next{i}_date']=d.get('filed','')
            answer[f'next{i}_url']=d.get('url','')
            present += warning is not None
            if warning: days.append(d['filed'])
        answer.update(first_date=min(days,default=''),first_days=(ts(min(days))-decision).days if days else None,
                      full_grid=int(present==3))
        if us:
            liquid,due = num(first.get('liquid')),num(first.get('due'))
            items = {s for q in events for s in q['items'].split()}
            complete = events and all(q['complete']=='1' for q in events)
            same = set(first.get('tags','').split()) & set(first.get('prev_tags','').split())
            prev_sales = num(first.get('prev_sales'))
            answer.update(shortfall=int(liquid<due) if None not in (liquid,due) and min(liquid,due)>=0 else None,
                          cashflip=int(cash<0) if cash is not None and prior and prior>0 else None,
                          stress5=int(20*(prior-cash)>=prev_sales) if same and prev_sales and prev_sales>0 and None not in (cash,prior) else None,
                          insolvent=int('1.03' in items) if complete else None, trigger=int('2.04' in items) if complete else None)
            # The historical unchanged-basis control uses the as-tagged originals.
            first_uncorrected = original[1]
            prior_doc = original[0]
            if set(first_uncorrected.get('prev_tags','').split()) & set(prior_doc.get('tags','').split()):
                ref = [num(first_uncorrected.get('prev_'+t)) for t in ('sales','op')]
                old = [num(prior_doc.get(t)) for t in ('sales','op')]
                answer['strict'] = int(ref==old) if None not in ref+old and min(ref[0],old[0])>0 else None
            else: answer['strict'] = None
        else:
            expected = pair(original)[0][:2]
            answer['strict'] = int(expected==(s,p)) if None not in (*expected,s,p) else None
    for f,val in answer.items(): check(row,f,val,k)
    return label

def us_audit(test):
    current = rows(US16/'inputs.csv')
    extras = {r['acc']:r for r in rows(US17/'inputs_facts.csv')}
    fixes = {r['acc']:r for r in rows(US17/'printed_sources.csv')}
    def copied(d):
        r = dict(d)
        if d.get('acc') in fixes:
            for k in ('sales','prev_sales','ytd_sales','prev_ytd_sales'):
                raw = fixes[d['acc']][k+'_thousands']
                if raw and num(d.get(k)) is not None: r[k]=str(int(raw)*1000)
        return r
    inputs = {(r['cik'],int(r['year']),r['period']):copied(r|extras.get(r['acc'],{})) for r in current}
    tgt = {(r['cik'],int(r['year']),r['period']):r for r in rows(US16/'later.csv')}
    in_june = {(r['cik'],int(r['year'])):r for r in rows('us_june_input.csv')}
    out_june = {(r['cik'],int(r['year'])):r for r in rows('us_june_target.csv')}
    x19 = {(r['cik'],int(r['year'])):r for r in rows(US19/'inputs.csv')}
    members = defaultdict(list)
    for r in rows(US19/'sector_inputs.csv'):
        members[r['target'],int(r['origin'])].append((r['peer'],r))
    events = defaultdict(list)
    for r in rows(US17/'later_events.csv'): events[r['cik'],int(r['year'])].append(r)
    ledger = rows(US16/'ledger.csv')
    for r in rows(US19/'native.csv'):
        group = [v for v in ledger if v['h']==r['horizon']]
        method=r['model']
        direct = [v for v in group if v[method] and v['actual']]
        for f,val in [('attempts',len(group)),('graded',len(direct)),('correct',sum(v[method]==v['actual'] for v in direct)),
                      ('negative',sum(v[method]=='down' for v in direct))]: check(r,f,val)
    native = {(r['cik'],int(r['year'])):r for r in ledger if r['h']=='future'}
    legacy, written, prints = (first_source(rows(path)) for path in (US18/'calls.csv',US17/'predictions.csv',US17/'printed_check.csv'))
    prev = first_source(rows(US19/'ledger.csv'))
    assert set(native)==set(prev)==set(test)
    graph = defaultdict(set)
    for ref in ledger:
        for i in ref['peers'].split():
            graph[ref['cik']].add(i)
            graph[i].add(ref['cik'])
    visited = set()
    components = set()
    for c in graph:
        if c in visited: continue
        group, queue = set(), [c]
        while queue:
            i = queue.pop()
            if i in group: continue
            group.add(i)
            queue.extend(graph[i]-group)
        visited.update(group)
        labels = {r['group'] for (key,y),r in test.items() if key in group}
        if not labels: continue
        assert len(labels)==1 and labels.issubset(group) and not labels.intersection(components)
        components.update(labels)
    assert len(components)==61
    for (c,y),row in test.items():
        k = (c,y)
        ref = native[k]
        assert ref['peers']==prev[k]['members'] and ref['sic']==row['sector'] and prev[k]['cluster']==row['group']
        sic = int(ref['sic'])
        block = 'I' if 4000<=sic<=4999 else 'C' if sic>=5000 or str(sic).startswith(('20','21','23','27','283')) else 'M'
        assert row['block']==block and row['fold']=='-1'
        docs = dict(q1=inputs[c,y,'Q1'],q2=in_june[k],q3=inputs[c,y,'Q3'],nine=inputs[c,y,'Q3'],
                    annual=inputs[c,y-1,'FY'],previous=inputs[c,y-2,'FY'])
        vals = {v:pair(d,v=='nine',v=='q2' and c in ('0000099250','0000110019')) for v,d in docs.items()}
        peers = members[k]
        assert [i for i,_ in peers]==ref['peers'].split() and all(d['accepted'][:10]<=row['decision'] for _,d in peers)
        if len({docs['q3']['acc']} | {d['acc'] for _,d in peers})!=len(peers)+1: peers=[]
        controls = us_controls(row,k,x19[k],x19.get((c,y-1),{}),ref,legacy[k],written[k],prints)
        answer = forecast(k,row,docs,vals,peers,controls)
        for f,other in [('q3','q3own'),('nine','nineown'),('annual','annual'),('peer','sectorcall')]:
            check(prev[k],other,answer[f],k)
        for f in controls: assert row[f]==prev[k][f],(f,k)
        first = tgt[c,y+1,'FY']
        after = tgt.get((c,y+2,'FY'),{}) if y<=2023 else {}
        qs = [copied(tgt[c,y+1,'Q1']),out_june[c,y+1],inputs.get((c,y+1,'Q3'),{})]
        grade(k,row,copied(first),after,qs,(tgt[c,y,'FY'],first),events[k])
        for f in ('actual','severe','turn','lower_op','lower_net','strict','stress5','cashflip','shortfall','insolvent','trigger','missing'):
            assert row[f]==prev[k][f],(k,f)
    print('US direct rows',len(test),'native panels',len(rows(US19/'native.csv')))

def br_audit(test,training):
    facts = {}
    for nm in ('train_input','first_input','second_input','train_target','target'):
        for r in rows('br_'+nm+'.csv'):
            ident = (r['id'],int(r['year']),r['period'])
            assert facts.setdefault(ident,r)==r
    roster = {(r['id'],int(r['year'])):r for r in rows('roster.csv')}
    assert set(test).isdisjoint(training) and set(test)|set(training)==roster.keys()
    groups = defaultdict(list)
    for (c,y),ref in roster.items():
        d = facts[c,y,'q3']
        if variations(pair(d))['margin'] is not None: groups[y,ref['sector']].append((c,d))
    for (c,y),row in (test|training).items():
        k = (c,y)
        rec = roster[k]
        assert all(row[f]==rec[f] for f in ('name','sector','fold','block')) and row['group']==rec['sector']
        docs = {p:facts[c,y,p] for p in PERIODS[:4]}
        docs.update(annual=facts[c,y-1,'fy'], previous=facts.get((c,y-2,'fy'),{}),oldnine=facts[c,y-1,'nine'])
        def sig(d): return tuple(d[k] for k in ('sales','op','prev_sales','prev_op'))
        by_amount = {}
        for i,d in groups[y,rec['sector']]:
            if i!=c and sig(d)!=sig(docs['q3']): by_amount.setdefault(sig(d),(i,d))
        forecast(k,row,docs,{p:pair(d) for p,d in docs.items()},list(by_amount.values()),{})
        if k in training:
            grade(k,row,facts[c,y+1,'fy'],{},[],[],[],True)
            assert y<=2015
        else:
            qs = [facts[c,y+1,p] for p in PERIODS[:3]]
            nextfy = facts[c,y+2,'fy'] if y<=2019 else {}
            grade(k,row,facts[c,y+1,'fy'],nextfy,qs,facts[c,y,'fy'],[])
            assert row['missing']==facts[c,y+1,'fy']['problem']
    print('Brazilian training and evaluation rows',len(training),len(test))

def tree_check(tree, x, y, depth=0):
    n,yes=len(y),int(y.sum())
    assert (tree['rows'],tree['events'],tree['vote'])==(n,yes,int(yes*2>=n))
    best = None
    if depth<2:
        for j in range(x.shape[1]):
            vals = sorted(set(x[:,j]))
            for a,b in zip(vals,vals[1:]):
                mask = x[:,j]<=a
                n1 = int(mask.sum())
                if min(n1,n-n1)<20: continue
                y1 = int(y[mask].sum())
                # Maximizing the reduction in weighted Gini impurity amounts to
                # minimizing this exact rational sum of class-pair products.
                loss = F(y1*(n1-y1),n1)+F((yes-y1)*(n-n1-yes+y1),n-n1)
                if loss>=F(yes*(n-yes),n): continue
                if best is None or loss<best[0]: best = (loss,j,(a+b)/2)
    if best is None:
        assert 'column' not in tree
        return lambda z:int(2*yes>=n)
    loss,j,middle = best
    assert tree['column']==j and abs(tree['threshold']-middle)<1e-10
    mask = x[:,j] <= middle
    left = tree_check(tree['left'],x[mask],y[mask],depth+1)
    right = tree_check(tree['right'],x[~mask],y[~mask],depth+1)
    return lambda z:left(z) if z[j]<=middle else right(z)

def fitted(training,held):
    records = json.loads((ROOT/'fits.json').read_text())
    fields = ('q3_margin','q3_pp','nine_pp','q3_sales')
    def vector(r): return np.array([float(r[f]) for f in fields]) if all(r[f] for f in fields) else None
    model = {}
    for fold in ('-1','0','1','2'):
        for block in ('all','M','I','C'):
            sub = [r for r in training if r['actual'] and r['fold']!=fold and (block=='all' or r['block']==block) and vector(r) is not None]
            issuers = {r['id'] for r in sub}
            assert issuers.isdisjoint(r['id'] for r in held if r['fold']==fold)
            x = np.array([vector(r) for r in sub])
            y = np.array([int(r['actual']) for r in sub])
            spec = records[fold+block]
            assert (len(issuers),len(y),y.sum())==(spec['issuers'],spec['rows'],spec['declines'])
            v = np.arcsinh(x)
            center = v.mean(axis=0)
            sd = v.std(axis=0)
            if len(issuers)<30 or 0 in sd or len(set(y))<2:
                assert 'coef' not in spec
                continue
            np.testing.assert_allclose(center,spec['center'],rtol=1e-10)
            np.testing.assert_allclose(sd,spec['scale'],rtol=1e-10)
            X = np.column_stack((np.ones(len(v)),(v-center)/sd))
            def fun(b):
                scores = X@b
                return (np.logaddexp(0,scores)-y*scores).sum()+b[1:]@b[1:]/2
            def grad(b): return X.T@(expit(X@b)-y)+np.r_[0.,b[1:]]
            assert np.max(abs(grad(np.array(spec['coef']))))<1e-8
            optimum = minimize(fun,np.zeros(5),jac=grad,method='BFGS',tol=1e-10)
            np.testing.assert_allclose(optimum.x,spec['coef'],rtol=0,atol=5e-7)
            model[fold+block] = optimum.x,center,sd,tree_check(spec['tree'],x,y)
    for r in held:
        vec = vector(r)
        for key,family in [('industry',r['block']),('logit','all')]:
            test = model.get(r['fold']+family)
            if vec is None or test is None:
                check(r,key,None)
                if family=='all': check(r,'tree',None)
                continue
            coef,mu,sd,tree = test
            score = np.r_[1.,(np.arcsinh(vec)-mu)/sd]@coef
            check(r,key,int(score>=0),r['id'])
            if family=='all':check(r,'tree',tree(vec),r['id'])
    print('Refitted',len(model),'of',len(records),'models. Learner calls',3*len(held))

if __name__=='__main__':
    import sys
    data,train = rows('ledger.csv'), rows('training.csv')
    def indexed(data): return {(r['id'],int(r['year'])):r for r in data}
    us = indexed([r for r in data if r['sample']=='US'])
    br = indexed([r for r in data if r['sample']=='BR'])
    assert len(us)==781 and len(br)==1185
    assert strict_flag(F(-1,2))==0 and strict_flag(F(-50001,100000))==1
    for test in sys.argv[1:] or ('us','br','models'):
        if test=='us': us_audit(us)
        elif test=='br': br_audit(br,indexed(train))
        elif test=='models': fitted(train,data)
    print('Cell checks',sum(checks.values()))
