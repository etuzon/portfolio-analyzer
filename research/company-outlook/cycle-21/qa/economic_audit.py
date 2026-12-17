"""Decisions, gross leverage, cash quality, stress bounds and dedicated case arithmetic."""
from common import *
from collections import defaultdict,Counter
from itertools import product
from math import isclose
import json

C=Counter()
def read(name):
    yield from rows(STUDY/(name+'.csv'))
def k(r):return r.get('id',r.get('cik')),r['year']
def group(f,key=k):
    data=list(read(f))
    bykey={key(r):r for r in data}
    assert len(data)==len(bykey)
    return bykey
def audit(label,row,fields):
    for n,v in fields.items():
        observed=row[n]
        if v is None or type(v) is str:
            ok=(observed==('' if v is None else v))
        else:
            ok=observed!='' and isclose(float(v),float(observed),abs_tol=(.00000051 if label.startswith('invest') else 1e-8),rel_tol=1e-10)
        assert ok,(label,k(row) if 'year' in row else row.get('issuer'),n,v,observed)
        C[label]+=1
def days(b,a):
    return (date.fromisoformat(b)-date.fromisoformat(a)).days if a and b else None
def shift(v):return (v>0)-(v<0)
M=1000000
L=group('ledger')
focus=group('qa/us_errors')
X=group('finance/context')

def contexts():
    panel=group('finance/cash')
    records=group('errors')
    filings=group('../cycle-19/inputs')
    notes=group('finance/markets',lambda r:r['url'])
    assert len(X)==len(notes)==317 and X.keys()==focus.keys()==records.keys()==panel.keys()
    rival=group('rivals',lambda r:(k(r),r['other']))
    total=len(rival)
    same_issue=0
    cash_examples=Counter()
    unadjusted=0
    divergences=0
    for key,obs in X.items():
        c,y=key
        l=L[key]
        raw=filings[key]
        assert obs['accepted'][:10]<=l['decision'] and obs['q3_date']<=l['decision']
        assert obs['acc'].replace('-','') in obs['q3_url'] and obs['q3_url']==raw['url']==l['q3_url']
        note=notes[raw['url']]
        assert note['lines'] and note['reader_time'] and any('\u05d0'<=s<='\u05ea' for s in note['he']) and note['en']
        audit('context',obs,panel[key]|{n:note[n] for n in ('he','en','reader_time','lines')})
        audit('error',records[key],obs)
        audit('error',records[key],l)
        mapping={'cash':'funds','line':'line','current_debt':'debt','rpo':'rpo','ar_use':'drain','prior_ar_use':'prev_drain'}
        audit('independent input',obs,dict(cfo=numeric(l['m9_cfo']),ppe=numeric(l['m9_ppe']),**{n:numeric(raw[v]) for n,v in mapping.items()}))
        for p in ('','prior_'):
            o,e,ar,stock,ap=(numeric(obs[p+n]) for n in ('cfo','ppe','ar_use','inv_use','ap_source'))
            net=o-e if o!=None and e!=None else None
            ex=net-(ap-stock-ar) if None not in (ap,stock,ar,net) else None
            audit('cash flow',obs,{p+'fcf':net,p+'fcf_ex_three':ex})
        if obs['fcf'] and obs['prior_fcf']:
            unadjusted+=1
        if obs['fcf_ex_three'] and obs['prior_fcf_ex_three']:
            reported=numeric(obs['fcf'])-numeric(obs['prior_fcf'])
            alt=numeric(obs['fcf_ex_three'])-numeric(obs['prior_fcf_ex_three'])
            cash_examples[shift(reported),shift(alt)]+=1
            divergences+=int(alt*reported<0)
        linked=records[key]['opposites'].split()
        possible={r['id'] for r in L.values() if r['sample']=='US' and r['sector']==l['sector'] and r['id']!=c and r['base']==l['base'] and r['actual'] and r['actual']!=l['actual'] and r['year']==y}
        assert set(linked)==possible and len(possible)==len(linked)
        same_issue+=bool(possible)
        for other in possible:
            op=L[other,y]
            audit('rival',rival.pop((key,other)),dict(focal=l['name'],opposite=op['name'],same_color=int(l['color']==op['color']),same_peers=int(l['peer_ids']==op['peer_ids']),focal_change=l['q3_pp'],opposite_change=op['q3_pp'],focal_sales=l['q3_sales'],opposite_sales=op['q3_sales'],focal_annual=l['delta'],opposite_annual=op['delta'],focal_filing=l['q3_url'],other_filing=op['q3_url']))
    assert not rival and unadjusted==267 and divergences==17 and sum(cash_examples.values())==54
    print('Case coverage',len(X),len({c for c,y in X}),'IDs,',len({r['sector'] for r in X.values()}),'industries',same_issue,'with',total,'pairs')
    print('Cash',unadjusted,'paired source cash less PP&E',sum(cash_examples.values()),'fully matched three working capital changes',cash_examples)

def economics():
    expo=group('exposure')
    errors=group('errors')
    assert expo.keys()=={i for i,r in L.items() if r['color']}
    cross=defaultdict(list)
    for i,t in expo.items():
        l=L[i]
        s,o,g=(numeric(l[v]) for v in ('raw_sales','raw_op','raw_gross'))
        observed=None not in (s,o) and s>0
        pos=observed and o>0
        vol=pos and g!=None and 0<g<=s
        a,b,prev,old=(numeric(l[v]) for v in ('sales','op','prev_sales','prev_op'))
        goal=(old/prev-Fraction(1,200)) if None not in (a,b,prev,old) and prev>0 and a>0 else None
        gap=a*goal-b if goal!=None else None
        fields=dict(deficit=max(0,-o) if observed else None,
            price_cut=100*o/s if pos else None,cost_shock=100*o/(s-o) if pos and s>o else None,
            volume_proxy=100*o/g if vol else None,break_even=(s-o*s/g) if vol and o<=g else None,
            boundary=100*goal if goal!=None else None,
            price_to_restore=gap/(1-goal) if gap!=None and gap>0 and goal<1 else None)
        gapname='threshold_gap'
        fields[gapname]=gap
        early=sorted((l[period+'_date'],period) for period in ('annual','q1','q2','q3','nine') if l[period+'_date'] and decline(numeric(l[period+'_pp'])))
        start,period=early[0] if early else ('','')
        low,high=numeric(l['peer_min']),numeric(l['peer_max'])
        clue=''.join(n for n in (('v6' if l['sample']=='US' else 'annual'),'q3','peer') if l[n]=='1')
        fields.update(triggers=clue,early_day=start,early_clue=period,days_before=days(l['decision'],start),first_target=l['first_date'],
                dispersion=high-low if l['peer_pp'] else None,split_sign=int(low*2<-1 and high*2>1) if l['peer_pp'] else None)
        audit('exposure',t,fields)
        if i in errors:audit('error calculations',errors[i],fields)
        if l['base']=='1':
            m=l|t
            for n in 'color triggers path gross arload absorption debtgap creditgap remaining wrate split_sign'.split():
                cross[l['sample'],n,m[n]].append(l)
    for a in read('evidence'):
        data=cross.pop((a['sample'],a['field'],a['value']))
        audit('evidence',a,dict(n=len(data),graded=sum(bool(r['actual']) for r in data),events=sum(r['actual']=='1' for r in data),alarms=sum(r['actual']=='0' for r in data),severe=sum(r['severe']=='1' for r in data)))
    assert not cross
    print('Exposure decisions',len(expo),'gap field',gapname)

def cases():
    card=group('finance/checks',lambda r:r['case'])
    misses={i for i in focus if L[i]['severe']=='1'}
    assert len(misses)==5 and misses<={k(r) for r in card.values()}
    src=list(read('finance/sources'))
    filings=group('finance/filings',lambda r:r['url'])
    assert len(filings)==len(src)
    raw_hash={r['url']:r['sha256'] for r in read('../cycle-16/sources') if r['kind']=='filings'}
    for s in src:
        accepted=filings[s['url']]
        assert accepted['date']==s['date'] and accepted['acceptance'][:10]<=s['date']
        if accepted['archive_sha256']:
            assert accepted['archive_sha256']==raw_hash[accepted['accepted_source']]
        else:assert accepted['accepted_source'].endswith('0000037996-23-000068-index.htm')
        main=L[k(s)]
        assert k(card[s['case']])==k(s) and (s['date']<=main['decision'])==(s['status']=='known') and s['url'].startswith('https://') and s['lines']
    for num,c in card.items():
        t=L[k(c)]
        assert all(any(r['url']==t[x] and r['date']==t[y] for r in src) for x,y in (('q3_url','q3_date'),('outcome','published')))
        d={n:numeric(t[x])/M for n,x in zip(('q3_op','q3_sales','q3_prev_op','q3_prev_sales','fy_op','fy_sales','fy_prev_op','fy_prev_sales'),('raw_op','raw_sales','raw_prev_op','raw_prev_sales','op','sales','prev_op','prev_sales'))}
        for name in ('q3','fy'):
            a,b,p,q=[d[name+'_'+n] for n in ('op','sales','prev_op','prev_sales')]
            _,_,chg=event(a,b,p,q)
            if name=='q3':
                d.update(q3_change_pp=chg,q3_cost_gap_to_decline=b*(chg+Fraction(1,2))/100,zero_price_pct=100*a/b if a>0 else None,
                         zero_volume_pct_c25=400*a/b if a>0 else None,cost_rise_to_zero_usdm=a if a>0 else None)
            else:d.update(change_pp=chg)
        d.update(decision_days=days(t['published'],t['decision']),warned=t['base'],event=t['actual'],severe=t['severe'])
        if c['expense']:
            adjust=a+numeric(c['expense'])
            delta=event(adjust,b,p+numeric(c['prior_expense']),q)[2]
            d.update(adjusted=adjust,adjusted_delta_pp=delta,clearance_usdm=(delta+Fraction(1,2))*b/100)
        audit('case',c,d)
    scenario=json.loads((STUDY/'finance/scenarios.json').read_text())
    avail=Fraction(870233+21843961-5395404,M)
    rate=numeric(card['174']['q3_sales'])/92
    change=Fraction((6667825-204915+4318893+627216)-(13079923-5251088)-(8747102-3076785),M)
    audit('scenario',scenario['174'],dict(sep_ceiling=avail,days_if_all=avail/rate,days_if_half=2*avail/rate,all_30_gap=30*rate-avail,half_30_room=avail-15*rate,change_ex_both=change))
    audit('scenario',scenario['99'],dict(stale_no_roll_gap=numeric('183.918')-numeric(X[k(card['99'])]['cash'])/M,new_nominal_room=numeric('91.082')))
    audit('scenario',scenario['133'],dict(static_cash_after_coupon=numeric(X[k(card['133'])]['cash'])/M-150*numeric('0.08625')))
    audit('scenario',scenario['210'],dict(q3_headroom_usd=numeric(card['210']['q3_cost_gap_to_decline'])*M))
    audit('scenario',scenario['253'],dict(cash_ex_payment_and_accrued_dividend=numeric(X[k(card['253'])]['cash'])/M-numeric('737.3')))
    print('Deep US cases',len(card),'of which',len(misses),'severe misses. Source rows',len(src))

if __name__=='__main__':
    contexts();economics();cases()
    print('Verified cells',C)
