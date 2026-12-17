"""Finance's independent re-computation. Read only published US decisions and the C19 discovery results."""
from fractions import Fraction as F
from datetime import date,timedelta
from statistics import mean
from predict import read,save,D
def key(r):return r['cik'],r['year']
def by(path):return {key(r):r for r in read(path)}
def asdecimal(x):return D(x.numerator)/x.denominator
def exact(x,y):return abs(D(x)-D(y))<D('1e-10')
def figures(r,keys):
    return [int(r[k]) for k in keys.split()]
def event(op,s,op0,s0):
    assert min(s,s0)>0
    return F(op,s)-F(op0,s0)<F(-1,200)
def counts(rows,k,b):
    sample=[r for r in rows if r.get(k) and r.get(b) and r['actual']]
    def count(eq):
        return sum(all(r[field]==v for field,v in eq.items()) for r in sample)
    out={'n':len(sample)}
    for name,p,t in [('tp','1','1'),('fp','1','0'),('tn','0','0'),('fn','0','1')]:
        out[name]=count({k:p,'actual':t})
    out.update(correct=out['tp']+out['tn'],severe_misses=count({k:'0','severe':'1'}))
    if k!=b:
        for name,p,t in [('gained','1','1'),('added','1','0'),('removed','0','0'),('lost','0','1')]:
            out[name]=count({k:p,b:str(1-int(p)),'actual':t})
    return out
def confirm(vals,target):
    for key,v in vals.items():
        assert int(target[key])==v,(key,v,target)
def original():
    rows=read('../../cycle-18/switches.csv')
    assert len(rows)==69 and sum(int(r['severe']) for r in rows)==8 and sum(int(r['actual']) for r in rows)==21
    for r in rows:r['always']='1';r['never']='0'
    for old in read('../baseline.csv'):
        k=old['reference']
        c=counts(rows,k,'never')
        confirm(dict(n=c['n'],correct=c['correct'],detected=c['tp'],turns_caught=8-c['severe_misses'],false_alarms=c['fp']),old)
def audit():
    original()
    raw=by('../inputs.csv')
    ledger=read('../ledger.csv')
    for r in ledger:
        c,y=key(r)
        q=raw[c,y]
        prior=raw.get((c,str(int(y)-1)),{})
        assert q['url']==r['url'] and q['acc']==r['q_acc']
        assert q['accepted'][:10]<=r['decision'] and q['filed']<=r['decision']
        if r['actual']:
            v=figures(r,'reported_op reported_sales reported_prev_op reported_prev_sales')
            assert event(*v)==int(r['actual'])
            assert int(r['severe'])==(event(*v) and v[2]>0>v[0])
        if r['q3own']:assert int(r['q3own'])==event(*figures(q,'op sales prev_op prev_sales'))
        for k,metric in [('wrate','baddebt'),('wrtyrate','warranty'),('crate','assetcur')]:
            if not r[k]:continue
            a,b=figures(q,'ytd_sales prev_ytd_sales')
            assert min(a,b)>0
            if k=='crate':
                assert prior['ytd_sales']==q['prev_ytd_sales']
                v,w=int(q[metric]),int(prior[metric])
            else:v,w=figures(q,metric+' prev_'+metric)
            assert min(v,w)>=0
            assert int(r[k])==(F(v,a)>F(w,b))
        if r['fixed']:
            g,s,o,s0=figures(q,'gross sales op prev_sales')
            y1=F(g*F(s,s0)-(g-o),F(s*s,s0))
            assert int(r['fixed'])==(y1-F(o,s)<F(-1,200))
    future=[r for r in ledger if r['horizon']=='future']
    assert len(future)==len({key(r) for r in future})==781
    for r in future:
        r['both']=max(r['v6'],r['q3own']) if r['v6'] and r['q3own'] else ''
    for result in read('../pairs.csv'):
        if result['horizon']=='future':
            confirm(counts(future,result['method'],result['reference']),result)
    for z in read('../overlay.csv'):
        if z['operation'] not in ('add','confirm'):continue
        b,k=z['reference'],z['factor']
        act=max if z['operation']=='add' else min
        for r in future:
            r['alt']=act(r[b],r[k]) if r[b] and r[k] else r[b] if z['fallback']=='1' else ''
        confirm(counts(future,'alt',b),z)
    # Roll-forward additions are distinct from P&L. No credit or warranty cash assumed.
    panel={key(r):r for r in future}
    checks=[]
    returns={r['input_url']:r for r in read('../returns.csv')}
    sources={r['url']:r for r in read('us_fetches.csv')}
    for n in read('us_notes.csv'):
        a=raw[key(n)]; r=panel[key(n)]
        k=n['key']
        assert a['url'] in sources and r['outcome'] in sources
        assert r['both']=='0' and r[n['signal']]=='1'
        get=lambda k:D(n[k])
        if n['start']:
            assert get('finish')==get('start')+get('recognized')-get('removed')+D(n['recovered'] or 0)+D(n['other'] or 0)
        if n['signal']=='wrate':
            f,g='current_chargeoff','prior_chargeoff'
            assert get(f)*10**6==int(a['baddebt']) and get(g)*10**6==int(a['prev_baddebt'])
            if n['recovered']:assert get('recovered')*10**6==int(a['recover'])
        else:
            f,g='current_provision','prior_provision'
            assert get(f)*10**6==int(a['warranty']) and get(g)*10**6==int(a['prev_warranty'])
            assert get('removed')*10**6==int(a['pay'])
            assert (get('recognized')-get(f))*10**6==int(a['adjust'])
        s,p=get('sales'),get('prior_sales')
        assert s*10**6==int(a['ytd_sales']) and p*10**6==int(a['prev_ytd_sales'])
        assert get(f)*p>get(g)*s
        for field,src in [('target_sales','sales'),('base_sales','prev_sales'),('target_op','op'),('base_op','prev_op')]:
            assert get(field)*10**6==int(r['reported_'+src]),k
        t,b,z,h=map(get,['target_sales','base_sales','target_op','base_op'])
        miss=t*(h/b-D('.005'))-z
        assert int(r['actual'])==int(miss>0)
        charge=adjusted=None
        if n['annual_provision']:
            charge=get('annual_provision')-get('base_provision')
            adjusted=100*((z+get('annual_provision'))/t-(h+get('base_provision'))/b)
        checks.append(dict(key=k,issuer=r['name'],origin_year=r['year'],filed=r['filed'],accepted=r['accepted'],source=r['url'],
            prior_bps=10000*get(g)/p,bps=10000*get(f)/s,prior_9m_intensity_pct=100*get('prior_provision')/p,
            current_9m_intensity_pct=100*get('current_provision')/s,half_point_9m=s/200,q3=r['q3own'],v6=r['v6'],nine_months=r['nineown'],
            last_annual=r['annual'],reported_op_change=z-h,actual_margin_change_pp=100*(z/t-h/b),decline=r['actual'],severe=r['severe'],
            shortfall_to_avoid_event_usd_m=miss,provision_change=charge,margin_change_before_both_provisions_pp=adjusted,net_pct=returns.get(r['url'],{}).get('net_pct'),
            published=r['published'],target_accepted=r['outcome_accepted'],target=r['outcome']))
    save('us_checks.csv',checks)
    assert {x['source'] for x in checks if x['key'] not in ('st','al')}=={r['url'] for r in future if r['both']=='0' and r['wrate']=='1'}
    for c in read('scope_changes.csv'):
        assert raw[key(c)][c['field']]==c['before'] and raw[key(c)]['url']==c['source']
    prices=read('../returns.csv')
    quotes={q['id']:q for q in read('../prices.csv')}
    assert set(returns)=={r['url'] for r in future if r['wrate']=='1'}
    for m in prices:
        q=quotes[m['id']]
        assert date.fromisoformat(m['filed'])<date.fromisoformat(m['entry'])
        assert m['entry']==q['start'] and m['exit']==q['end']
        div=sum(D(r['amount']) for r in read('../cash.csv')+read('../tru.csv') if r['id']==m['id'])
        assert D(m['dividends'])==div
        p0=D(m['as_traded_open']); p1=D(m['as_traded_close'])*int(m['split'])
        assert D(m['open_split'])==D(q['sa_open'] or q['hf_open']) and D(m['close_split'])==D(q['sa_close'])
        assert p1/p0==D(m['close_split'])/D(m['open_split'])
        assert not div or m['split']=='1'
        assert exact(m['gross_pct'],100*(p1-p0+div)/p0)
        assert exact(m['net_pct'],100*((999*p1+1000*div)/(1001*p0)-1))
    for s in read('../return_summary.csv'):
        if s['scope'] not in ('all','silent','dual','dual_silent'):continue
        rr=[r for r in prices if (s['decline']=='all' or r['actual']==s['decline']) and ('silent' not in s['scope'] or r['both_silent']=='1') and ('dual' not in s['scope'] or r['two_quotes']=='1')]
        assert int(s['n'])==len(rr) and exact(mean(D(r['net_pct']) for r in rr),s['mean_net'])
    print('Reconciled 69 prior rows,',len(ledger),'historical decisions,',len(checks),'US review cases and',len(prices),'return calculations')
if __name__=='__main__':audit()

def dates():
    from datetime import datetime,timezone
    from zoneinfo import ZoneInfo
    idx={(r['key'],r['period']):r for r in read('us_dates.csv')}
    records={r['key']:r for r in read('us_checks.csv')}
    for k,r in records.items():
        for topic,doc,pub,accepted in [('q','source','filed','accepted'),('t','target','published','target_accepted')]:
            e=idx[k,topic]
            assert r[doc]==e['document'] and r[pub]==e['filed']
            et=datetime.fromisoformat(e['accepted_ET']).replace(tzinfo=ZoneInfo('America/New_York'))
            original=datetime.fromisoformat(r[accepted].replace('Z','+00:00'))
            assert et.astimezone(timezone.utc)==original,(k,et,original)
    assert idx["pr","1"]["accepted_ET"]=="2022-04-28 12:57:14"
    results=[]
    for r in read('earlier.csv')+read('announcements.csv'):
        k=r['key']
        annex='date' in r
        get=lambda k:D(r[k])
        p=records[k]
        base=date.fromisoformat(p['filed'])
        year=int(p['origin_year'])
        if annex:
            t=r['date']
            s,o,b,h=map(get,['sales','op','prior_sales','prior_op'])
            a0,a1,up=None,None,None
            source=r['source']
        else:
            e=idx[k,r['period']]
            t=e['filed']
            s,o,b,h=map(get,['current_q_sales','current_q_op','prior_q_sales','prior_q_op'])
            a0=10000*get('prior_amount')/get('prior_sales')
            a1=10000*get('current_amount')/get('current_sales')
            up=int(a1>a0)
            source=e['document']
        curr=date.fromisoformat(t) if t else None
        margin=100*(o/s-h/b)
        results.append(dict(key=k,when=t,period=r['period'] if annex else str(year)+'Q'+r['period'],from_q3=(curr-base).days if curr else None,
            from_decision=(curr-date(year,12,12)).days if curr else None,prior_ytd_bps=a0,current_ytd_bps=a1,rate_rise=up,
            quarter_change_pp=margin,margin_decline=int(margin<D('-.5')),report=source))
    save('timing.csv',results)
if __name__=='__main__':dates()
