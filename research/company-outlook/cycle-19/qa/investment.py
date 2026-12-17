"""Independent audit of holding periods, transactions, point-in-time screens and clocks."""
from us import *
from statistics import mean
from datetime import timedelta

def trading_day(d,direction):
    # Only 23 evaluated periods. No full US holiday intervenes between any filing date
    # and the following weekday, or before year end in this set. Verify recorded volume.
    d=date.fromisoformat(d)+timedelta(days=direction)
    while d.weekday()>=5:d+=timedelta(days=direction)
    return d.isoformat()
def days(a,b):return (date.fromisoformat(a)-date.fromisoformat(b)).days
def investment():
    payouts=rows('cash')+rows('tru')
    assert len(set((r['id'],r['ex']) for r in payouts))==len(payouts)
    c=mapped('collections',lambda r:r['id'])
    quotes=mapped('prices',lambda r:r['id'])
    ret=mapped('returns',lambda r:r['id'])
    assert ret.keys()==quotes.keys()=={i for i in c if c[i]['wrate']=='1'}
    for i,r in ret.items():
        note=c[i];q=quotes[i]
        assert r['cik']==note['cik'] and r['origin']==note['year']
        for k in ('actual','severe','q3','v6','filed','scope'):assert r[k]==note[k]
        assert r['entry']==q['start']==trading_day(note['filed'],1)
        assert r['exit']==q['end']==trading_day(f"{int(note['year'])+2}-01-01",-1)
        assert note['accepted'][:10]<r['entry'] and q['ticker']==r['exit_symbol']
        assert int(q['sa_volume'] or q['hf_volume'])>0 and int(q['sa_exit_volume'])>0
        assert r['both_silent']==yes(r['q3']==r['v6']=='0')
        assert r['entry_symbol']=={'ACCS':'ISDR','CPAY':'FLT' if r['entry']<'2024-03-25' else 'CPAY'}.get(q['ticker'],q['ticker'])
        dual=True
        for f in ('open','close'):
            pair=[num(q,p+'_'+f) for p in ('sa','hf') if q[p+'_'+f]]
            assert pair and max(pair)-min(pair)<=F(5,1000)
            if len(pair)==1:dual=False
        assert r['two_quotes']==yes(dual)
        income=[p for p in payouts if p['id']==i]
        assert sorted(p['ex'] for p in income)==q['hf_ex_dates'].split()
        for p in income:
            assert r['entry']<p['ex']<=r['exit'] and (not p['pay'] or p['ex']<=p['pay']<=r['exit'])
            assert p['symbol']==q['ticker']
        cash=sum(num(p,'amount') for p in income)
        assert cash==num(r,'dividends')
        price=F(q['sa_open'] or q['hf_open'])
        close_price=F(q['sa_close'])
        lot=5 if q['ticker']=='EXLS' and r['entry']<'2023-08-01' else 1
        factor=5 if q['ticker']=='EXLS' and r['exit']<'2023-08-01' else 1
        entry=price*lot
        exit_price=close_price*factor
        assert entry==num(r,'as_traded_open') and exit_price==num(r,'as_traded_close')
        assert F(lot,factor)==num(r,'split')
        gain=exit_price*lot/factor+cash*lot-entry
        assert close(100*gain/entry,r['gross_pct'])
        fees=(entry+exit_price*lot/factor)/1000
        net=100*(gain-fees)/(entry+entry/1000)
        assert close(net,r['net_pct']) and close(-net,r['cash_minus_net'])
        r['gain']=net
    for s in rows('return_summary'):
        scope=s['scope']
        sub=[x for x in ret.values() if s['decline']=='all' or x['actual']==s['decline']]
        if 'silent' in scope:sub=[x for x in sub if x['both_silent']=='1']
        if 'dual' in scope:sub=[x for x in sub if x['two_quotes']=='1']
        if scope=='separate':sub=[x for x in sub if x['scope'] in ('separate','gross')]
        assert len(sub)==int(s['n']) and len({x['cik'] for x in sub})==int(s['issuers'])
        seq=[x['gain'] for x in sub]
        assert close(mean(seq),s['mean_net']) and close(median(seq),s['median_net'])
        assert int(s['cash_wins'])==sum(x<0 for x in seq)
        assert close(mean(F(x['gross_pct']) for x in sub),s['mean_gross'])
    print('Trades',len(ret),'distribution dates',len(payouts),'two matching price pairs',sum(r['two_quotes']=='1' for r in ret.values()))
    for f in ['all','silent']:
        cases=[x for x in ret.values() if f=='all' or x['both_silent']=='1']
        excl=[mean(x['gain'] for x in cases if x['cik']!=cik) for cik in {x['cik'] for x in cases}]
        print(f,'omit one issuer, mean net buy return range',round(float(min(excl)),3),round(float(max(excl)),3))
def clocks():
    led=mapped('ledger',hk)
    timeline=mapped('timeline',key)
    assert set(timeline)=={key(x) for x in led.values() if x['horizon']=='future'}
    for k,r in timeline.items():
        fy=led[('future',*k)]
        for a in ('severe','actual','v6','early','stream','wrate','arload','absorption','decision','filed','published','url','outcome','q3own'):
            assert fy[a]==r[a]
        for stamp,col in [('filed','to_annual'),('decision','from_decision')]:
            if r['published']:assert int(r[col])==days(r['published'],r[stamp])
            else:assert not r[col]
        for a in ('origQ1','priorQ3','priorFY','origQ3','laterQ3'):
            if r[a]:assert r[a]==yes(F(r[a+'_pp'])<F(-1,2))
        for h,a,b in [('q1','nextQ1','actual'),('current','current','actual'),('current','q4','q4')]:
            assert r[a]==led[(h,*k)][b]
        for label in ['first_grid','first_later','first_target']:
            options='nextQ1 laterQ3'.split() if label=='first_target' else 'priorQ3 priorFY origQ1 origQ3 laterQ3 q4 current nextQ1'.split()
            valid=[r[u+'_date'] for u in options if r[u]=='1' and (label!='first_later' or r[u+'_date']>r['decision'])]
            assert (min(valid) if valid else '')==r[label]
            if valid:assert int(r[label+'_days'])==days(r[label],r['filed'])
    known=mapped('severe_timing',key)
    assert set(known)=={k for k,r in timeline.items() if r['severe']=='1' and r['q3own']==r['v6']=='0'}
    for k,r in known.items():
        for name,subset in [('first_target','nextQ1 nextQ2 nextQ3 targetFY'),('first_later','current q4 nextQ1 nextQ2 nextQ3 targetFY'),
                ('first_warning','origQ1 origQ2 origQ3 q4 nextQ1 nextQ2 nextQ3 targetFY')]:
            valid=min(r[g+'_date'] for g in subset.split() if r[g]=='1')
            assert r[name]==valid and days(valid,r['filed'])==int(r[name+'_days'])
        assert int(r['decision_days'])==days(r['first_target'],timeline[k]['decision'])
    interim=rows('interim')
    for z in interim:
        d=100*(F(z['op'])/F(z['sales'])-F(z['prev_op'])/F(z['prev_sales']))
        e=known[z['cik'],z['origin']]
        assert close(d,z['delta']) and z['warning']==yes(d<F(-1,2))==e[z['quarter']]
        assert e[z['quarter']+'_url']==z['url'] and e[z['quarter']+'_date']==z['filed']
    for z in rows('statements'):
        t=led['future',*key(z)]
        assert z['event']==t['actual'] and z['severe']==t['severe']
        for m in ('sales','prev_sales','op','prev_op'):
            if z[m]:assert F(z[m])*F(z['scale_usd'])==num(t,'reported_'+m)
    print('Timelines',len(timeline),'dual misses',len(known),'interims',len(interim),'statement scale checks',len(rows('statements')))
    print(Counter(x['first_target_period'] for x in known.values()))
if __name__=='__main__':investment();clocks()
