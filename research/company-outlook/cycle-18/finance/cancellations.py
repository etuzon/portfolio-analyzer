"""Rebuild builder totals and test a post-result coverage supplement using gross orders only."""
import csv
from fractions import Fraction as F
from pathlib import Path
from statistics import mean, median

here = Path(__file__).resolve().parent
assert __debug__


def read(path):
    with (here / path).open() as file:
        return list(csv.DictReader(file))


def records(path, date='year', offset=0):
    data = read(path)
    result = {(row['issuer'], int(row[date]) - offset): row for row in data}
    assert len(result) == len(data) == 9
    return result


def growth(row, sales, units=None):
    now, old = F(row[sales]), F(row['prev_' + sales])
    if units:
        now /= F(row[units])
        old /= F(row['prev_' + units])
    return 100 * (now - old) / old


def same(value, reference):
    assert abs(value - F(reference)) < F(1,10**19)


def evaluate(data):
    count = lambda a,b: sum((warn,event)==(a,b) for warn,event in data)
    tp,fn,fp,tn = (count(True,True), count(False,True), count(True,False), count(False,False))
    return dict(n=len(data),correct=tp+tn,tp=tp,fp=fp,fn=fn,tn=tn)


dec = records('cancels.csv')
inputs = records('../builders_inputs.csv')
outcomes = records('../builders_outcomes.csv', 'fy', 1)
original = records('../builders.csv')
assert inputs.keys() == outcomes.keys() == original.keys() == dec.keys()
targets = ['actual','deliveries','realized','gross_pp']
predictions = {}
for k, rate in dec.items():
    x, y, prior = inputs[k], outcomes[k], original[k]
    assert x['date'] <= rate['filed'] < f'{k[1]}-12-12' < y['date']
    result = dict(book=growth(x,'dollars'),units=growth(x,'backlog'),
                  price=growth(x,'dollars','backlog'),orders=growth(x,'orders'),
                  q3=growth(x,'sales'),flat=0,actual=growth(y,'sales'),
                  deliveries=growth(y,'units'),realized=growth(y,'sales','units'),
                  gross_pp=100*(F(y['prev_cost'])/F(y['prev_sales'])-F(y['cost'])/F(y['sales'])))
    for name,value in result.items():
        same(value, prior[name])
    if x['prev_cancel']:
        result['cancel'] = -int(F(x['prev_cancel']) < F(x['cancel']))
        assert -result['cancel'] == int(prior['cancel'])
    result['gross_rise'] = -int(F(rate['gross_q3_pct']) > F(rate['prev_gross_q3_pct']))
    result['common_2022'] = -int(k[1]==2022)
    assert result['common_2022'] == result['gross_rise']
    predictions[k] = result

for metric in read('../builders_metrics.csv'):
    m,t,s = (metric[x] for x in ('method','target','scope'))
    group = [result for k,result in predictions.items() if m in result and
             (s!='paired_cancellations' or 'cancel' in result) and
             (s!='omit_recast' or k!=('PulteGroup',2022))]
    grade = evaluate([(r[m]<0,r[t]<0) for r in group])
    for name,value in grade.items():
        same(value, metric[name])
    if m!='cancel' and t!='gross_pp':
        err = [abs(r[m]-r[t]) for r in group]
        same(mean(err),metric['mae'])
        same(median(err),metric['medae'])

extra = []
for name in ('gross_rise','common_2022','flat','q3','orders','book','units','price'):
    for t in targets:
        for exclusion in (None,2021,2022,2023,'PulteGroup','Taylor Morrison','Meritage Homes'):
            z = [(r[name]<0,r[t]<0) for k,r in predictions.items() if exclusion not in k]
            g = evaluate(z)
            n,tp,fp,fn,tn = (g[x] for x in ('n','tp','fp','fn','tn'))
            p = lambda a,b: round(100*a/b,4) if b else ''
            extra.append(dict(factor=name,target=t,omit=exclusion,**g,accuracy_pct=p(g['correct'],n),
                balanced_pct=p(tp*(tn+fp)+tn*(tp+fn),2*(tn+fp)*(tp+fn)),precision_pct=p(tp,tp+fp),
                recall_pct=p(tp,tp+fn)))
with (here/'cancellations.csv').open('w',newline='') as f:
    out = csv.DictWriter(f,fieldnames=list(extra[0]))
    out.writeheader()
    out.writerows(extra)
