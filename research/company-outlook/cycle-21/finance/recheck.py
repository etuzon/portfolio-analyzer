"""Post-review cross-checks of already reported calculations. Reads only Cycle 21.
Run after the coordinator has assembled ledger, returns and investment cases.
Does not issue labels, change criteria or estimate a rule.
"""
from decimal import Decimal as D
from panel import rows, key, HERE
from datetime import datetime
from fractions import Fraction as F
import json

def near(x,v,e='0.000001'):
    assert abs(D(x)-D(v))<D(e),(x,v)

def d(x):
    return datetime.strptime(x,'%d/%m/%Y')

def links():
    context={key(r):r for r in rows('context.csv')}
    errors=rows('../errors.csv')
    assert len(errors)==len(context)==317
    assert len(set(map(key,errors)))==317
    for a in errors:
        b=context[key(a)]
        for field in ('q3_url','year','id','accepted','archive_sha256','en','he','lines',
                      'reader_time','fcf','prior_fcf','fcf_ex_three','prior_fcf_ex_three'):
            assert a[field]==b[field],(key(a),field)
    for c in json.loads((HERE/'cases.json').read_text()):
        assert len(c['en'].splitlines())==len(c['he'].splitlines())
        assert all(item['url'].startswith('https://www.sec.gov/Archives/') for item in c['sources'])
    print(len(errors),'context rows matched by CIK, year, evidence and cash fields')

def housing():
    # Original CVM filings reviewed. Figures in BRL thousands, as printed unless noted.
    brazil={r['name'].split()[0]:r for r in rows('../ledger.csv') if r['sample']=='BR'}
    for name,pair in {'RNI':(121564,134933),'DIRECIONAL':(121390,134617),
                      'URBA':(121640,134477),'TECNISA':(121702,135247)}.items():
        t=brazil[name]
        assert all(str(j) in t[k] for j,k in zip(pair,('q3_url','outcome')))
        assert t['q3_date']<=t['decision']<t['published']
        v=100*D(t['raw_op'])/D(t['raw_sales'])
        near(v,t['q3_margin'])
        delta=100*(D(t['op'])/D(t['sales'])-D(t['prev_op'])/D(t['prev_sales']))
        near(delta,t['delta'])
        print(name, 'price to zero %',round(v,4),'published change pp',round(delta,4),
              'color',t['color'],'split',t['split'],'post-Q1 retention',t['release'])
    assert 528237-364692==163545
    assert round(163545/528237*100,1)==31
    assert round((1135-686)/1135*100,1)==39.6
    assert 86805+9081+6507+63503+28121+53611==247628
    assert 247628-58579-(37249+27776+13887)==110137
    assert 37031+13125-9242-32520==8394
    assert 20867+48363==69230 and 27824+15936==43760

def investors():
    # Independent reconstruction from deposited numerical inputs. No intermediate outputs as inputs.
    raw=rows('../investors/results_inputs.csv')
    for a,z in zip(raw,rows('../investors/operations.csv'),strict=True):
        assert (a['issuer'],a['period'])==(z['issuer'],z['period'])
        S,O,s,o=[int(a[k]) for k in ['revenue','op','comparative_revenue','comparative_op']]
        near(D(100*(O*s-o*S))/D(s*S),z['op_margin_change_pp'])
        if a['period'] in ['2024Q3','2025FY']:
            print(a['issuer'],a['period'],'change pp',z['op_margin_change_pp'])
    for r,t in zip(rows('../investors/cash_inputs.csv'),rows('../investors/cash.csv'),strict=True):
        assert D(r['operating_cash'])-sum(D(r[k]) for k in ['cash_equipment','cash_development_extra','principal_extra'])==D(t['residual_after_investment'])
    p={s['issuer']:s for s in rows('../investors/prices_inputs.csv')}
    for r in rows('../investors/returns.csv'):
        s=p[r['issuer']]
        assert d('12/12/2024')<d(s['immediate_date'])<d(s['deferred_date'])<d(s['ex_date'])<d(s['paid_date'])<d(s['exit_date'])
        fee=F(int(r['cost_bps_each_side']),10000)
        cash=F(s[r['distribution_basis']])*F(s['divisor'])
        gains=[]
        for t in ['immediate','deferred']:
            cost=F(s[t+'_open'])*(1+fee)
            proceeds=F(s['exit_close'])*(1-fee)+cash
            profit=100*(proceeds-cost)/cost
            pct=D(profit.numerator)/D(profit.denominator)
            near(pct,r[t+'_pct'])
            gains.append(pct)
        near(gains[1]-gains[0],r['deferred_minus_immediate_pp'])
        if (r['distribution_basis'],r['cost_bps_each_side'])==('issuer_dividend','10'):
            print(r['issuer'],'returns at 10 bp each way',*(round(t,3) for t in gains))

def prices():
    x=rows('../returns.csv')
    q={(*key(t),t['feed']):t for t in rows('../quotes.csv')}
    count=0
    for r in x:
        if not r['net'] or r['feed']=='C20':continue
        v=q[*key(r),r['feed']]
        assert v['decision']<v['entry']<v['exit']
        for col,tag,bp in [('gross','entry',0),('net','entry',10),('stress','entry',50),('later','wait',10)]:
            if not r[col]:continue
            factor=D(v[tag+'_a'])/D(v[tag+'_c'])
            cost=D(v[tag+'_o'])*factor*(1+D(bp)/10000)
            proceeds=D(v['exit_a'])*(1-D(bp)/10000)
            near(100*(proceeds-cost)/cost,r[col])
        count+=1
    print(count,'direct endpoints of',len(x),'US classifiable calls,',sum(r['feed']=='C20' for r in x),'carried from published earlier table')

def measure():
    for r in rows('../summary.csv'):
        if r['ref']!='base' or r['method'] not in ('base','memory','pressure','split','breadth','exchange','red','staged','release','joint'):continue
        tp,tn,fp,fn,n,severe,hit=[D(r[k]) for k in ('tp','tn','fp','fn','n','severe','hit_severe')]
        assert n==tp+fp+tn+fn and tp+fp==D(r['reviews'])
        near(100*(tp+tn)/n,r['accuracy'])
        near(100*tp/(tp+fp),r['precision'])
        near(50*(tp/(tp+fn)+tn/(tn+fp)),r['balanced'])
        near(100*hit/severe,r['severe_recall'])
        print(r['sample'],r['method'],'matched',n,'TP FP',tp,fp,'serious',hit,'of',severe)
    for r in rows('../quality.csv'):
        if (r['method'],r['ref']) in [('op_persistent','op_check'),('op_check','op_persistent')]:
            assert int(r['n'])==471
            assert D(r['wilson'])<75
            print(r['method'],'471 cases, accuracy / Wilson lower',round(D(r['accuracy']),2),round(D(r['wilson']),2),'failure hits',r['tp'])
    for r in rows('../growth.csv'):
        if r['metric']=='sales' and r['panel']=='financial' and r['method'] in ('flat','shared'):
            print(r['sample'],r['method'],'sales size error',round(D(r['mae']),4),'direction',round(D(r['direction']),4))

if __name__=='__main__':
    links()
    housing()
    investors()
    prices()
    measure()
