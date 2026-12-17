"""Retrospective falsification tests only. Preserve all locked labels and sparse supports."""
from score import *
from chronology import days
def distress(a):
    idx=take('ledger.csv',k3)
    data={
    '1046102':('abandoned acquisition', 'Termination of the acquisition triggered special note redemption. No inference of operating default.', '104–114'),
    '1065059':('refinancing or redemption','Issuer elected to redeem $74.264m of 8.25% notes due 2027 at par plus accrued interest.','58–60'),
    '1136294':('new petition','Chapter 11 on 22/07/2023, acceleration and expected delisting. No annual substitute. Q3 operating loss $6.3m. Liquidity $7.3m versus $30m revolver headline.','108–121 148–175 195'),
    '1163302':('acquisition','Takeover and delisting. Inspect notes by series and successor.','164–175'),
    '1439404':('acquisition','Take-Two merger, repayment, release of liens and note consequences.','112–134'),
    '1590895':('acquisition','William Hill transaction, change of control notices.','127–136'),
    '1622879':('reporting default','Late statements after auditor suspension. Intent to seek waiver is not lender agreement or evidence of a missed coupon.','81–90'),
    '1640265':('receivership','Court ordered receiver 08/12/2023. Stay and appeal. Affirmed 03/12/2024. Original court order predates 12 December decision.','85–103'),
    '1661181':('new funding','Convertible preferred funding triggers required term-loan repayment under amendment.','95–128'),
    '1735707':('existing petition','Chapter 11 petition 20/09/2020 predates Q3 report. Confirmation on 26/04/2021, exit finance planned.','89–95 128–135')}
    cases=[]
    for e in read('../cycle-17/later_events.csv'):
        if not set(e['items'].split())&{'1.03','2.04'}:continue
        r=idx['future',*key(e)]
        assert (r['insolvent']=='1')==('1.03' in e['items']) and (r['trigger']=='1')==('2.04' in e['items'])
        code,finding,location=data[str(int(e['cik']))]
        cases.append(dict(name=r['name'],**e,classification=code,finding=finding,reader_lines=location,days_from_decision=days(e['filed'],r['decision']),
                         **{k:r[k] for k in 'q3own v6 early stream debtgap rentgap creditgap intrate actual severe'.split()},input=r['url'],public=r['filed'],input_accepted=r['accepted']))
    assert len(cases)==10
    save('events.csv',cases)
    assert sum(r['insolvent']=='1' for r in a)==3 and sum(r['trigger']=='1' for r in a)==8
def extreme(a):
    growth=[r for r in read('growth.csv') if r['horizon']=='future' and r['metric']=='opmargin' and r['fixed'] and r['out'] and r['q3']]
    m=take('inputs.csv',key)
    obs=[];checks=[]
    for r in a:
        if key(r) in {key(o) for o in growth}:
            q=m[key(r)];g=next(x for x in growth if key(x)==key(r))
            obs.append({k:r[k] for k in 'name cik year url outcome filed published'.split()}|{k:q[k] for k in ('op','gross','sales','prev_sales')}|{k:g[k] for k in ('out','flat','fixed','q3')}|{'abs_error':abs(D(g['fixed'])-D(g['out']))})
    obs.sort(key=lambda z:-z['abs_error'])
    assert len(obs)==336 and obs[0]['cik']=='0001120970'
    save('leverage.csv',obs)
    for mode,subset in [('all',obs),('omit_case',obs[1:]),('omit_company',[r for r in obs if r['cik']!=obs[0]['cik']])]:
        for k in ['fixed','flat','q3']:
            diff=[abs(D(r[k])-D(r['out'])) for r in subset]
            checks.append(dict(scope=mode,model=k,n=len(subset),mae=mean(diff),median=median(diff)))
    save('outlier.csv',checks)
def screen(a):
    v=take('timeline.csv',key); rows=[]
    for r in a:
        if r['sector']!='4833':continue
        t=v[key(r)]
        rows.append({k:r[k] for k in 'cik name year cluster sector lead filed accepted url v6 v7 q3own early stream nineown annual sectorcall never always wrate published outcome outcome_accepted delta actual severe'.split()}|
                    dict(off_year=str(int((int(r['year'])+1)%2)),either=max(r['q3own'],r['v6']),priorQ3=t['priorQ3']))
    assert len(rows)==26
    save('broadcast.csv',rows)
    scores=[]
    for b in 'v6 v7 q3own early stream nineown annual sectorcall never always wrate either priorQ3'.split():
        for axis in ['all','year','cik','cluster']:
            for level,u in (groupby(rows,axis).items() if axis!='all' else [('all',rows)]):
                for rule in (['only','omit'] if axis!='all' else ['only']):
                    d=measure(u if rule=='only' else [r for r in rows if r[axis]!=level],'off_year',b,ci=axis=='all')
                    scores.append(dict(axis=axis,level=level,subset=rule,**d))
    save('broadcast_check.csv',scores)
if __name__=='__main__':
    a=[r for r in read('ledger.csv') if r['horizon']=='future']
    distress(a);extreme(a);screen(a)
