"""Diagnostic case checks with integer units, raw prices and independent arithmetic."""
from common import *
from economic_audit import C,audit,read,group
from itertools import product
import json

I=STUDY/'investors'
src=group('investors/sources',lambda r:r['source'])
qkey=lambda r:(r['issuer'],r['period'])
as_iso=lambda s:datetime.strptime(s,'%d/%m/%Y').date().isoformat()
N=Fraction
def sources():
    verify(I/'selection.sha256')
    for r in read('qa/investor_hash_audit'):
        assert r['sha256']==src[r['source']]['raw_sha256']
    cards=json.loads((I/'cards.json').read_text())
    for card in cards:
        assert card['en'] and card['he'] and card['sources']
        for x in card['sources']:
            assert any(all(s[k]==v for k,v in x.items()) for s in src.values())
    print('Investor sources',len(src),'verified hashes at capture',len(list(read('qa/investor_hash_audit'))),'cards',len(cards))
def ops():
    originals=group('investors/results_inputs',qkey)
    statements=group('investors/operations',qkey)
    assert originals.keys()==statements.keys() and len(statements)==18
    for i,r in originals.items():
        b,h,p,n,s,g,o,z=[N(r[f]) for t in ('comparative_','') for f in [t+x for x in ('revenue','gross_profit','op','net')]]
        bad,severe,pp=event(o,s,p,b)
        audit('invest operating',statements[i],dict(sales_growth_pct=(s-b)*100/b,gross_margin_pct=g*100/s,
             gross_margin_change_pp=event(g,s,h,b)[2],prior_op_margin_pct=p*100/b,op_margin_pct=o*100/s,op_margin_change_pp=pp,
             worse_than_minus_half_pp=str(bool(bad)),serious=str(bool(severe)),pretax_operating_change=o-p,net_income_change=z-n,
             observed_op_change_per_sales_change_pct=100*(o-p)/(s-b),price_cut_to_zero_pct_fixed_units_costs=100*o/s if o>0 else None,
             volume_drop_pct_if_all_COGS_variable_and_other_costs_fixed=100*o/g if o>0 else None))
        if i==('PCBT','2025Q4'):
            assert 0<pp+N(1,2)<N('0.004') and not bad and event(o-2,s,p,b)[0] and not event(o-1,s,p,b)[0]
            print('PCBT Q4 margin change',float(pp),'pp, expense to boundary',float((pp+N(1,2))*s/100),'USDk')
    for name,v in [('PCBT',[152875,27883,10400,8481,181632,37978,18066,13074]),('ELTK',[46527,10339,4392,4224,51790,7984,2347,826])]:
        assert [int(q) for q in list(originals[name,'2025FY'].values())[3:]]==v
        q1,q2,q3,m9,fy,annual,q4=[originals[name,x] for x in ('2024Q1','2024Q2','2024Q3','2024M9','2024FY','2025FY','2025Q4')]
        for key in ('revenue','gross_profit','op','net'):
            assert sum(int(q[key]) for q in (q1,q2,q3))==int(m9[key])
            assert fy[key]==annual['comparative_'+key]
            assert int(fy[key])-int(m9[key])-int(q4['comparative_'+key])==(-1 if name=='ELTK' and key=='net' else 0)
    residuals=group('investors/cash',qkey)
    for v in read('investors/cash_inputs'):
        i=qkey(v)
        x,p,e,l=[int(v[f]) for f in ('operating_cash','cash_equipment','cash_development_extra','principal_extra')]
        net=int(originals[i]['net']) if i in originals else None
        audit('invest cash',residuals.pop(i),dict(cash_before_capex=x-l,residual_after_investment=x-(p+e+l),cfo_minus_net=x-net if net!=None else None))
    assert not residuals
def prices():
    results=group('investors/returns',lambda r:(r['issuer'],r['distribution_basis'],int(r['cost_bps_each_side'])))
    checks=group('investors/action_check',lambda r:r['source'])
    for r in read('investors/prices_inputs'):
        name=r['issuer']
        sec=name=='ELTK'
        currency='USD' if sec else 'ILS'
        divisor=1 if sec else 100
        assert r['ccy']==currency and int(r['divisor'])==divisor
        p,d='elp eld'.split() if sec else 'pcp pcd'.split()
        quotes,dist=[HERE/'.work/prices'/f for f in (p,d)]
        assert digest(quotes)==src[p]['raw_sha256'] and digest(dist)==src[d]['raw_sha256']
        history={v['t']:v for v in json.loads(quotes.read_text(),parse_float=N)['data']}
        dates=sorted(t for t in history if '2024-12-12'<=t<'2026-01-01')
        adj={t:N(history[t]['a'])/history[t]['c'] for t in dates}
        jumps=sorted(((abs(adj[b]-adj[a]),b) for a,b in zip(dates,dates[1:])),reverse=True)
        local=lambda v:date.fromisoformat(v).strftime('%d/%m/%Y')
        audit('invest action',checks.pop(p),dict(sessions_incl_anchor=len(dates),first=local(dates[0]),last=local(dates[-1]),
                largest_factor_change=jumps[0][0],date_largest=local(jumps[0][1]),next_largest_factor_change=jumps[1][0],date_second=local(jumps[1][1])))
        release=as_iso(src['el24' if sec else 'pc24']['date'])
        start,later,exit,pre,ex,paid=[as_iso(r[tag+'_date']) for tag in ('immediate','deferred','exit','pre','ex','paid')]
        assert start==min(x for x in history if x>'2024-12-12') and later==min(x for x in history if x>release)
        assert exit==max(x for x in history if x<'2026-01-01')
        assert start<later<pre<ex<=paid<=exit and pre==max(x for x in history if x<ex)
        assert all(history[x]['v']>0 for x in [start,later,exit])
        audit('invest raw price',r,dict(immediate_open=history[start]['o'],deferred_open=history[later]['o'],exit_close=history[exit]['c'],
              pre_raw=history[pre]['c'],pre_adjusted=history[pre]['a'],ex_raw=history[ex]['c'],ex_adjusted=history[ex]['a']))
        issuer=N('0.19') if sec else N('25.04882')/100
        implied=(N(history[pre]['c'])-N(history[pre]['a'])*history[ex]['c']/history[ex]['a'])/divisor
        div=N('0.1425') if sec else N('0.25027')
        text=dist.read_text()
        assert f'dt:"{ex}"' in text and str(float(div)) in text and f'pay:"{paid}"' in text and implied==div
        assert N(r['issuer_dividend'])==issuer and N(r['provider_dividend'])==div and issuer!=div
        for source,d in [('issuer_dividend',issuer),('provider_dividend',div)]:
            for fee in (0,10,50):
                proceeds=history[exit]['c']*(10000-fee)+d*divisor*10000
                early,late=[100*(proceeds/(history[t]['o']*(10000+fee))-1) for t in (start,later)]
                audit('invest price scenario',results.pop((name,source,fee)),dict(currency=currency,cash_per_share=d,implied_from_series=div,
                         immediate_pct=early,deferred_pct=late,deferred_minus_immediate_pp=late-early))
                if fee==10:print(name,source,'10bp',float(early),float(late),float(late-early))
    assert not results and not checks
def bridges():
    # Values measured in original units. Check retained signed and rejected sensitivities as arithmetic only.
    vals=[N(-7464)]
    for a,b,h in [(72864,44318,N(3,2)),(78946,48645,N(5,4)),(97460,62865,N(1))]:
        vals.extend((N(a,b),a-b*h,a-b*N(3,2)))
    vals.extend((N(740300,10095),event(20584,83399,20027,75140)[2],N(1074500,9853),N(446900,16129),
             22301-25905,event(4547,51790,4392,46527)[2],N(80000000,4134950),N(80000000,5950267),-6263+5836,47644))
    for shares,earnings in [(1163182564,15855),(945867403,11872)]:
        ownership=N(63905931,shares)
        vals.extend([100*ownership,earnings*ownership])
    eps=[N(profit*1000,shares) for profit,shares in [(59531,20000436),(55256,18595651),(57411,17528214),(94680,16864919)]]
    vals.extend(eps)
    vals.extend([92953,N(4151600,120424),1969,2589,N('575.24'),2147,N('12.75'),N('29.25'),N(5490000,75196),N(9400000,82451),
                 N(1806600,92600),N(1806600,89032),N('171.9'),4087-48453*(N(3653,40900)-N(1,200)),-3819,N(402400,17894),-3266,-1930])
    apple=N(161155000000,907559761)
    vals.extend([apple,apple/eps[-1],apple/20,N(92953000,16864919)])
    vals.extend([6000-5309,1146-1276,event(37978,181632,27883,152875)[2]])
    vals.append((17283-2713)-(14928-664))
    for r,n in zip(read('investors/bridges'),vals,strict=True):
        assert all(x in src for x in r['source'].split()) and r['unit']
        audit('invest bridge',r,dict(value=n))
if __name__=='__main__':
    sources();ops();prices();bridges()
    print('Verified cells',C)
