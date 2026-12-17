"""Financial review. Recalculate gaps from the dated USD extracts with alternate arithmetic.
Use python3 -B challenge.py in this directory after the main Cycle 16 ledger exists.
"""
from pathlib import Path
import csv
from math import sqrt, isclose
from statistics import median
from datetime import date, datetime

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE.parent / name).open(newline='',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def load(name):
    return {(r['cik'],r['period'],int(r['year'])):r for r in read(name)}


def write(name, rows):
    with (HERE / name).open('w',newline='',encoding='utf8') as f:
        w = csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:(f'{x:.7f}' if type(x)==float else x) for k,x in row.items()})


def classify(g,m):
    if g > 1 + 1e-10 and m > .5 + 1e-10:
        return 'up'
    if g < -1 - 1e-10 and m < -.5 - 1e-10:
        return 'down'
    return 'flat'


def ratios(b):
    return (100 * (float(b['sales']) - float(b['prev_sales'])) / float(b['prev_sales']),
            100 * float(b['net']) / float(b['sales']))


def gaps(members):
    return tuple(x[0]-median(x[1:]) for x in zip(*members))


def close(a,b):
    return isclose(a,float(b),abs_tol=1e-7,rel_tol=1e-10)


def projection(h,q,qold,a,q1):
    if h == 'q1':
        mg = 100*float(q1['net'])/float(q1['sales'])
        old = 100*float(q['prev_net'])/float(q['prev_sales'])
        growth,margin = ratios(q)
        return growth,mg + margin-old
    ys,yn = float(q['ytd_sales']),float(q['ytd_net'])
    ps,pn = float(qold['ytd_sales']),float(qold['ytd_net'])
    if h=='long':
        ps2,pn2=float(qold['prev_ytd_sales']),float(qold['prev_ytd_net'])
        return 100*(sqrt(ys/ps2)-1),100*median([yn/ys,pn/ps,pn2/ps2])
    yr = float(a['sales'])
    old4 = yr - ps
    prior_profit = float(a['net']) - pn
    if h=='future':
        prior_ttm = ps + float(a['prev_sales']) - float(qold['prev_ytd_sales'])
        return 100*(old4+ys-prior_ttm)/prior_ttm, 100*(yn+prior_profit)/(old4+ys)
    assert h == 'current'
    multiplier = float(q['sales']) / float(q['prev_sales'])
    latest = old4 * multiplier
    earnings = (prior_profit * multiplier + old4 * float(q['net'])/float(q['prev_sales'])
                - latest * float(q['prev_net'])/float(q['prev_sales']))
    return 100*(ys+latest-yr)/yr,100*(yn+earnings)/(ys+latest)


def assess():
    raw,observed=load('inputs.csv'),load('later.csv')
    ledger=read('ledger.csv')
    issues,cases=[],[]
    for h in ('q1','current','future','long'):
        fore=[r for r in ledger if r['h']==h]
        full=[r for r in fore if r['actual']]
        score=missed=severe=abserrors=own_weak=peer_down_only=0
        for r in fore:
            y=int(r['year'])
            members=r['cik'].split()+r['peers'].split()
            assert len(set(members))==len(members)>=3
            if r['fallback']=='1':
                assert r['v7']==r['nine' if h=='current' else 'q3']
            else:
                pf=[]
                for c in members:
                    q,qold,a,q1=raw[c,'Q3',y],raw[c,'Q3',y-1],raw[c,'FY',y-1],raw[c,'Q1',y]
                    used={'q1':(q,q1),'long':(q,qold),'current':(q,qold,a),'future':(q,qold,a,raw[c,'FY',y-2])}
                    for b in used[h]:
                        assert b['filed']<=f'{y}-12-12' and datetime.fromisoformat(b['accepted']).date()<=date(y,12,12)
                    pf.append(projection(h,q,qold,a,q1))
                pg,pm=gaps(pf)
                assert close(pg,r['predG']) and close(pm,r['predM'])
                assert classify(pg,pm)==r['v7']
            if not r['actual']:
                continue
            period,lag={'q1':('Q1',1),'current':('FY',0),'future':('FY',1),'long':('FY',2)}[h]
            filings=[observed[c,period,y+lag] for c in members]
            assert all(b['filed']>f'{y}-12-12' and b['filed']<=b['cut'] for b in filings)
            real=[ratios(b) for b in filings]
            g,m=gaps(real)
            assert all([close(g,r['g']),close(m,r['m']),classify(g,m)==r['actual']])
            score+=r['v7']==r['actual']
            severe+={r['v7'],r['actual']}=={'down','up'}
            missed+=r['actual']=='down' and r['v7']!='down'
            own_weak+=r['own']=='1' and r['actual']!='down'
            peer_down_only+=r['own']=='0' and r['actual']=='down'
            abserrors+=r['own']=='1'
            if h=='future' and (r['cik'],y) in [('0001370637',2021),('0001274494',2022)]:
                row=filings[0]
                # Isolate size of one reported item holding everything else fixed, including taxes.
                factor_m=1045.022 if y==2021 else -659.7
                delta=100*factor_m*1e6/float(row['sales'])
                cases.append(dict(name=r['name'],year=y,pred_growth=pf[0][0],pred_margin=pf[0][1],
                                  growth_gap=pg,margin_gap=pm,growth=real[0][0],margin=real[0][1],
                                  peer_growth=real[0][0]-g,peer_margin=real[0][1]-m,
                                  actual=r['actual'],isolated_item_usd_m=factor_m,
                                  adjusted_margin=real[0][1]+delta,adjusted_margin_gap=m+delta,
                                  sensitivity_only=classify(g,m+delta)))
        issues.append(dict(h=h,attempts=len(fore),core=sum(r['fallback']=='0' for r in fore),
                           graded=len(full),hits=score,missed=missed,opposite=severe,
                           both_available=sum(r['own']!='' for r in full),
                           peer_down=sum(r['actual']=='down' and r['own']!='' for r in full),
                           own_margin_down=abserrors,only_own_down=own_weak,only_peer_down=peer_down_only))
    return issues,cases


if __name__=='__main__':
    overall,cases=assess()
    write('replay.csv',overall)
    write('counterexamples.csv',cases)
