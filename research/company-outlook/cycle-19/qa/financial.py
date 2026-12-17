"""Read the archived financial exhibits, independently recalculate reported examples."""
from us import *
from statistics import mean
from datetime import datetime
from zoneinfo import ZoneInfo

def numbers(r):
    z={}
    for k,x in r.items():
        try:z[k]=F(x)
        except (ValueError,TypeError):continue
    return z
def equal(r,k,n,tolerance=1e-8):
    assert r[k] and abs(F(r[k])-n)<=tolerance,(r.get('key',r.get('cik')),k,r[k],float(n))
def growth():
    led=mapped('ledger',hk)
    older=mapped('../cycle-18/ledger',hk)
    inp=mapped('inputs',key)
    record=defaultdict(list)
    for r in rows('growth'):
        d=led[hk(r)];q=inp[key(r)]
        f=r['metric']
        for col in ('out','q3','annual','trend'):assert older[hk(r)][f+'_'+col]==r[col]
        assert r['flat']=='0'
        if r['fixed']:assert f=='opmargin' and r['fixed']==d['fixed_pp']
        for a,source,pre in [('out',d,'reported_'),('q3',q,'')]:
            if not r[a]:continue
            if f=='eps' or (a=='q3' and f in ('netmargin','net')):continue
            if f in ('op','net'):v=num(source,pre+f)-num(source,pre+'prev_'+f)
            elif f=='sales':v=100*(num(source,pre+'sales')/num(source,pre+'prev_sales')-1)
            else:
                field=f.removesuffix('margin')
                v=100*(num(source,pre+field)/num(source,pre+'sales')-num(source,pre+'prev_'+field)/num(source,pre+'prev_sales'))
            equal(r,a,v)
        record[r['horizon'],f].append(r)
    for r in rows('errors'):
        s=record[r['horizon'],r['metric']]
        z=[x for x in s if x['out'] and all(x[m] for m in r['panel'].split('+'))]
        assert int(r['n'])==len(z)
        if not z:continue
        diff=[F(x[r['method']])-F(x['out']) for x in z]
        equal(r,'mae',mean(abs(v) for v in diff))
        equal(r,'median',median(abs(v) for v in diff))
        equal(r,'bias',mean(diff))
        equal(r,'directions',sum((F(x[r['method']])<0)==(F(x['out'])<0) for x in z))
    print('US growth rows',sum(map(len,record.values())),'error summaries',len(rows('errors')))
def israel():
    for lock in ('design','freeze'):
        for line in (P/'finance'/f'{lock}.sha256').read_text().splitlines():
            digest,name=line.split(maxsplit=1)
            assert hashlib.sha256((P/'finance'/name).read_bytes()).hexdigest()==digest
    index=lambda f:mapped('finance/'+f,lambda x:x['key'])
    inputs,plans,later,results=map(index,['input','predictions','outcomes','results'])
    for i,plan in plans.items():
        x,y=numbers(inputs[i]),numbers(later[i])
        assert y['sales']-y['cost']==y['gp'] and y['pretax']-y['tax']==y['net']
        assert inputs[i]['units']==plan['units']==later[i]['units']==results[i]['units']
        assert plan['origin']=='2024-03-31' and plan['target']=='2024-12-31'
        assert abs(x['parent']/x['shares']-x['dil_eps'])<F(5,1000)
        base=x['op']/x['sales']
        for name,op,den,prior in [('last_q','q_op','q_sales','p'),('annual','op','sales','prior_')]:
            assert plan[name]==yes(x[op]/x[den]+F(1,200)<x[prior+op]/x[prior+den])
        for name,field in [('ecl_rate','ecl'),('over90_rate','gross90'),('write','write'),('warranty','warranty')]:
            if field not in x:assert not plan[name]
            else:
                def val(pre):return x[pre+field]/(x[pre+'ar'] if name.endswith('_rate') else 1)
                assert plan[name]==yes(val('')>val('prev_'))
        tax_factor=x['net']/x['pretax']
        if i=='M':
            mix=[numbers(a) for a in rows('finance/drivers')]
            residual=[a['revenue_2023']-a['backlog_2022']+a['backlog_2023'] for a in mix]
            z=sum(residual)
            shipping=F('63.112')
            fixed=x['gp']-x['op']-shipping
            profit=sum(b*a['gross_profit_2023']/a['revenue_2023'] for a,b in zip(mix,residual))-fixed-z*shipping/x['sales']
            equal(plan,'q1_sales',F('524.425')+sum(a['q1_backlog_2023']-a['q1_backlog_2022'] for a in mix if 'q1_backlog_2023' in a))
            equal(plan,'guide_sales',x['sales']*F('1.06'))
        if i=='D':
            z=1991
            profit=F('169.2')
            net=F('106.9')-F('3.8')*tax_factor
            eps=F('3.815')-F('3.8')*tax_factor/x['shares']
        if i=='S':
            keep=x['sales']-F(1690,12)
            z=keep+(5303-805)*F('0.017')
            profit=keep*(x['op']-70)/x['sales']+25-25
        if i!='D':
            net=(profit-(x['op']-x['pretax']))*tax_factor
            eps=(net+x['parent']-x['net'])/x['shares']
        for f,v in [('sales',z),('op',profit),('net',net),('dil_eps',eps),('margin_pp',100*profit/z)]:equal(plan,f,v)
        assert plan['bridge']==yes(profit/z+F(1,200)<base)
        margin0=y['base_op']/y['base_sales']
        change=y['op']/y['sales']-margin0
        cf=y['cfo']-y['base_cfo']
        c=results[i]
        assert c['decline']==yes(change<F(-1,200)) and c['turn']==yes(y['op']<0<y['base_op'])
        assert c['net_down']==yes(y['net']<y['base_net']) and c['cfo_fell_5']==yes(20*cf<=-y['base_sales'])
        equal(c,'change_pp',100*change)
        equal(c,'op_floor_at_actual_sales',y['sales']*(margin0-F(1,200)))
        for t,u in [('23',x),('24',y)]:
            after=u['cfo']-u['tangible']
            equal(c,'cash_'+t+'_after_pp',after)
            equal(c,'cash_'+t+'_after_pp_intangibles_lease',after-u['intangible']-u['lease'])
        print('Israeli case',i,'observed pp change',round(float(change*100),3),'forecast minus reported operating profit',round(float(profit-y['op']),3))
    for r in rows('finance/errors'):
        e=F(r['forecast'])-F(r['actual'])
        equal(r,'error',e,2e-8);equal(r,'abs_error',abs(e),2e-8)
    print('Israeli forecast errors',len(rows('finance/errors')))
def examples():
    us=mapped('finance/us_notes',lambda r:r['key'])
    led=mapped('ledger',hk)
    for r in rows('finance/us_checks'):
        x=us[r['key']]
        d=led['future',*key(x)]
        y=numbers(x)
        for f,g in [('target_sales','sales'),('target_op','op'),('base_sales','prev_sales'),('base_op','prev_op')]:assert y[f]*1000000==num(d,'reported_'+g)
        for f in ('filed','accepted','published'):assert d[f]==r[f]
        assert d['outcome_accepted']==r['target_accepted'] and d['actual']==r['decline'] and d['severe']==r['severe']
        if 'start' in y:assert y['finish']==y['start']+y['recognized']-y['removed']+y.get('recovered',0)+y.get('other',0)
        delta=y['target_op']/y['target_sales']-y['base_op']/y['base_sales']
        equal(r,'shortfall_to_avoid_event_usd_m',y['target_sales']*(-F(1,200)-delta))
        equal(r,'actual_margin_change_pp',100*delta)
        if 'annual_provision' in y:
            equal(r,'margin_change_before_both_provisions_pp',100*(delta+y['annual_provision']/y['target_sales']-y['base_provision']/y['base_sales']))
        risk='chargeoff' if x['signal']=='wrate' else 'provision'
        equal(r,'bps',10000*y['current_'+risk]/y['sales'])
        equal(r,'prior_bps',10000*y['prior_'+risk]/y['prior_sales'])
    early={(r['key'],r['period']):r for r in rows('finance/earlier')}
    for r in rows('finance/timing'):
        if r['current_ytd_bps']:
            y=numbers(early[r['key'],r['period'][-1]])
            equal(r,'current_ytd_bps',10000*y['current_amount']/y['current_sales'])
            equal(r,'prior_ytd_bps',10000*y['prior_amount']/y['prior_sales'])
            equal(r,'quarter_change_pp',100*(y['current_q_op']/y['current_q_sales']-y['prior_q_op']/y['prior_q_sales']))
        if r['when']:
            x=led['future',*key(us[r['key']])]
            for f,ref in [('from_decision','decision'),('from_q3','filed')]:assert int(r[f])==(date.fromisoformat(r['when'])-date.fromisoformat(x[ref])).days
    p=next(r for r in rows('../cycle-16/inputs') if r['acc']=='0001085869-22-000081')
    x=next(r for r in rows('finance/us_dates') if r['key']=='pr' and r['period']=='1')
    assert p['filed']==x['filed'] and p['url']==x['document']
    assert datetime.fromisoformat(p['accepted']).astimezone(ZoneInfo('America/New_York')).replace(tzinfo=None)==datetime.fromisoformat(x['accepted_ET'])
    print('US case statements',len(us),'timing observations',len(rows('finance/timing')))
def investor():
    vals=mapped('investors/calculations',lambda r:r['calculation'])
    def compare(k,x):equal(vals[k],'result',x,5.1e-7)
    for rec in rows('investors/amounts'):
        y=numbers(rec)
        name=f"{rec['issuer']} {rec['period']} "
        compare(name+'reported operating margin',100*y['op']/y['sales'])
        if 'gross' in y:compare(name+'gross margin',100*y['gross']/y['sales'])
        if 'cash_ppe' in y:
            v=y['cfo']-y['cash_ppe']-y.get('cash_intangibles',0)
            compare(name+'after cash capital spending',v)
            compare(name+'after cash capital spending lease principal and interest',v-y['lease_principal']-y.get('financing_interest',0))
    compare('FlightSafety incremental profit per net fixed assets',F(15900,509))
    compare('FlightSafety unbridged fixed asset movement',570+1635-923-1079)
    compare('FlightSafety incremental profit per excess capex',F(15900,712))
    compare('USAir preferred annual dividend',358*F('0.0925'))
    compare('Capital Cities after tax gain',(630-F('172.5'))*F('.65'))
    compare('ConocoPhillips price gap as share of position cost',100*F(4398-7008,7008))
    compare('Additional profit to avert FY25 margin event at actual sales',(F('48.270')/F('258.981')-F('0.005'))*F('314.083')-F('56.228'))
    compare('Q2 publication to annual publication',(date(2026,3,25)-date(2025,8,17)).days)
    print('Investor reported financial periods',len(rows('investors/amounts')))
if __name__=='__main__':growth();israel();examples();investor()
