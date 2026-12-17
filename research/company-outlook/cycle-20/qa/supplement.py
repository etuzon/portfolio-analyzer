"""Read-only checks of the two historical case studies. No prospective grades."""
from datetime import date, datetime
from hashlib import sha256
from statistics import median
from lineage import ROOT, rows, book, check, checks, table as raw_br
from diagnostic import all_fields


def hashes():
    for path in ['investors/selected','investors/action','finance/protocol','finance/freeze']:
        manifest=ROOT/(path+'.sha256')
        for entry in manifest.read_text().splitlines():
            digest,name=entry.split('  ')
            assert '/' not in name and sha256((manifest.parent/name).read_bytes()).hexdigest()==digest
    for a,b in [('finance/protocol','finance/freeze'),('investors/selected','investors/action')]:
        assert (ROOT/(a+'.utc')).read_text() < (ROOT/(b+'.utc')).read_text()


def amount(r,suffix=''):
    return {k:int(r[k+suffix])*(1000 if r.get('unit')=='million' else 1) for k in ['R','O','G','N','CFO','capex']if r.get(k+suffix)}


def delta(a,b):
    return dict(sales_pct=100*(b['R']/a['R']-1),**{k+'_pp':100*(b[k]/b['R']-a[k]/a['R']) for k in 'GON'})


def between(s):
    return (datetime.strptime(s,'%d/%m/%Y').date()-date(2022,12,12)).days


def finance():
    def table(name,*keys):return book(rows('finance/'+name+'.csv'),'issuer',*keys)
    prior=table('inputs','window')
    reported=table('outcomes','year')
    results=table('results','year')
    periods=table('quarters','period')
    guidelines=table('guidance','quarter')
    scenario=table('scenarios')
    projected=table('predictions','rule')
    graded=table('grades','rule','signal')
    growth=table('growth_errors','method','metric')
    bridges=table('bridge_errors','field')
    quality=table('quality_grades','measure')
    track=table('track','quarter')
    assert len(prior)==20 and len(reported)==12 and len(graded)==106 and len(growth)==123 and len(track)==16
    used=set()
    for name in ['CAMT','NVMI','KRNT','ORL']:
        issued={}
        for q in ('FY21','Q1','Q2','Q3','9M'):
            original=prior[name,q]
            assert between(original['date'])<0
            issued[q]=delta(amount(original,'0'),amount(original,'1'))
        for when in ['0','1']:
            for m in 'RGON':
                field=m+when
                difference=sum(int(prior[name,q][field]) for q in ('Q1','Q2','Q3'))-int(prior[name,'9M'][field])
                assert difference==(216 if (name,field)==('KRNT','G1') else 0)
        if name=='KRNT':issued['9M']['G_pp']=None
        st=['Q1','Q2','Q3']
        issued['median']={m:median(issued[q][m] for q in st) for m in issued['Q1']}
        issued['flat']=dict.fromkeys(issued['Q1'],0)
        annual=[amount(reported[name,str(year)]) for year in (2022,2023,2024)]
        for year,(a,b) in zip(('2023','2024'),zip(annual,annual[1:])):
            d=delta(a,b)
            volume=(b['R']-a['R'])*a['G']/a['R']
            all_fields(results[name,year],**d,event=d['O_pp']<-.5,severe=d['O_pp']<-.5 and a['O']>0>b['O'],
                       op_down=b['O']<a['O'],net_down=b['N']<a['N'],cfo_fall5=b['CFO']-a['CFO']<=-.05*a['R'],
                       gross_sales=volume,gross_rate=b['G']-a['G']-volume,overhead_effect=(a['G']-a['O'])-(b['G']-b['O']),
                       delta_O=b['O']-a['O'],profit_shortfall=(a['O']/a['R']-.005)*b['R']-b['O'])
        outcomes=delta(annual[0],annual[1])
        for m in ['O','cash']:
            hist=[amount(prior[name,'FY21'],suffix) for suffix in ['0','1']]
            x=[r['O'] if m=='O' else r['CFO']-r['capex'] for r in [*hist,*annual[1:]]]
            miss=min(x[2:])<=0
            all_fields(quality[name,m],FY20=x[0],FY21=x[1],FY23=x[2],FY24=x[3],failed=miss,
                       one_year_failure=x[1]<=0,two_year_failure=min(x[:2])<=0,
                       one_year_correct=(x[1]<=0)==miss,two_year_correct=(min(x[:2])<=0)==miss)
        for q in [*st,'Q4']:
            a=amount(periods[name,'Q4_22']) if q=='Q4' else amount(prior[name,q],'1')
            b=amount(periods[name,q])
            d=delta(a,b)
            r=track[name,q]
            all_fields(r,change_pp=d['O_pp'],event=d['O_pp']<-.5,date=periods[name,q]['date'],days=between(periods[name,q]['date']),
                       R0=a['R'],R1=b['R'],O0=a['O'],O1=b['O'],N0=a['N'],N1=b['N'])
        flags={'any_Q1_Q2':min(issued[q]['O_pp'] for q in st[:2])<-.5,'any_Q1_Q3':min(issued[q]['O_pp'] for q in st)<-.5,
               'lacks_resilience':any(issued[q]['O_pp']<0 or issued[q]['sales_pct']<0 or int(prior[name,q]['O1'])<=0 for q in st)}
        if name!='ORL':
            g=guidelines[name,'Q4']
            midpoint=(int(g['lower'])+int(g['upper']))/2-int(g['contra'])
            q3=amount(prior[name,'Q3'],'1')
            margin=q3['G']/q3['R']
            costs=q3['G']-q3['O']
            gross=margin*midpoint
            q4=dict(R=midpoint,G=gross,O=gross-costs,N=gross-costs+q3['N']-q3['O'])
            a={k:amount(prior[name,'9M'],'1')[k]+q4[k] for k in q4}
            b={k:x*4 for k,x in q4.items()}
            issued['Q4_run']=delta({k:int(v) for k,v in a.items()},{k:int(v) for k,v in b.items()})
            correction=delta(a,b)
            precision=book(rows('corrections/precision.csv'),'issuer','field')
            for m in ['G_pp','O_pp','N_pp']:
                exact,locked=correction[m],issued['Q4_run'][m]
                r=precision[name,m]
                all_fields(r,locked=locked,full=exact,change_pp=exact-locked,actual=outcomes[m],
                           locked_error=locked-outcomes[m],full_error=exact-outcomes[m])
                assert abs(int(r['exact_n'])/int(r['exact_d'])-exact)<1e-10
            deviations=[abs(v-correction[k]) for k,v in issued['Q4_run'].items()]
            assert max(deviations)<.000104 and all(round(correction[k],2)==round(v,2) for k,v in issued['Q4_run'].items())
            print(name,'max locked vs full-precision Q4 difference',max(deviations))
            model=scenario[name,]
            all_fields(model,q4=midpoint,gross=margin,overhead=costs,breakeven=costs/margin,avoid=costs/(margin+.005-a['O']/a['R']))
            for k in q4:
                all_fields(model,**{k+'0':a[k],k+'1':b[k]})
                if k=='G':continue
                x,y=annual[0][k],annual[1][k]
                all_fields(bridges[name,k],projected_22=a[k],projected_23=b[k],actual_22=x,actual_23=y,
                           error_23=b[k]-y,est_delta=b[k]-a[k],delta=y-x,delta_error=b[k]-a[k]-y+x,no_change_error=x-y)
            obs=int(periods[name,'Q4_22']['R'])
            actual=obs+(4300 if name=='KRNT' else 0)
            all_fields(table('q4')[name,],estimated_reported=midpoint,reported=obs,error=midpoint-obs,
                       actual_on_basis=actual,in_range=None if name=='CAMT' else int(g['lower'])<=actual<=int(g['upper']))
        else:
            for stress in rows('finance/spread.csv'):
                low=stress['label']=='prior'
                raw=5.7 if low else 19.5
                level=raw*.8+12*.2
                change=(level-14)*305000/5.5
                pp=100*change/int(prior[name,'9M']['R1'])
                all_fields(stress,net=level,kbbl=305000/5.5,change=change,adjusted_op=501000+change,pp=pp)
                flags['spread_'+stress['label']]=pp<-.5
        for rule in [*issued,*flags]:
            rec=projected[name,rule]
            used.add((name,rule))
            typ={'event':flags.get(rule)}
            if rule in issued:
                d=issued[rule]
                all_fields(rec,**d)
                typ=dict(event=d['O_pp']<-.5,sales_down=d['sales_pct']<0,gross_down=None if d['G_pp'] is None else d['G_pp']<0)
                for m,x in d.items():
                    if x is None:continue
                    y=outcomes[m]
                    all_fields(growth.pop((name,rule,m)),projection=x,actual=y,error=x-y,abs_error=abs(x-y))
            for signal,p in typ.items():
                check(rec,signal,p)
                if p is None:continue
                event=outcomes['O_pp']<-.5
                kind=('T' if p==event else 'F')+('P'if p else 'N')
                all_fields(graded.pop((name,rule,signal)),flag=p,event=event,outcome=kind,days_to_report=between(reported[name,'2023']['date']))
    assert used==set(projected) and not graded and not growth
    print('Four-company forecast cells',sum(checks.values()))


def sensitivities():
    # Trace each Brazilian movement to source units. Royalty credits and adjustments are distinct.
    c='07.206.816/0001-15'
    regulator=[list(r.values()) for r in rows('finance/cvm_rows.csv')]
    assert regulator==[r for r in raw_br('dfp',2021,'DRE_con_') if r[0]==c and r[11] in ['3.01','3.03','3.05','3.04.06']]
    def br_change(x,y,m,n):
        return 100*(x/y-m/n)
    a,b=[next(r for r in rows(name+'.csv') if r['doc']==doc and r['period']==period) for name,doc,period in
          [('br_second_input','98080','q3'),('br_target','103574','q1')]]
    def diff(r,x=0,y=0):
        return br_change(float(r['op'])-x,float(r['sales']),float(r['prev_op'])-y,float(r['prev_sales']))
    d={(r[9][:4],r[11]):float(r[13])/1000 for r in regulator}
    (s,g,o,e),(t,h,p,v)=[[d[year,k] for k in ['3.01','3.03','3.05','3.04.06']] for year in ('2020','2021')]
    gap=(o/s-.005)*t-p
    in_qty,out_qty=1986.9,1702.9
    x,y=g/in_qty,h/out_qty
    md=[diff(a),diff(a,151100,63500),diff(a,124800,37300),br_change(p,t,o,s),br_change(p-v,t,o-e,s),
        diff(b),gap,gap/(1-o/s+.005),x,y,(out_qty-in_qty)*x,(y-x)*out_qty]
    reserve=[100*a/(a+r) for a,r in [(738,67360),(5227,93632),(9243,65459)]]
    fund=48.725-15.140
    series={'MDIA3':md,
            'CAMT':[100*(334030/349879-1),100*(429234/334030-1)],
            'NVMI':[-31.694,7.901,br_change(293177,517922,322396,570729),227.424-200],
            'KRNT':[*reserve,39.167,fund,fund-28.173,fund-84.055,br_change(-87531+5152,219786,-69882,271518)],
            'ORL':[13.9+5.9,13.9+5.9-19.2,14.9+.9,14.9+.9-12.9,10.2+.4,10.2+.4-7.9,79+107,br_change(360597-186000,3037791,78146,1782082)]}
    # Some figures above are manual note transcriptions, not independently audited values.
    for issuer,values in series.items():
        for r,value in zip([r for r in rows('finance/sensitivities.csv') if r['issuer']==issuer],values,strict=True):
            check(r,'value',value,issuer)
    print('Supplementary financial values',sum(map(len,series.values())))


def printed(r,**values):
    for k,v in values.items():
        if v is None:assert not r[k]
        else:assert abs(float(r[k])-v)<.00000051,(k,r[k],v,str(r)[:80])


def investor():
    def table(name,*keys):return book(rows('investors/'+name+'.csv'),'ticker',*keys)
    periods=table('quarters','year')
    yr=table('years','year')
    assert len(periods)==11 and len(yr)==12
    for (t,q),r in table('quarter_calculations','period').items():
        year,n=q[:4],q[-1]
        def margin(v):return 100*int(v['o'+n])/int(v['s'+n])
        prior=periods.get((t,str(int(year)-1)))
        v=periods[t,year]
        printed(r,rounding_ils=int(v['scale_ils']),margin_pct=margin(v),yoy_pp=margin(v)-margin(prior) if prior else None)
    for (t,y),r in table('annual_calculations','year').items():
        v=yr[t,y]
        s,g,o,n,cfo,cap,extra,lease,div=[int(v[k] or 0) for k in 'sales gross operating net cfo cash_capex cash_intangible lease_principal paid_common'.split()]
        cash=cfo-cap-extra
        printed(r,gross_pct=100*g/s,operating_pct=100*o/s,net_pct=100*n/s,after_cash_capex=cash,
                after_lease=cash-lease,after_lease_and_common=cash-lease-div)
        if y=='2022':continue
        prev=yr[t,str(int(y)-1)]
        ps,pg,po=[int(prev[k]) for k in ('sales','gross','operating')]
        change=100*(o/s-po/ps)
        limit=po/ps-.005
        gap=max(0,s*limit-o)
        printed(r,op_change_pp=change,decline=change<-.5,severe=change<-.5 and po>0>o,change_sales_pct=100*(s/ps-1),
                change_op=o-po,change_parent=int(v['parent'])-int(prev['parent']),change_gross=g-pg,change_below_gross_cost=g-pg-o+po,
                fixed_cost_cut_to_boundary=gap,price_recovery_to_boundary=gap/(1-limit))
        if v['variable']:
            contribution=s-int(v['variable'])
            rate=contribution/s
            printed(r,contribution_proxy=contribution,proxy_rate_pct=rate*100,sales_break_even=s-o/rate,
                    additional_sales_to_boundary=gap/(rate-limit))
            if v['sales_volume_change_pct']:
                weight=1+float(v['sales_volume_change_pct'])/100
                printed(r,composite_unit_revenue_pct=100*(s/(ps*weight)-1),composite_unit_variable_pct=100*(int(v['variable'])/(int(prev['variable'])*weight)-1),
                        composite_unit_spread_pct=100*(contribution/((ps-int(prev['variable']))*weight)-1))
    hist=table('prices','t')
    payouts=table('payouts','ex_date')
    assert len(payouts)==21
    for key,r in table('distribution_checks','ex_date').items():
        v=payouts[key]
        a,b,c,d,reported=[float(v[k]) for k in ['before_raw','before_adj','ex_raw','ex_adj','ils']]
        implied=(a-b*c/d)/100
        printed(r,implied_ils=implied,residual_ils=implied-reported,provider_minus_issuer_ils=reported-float(r['issuer_ils']))
        assert abs(implied-reported)<.0001
    positions=table('positions','case')
    assert len(positions)==7
    for (t,p),r in positions.items():
        a,b=r['entry'],r['exit']
        assert b=='2025-12-31'
        assert a==('2022-02-07' if p=='block' else '2024-11-13' if (t,p)==('POLP','next') else '2024-11-28')
        entry=80.50 if p=='block' else float(hist[t,a]['o'])/100
        out=float(hist[t,b]['c'])/100
        dist=sum(float(v['ils']) for (issuer,dt),v in payouts.items() if t==issuer and a<dt<=v['paid']<=b)
        def profit(k):return 100*((out*(1-k)+dist)/(entry*(1+k))-1)
        printed(r,opened_ils=entry,closed_ils=out,dividends_ils=dist,price_only_pct=100*(out/entry-1),gross_pct=profit(0),closing_session_volume=int(hist[t,b]['v']))
        if p=='block':continue
        start,end=hist[t,a],hist[t,b]
        adj=float(end['a'])*float(start['c'])/(float(start['a'])*float(start['o']))
        printed(r,opening_session_volume=int(start['v']),ten_bp_pct=profit(.001),fifty_bp_pct=profit(.005),reinvest_proxy_pct=100*(adj-1))
    # Direct PDF pages. Avoid rounded annual quarterly summaries for during-year evidence.
    records=book(rows('investors/bridges.csv'),'name','metric')
    originals={'Polyram':[(33535,266773,29660,250533),(103095,777646,85191,769406)],
               'Palram':[(80962,490313,65254,439127),(235508,1419291,143096,1294374)],
               'Rimoni':[(10610,46761,12239,52233),(34881,142704,37847,165217)]}
    for issuer,figs in originals.items():
        for period,(o,s,po,ps) in zip(['Q3','9M'],figs):
            printed(records[issuer,period+' 2024 margin change'],value=100*(o/s-po/ps))
    print('Israel industrial case arithmetic, 12 annual rows, 44 quarters, six original Q3/9M changes, 21 payments and seven positions')


if __name__=='__main__':
    hashes()
    finance()
    sensitivities()
    investor()
