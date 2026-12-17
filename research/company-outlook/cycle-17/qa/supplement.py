"""Challenge the disclosed selection, denominators, incremental warnings and additional tests."""
from statistics import mean, median
from math import isclose
from collections import Counter
from audit import read, old, D
from aggregates import sets, core, compare

filings={(r['cik'],int(r['year'])):r for r in read('inputs',old) if r['period']=='Q3'}
future={(r['cik'],int(r['year'])):r for r in sets['future']}
original={(r['cik'],int(r['year'])):r for r in read('guidance')}
new={(r['cik'],int(r['year'])):r for r in read('guide_transfer')}
notes={(r['cik'],int(r['year'])):r for r in read('backlog_notes')}
selected={'0000029002','0001463101'}
assert set(original)=={k for k in future if k[0] in selected}
assert set(new)=={k for k,r in future.items() if r['sector']=='3674' and k[0] not in selected}
assert len(original)==9 and len(new)==12


def verify(r,fields):
    for key,expected in fields.items():
        actual=r[key]
        if expected is None:
            ok=actual==''
        elif type(expected)==str:
            ok=expected==actual
        else:
            ok=actual!='' and isclose(float(expected),float(actual),rel_tol=1e-12,abs_tol=1e-10)
        assert ok,(r.get('name'),r.get('method'),r.get('year'),key,expected,actual)


def check_common(r):
    k=(r['cik'],int(r['year']))
    origin=future[k]
    verify(r,{a:b for a,b in origin.items() if a in r})
    return k


def midpoint(r):
    return (D(r['low'])+D(r['high']))/2


guided=read('guided_cases')
for r in guided:
    c,y=key=check_common(r)
    verify(r,original[key])
    q=D(filings[key]['sales'])/10**6
    l,h,v=map(D,(r['low'],r['high'],r['result']))
    valid=key not in {('0000029002',2020),('0001463101',2021)}
    assert f'{y}-09-30'<r['guided']<=f'{y}-12-12'<r['released']<=f'{y+1}-03-31'
    assert l<h and q>0 and v>0
    m=midpoint(r)
    prior=original.get((c,y-1))
    if prior and not prior['basis'].startswith('excluded'):
        assert prior['released']<r['guided']
        offset=(D(prior['result'])-midpoint(prior))/D(prior['quarter'])
        adjusted=m+q*offset
    else:
        adjusted=offset=None
    verify(r,dict(base=q,mid=m,quarter=q,sequential=int(v<q),corrected=adjusted,
                  comparable=int(valid),range_hit=int(l<=v<=h) if valid else None,
                  guide_down=None if key==('0000029002',2020) else int(m<q),
                  prior_miss=None if offset is None else int(offset<0)))
    for k,point in [('base',q),('mid',m),('corrected',adjusted)]:
        tested=valid and point is not None
        verify(r,{k+'_error':100*(point-v)/q if tested else None,
                  k+'_down':int(point<q) if tested else None})

transfer=read('transfer_cases')
for r in transfer:
    c,y=key=check_common(r)
    verify(r,new[key])
    assert f'{y}-09-30'<r['filed']<=f'{y}-12-12'
    q=D(filings[key]['sales'])/10**6
    m=midpoint(r) if r['status']=='available' else None
    verify(r,dict(quarter=q,mid=m,guide=int(m<q) if m is not None else None))

# Original Enphase, Diodes, nLIGHT and IPG results releases. Dollars in millions.
for key,bounds in [(('0000029002',2023),('404.647','315.25','334.75','322.699')),
                   (('0001463101',2023),('551.082','300','350','302.570'))]:
    verify(original[key],dict(zip(('quarter','low','high','result'),map(D,bounds))))
verify(new['0001111928',2020],dict(low=290,high=320))
verify(new['0001124796',2020],dict(low=59,high=65))


def near(note):
    total=D(note['amount_usdm'])
    if note['near_usdm']:
        return D(note['near_usdm'])
    if note['after_usdm']:
        return total-D(note['after_usdm'])
    if note['near_pct']:
        return total*D(note['near_pct'])*D(note['consolidated_pct'] or 100)/10000
    return None


backlog=read('backlog')
assert {(r['cik'],int(r['year'])) for r in backlog}=={k for k,r in future.items() if r['sector'].startswith('16')}
for r in backlog:
    c,y=key=check_common(r)
    a,b=notes.get((c,y-1)),notes.get(key)
    verify(r,dict(filed=filings[key]['filed'],prior_filed=filings[c,y-1]['filed']))
    if a is None or b is None:
        assert c=='0000080035'
        verify(r,dict(total=None,prior=None,prior12=None,near12=None,near_down=None,total_down=None))
        continue
    assert b['definition']==a['definition']==r['basis']
    t,u=D(b['amount_usdm']),D(a['amount_usdm'])
    v,w=near(b),near(a)
    verify(r,dict(total=t,prior=u,prior12=w,near12=v,total_down=int(t<u),
                  near_down=None if None in (v,w) else int(v<w)))
    for old_amt,near_amt in [(u,w),(t,v)]:
        assert near_amt is None or 0<=near_amt<=old_amt

for y,tot,s,co in [(2020,12795,31,87),(2021,14759,26,92)]:
    verify(notes['0001357615',y],dict(amount_usdm=tot,near_pct=s,consolidated_pct=co))
    bounds=[tot*(s+j)*(co+j)/10000 for j in [-.5,.5]]
    print('KBR',y,'conditional nearest-point bounds',bounds)
for y,tot,val in [(2021,'672.506','207.4'),(2022,'352.723','168.2')]:
    verify(notes['0001136294',y],dict(amount_usdm=D(tot),near_usdm=D(val)))

for r in read('guided_metrics'):
    if r['sample']=='warning':
        verify(r,compare(guided,r['method'],'q3own','actual',True))
    else:
        sub=[t for t in guided if t['comparable']=='1' and t[r['sample']]!='']
        ref='mid_down' if r['sample']=='corrected' else 'base_down'
        verify(r,compare(sub,r['method'],ref,'sequential',True))
        errors=[abs(D(t[r['method'].replace('_down','_error')])) for t in sub]
        verify(r,dict(mae_pct_q3=mean(errors)))
for filename,rows in [('transfer_metrics',transfer),('backlog_metrics',backlog)]:
    for r in read(filename):
        verify(r,compare(rows,r['method'],r['reference'],'actual',True))

fields=['raw','wip','finished','inventory','stockup','annual','q3own','v6','v7']
for r in read('probes'):
    selection,k,b=r['slice'],r['method'],r['reference']
    rows=list(future.values())
    if selection in ['manufacturing','other']:
        rows=[t for t in rows if (2000<=int(t['sector'])<=3999)==(selection=='manufacturing')]
    elif selection!='all':
        rows=[t for t in rows if t[selection]=='1']
    if r['kind']=='matched':
        rows=[t for t in rows if all(t[x] for x in fields)]
    verify(r,compare(rows,k,b,'actual',True))
    counts=Counter((t['actual'],t[b],t[k]) for t in rows)
    verify(r,dict(new_tp=counts['1','0','1'],lost_tp=counts['1','1','0'],
                  new_fp=counts['0','0','1'],removed_fp=counts['0','1','0']))

for r in read('other_common')+read('nowcast'):
    target=r.get('target','actual')
    if target.endswith('_failure'):
        key=target.split('_')[0]
        ref=key+'_last'
        columns=['q3own','annual','v6','v7','always','never',ref,key+'_both']
    else:
        columns=core
        ref='q3own' if target!='actual' else 'nineown'
    batch=[t for t in sets[r['horizon']] if all(t[k] for k in columns)]
    verify(r,compare(batch,r['method'],ref,target,True))

for r in read('outliers'):
    h,k,method=r['horizon'],r['target'],r['method']
    cols=[k+'_'+f for f in ('q3','annual','trend','out')]
    batch=[t for t in sets[h] if all(t[f] for f in cols)]
    def loss(t,col):
        return abs(D(t[col])-D(t[k+'_out']))
    costs=[loss(t,method) for t in batch]
    base=[loss(t,k+'_q3') for t in batch]
    largest=batch[costs.index(max(costs))]
    verify(r,dict(peak=max(costs),median=median(costs),mae=mean(costs),n=len(costs),share_pct=100*max(costs)/sum(costs),
                  biggest=largest['name'],year=largest['year'],source=largest['url'],result=largest['outcome'],
                  better=sum(x<y for x,y in zip(costs,base)),worse=sum(x>y for x,y in zip(costs,base))))
print('Q4 releases, sector transfer, backlog, matched controls, inventory challenges and growth outliers pass')

# Later sensitivity tests on prior reports, outside the main comparison.
from audit import amount, require, maybe
annuals={(r['cik'],int(r['year'])):r for r in read('inputs',old) if r['period']=='FY'}
longs={(r['cik'],int(r['year'])):r for r in sets['long']}
invest=read('reinvestment')
assert len(longs)==len(invest)==619 and set(longs)=={(r['cik'],int(r['year'])) for r in invest}


def matched_capital(early,late):
    require(set(early['tags'].split()) & set(late['prev_tags'].split()))
    for f in ['sales','op','assets','funds','due','debt']:
        require(amount(early,f)==amount(late,'prev_'+f))
    require(amount(early,'sales')>0)
    def calc(t):
        a,c,l,d=[amount(t,f) for f in ['assets','funds','due','debt']]
        require(min(a,c,l,d)>=0 and a+d>c+l)
        return a+d-(c+l),amount(t,'op')
    return calc(early)+calc(late)


for r in invest:
    c,y=r['cik'],int(r['year'])
    master=longs[c,y]
    oldfy,newfy=annuals[c,y-2],annuals[c,y-1]
    verify(r,{k:v for k,v in master.items() if k in r})
    verify(r,dict(start_url=oldfy['url'],last=master['op_last'],average=master['capital'],failure=master['op_failure']))
    amounts=maybe(lambda:matched_capital(oldfy,newfy))
    changes=dict.fromkeys(['falling','negative','incremental_pct','below_start'])
    if amounts:
        assert oldfy['filed']<newfy['filed']<=f'{y}-12-12'
        k0,p0,k1,p1=amounts
        verify(r,dict(k0=k0,k1=k1,op0=p0,op1=p1))
        if k0<k1:
            incremental=(p1-p0)/(k1-k0)
            assert (incremental<0)==(p1<p0)
            assert (incremental<p0/k0)==(p1/k1<p0/k0)
            changes=dict(falling=int(p1<p0),negative=int(incremental<0),incremental_pct=100*incremental,
                         below_start=int(p1/k1<p0/k0))
    verify(r,changes)
    assert bool(r['problem'])==(changes['falling'] is None)
main=[r for r in invest if r['negative'] and r['last']]
assert len(main)==190 and sum(bool(r['failure']) for r in main)==173
for r in read('reinvestment_metrics'):
    batch=main if r['sample']=='positive_delta' else [t for t in main if t['average']]
    verify(r,dict(origins=len(longs),**compare(batch,r['method'],'last','failure',True)))

archive=old.parent/'cycle-14'/'finance'
rates={r['source']:r for r in read('commercial',archive)}
documents={r['source']:r for r in read('sources',archive)}
organic=read('organic')
assert len(organic)==14 and {(r['issuer'],int(r['year'])) for r in organic}=={(i,y) for i in ['PG','KMB'] for y in range(2019,2026)}
for r in organic:
    event=r['issuer']+r['year']
    start=r['issuer']+str(int(r['year'])-1)
    a,b=documents[start],documents[event]
    assert b['period_start']<=a['filed']<b['period_end']<b['filed']
    verify(r,dict(origin=a['filed'],source=a['url'],released=b['filed'],outcome=b['url'],horizon='underway'))
    f=rates[start]
    result=D(rates[event]['organic']) if rates[event]['scope']==f['scope'] else None
    baseline=D(f['organic'])
    def flags(v):
        return (None,None) if v is None else (int(v<0),int(v<baseline))
    forecast=maybe(lambda:mean([amount(f,'guide_low'),amount(f,'guide_high')]))
    loss,slow=flags(result)
    verify(r,dict(down=loss,slower=slow,result=result))
    for col,v in dict(guide=forecast,reported=D(f['reported']),organic=baseline,flat=D(0)).items():
        loss,slow=flags(v)
        error=None if result is None or v is None else abs(result-v)
        verify(r,{col:v,col+'_down':loss,col+'_slower':slow,col+'_error':error})
shared=[t for t in organic if t['guide_error']]
assert len(shared)==12 and [(r['issuer'],r['year']) for r in shared if r['down']=='1']==[('KMB','2021')]
for r in read('organic_metrics'):
    target,method=r['target'],r['method']
    column=method.split('_')[0]+'_error'
    verify(r,dict(total=len(organic),mae=mean(D(t[column]) for t in shared),
                  **compare(shared,method,'organic_'+target,target,False)))
print('Later sensitivities pass on 173 reinvestment outcomes and 12 matched organic growth reports')

# Check the post-review controls on common denominators and all four kinds of switch.
from aggregates import methods
controls=read('controls')
panels={'simple':['q3own','annual'],'full':core}
assert len(controls)==516
assert {(r['sample'],r['method'],r['reference']) for r in controls}=={
    (sample,m,b) for sample,cols in panels.items() for m in methods[10:] for b in cols}
fields='groups years lo hi dlo dhi miss_lo miss_hi fp_lo fp_hi'.split()
paired_intervals=0
for r in controls:
    m,b=r['method'],r['reference']
    available=[t for t in sets['future'] if all(t[k] for k in panels[r['sample']])]
    graded=[t for t in available if t[m] and t['actual']]
    pattern=Counter(t['actual']+t[m]+t[b] for t in graded)
    scheduled=b in ('q3own','annual')
    expected=compare(available,m,b,'actual',scheduled)
    if not scheduled:
        expected.update(dict.fromkeys(fields))
    else:
        paired_intervals+=sum(expected[key] is not None for key in fields[2::2])
    verify(r,dict(horizon='future',issuers=len({t['cik'] for t in graded}),
                  newly_caught=pattern['110'],lost_detections=pattern['101'],
                  new_alarms=pattern['010'],removed_alarms=pattern['001'],
                  **expected))
    if m=='wip' and b=='annual' and r['sample']=='full':
        verify(r,dict(n=137,tp=40,fn=22,base_fn=22,fp=34,base_fp=30,newly_caught=14,lost_detections=14))
assert paired_intervals==672
print('516 further controls pass, including all 672 intervals from 5,000 crossed draws')

# Section totals transcribed from issuer statements in USD thousands.
# Original Q3 releases report three-month and nine-month columns separately.
import audit
audit.prepare()
tg,nw='0000099250','0000110019'
printed={
    (tg,2018,'FY'):[2059881,1775005],(tg,2019,'FY'):[2452742,2059881],
    (tg,2020,'FY'):[2504313,2452742],(tg,2021,'FY'):[2654800,2504313],
    (tg,2019,'Q3'):[645716,501410,1832620,1472321],
    (tg,2020,'Q3'):[625955,645716,1869014,1832620],
    (tg,2021,'Q3'):[665885,625955,1940901,1869014],
    (tg,2020,'Q1'):[627368,597093],(tg,2021,'Q1'):[643777,627368],(tg,2022,'Q1'):[686468,643777],
    (nw,2020,'FY'):[449482,444422],(nw,2021,'FY'):[443558,449482],
    (nw,2021,'Q3'):[108610,110475,329426,335672],(nw,2022,'Q1'):[113819,112894]}
sales_fields=['sales','prev_sales','ytd_sales','prev_ytd_sales']
published=read('printed_sources')
assert len(printed)==len(published)==14
for row in published:
    key=row['cik'],int(row['year']),row['period']
    raw=printed[key]
    verify(row,{f+'_thousands':v for f,v in zip(sales_fields,raw)})
    copies=[book[key] for book in (audit.origins,audit.final) if key in book]
    assert copies
    for t in copies:
        verify(row,{field:t[field] for field in ['url','acc','filed']+sales_fields})
        for field,v in zip(sales_fields,raw):
            t[field]=str(1000*v)
checks={(x['horizon'],x['cik'],int(x['year'])):x for x in read('printed_check')}
assert len(checks)==30
unlinked=set()
checked={}
for h in ('q1','current','future','long'):
    checked[h]=[]
    for original_case in sets[h]:
        t=original_case.copy()
        checked[h].append(t)
        c,y=t['cik'],int(t['year'])
        if c not in (tg,nw):
            continue
        unlinked.add(t['cluster'])
        status=checks.pop((h,c,y))
        verify(status,{k:t[k] for k in ['url','base_url','outcome','name']})
        q,prior,fy=[audit.origins[c,a,k] for a,k in ((y,'Q3'),(y-1,'Q3'),(y-1,'FY'))]
        actual=audit.final[audit.locate(h,c,y)]
        measurements={'q3own':lambda:audit.change(q),'nineown':lambda:audit.change(q,prefix='ytd_'),
                      'annual':lambda:audit.change(fy),'actual':lambda:audit.change(actual),
                      'early':lambda:audit.forecast(h,q,prior,fy,'op')}
        for k,f in measurements.items():
            verify(status,{k+'_tagged':t[k]})
            delta=f() if t[k] else None
            t[k]=str(audit.down(delta)) if delta is not None else ''
            verify(status,{k+'_printed':t[k],k+'_printed_pp':delta})
        if t['actual']:
            s,p,u,v=audit.two(actual,'op')
            t['severe']=str(int(t['actual']=='1' and v>0>p))
            verify(status,dict(margin=100*p/s,prior_margin=100*v/u))
assert len(unlinked)==1 and not checks
sensitivity=read('scope_metrics')
assert len(sensitivity)==272
for row in sensitivity:
    style,h=row['sample'],row['horizon']
    panel=checked[h]
    if style!='printed':
        panel=[r for r in panel if r['cluster'] not in unlinked]
    if style!='omit_linked_paired':
        panel=[r for r in panel if all(r[k] for k in core)]
    verify(row,compare(panel,row['method'],'q3own','actual',style!='omit_linked_paired'))
    if style!='omit_linked_paired' and row['method']=='early':
        print(style,h,row['n'],row['tp'],row['fp'],row['fn'],row['tn'],row['delta'])
print('14 printed totals and comparatives, 30 cases, 272 linked or printed comparisons pass')
