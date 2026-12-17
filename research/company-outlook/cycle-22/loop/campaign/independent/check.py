"""Read only exposed US controls and fixed historical grades. No submitted code imports."""
import csv
import hashlib
from collections import Counter
from datetime import date
from decimal import Decimal as D
from itertools import islice
from math import sqrt
from pathlib import Path
from statistics import mean, median

LOOP = Path(__file__).resolve().parents[2]
FILE = LOOP.parent / 'ledger.csv'
assert hashlib.sha256(FILE.read_bytes()).hexdigest() == '35ba5e44b279fef97aeeed047bb00d4932bdb92794c061cfd72a1f7999bf6dba'
with FILE.open(encoding='utf8', newline='') as f:
    us = list(islice(csv.DictReader(f), 781))
assert len(us) == len({(r['id'],r['year']) for r in us}) == 781
assert {r['sample'] for r in us} == {'US'}


def grade(rows, signal, event):
    cells = Counter((r[signal],r[event]) for r in rows)
    return tuple(cells[i,j] for i,j in ('11','10','01','00'))  # TP FP FN TN


def wilson(k,n):
    p, z = k/n, 1.959963984540054
    return (p+z*z/(2*n)-z*sqrt((p*(1-p)+z*z/(4*n))/n))/(1+z*z/n)


def quarterly(value):
    return bool(value) and D(value)<D('-0.5000000001')


for r in us:
    if r['actual']:
        a,b,c,d = (D(r[k]) for k in ('op','prev_op','sales','prev_sales'))
        assert min(c,d)>0 and date.fromisoformat(r['published'])<=date(int(r['year'])+2,6,30)
        event = 200*(a*d-b*c)<-c*d
        assert event == bool(int(r['actual']))
        assert (event and b>0>a) == bool(int(r['severe']))
    assert bool(r['base']) == bool(r['pressure']) == bool(r['q3_pp'] and r['v6'])
    if r['base']:
        assert not r['peer_pp'] or int(r['peer_n'])>=2
        base = r['v6']=='1' or quarterly(r['q3_pp']) or quarterly(r['peer_pp'])
        earlier = quarterly(r['q1_pp']) or quarterly(r['q2_pp'])
        weak = D(r['q3_sales'])<0 or (bool(r['gross_pp']) and D(r['gross_pp'])<0)
        assert base == bool(int(r['base']))
        assert (base or (earlier and weak)) == bool(int(r['pressure']))
a = [r for r in us if r['pressure'] and r['actual']]
print('A attempts, issued, matched, issuers, groups, origins',len(us),sum(bool(r['base']) for r in us),len(a),
      *(len({r[k] for r in a}) for k in ('id','group','year')))
for k in ('base','pressure','memory','product_rule','earned','v6','v7','q3','always','never'):
    print(k,'TP FP FN TN',grade(a,k,'actual'),'serious',sum(r[k]==r['severe']=='1' for r in a),
          'reviews including unresolved',sum(r[k]=='1' for r in us))
print('Ungraded changes against Combined',sum(r['pressure']!=r['base'] and not r['actual'] for r in us))
print('Filing interval median days',median(int(r['lead']) for r in a if r['actual']==r['pressure']=='1'))
for r in a:
    if r['severe']=='1' and r['base']=='0':
        print(r['id'],r['year'],r['name'],'Pressure',r['pressure'])
        if r['pressure']=='0':
            print('margin pp, days until filing',float(100*(D(r['op'])/D(r['sales'])-D(r['prev_op'])/D(r['prev_sales']))),
                  (date.fromisoformat(r['published'])-date.fromisoformat(r['decision'])).days)
            print('annual v6 v7 Q3 C18',[r[k] or '?' for k in ('annual','v6','v7','q3','stream')])

for code in ('op','fcf'):
    check,last,failure = (code+s for s in ('_check','_last','_failure'))
    b = [r for r in us if int(r['year'])<=2023]
    issued = [r for r in b if r[check] and r[last]]
    for r in issued:
        values = [D(r[p+'_op']) if code=='op' else D(r[p+'_cfo'])-D(r[p+'_ppe']) for p in ('fy','m9')]
        assert (values[0]<=0) == bool(int(r[last]))
        assert (min(values)<=0) == bool(int(r[check]))
    matched = [r for r in issued if r[failure]]
    print('B',code,'attempts, paired calls, matched, unknown changes',len(b),len(issued),len(matched),
          sum(r[check]!=r[last] and not r[failure] for r in issued))
    for signal in (last,check):
        cells = grade(matched,signal,failure)
        correct = cells[0]+cells[3]
        print(signal,'TP FP FN TN',cells,'correct, Wilson lower',correct,round(wilson(correct,len(matched)),6))

print('C metric, pairs, control, mean absolute error, median absolute error, signed bias, exact sign hits')
for metric in ('sales','margin','netmargin','profit','net'):
    prefix = 'c_'+metric+'_'
    rows = [r for r in us if r['out_'+metric] and all(r[prefix+k] for k in ('flat','q3','nine','annual','median','shared'))]
    for k in ('flat','q3','nine','annual','median','shared'):
        errors, hits = [], 0
        for r in rows:
            previous,current = D(r['prev_sales']),D(r['sales'])
            assert min(previous,current)>0
            if metric=='sales':
                actual = 100*(current-previous)/previous
            else:
                key = 'op' if metric in ('profit','margin') else 'net'
                x,y = D(r[key]),D(r['prev_'+key])
                actual = 100*(x/current-y/previous) if metric.endswith('margin') else 100*(x-y)/previous
            assert abs(actual-D(r['out_'+metric])) < D('1e-16')
            forecast = D(r[prefix+k])
            if k=='shared':
                annual,quarter = D(r[prefix+'annual']),D(r[prefix+'q3'])
                assert forecast == (min(annual,quarter,key=abs) if annual*quarter>0 else 0)
            errors.append(float(forecast-actual))
            hits += (forecast*actual>0 or forecast==actual==0)
        print(metric,len(rows),k,*(round(x,4) for x in (mean(map(abs,errors)),median(map(abs,errors)),mean(errors))),hits)

with (LOOP/'results/cycle-23/annotation.csv').open() as f:
    timing = [r for r in csv.DictReader(f) if r['boundary'] and r['nine'] and r['label_base_drop']]
print('23 separate timing',len(timing),*(sum(r[k]==r['label_base_drop'] for r in timing) for k in ('boundary','nine')))
with (LOOP/'results/cycle-27/signals.csv').open() as f:
    signals = {(r['id'],r['year']):r for r in csv.DictReader(f)}
guidance = [r|signals[r['id'],r['year']] for r in a if (r['id'],r['year']) in signals]
print('27 original hand grades, attempts, matched, decisive',len(signals),len(guidance),sum(r['G']!='?' for r in guidance))
for k in ('base','pressure','W'):
    print(k,'TP FP FN TN',grade(guidance,k,'actual'))
print('Changed from Pressure',[(r['name'],r['year'],r['W'],r['lead']) for r in guidance if r['pressure']!=r['W']])
print('Wilson 27/30 and 28/30',wilson(27,30),wilson(28,30))
