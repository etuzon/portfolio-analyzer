"""Check 11 retrospective cases against reported USD and compute bounded scenarios."""
from decimal import Decimal as D
from datetime import date
from panel import rows, write, key, historical_us, HERE
import json, gzip, hashlib, sys

M=D(1_000_000)
def dollars(d,k):return D(d[k])/M
def amounts(d):return [dollars(d,k) for k in ('sales','op','prev_sales','prev_op')]

facts={(r['cik'],r['year']):r for r in rows('../../cycle-19/inputs.csv')}
ledger={key(r):r for r in historical_us()}
cash={key(r):r for r in rows('context.csv')}
sources=rows('sources.csv')
assert len({r['url'] for r in sources})==len(sources)
keys={int(r['case']):key(r) for r in sources}
def filing_times():
    archive={s['cik']:s for s in rows('../../cycle-16/sources.csv') if s['kind']=='filings'}
    checked=[]
    for r in sources:
        cik,acc,filename=r['url'].split('/')[6:]
        if cik=='37996':
            # SEC index L15–19, 27 October filing date, preceding evening acceptance.
            assert acc=='000003799623000068' and r['date']=='2023-10-27'
            source='https://www.sec.gov/Archives/edgar/data/37996/0000037996-23-000068-index.htm'
            timestamp='2023-10-26T19:41:47-04:00'
            digest=''
        else:
            s=archive[cik.zfill(10)]
            raw=gzip.decompress((HERE.parents[3]/'.runtime'/s['path']).read_bytes())
            digest=hashlib.sha256(raw).hexdigest()
            assert digest==s['sha256']
            meta=json.loads(raw)['filings']['recent']
            i,=[i for i,x in enumerate(meta['accessionNumber']) if x.replace('-','')==acc]
            assert r['date']==meta['filingDate'][i] and filename==meta['primaryDocument'][i]
            source=s['url']
            timestamp=meta['acceptanceDateTime'][i]
        checked.append(dict(case=r['case'],url=r['url'],date=r['date'],acceptance=timestamp,
                            accepted_source=source,archive_sha256=digest))
    write('filings.csv',checked)
if '--archive' in sys.argv:
    filing_times()
assert {t['url']:t['date'] for t in rows('filings.csv')}=={t['url']:t['date'] for t in sources}
for t in sources:
    r=ledger[key(t)]
    assert (t['date']<=r['decision'])==(t['status']=='known')
    assert t['url'].startswith('https://www.sec.gov/Archives/edgar/')
    assert t['reader_time'] and t['lines']
missed={key(r) for r in ledger.values() if r['base']=='0' and r['severe']=='1'}
assert missed<=set(keys.values()) and len(missed)==5
# Isolate specified operating charges in USD millions. Prior year delta is zero if unchanged by design.
# Full reversal holds indirect effects fixed. The stated comparison year stays as filed unless adjusted.
test={99:('warranty increase','4.157','0'),133:('impairment','52.874470','0'),
      174:('held for sale','5.511','0'),210:('goodwill and trademark','38.255','0'),
      253:('contingent consideration, both years','398.6','-9.8')}
def audit(i):
    k=keys[i]
    r,q=ledger[k],facts[k]
    assert q['url']==r['q3_url'] and q['filed']==r['q3_date']
    assert all(any(s['url']==r[z] and s['date']==r[d] for s in sources)
               for z,d in [('q3_url','q3_date'),('outcome','published')])
    s,o,sp,op=amounts(q)
    f,b,fp,bp=amounts(r)
    gap=(b/f-bp/fp)*100
    quarter=(o/s-op/sp)*100
    assert abs(gap-D(r['delta']))<D('1e-20') and abs(quarter-D(r['q3_pp']))<D('1e-20')
    assert (gap<D('-.5'))==(r['actual']=='1')
    out=dict(case=i,id=k[0],year=k[1],name=r['name'],decision=r['decision'],
             q3_prev_sales=sp,q3_prev_op=op,q3_sales=s,q3_op=o,q3_change_pp=quarter,
             q3_cost_gap_to_decline=o-s*(op/sp-D('.005')),
             zero_price_pct=100*o/s if o>0 else None,
             zero_volume_pct_c25=400*o/s if o>0 else None,
             cost_rise_to_zero_usdm=o if o>0 else None,
             published=r['published'],fy_prev_sales=fp,fy_prev_op=bp,fy_sales=f,fy_op=b,change_pp=gap,
             decision_days=(date.fromisoformat(r['published'])-date.fromisoformat(r['decision'])).days,
             warned=r['base'],event=r['actual'],severe=r['severe'],condition=None,expense=None,
             prior_expense=None,adjusted=None,adjusted_delta_pp=None,clearance_usdm=None)
    if i in test:
        name,x,y=test[i]
        adj=b+D(x)
        g=100*(adj/f-(bp+D(y))/fp)
        out.update(condition=name,expense=x,prior_expense=y,adjusted=adj,
                   adjusted_delta_pp=g,clearance_usdm=(g+D('.5'))*f/100)
    return out
cases={i:audit(i) for i in keys}
write('checks.csv',list(cases.values()))
for i,c in cases.items():
    print(i,*(f'{k}={float(v):.7f}' for k,v in c.items() if v is not None and k in (
          'q3_cost_gap_to_decline','zero_price_pct','zero_volume_pct_c25','adjusted','adjusted_delta_pp','clearance_usdm')))

def money(i,k):return dollars(cash[keys[i]],k)

# All arithmetic below is in USD millions unless the key gives the unit.
# Sources are case identifiers in sources.csv. All derived values stay separate from labels.
resources_22=money(173,'cash')+15-D('11.904062')
resources_23=money(174,'cash')+D('21.843961')-D('5.395404')
daily=cases[174]['q3_sales']/92
change=money(174,'fcf')-money(174,'prior_fcf')
ar_effect=money(174,'prior_ar_use')-money(174,'ar_use')
ap_effect=D('8.747102')-D('3.076785')
assert D('2.176010')+D('1.210179')-D('1.028844')==D('2.357345')
assert D('.840522')+D('1.143757')+D('.093368')==D('2.077647')
assert D('13.477')+D('10.521')+D('.579')-D('5.519')-D('.386')==D('18.672')
assert D('18.479')+D('1.934')-D('15.057')-D('1.199')==D(test[99][1])
assert D('21.610')+D('18.479')+D('1.934')-D('13.052')-D('1.448')==D('27.523')
assert D('35.913')+D('2.342')==D(test[210][1])
sensitivity={
'99':dict(stale_no_roll_gap=D('183.918')-money(99,'cash'),new_nominal_room=275-D('183.918'),
          price_loss_3pct=cases[99]['q3_sales']*D('.03'),
          old_line_interest_annual_if_unchanged=D('183.918')*D('.0715')),
'100':dict(top_three_sales_pct=39+17+12,sales_min=70-15,sales_max=100-15,
    pretax_min=25-4,pretax_max=40-4,later_sales_estimate=99-15,later_pretax_estimate=27-4,
    pretax_impact_per_lost_dollar_3Q=D(4)/15,pretax_impact_per_lost_dollar_2H=D(27)/99,
    gross_change=D('741.4')-D('624.3'),sales_change=cases[100]['fy_sales']-cases[100]['fy_prev_sales']),
'133':dict(annual_coupon=300*D('.08625'),half_year_coupon=150*D('.08625'),
           static_cash_after_coupon=money(133,'cash')-150*D('.08625')),
'173':dict(sep_ceiling=resources_22),
'174':dict(report_cash_change=change,AR_effect=ar_effect,AP_and_accrual_effect=ap_effect,
           change_ex_both=change-ar_effect-ap_effect,sep_ceiling=resources_23,
           sep_daily_billings_proxy=daily,days_if_all=resources_23/daily,days_if_half=2*resources_23/daily,
           all_30_gap=30*daily-resources_23,half_30_room=resources_23-15*daily,
           quarter_pure_price_stress_1pct=cases[174]['q3_op']-cases[174]['q3_sales']/100),
'210':dict(after_software_prior=money(210,'prior_fcf')-D('6.447'),
           after_software=money(210,'fcf')-D('14.594'),
           after_software_ex_three_prior=money(210,'prior_fcf_ex_three')-D('6.447'),
           after_software_ex_three=money(210,'fcf_ex_three')-D('14.594'),
           overdue_financing_old=D('.713')+D('.078')+D('.073'),
           overdue_financing_new=D('1.052')+D('.201')+D('.270'),
           unbilled_late_exposure_old=D('.329')+D('.386'),
           unbilled_late_exposure_new=D('2.237')+D('.867'),
           q3_headroom_usd=cases[210]['q3_cost_gap_to_decline']*M),
'253':dict(cash_ex_payment=money(253,'cash')-700,
           cash_ex_payment_and_accrued_dividend=money(253,'cash')-700-D('37.3'),
           max_nominal_price=700+1250,prior_adjusted=cases[253]['fy_prev_op']-D('9.8'),
           payer_proxy_change_pct=(D(301)/299-1)*100,active_proxy_change_pct=(D('7.6')/D('8.4')-1)*100,
           delta_single_reversal_pp=100*(cases[253]['adjusted']/cases[253]['fy_sales']-
                                         cases[253]['fy_prev_op']/cases[253]['fy_prev_sales'])),
'39':dict(q4_fixed_discount=D('.6')*(D('2.41')-D('2.08')),
          miss_low_kt=770-757,miss_high_kt=790-757,
          approx_output_nominal_pct_24=100*D(757)/927,approx_output_nominal_pct_25=100*D(826)/927,
          prior_volume_rate_effect=D('28.4')*(D('3.46')-D('2.30')),
          new_rate_quantity_effect=(D('30.5')-D('28.4'))*D('3.46'),
          gas_shock_usd_per_mmbtu=cases[39]['fy_op']/D('30.5'),
          UAN_price=482775*D(58)/M,UAN_volume=(549955-482775)*D(347)/M),
'400':dict(fixed_absorption_drag=111-12,op_decline=cases[400]['fy_prev_op']-cases[400]['fy_op'],
           known_sales_effect=-75+38+24,other_sales=cases[400]['fy_sales']-cases[400]['fy_prev_sales']-(-75+38+24))}
(HERE/'scenarios.json').write_text(json.dumps(sensitivity,default=str,indent=2)+'\n')

if (HERE/'cases.json').exists():
    cards=json.loads((HERE/'cases.json').read_text())
    assert {key(r) for r in ledger.values() if key(r) in missed} <= {(r['id'],str(r['year'])) for r in cards}
    for r in cards:
        assert (r['id'],str(r['year'])) in set(keys.values())
        assert r['en'] and r['he'] and r['sources']
        for s in r['sources']:
            assert any(t['url']==s['url'] and t['date']=='-'.join(reversed(s['date'].split('/'))) for t in sources)
