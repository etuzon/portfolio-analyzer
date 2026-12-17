"""Checks on exposed post-hoc tests. Not a new evaluation."""
from rates import *
from investment import days
from us import ratio as normalized_rise
def audit():
    historical=mapped('timeline',key)
    q=mapped('past_quarter',key)
    last=mapped('../cycle-18/switches',key)
    notes=mapped('revisit',key)
    assert notes.keys()==last.keys()
    for k,s in last.items():
        r=notes[k]
        assert s.items()<=r.items()
        for f,n in [('v6','v6_change'),('q3own','q3_change')]:
            name='agree' if s[f]==s['stream'] else {'00':'cleared','01':'added','10':'missed','11':'found'}[s['actual']+s['stream']]
            assert r[n]==name
        assert F(r['difference'])==F(r['recognized'])-F(r['prior_recognized'])
        if r['sales_9m']:assert F(r['half_point_scale'])*200==F(r['sales_9m'])
    for x in fy:
        k=key(x)
        x['either']=x['both']
        for m in ['origQ1','priorQ3']:
            x[m]=historical[k][m]
            assert x[m]==q[k][m]
            if x[m]:assert q[k][m+'_date']<=q[k]['decision'] and q[k][m+'_source']
        assert q[k]['either']==x['either']
    for r in rows('memory'):
        f,m,b=[r[k] for k in ('factor','mode','reference')]
        a=fy if m!='silent' else [x for x in fy if x[b]=='0']
        def proposal(x):
            if m in ('replace','silent'):return x[f]
            if not x[b] or not x[f]:return x[b]
            return yes(x[f]+x[b]!='00') if m=='add' else yes(x[f]+x[b]=='11')
        panel=check(a,r,proposal)
        if f=='origQ1' and b=='either':intervals(panel,r)
    tv=mapped('broadcast',key)
    assert set(tv)=={key(x) for x in fy if x['sector']=='4833'}
    assert len({x['cluster'] for x in tv.values()})==1
    for k,x in tv.items():
        d=book[('future',*k)]
        for f in x.keys()-{'off_year'}:assert x[f]==d[f]
        assert x['off_year']==yes(int(x['year'])%2==0)
    for r in rows('broadcast_check'):
        a=list(tv.values())
        if r['axis']!='all':a=[x for x in a if (x[r['axis']]==r['level'])==(r['subset']=='only')]
        check(a,r)
        assert not r['lo'] and not r['delta_lo']
    events=mapped('events',key)
    assert set(events)=={key(x) for x in fy if x['insolvent']=='1' or x['trigger']=='1'}
    for k,x in events.items():
        row=book[('future',*k)]
        assert x['begin_exclusive']<x['filed']<=x['cut'] and x['accepted'][:10]<=x['cut']
        assert x['acc'].replace('-','') in x['url']
        for f,n in [('insolvent','1.03'),('trigger','2.04')]:assert row[f]==yes(n in x['items'].split())
        assert int(x['days_from_decision'])==days(x['filed'],row['decision'])
    obs=rows('leverage')
    assert len(obs)==336 and obs[0]['cik']=='0001120970'
    for x in obs:
        error=abs(F(x['fixed'])-F(x['out']))
        assert close(error,x['abs_error']) and x['fixed']==book[('future',*key(x))]['fixed_pp']
    for r in rows('outlier'):
        sub={'all':obs,'omit_case':obs[1:],'omit_company':[x for x in obs if x['cik']!=obs[0]['cik']]}[r['scope']]
        errs=[abs(F(x[r['model']])-F(x['out'])) for x in sub]
        assert len(sub)==int(r['n']) and close(mean(errs),r['mae']) and close(median(errs),r['median'])
    cases=mapped('causes',key)
    severe=mapped('severe_timing',key)
    assert len(cases)==13 and cases.keys()==severe.keys()
    for k,x in cases.items():
        y=severe[k]
        assert x['filing']==y['first_target'] and x['period']==y['first_target_period']
        assert min(x['filing'],x['release'] or x['filing'])==x['first_located']
        assert int(x['decision_days'])==days(x['first_located'],historical[k]['decision'])
        assert int(x['days'])==days(x['first_located'],x['q3'])
        assert (x['earlier']=='True')==('1' in [y['origQ1'],y['origQ2']])
        assert x['annual_days']==y['filing_days']
    for x in rows('qa/news'):
        k=x['cik'],x['origin']
        y=next(r for r in rows('interim') if r['url']==x['filing'])
        assert cases[k]['exhibit']==x['release'] and cases[k]['release']==x['publication_date']
        assert x['filing_accepted_utc']==y['accepted'] and x['period']==y['quarter']
        assert all(x[f]==y[g] for f,g in [('unit','scale'),('sales','sales'),('prior_sales','prev_sales'),('operating','op'),('prior_operating','prev_op')])
    print('Memory and broadcast',dict(status),'timing median days',median(int(x['days']) for x in cases.values()))
def scope():
    adjusted=mapped('inputs',key)
    for x in rows('finance/scope_changes'):
        if key(x) in adjusted:
            q=adjusted[key(x)]
            assert q[x['field']]==x['before'] and q['url']==x['source']
            q[x['field']]=x['after']
    changed=set()
    revised=defaultdict(list)
    for k,r in book.items():
        q=adjusted[key(r)]
        p=adjusted.get((r['cik'],str(int(r['year'])-1)),{})
        s=r.copy()
        if s['reserve']:s['reserve']=yes(opt(lambda:allowance(q)>allowance(p)))
        if s['provision']:s['provision']=yes(opt(lambda:normalized_rise(q,'ytd_bad',True)))
        if key(r) in flags:
            basis=flags[key(r)]['scope']
            if basis!='gross':s['netwrite']=''
            if basis not in ['gross','separate']:s['wrate']=s['baddebt']=''
        for f in ('wrate','baddebt','reserve','provision','netwrite'):
            if r[f]!=s[f]:changed.add((k,f,r[f],s[f]))
        revised[r['horizon']].append(s)
    assert changed=={(hk(x),x['method'],x['before'],x['after']) for x in rows('field_effects')}
    for r in rows('field_scores'):check((by if r['version']=='locked' else revised)[r['horizon']],r)
    print('Sensitivity',len(changed),'altered cells',len(rows('field_scores')),'scores')

def stations():
    panel=mapped('stations',key)
    assert mapped('broadcast',key).keys()==panel.keys()
    inp=mapped('inputs',key)
    source=mapped('broadcast',key)
    def threshold(s,o,loss,pc):
        # Directly substitute into the margin on the smaller hypothetical revenue base.
        c=F(pc)/100
        assert 0<loss<s
        result=(o-loss*c)/(s-loss)-o/s
        assert abs(result+F(1,200))<F(1,10**20)
        assert (o-loss*(c+F(1,10000)))/(s-loss)-o/s<F(-1,200)
    for k,r in panel.items():
        assert source[k].items()<=r.items()
        q=inp[k];d=book[('future',*k)]
        s,o,t,p=map(F,[r['prior_sales'],r['prior_op'],r['new_sales'],r['new_op']])
        assert [z*10**6 for z in (s,o,t,p)]==[num(d,'reported_'+f) for f in ('prev_sales','prev_op','sales','op')]
        assert close(t*(o/s-F(1,200))-p,r['profit_gap'])
        assert F(r['sales_q3'])*10**6==num(q,'sales')
        if r['political_q3']:
            assert r['ad_accepted'][:10]<=d['decision'] and r['ad_filed']<=d['decision']
            assert close(100*num(r,'political_q3')/num(r,'sales_q3'),r['share_pct'])
        if r['delta_ads']:
            delta=num(r,'delta_ads')
            if r['prior_political']:assert delta+num(r,'prior_political')==num(r,'target_political')
            assert delta+num(r,'implied_other_at_full')==p-o
            if delta<0:threshold(s,o,-delta,r['contribution_to_cross_pct'])
    for r in rows('station_check'):
        def include(x):
            repeat=x['cik'] in ('0000039899','0000043196','0001142417')
            return {'three_repeat':repeat,'outside_three':not repeat,'all':True,'quantified':bool(x['political_q3']),
                    'explicit':x['reading']=='direct','not_disclosed':not x['political_q3']}[r['sample']]
        check([x for x in panel.values() if include(x)],r)
    for r in rows('swings'):
        k=r['cik'],'2024'
        p=r['cik'],'2023'
        s,o=num(inp[k],'sales')/10**6,num(inp[k],'op')/10**6
        assert s==num(r,'q3_sales') and o==num(r,'q3_op')
        diff=num(panel[k],'political_q3')-num(panel[p],'political_q3')
        assert r['url']==panel[k]['ad_source'] and r['prior']==panel[p]['ad_source']
        assert diff==num(r,'reversal')
        assert diff+num(r,'nonpolitical_change')==s-num(inp[p],'sales')/10**6
        threshold(s,o,diff,r['contribution_threshold_pc'])
        print(r['cik'],'contribution needed to reach threshold',round(float(r['contribution_threshold_pc']),3))
    counts=Counter((int(r['political_q3']!=''),int(r['actual']==r['off_year'])) for r in panel.values())
    print('Calendar controls',dict(counts))

def attribution():
    old=mapped('revisit',key)
    support=mapped('contract_scope',key)
    assert set(support)==set(old)
    for k,r in old.items():assert r.items()<=support[k].items()
    for r in rows('old_support'):
        needs=['actual',r['base'],'v6','v7','q3own','early','nineown','annual','frequency','always','never']
        check([x for x in fy if all(x[n] for n in needs)],r)
    prices=mapped('returns',lambda r:r['id'])
    w=mapped('collections',key)
    c=mapped('credit_cases',key)
    l=mapped('loss_cases',key)
    assert w.keys()==c.keys()
    assert l.keys()=={key(x) for x in fy if x['severe']=='1'}
    for k,r in c.items():
        assert w[k].items()<=r.items() and r['comment']
        quote=prices.get(r['id'],{})
        assert r['net_pct']==quote.get('net_pct','') and r['earliest_entry']==quote.get('entry','')
    for k,r in [*c.items(),*l.items()]:
        ref=book[('future',*k)]
        for name in ('reported_op','reported_sales','reported_prev_op','reported_prev_sales','delta','outcome','published'):
            assert r[name]==ref[name]
        if not ref['actual']:assert not r['gap_usd'];continue
        before=F(r['reported_prev_op'])/F(r['reported_prev_sales'])
        current=F(r['reported_op'])
        sales_now=F(r['reported_sales'])
        assert abs((current+F(r['gap_usd']))/sales_now+F(1,200)-before)<F(1,10**18)
        if r.get('charge'):
            restored=current+F(r['usd_m'])*1000000
            assert restored==F(r['profit_ex_usd']) and yes(restored>0)==r['positive_ex']
            assert yes(restored/sales_now<before-F(1,200))==r['event_ex']
    adj=[r for r in l.values() if r['charge']]
    assert len(adj)==7 and all(r['detail'] for r in l.values())
    assert sum(r['positive_ex']=='1' for r in adj)==sum(r['event_ex']=='1' for r in adj)==6
    print('Attribution',len(w),'credit',len(l),'loss',len(adj),'charge sensitivities')

if __name__=='__main__':audit();scope();stations();attribution()
