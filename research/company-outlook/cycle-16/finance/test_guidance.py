"""Separate historical issuer tests. Run with python3 test_guidance.py. No application imports."""
import csv
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def write(name, rows):
    def fmt(x):
        if isinstance(x, D):
            return f'{x:.6f}'
        return x
    with (HERE / name).open('w', encoding='utf8', newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        out.writeheader()
        for r in rows:
            out.writerow({k: fmt(v) for k,v in r.items()})


def direction(x):
    return int(x > 0) - int(x < 0)


def guide(r, product=False):
    lo, hi = ('product_low_m','product_high_m') if product else ('low_millions','high_millions')
    assert bool(r[lo]) == bool(r[hi])
    if not r[lo]:
        return None
    assert 0 < D(r[lo]) <= D(r[hi])
    return (D(r[lo]) + D(r[hi])) / 2


def forecast(p, q, product=False):
    # p is the previous year's release, q is the release on the observation date.
    rev = 'product_thousands' if product else 'usd_thousands'
    prior, base = D(p[rev]) / 1000, D(q[rev]) / 1000
    assert 0 < prior and 0 < base
    current, preceding = guide(q, product), guide(p, product)
    forecasts = dict(level=base, compound=base * base / prior, midpoint=current)
    if not product:
        forecasts['adjusted'] = None
        if current is not None and preceding is not None:
            forecasts['adjusted'] = current + (base - preceding) * base / prior
    return forecasts


def audit():
    records = read('annual.csv')
    urls = {r['source']:r['link'] for r in read('sources.csv')}
    periods = {(r['code'][0],2000 + int(r['code'][1:])):r for r in records}
    assert len(periods)==len(records)==20 and all(r['code'] in urls for r in records)
    for (code,y),r in periods.items():
        release = datetime.strptime(r['release'],'%d/%m/%Y').date()
        assert release.year == y + 1
        if r['backlog_date']:
            assert datetime.strptime(r['backlog_date'],'%d/%m/%Y').date() <= release
        if y>2015:
            consistent = r['comparative']==periods[code,y-1]['usd_thousands']
            assert consistent == (r['code']!='g22')
            assert r['product_comparative']==periods[code,y-1]['product_thousands']
    rows, backlog = [], []
    for issuer in ('g','o'):
        for y in range(2017,2025):
            p,q = periods[issuer,y-2],periods[issuer,y-1]
            estimates = forecast(p,q)
            a = periods[issuer,y]
            base, actual = estimates['level'],D(a['usd_thousands']) / 1000
            compatible = a['comparative']==q['usd_thousands']
            same_prior = q['comparative']==p['usd_thousands']
            # The 2018 initial guide explicitly excludes US Geothermal. The 2019 Puna
            # exclusion assumes no sales while idle, consistent with reported operations.
            scope = q['code'] != 'o17'
            prev_scope = p['code'] != 'o17'
            guidance = estimates['midpoint']
            assert guidance is None or guidance > 0
            reason = []
            if not compatible: reason.append('recast comparison at outcome')
            if not same_prior: reason.append('recast comparison at origin')
            if guidance is None: reason.append('no guidance')
            if not scope: reason.append('USG excluded')
            if not prev_scope: reason.append('prior USG exclusion blocks correction')
            cause = '; '.join(reason)
            record = dict(company=issuer,year=y,prior=p['code'],origin=q['code'],cut=q['release'],
                          actual_source=a['code'],actual_release=a['release'],base=base,actual=actual,
                          down=int(actual<base),reason=cause)
            for method,value in estimates.items():
                usable = value is not None and compatible
                if method in ('midpoint','adjusted'): usable &= scope
                if method in ('compound','adjusted'): usable &= same_prior
                if method=='adjusted': usable &= prev_scope
                record[method]=value
                record[method+'_ok']=int(usable)
                record[method+'_error']=value-actual if value is not None else None
            record['inside']=int(D(q['low_millions'])<=actual<=D(q['high_millions'])) if guidance is not None else None
            rows.append(record)
            if issuer=='o':
                # Qualified test separately from an intentionally naive sensitivity.
                both = bool(p['backlog_m'] and q['backlog_m'])
                ok = both and bool(p['backlog_date'] and q['backlog_date']) and p['backlog_ytd']==q['backlog_ytd']=='yes'
                adj = forecast(p,q,True)
                actual = D(a['product_thousands']) / 1000
                start = adj['level']
                backlog.append(dict(year=y,prior=p['code'],origin=q['code'],outcome=a['code'],
                    original_backlog=p['backlog_m'],backlog=q['backlog_m'],comparable=int(ok),
                    problem=('' if ok else 'period basis unverified' if both else 'missing snapshot'),
                    naive=direction(D(q['backlog_m'])-D(p['backlog_m'])) if both else None,
                    last=direction(adj['compound']-start),guide=direction(adj['midpoint']-start),
                    guide_m=adj['midpoint'],base=start,sales=actual,realized=direction(actual-start)))
    return rows,backlog


def compare(rows):
    panels = {'control':('level','compound'),'guidance':('level','compound','midpoint'),
              'history':('level','compound','midpoint','adjusted'),
              'release_only':('level','compound','midpoint'),
              'history_release_only':('level','compound','midpoint','adjusted')}
    for group, methods in panels.items():
        for code in ('all','g','o'):
            available = [r for r in rows if code in ('all',r['company'])]
            common = [r for r in available if all(r[m] is not None for m in methods)
                      and ('release_only' in group or all(r[m+'_ok'] for m in methods))]
            for m in methods:
                errors = [abs(r[m]-r['actual']) * 100 / r['base'] for r in common]
                changes = [(direction(r[m]-r['base']),direction(r['actual']-r['base'])) for r in common]
                diff = [direction(abs(r[m]-r['actual'])-abs(r['midpoint']-r['actual']))
                        for r in common if 'midpoint' in methods]
                yield dict(panel=group,company=code,model=m,attempts=len(available),n=len(common),
                           average_error_pct_base=mean(errors),median_error_pct_base=median(errors),
                           mean_dollar_abs_error_m=mean(abs(r[m]-r['actual']) for r in common) if code!='all' else None,
                           direction_hits=sum(x==y for x,y in changes),declines=sum(y<0 for _,y in changes),
                           misses=sum(x>=0 and y<0 for x,y in changes),false=sum(x<0 and y>=0 for x,y in changes),
                           opposite=sum(x*y<0 for x,y in changes),
                           in_range=sum(r['inside'] for r in common) if m=='midpoint' else None,
                           beats_mid_error=diff.count(-1) if diff else None,loses_to_mid_error=diff.count(1) if diff else None)


if __name__=='__main__':
    cases,orders=audit()
    write('cases.csv',cases)
    write('backlog.csv',orders)
    write('comparisons.csv',list(compare(cases)))
