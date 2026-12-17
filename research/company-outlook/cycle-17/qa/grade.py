"""Score the retired historical Finnish challenge. No network or external writes."""
import csv
from datetime import datetime, date
from math import sqrt
from statistics import NormalDist
from warn import ROOT, NAMES, read, predict, F, margin, display


def save(name, rows):
    with (ROOT/name).open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def interval(k, n):
    if n == 0:
        return '', ''
    p, z = k/n, NormalDist().inv_cdf(.975)
    return [display(100*(p+z*z/(2*n)+s*z*sqrt(p*(1-p)/n + z*z/(4*n*n)))/(1+z*z/n)) for s in (-1,1)]


def pct(k, n):
    return display(100*k/n) if n else ''


def totals(rows, method, group):
    available = [r for r in rows if r['actual'] != '' and r[method] != '']
    n = len(available)
    def counts(key):
        return [sum(int(r[key]) == p and r['actual'] == y for r in available)
                for p,y in [(1,1),(1,0),(0,1),(0,0)]]
    tp, fp, fn, tn = counts(method)
    btp, bfp, bfn, btn = counts('q3')
    pos, neg = tp+fn, tn+fp
    lo, hi = interval(tp+tn, n)
    rlo, rhi = interval(tp, pos)
    flo, fhi = interval(fp, neg)
    saved, added = bfn-fn, fp-bfp
    return dict(group=group, method=method, eligible=len(rows), issued=sum(r[method]!='' for r in rows),
                n=n, declines=pos, tp=tp, fp=fp, fn=fn, tn=tn,
                accuracy=pct(tp+tn,n), balanced=display(50*(tp/pos+tn/neg)) if pos and neg else '',
                precision=pct(tp,tp+fp), recall=pct(tp,pos), fpr=pct(fp,neg),
                severe_miss=sum(r['severe'] and r[method]=='0' for r in available),
                lo=lo,hi=hi,recall_lo=rlo,recall_hi=rhi,fpr_lo=flo,fpr_hi=fhi,
                q3_hits=btp+btn, saved=saved, added=added,
                added_per_saved=display(added/saved) if saved>0 else '')


def check():
    calls = read('warning.csv')
    result = read('results.csv')
    for r,p in zip(calls,predict(),strict=True):
        assert all(r[k]==str(p.get(k,'')) for k in r)
    inputs = read('input_sources.csv')
    observed = read('result_sources.csv')
    expected = {(r['id'], t) for r in calls if r['id'] != '6' for t in ('FY2023','FY2024')}
    for r in observed:
        expected.remove((r['id'], r['period']))
        d = datetime.strptime(r['published'], '%d/%m/%Y').date()
        end = date(int(r['period'][-4:]),12,31)
        assert end < d and (d-end).days < 100 and r['unit'] == 'EUR million'
    assert not expected
    assert len(set(s['sha256'] for s in inputs+observed)) == len(inputs)+len(observed)
    frozen = datetime.fromisoformat((ROOT/'before.utc').read_text().strip().replace('Z','+00:00'))
    assert max(datetime.fromisoformat(r['retrieved_utc']) for r in inputs) < frozen
    assert min(datetime.fromisoformat(r['retrieved_utc']) for r in observed) > frozen
    rows = []
    for p,r in zip(calls,result,strict=True):
        assert (r['id'],r['issuer']) == (p['id'],p['issuer'])
        m0 = m1 = change = None
        actual = severe = ''
        if p['id'] != '6':
            sa, pa, sb, pb, sc, pc = [F(r[k]) for k in ['first23s','first23p','comp23s','comp23p','f24s','f24p']]
            m0, m1 = margin(sb,pb), margin(sc,pc)
            change = m1-m0
            assert bool(r['scope']) == ((sa,pa)!=(sb,pb))
            if not r['scope']:
                actual = int(change < F(-1,2))
                severe = int(actual and pb>0>pc)
        rows.append(dict(id=p['id'],issuer=p['issuer'],scope=r['scope'],m23=display(m0),m24=display(m1),
                         change_pp=display(change),actual=actual,severe=severe,**{k:p[k] for k in NAMES}))
    save('grades.csv',rows)
    eligible = [r for r in rows if r['id']!='6']
    shared = [r for r in eligible if all(r[k]!='' for k in NAMES)]
    save('rates.csv',[totals(data,k,label) for label,data in [('available',eligible),('common',shared)] for k in NAMES])


if __name__=='__main__':
    check()
