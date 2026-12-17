"""Independent follow-up. Read only the exposed research tables and test numerator effects.
Exploratory partitions were chosen after the first results, with no new validation credits.
"""
from challenge import load,read,write
from collections import Counter
from statistics import mean
from decimal import Decimal as D

def deterioration(f):
    return int(100 * (D(f['op'])/D(f['sales'])-D(f['prev_op'])/D(f['prev_sales'])) < D('-0.5000000001'))


def signs():
    vintage,real=load('inputs.csv'),load('later.csv')
    tests = {(r['year'],r['cik']):r for r in read('signals.csv')}
    results = []
    for r in read('ledger.csv'):
        year, c, h = int(r['year']),r['cik'],r['h']
        s=tests[str(year),c]
        if not r['own'] or not s['q3own'] or not s['inventory']:
            continue
        q,old = vintage[c,'Q3',year],vintage[c,'Q3',year-1]
        later = real[c,'Q1' if h=='q1' else 'FY',year+dict(current=0,future=1,long=2,q1=1)[h]]
        y,reference=deterioration(later),deterioration(q)
        assert str(y)==r['own'] and str(reference)==s['q3own']
        inventory = int(D(q['inventory'])*D(old['sales']) > D(old['inventory'])*D(q['sales']))
        assert str(inventory)==s['inventory']
        change = int(D(q['inventory']) > D(old['inventory']))
        sales_down = int(D(q['sales'])<D(old['sales']))
        results.append(dict(h=h,year=year,cik=c,indicator=inventory,more_stock=change,
                            less_sales=sales_down,baseline=reference,outcome=y,disjoint=int(r['disjoint'])))
    return results


def summary(rows):
    counts=read('downside.csv')
    for h in ('q1','current','future','long'):
        pool=[r for r in rows if r['h']==h]
        for group in ['all','sales_not_down','sales_down','disjoint','first_year','last_year','ratio_only','stock_only']:
            cases = [r for r in pool if group=='all' or group=='sales_not_down' and not r['less_sales']
                     or group=='sales_down' and r['less_sales'] or group=='disjoint' and r['disjoint']
                     or group=='first_year' and r['year']==min(x['year'] for x in pool)
                     or group=='last_year' and r['year']==max(x['year'] for x in pool)
                     or group=='ratio_only' and r['indicator'] and not r['more_stock']
                     or group=='stock_only' and r['more_stock'] and not r['indicator']]
            for m in ('indicator','more_stock','less_sales','baseline'):
                n=len(cases)
                pos = sum(r['outcome'] for r in cases)
                miss = sum(r['outcome'] and not r[m] for r in cases)
                false = sum(not r['outcome'] and r[m] for r in cases)
                if group=='all' and m in ('indicator','baseline'):
                    v = 'errors' if m=='indicator' else 'q3own'
                    assert {r['metric']:int(r[v]) for r in counts if r['method']=='inventory' and r['h']==h}==dict(miss=miss,false=false)
                yield dict(h=h,group=group,predictor=m,total=n,actual_declines=pos,
                           calls=sum(r[m] for r in cases),misses=miss,false=false)


def non_peer():
    annual=read('epd.csv')
    pairs=read('maintenance.csv')
    check=[]
    for meth in ('repeat','sustaining','all'):
        sign=lambda x:(x>0)-(x<0)
        absolute=[]; hit=miss=false=0
        for a,b in zip(annual,annual[1:]):
            x,y=D(a['profit']),D(b['profit'])
            pred=x if meth=='repeat' else D(a['cfo']) - D(a['sustaining' if meth=='sustaining' else 'capex'])
            direction=sign(x-D(a['comparative'])) if meth=='repeat' else sign(pred-x)
            r=next(v for v in pairs if v['origin']==a['year'] and v['method']==meth)
            assert D(r['estimate'])==pred and D(r['abs_error'])==abs(pred-y) and int(r['direction'])==direction
            absolute.append(abs(pred-y))
            hit+=direction==sign(y-x)
            miss+=direction>=0 and y<x
            false+=direction<0 and y>=x
        check.append(dict(study='EPD',method=meth,total=len(absolute),hits=hit,misses=miss,false=false,mae=str(round(mean(absolute),2))))
    history={r['source']:r for r in read('../cycle-14/finance/commercial.csv')}
    def bad(r):
        return int(100*(D(r['op'])/D(r['sales'])-D(r['comp_op'])/D(r['comp_sales']))<D('-.5000000001'))
    for r in read('commercial.csv'):
        base, target, method = history[r['source']],history[r['target']],r['method']
        assert str(bad(base))==r['repeat']
        if target['scope']=='full':
            assert str(bad(target))==r['decline']
        else:
            assert not r['decline']
        if method=='guide' and base['guide_low']:
            value=(D(base['guide_low'])+D(base['guide_high']))/2
        elif method!='guide' and base[method]:
            value=D(base[method])
        else:
            assert not r['warning']
            continue
        assert int(r['warning'])==int(value<0)
    for method in ('reported','organic','price','volume','guide'):
        pool=[r for r in read('commercial.csv') if r['method']==method and r['warning'] and r['decline']]
        for name,items in [('releases',pool),('no_splices',[r for r in pool if r['source'] not in ('PG2018','PG2019','KMB2018')])]:
            miss=sum(r['decline']=='1' and r['warning']=='0' for r in items)
            false=sum(r['decline']=='0' and r['warning']=='1' for r in items)
            check.append(dict(study=name,method=method,total=len(items),hits=len(items)-miss-false,
                              misses=miss,false=false,mae=''))
    return check


if __name__=='__main__':
    write('inventory.csv',list(summary(signs())))
    write('ancillary.csv',non_peer())
