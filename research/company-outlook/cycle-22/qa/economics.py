"""Independent consistency, temporal and denominator checks on explanatory studies."""
from claims import D, Counter, Path, filehash, order, norm, equal, read
from claims import us_inputs, chinese_inputs
from datetime import date
from collections import defaultdict

def check(row,field,value,tol=D('0.00000051')):
    reported=row.get(field)
    assert equal(value,reported) or (reported and abs(D(reported)-D(value))<=tol),(row.get('id',''),row.get('year',''),field,value,reported)

def keyed(f):
    rows=list(read(f+'.csv'))
    out={order(r):r for r in rows}
    assert len(rows)==len(out)
    return out

def clocks():
    for p in ['qa/preserved.txt','qa/retrieved.txt','qa/first_read.txt']:
        for row in Path(p).read_text().splitlines():
            if len(row.split('  ')[0])==64 and '  ' in row:
                digest,name=row.split('  ')
                if name=='qa/outcomes.py':continue # compare code added after first_read
                assert filehash(name)==digest,name
    print('Local receipts and locked files preserved. The outcome comparator was added after first reading.')

def investigations():
    main=keyed('qa/primary')
    full=keyed('qa/expectations')
    recovered=keyed('layout_recovered')
    assert {k for k in main if main[k]!=full[k]}==set(recovered) and len(recovered)==5
    for k,row in recovered.items():
        for col in 'sales prev_sales op prev_op net prev_net actual severe delta op_failure out_netmargin out_net'.split():
            assert equal(row[col],full[k][col]),(k,col,row[col],full[k][col])
    for r in read('diagnostic_panels.csv'):
        if r['panel']=='extended' and r['ref']=='pressure':
            assert int(r['n'])==144 and int(r['ref_tp'])==52 and int(r['ref_fp'])==74
    calls=keyed('predictions')
    cases=keyed('investigations')
    assert main.keys()==cases.keys()==calls.keys()
    counts=Counter()
    for k,r in cases.items():
        m=main[k]
        for field,source in zip('category actual severe disagreement economic_switch'.split(),'initial_flag actual severe disagree economic_switch'.split()):
            assert equal(r[field],m[source]),(k,field,r[field],m[source])
        assert r['date']==calls[k]['decision'] and r['decision_evidence']<=r['date']
        if r['first_update']:assert r['first_update']>r['date']
        if r['annual_date']:assert r['annual_date']>r['date']
        o,s=norm(r['q3_op']),norm(r['q3_sales'])
        if o!=None and s!=None:
            assert o==norm(calls[k]['raw_op']) and s==norm(calls[k]['raw_sales'])
            check(r,'price_hit',100*o/s if o>0 and s>0 else None)
            check(r,'cost_hit',100*o/(s-o) if s>o>0 else None)
            check(r,'already_loss',-o if o<=0 else None)
            counts['operating']+=1
        if m['actual']:
            require=D(m['sales'])*(D(m['prev_op'])/D(m['prev_sales'])-D('.005'))
            check(r,'required_profit',require)
            check(r,'clearance',D(m['op'])-require)
            assert (D(r['clearance'])<0)==(r['actual']=='1')
            counts['boundary']+=1
        else:assert not r['required_profit'] and not r['clearance']
    print('Issuer investigations',len(cases),counts,'additional publication layouts',len(recovered))
    return {k:v for k,v in main.items() if calls[k]['sample']=='US'}

def finance(us):
    fp={k for k,r in us.items() if r['initial_flag']=='fp'}
    severe={k for k,r in us.items() if r['initial_flag']=='severe_miss'}
    disagreement={k for k,r in us.items() if r['disagree']=='1'}
    switches={k for k,r in us.items() if r['economic_switch']=='1'}
    context=keyed('finance/context')
    more=keyed('finance/additional')
    assert (len(fp),len(severe),len(disagreement))==(332,2,298)
    assert fp=={k for k,r in context.items() if r['reason']=='false'}
    assert severe=={k for k,r in context.items() if r['reason']=='miss'}
    assert disagreement<=context.keys()|more.keys() and not context.keys()&more.keys()
    extra=keyed('finance/extra')
    assert set(extra)==switches-set(context)-set(more)
    assert set(context)|set(more)|set(extra)<=us.keys()
    checks=Counter()
    for k,r in {**context,**more,**extra}.items():
        assert r['q3_date']<=r['decision'] and r['accepted'][:10]<=r['decision']
        if 'note_accepted' in r:assert r['note_accepted'][:10]<=r['decision']
        assert r['en'] and r['he'] and r['lines']
        for t in ['next1_date','published']:
            if r.get(t):assert r[t]>r['decision']
        if k not in context:continue
        for tag in ('','prior_'):
            for name,expr in [('fcf',[('cfo',1),('ppe',-1)]),('fcf_ex_three',[('cfo',1),('ppe',-1),('ar_use',1),('inv_use',1),('ap_source',-1)])]:
                if all(norm(r[tag+col])!=None for col,_ in expr):
                    check(r,tag+name,sum(sign*D(r[tag+c]) for c,sign in expr))
                    checks[name]+=1
                else:assert not r[tag+name]
    print('US context and additional evidence',len(context),len(more),'old disagreements',len(disagreement),'extra switch leads',len(extra),checks)
    sources=list(read('finance/sources.csv'))
    for r in sources:
        assert (r['known']=='1')==(max(r['filed'],r['accepted_utc'][:10])<=r['decision'])
        assert r['accession'].replace('-','') in r['url'] and r['lines']
    print('Deep primary source links by decision availability',Counter(r['known'] for r in sources))
    base=keyed('finance/comparison_year')
    assert set(base)=={k for k,v in us.items() if v['initial_flag'] in ('fp','tp','severe_miss','fn','tn')}
    checked=Counter()
    for k,r in base.items():
        assert all(equal(r[c],us[k][c]) for c in 'actual severe op sales prev_op prev_sales published outcome'.split())
        if r['unavailable']:continue
        assert r['decision']<r['base_date']<r['published']
        for f in ('sales','op'):
            assert D(r['nine_prior_'+f])==D(r['old_nine_'+f]) and D(r['base_'+f])==D(r['prev_'+f]) and D(r['fy_'+f])==D(r['base_prior_'+f])
        assert D(r['fy_sales'])>D(r['nine_prior_sales'])
        def trailing(f):return D(r['nine_'+f])+D(r['fy_'+f])-D(r['old_nine_'+f])
        tr=100*trailing('op')/trailing('sales')
        prior,current,old=[100*D(r[p+'op'])/D(r[p+'sales']) for p in ['prev_','','fy_']]
        check(r,'trailing_less_old_annual_pp',tr-old)
        check(r,'comparison_less_trailing_pp',prior-tr)
        check(r,'target_less_trailing_pp',current-tr)
        check(r,'actual_delta_pp',current-prior)
        before=prior<tr-D('.5')
        after=current<tr-D('.5')
        check(r,'deeper_than_trailing',int(after))
        check(r,'base_fall',int(before))
        checked['all']+=1
        if k in fp:
            checked['false']+=1
            checked['both']+=int(before and after)
            checked['base']+=int(before)
            checked['target']+=int(after)
    assert tuple(checked[k] for k in ('all','false','base','target','both'))==(495,240,90,36,33)
    print('Trailing bridge',checked)
    later=keyed('finance/later')
    assert set(later)=={(c,y) for (c,y),r in us.items() if r['initial_flag'] in ['fp','tn'] and us.get((c,y+1),{}).get('initial_flag') in ('fp','tn','tp','fn','severe_miss')}
    n=Counter()
    for (c,y),r in later.items():
        row,nxt=us[c,y],us[c,y+1]
        assert r['next_cut']<r['date']<r['next_date'] and r['date']==row['published'] and r['next_date']==nxt['published']
        assert r['event']==nxt['actual'] and r['serious']==nxt['severe']
        assert (r['recast']=='1')==any(D(row[f])!=D(nxt['prev_'+f]) for f in ['op','sales'])
        n[r['warn'],r['serious']]+=1
    print('Consecutive non-event observations, first classification unavailable at next cutoff',n)

def studies():
    charges=list(read('finance/charges.csv'))
    assert len(charges)==13
    for r in charges:
        prior,later=[D(r[p+'_oi'])+D(r[p+'_add']) for p in ['prior','later']]
        check(r,'prior_oi_plus',prior)
        check(r,'later_oi_plus',later)
        change=100*(later/D(r['later_sales'])-prior/D(r['prior_sales']))
        check(r,'mechanical_margin_change_pp',change)
        check(r,'gap',(change+D('.5'))*D(r['later_sales'])/100)
        check(r,'positive',int(later>0))
        check(r,'clears',int(change>=D('-.5')))
        assert r['next_cut']<r['later_filing']
    impair=[r for r in charges if r['impairment']=='1']
    print('Mechanical expense sensitivities, impairment, positive, clear',len(charges),len(impair),*[sum(int(r[c]) for r in impair) for c in ('positive','clears')])
    guidance={(r['measure'],r['year']):r for r in read('finance/guidance.csv')}
    assert len(guidance)==8
    for (measure,year),r in guidance.items():
        low,high,x=[D(r[k]) for k in ['low','high','actual']]
        assert low<=high
        check(r,'actual_less_midpoint',x-(low+high)/2)
        check(r,'actual_less_nearest_bound_if_outside',x-min(high,max(x,low)))
        if year=='2024':check(r,'actual_less_later_prior_year',x-D(guidance[measure,'2023']['actual']))
    totals=defaultdict(lambda:[D(0),D(0)])
    for r in read('finance/kronos.csv'):
        check(r,'difference_kt',D(r['production_kt'])-D(r['sales_kt']))
        for i,x in enumerate(['sales_USD_m','oi_USD_m']):totals[r['year']][i]+=D(r[x])
    assert totals['2024']==[D('1887.1'),D('122.9')] and totals['2025']==[D('1859.4'),D('-36.5')]
    licenses=list(read('finance/licenses.csv'))
    for r in licenses:
        for tag,v,h in [('','carrying_USD_m','excess_pct'),('later_','revised_carrying','revised_excess_pct')]:
            b,head=D(r[v]),D(r[h])/100
            if not tag:check(r,'drop_to_book_pct',100*head/(1+head),D('.0000051'))
            for d in (5,10,15,20):
                check(r,f'{tag}charge_{d}pct',max(0,b-b*(1+head)*(100-d)/100))
    print('Guidance',len(guidance),'Kronos annual sales and profit in USD millions',dict(totals),'licenses',len(licenses),'market-period shock calculations',len(licenses)*8)


def financing():
    cases=defaultdict(list)
    for r in read('finance/funding.csv'):
        cases[r['opening_vendor_or_accruals'],r['receipt'],r['basis']].append(r)
    assert len(cases)==8
    for (supplier,receipt,basis),rows in cases.items():
        prior=date(2021,9,30)
        debt=D('2.044')
        liquid=D('11.987')-D(supplier)+D(receipt)
        assert len(rows)==4
        for r in rows:
            end=date.fromisoformat(r['date'])
            period=D((end-prior).days)/365
            interest=(debt if basis=='plus_PIK' else D('1.595'))*period*D('.06')
            debt+=interest
            owing=debt if end==date(2022,7,19) else 0
            liquid-=interest+owing
            if prior==date(2021,9,30):liquid-=D('1.5')*D('0.0025')*period
            check(r,'period_cash_interest',interest)
            check(r,'debt_pre_settlement',debt)
            check(r,'principal_plus_pik_paid',owing)
            check(r,'cash',liquid)
            check(r,'december_cash_above_proxy',liquid-D('1.5') if end==date(2021,12,31) else None)
            prior=end
    print('TSS funding assumptions, settlement and interest quarters',sum(map(len,cases.values())))

def bridge(us):
    source={**dict(us_inputs(us)),**dict(chinese_inputs())}
    data=keyed('pressure_location')
    main=keyed('qa/primary')
    calls=keyed('predictions')
    assert set(data)==set(source)==set(main)
    counts=Counter()
    groups=defaultdict(Counter)
    for k,r in data.items():
        doc=source[k]
        q=doc['q3']
        smp='US' if k in us else 'CN'
        assert r['sample']==smp and r['unit']==('USD' if k in us else 'CNY')
        assert r['filed']==calls[k]['q3_date'] and r['url']==calls[k]['q3_url']
        s,t,g,h,y,z=[q.get(a) for a in ('sales','prev_sales','gross','prev_gross','op','prev_op')]
        if None in [s,t,g,h,y,z] or min(s,t)<=0:
            assert r['gross_bridge']=='unknown',(k,r['gross_bridge'])
            assert not any(r[f] for f in ['gross_sales_scale','gross_rate','other_income_expense','change_op'])
        else:
            scale=h*(s/t-1)
            rate=s*(g/s-h/t)
            residual=y-z-(g-h)
            for field,value in zip(('gross_sales_scale','gross_rate','other_income_expense','change_op'),(scale,rate,residual,y-z)):
                check(r,field,value)
            assert r['gross_bridge']==('neither','other','gross','both')[2*int(h>g)+int(residual<0)]
            counts[smp,'gross']+=1
        a,b,c,d=doc['nine'].get('sales'),doc['nine'].get('prev_sales'),q.get('receipts'),q.get('prev_receipts')
        if None in [a,b,c,d]:
            assert r['cash_sales']=='unknown'
            assert not r['cash_gap']
        else:
            assert smp=='CN'
            check(r,'change_receipts',c-d)
            check(r,'change_sales',a-b)
            check(r,'cash_gap',(c-a)-(d-b))
            assert r['cash_sales']==('neither','sales_down','cash_down','both_down')[int(a<b)+2*int(c<d)]
            counts[smp,'cash']+=1
        if calls[k]['pressure']=='1':
            grade=main[k]
            for field in ('gross_bridge','cash_sales'):
                if field=='cash_sales' and smp=='US':continue
                group=groups[smp,field,r[field]]
                group['alerts']+=1
                group[{'1':'declines','0':'false','':'unknown'}[grade['actual']]]+=1
                group['severe']+=int(grade['severe'] or 0)
    for r in read('locations.csv'):
        group=groups.pop((r['sample'],r['field'],r['location']),Counter())
        assert all(int(r[f])==group[f] for f in ('alerts','declines','false','unknown','severe'))
    assert not groups
    print('Profit and collection changes, full and grouped records verified',counts)

if __name__=='__main__':
    clocks()
    us=investigations()
    finance(us)
    bridge(us)
    studies()
    financing()
