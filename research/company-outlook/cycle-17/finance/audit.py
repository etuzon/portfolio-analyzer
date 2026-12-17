"""Independent financial check of exposed next full years. Standard library only."""
import csv
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ARCHIVE = ROOT.parent / 'cycle-16'
TOLERANCE = Fraction(1, 10**10)
LIMIT = -Fraction(1, 2) - TOLERANCE


def read(file):
    with file.open() as fp:
        return list(csv.DictReader(fp))


def number(r, col):
    if r.get('problem') or r.get(col, '') in ('', 'conflict'):
        raise ValueError(col)
    return Fraction(r[col])


def values(*parts):
    if not set.intersection(*(set(r[p+'tags'].split()) for r, p in parts)):
        raise ValueError("sales concept")
    result = []
    for r, p in parts:
        s = number(r, p+'sales')
        if s <= 0:
            raise ValueError("sales")
        result.append((s, number(r, p+'op')))
    return result


def margin(pair):
    sales, operating = pair
    if sales <= 0:
        raise ValueError("nonpositive")
    return 100*operating/sales


def own(r):
    x, y = values((r,''), (r,'prev_'))
    return margin(x) - margin(y)


def trailing(q, b, a, c):
    new, mid, old, base1, base2, mcheck, acheck = values(
        (q,'ytd_'), (b,'ytd_'), (b,'prev_ytd_'), (a,''), (c,''),
        (q,'prev_ytd_'), (a,'prev_'))
    if mid != mcheck or base2 != acheck or mid[0] >= base1[0] or old[0] >= base2[0]:
        raise ValueError("incompatible splice")
    latest = [x+y-z for x, y, z in zip(new, base1, mid)]
    previous = [x+y-z for x, y, z in zip(mid, base2, old)]
    return margin(latest)-margin(previous)


def stage(q, b, name):
    if not set.intersection(set(q['tags'].split()), set(q['prev_tags'].split()), set(b['tags'].split())):
        raise ValueError("sales concept")
    if number(q,'prev_sales') != number(b,'sales'):
        raise ValueError("sales bridge")
    if 'conflict' in (q[name], b[name]):
        raise ValueError("conflict")
    if not q[name] or not b[name]:
        name += "_net"
    if min(number(r, name) for r in (q,b)) < 0 or min(number(r, "sales") for r in (q,b)) <= 0:
        raise ValueError("domain")
    return int(number(q,name)/number(q,'sales') > number(b,name)/number(b,'sales'))


def datebook(file):
    facts = {f['acc']:f for f in read(ROOT/'inputs_facts.csv') if f['acc']}
    out = {}
    for r in read(ARCHIVE/file):
        if file == 'inputs.csv':
            r.update(facts.get(r['acc'], {}))
        out[r['cik'], int(r['year']), r['period']] = r
    return out


def opt(f):
    try:
        return f()
    except (KeyError, ValueError):
        return ''


def recount(panel, key):
    pairs = Counter((r[key], r['actual']) for r in panel)
    severe = sum(1 for r in panel if r[key]=='0' and r['severe']=='1')
    return dict(n=len(panel),tp=pairs['1','1'],fp=pairs['1','0'],fn=pairs['0','1'],
                tn=pairs['0','0'],severe=severe)


def main():
    inputs = datebook('inputs.csv')
    results = datebook('later.csv')
    rows = [r for r in read(ROOT/'ledger.csv') if r['horizon']=='future']
    assert len(rows) == len(set((r['year'],r['cik']) for r in rows)) == 781
    names = ['early','q3own','annual','v6','v7','never']
    stages = ['raw','wip','finished']
    for r in rows:
        c, y = r['cik'], int(r['year'])
        q, b = inputs[c,y,'Q3'], inputs[c,y-1,'Q3']
        a, d = inputs[c,y-1,'FY'], inputs[c,y-2,'FY']
        m = results[c,y+1,'FY']
        for f in (q,b,a,d):
            if not f['problem']:
                assert f['filed'] <= f'{y}-12-12'
        if not m['problem']:
            assert f'{y}-12-12' < m['filed'] <= f'{y+2}-06-30'
        for key, value in [('actual',opt(lambda: own(m))), ('q3own',opt(lambda: own(q))),
                           ('annual',opt(lambda: own(a))), ('early',opt(lambda: trailing(q,b,a,d)))]:
            expected = '' if value == '' else str(int(value < LIMIT))
            assert r[key] == expected, (key,c,y,r[key],expected)
            if key in ('actual','early') and value!='':
                assert abs(Fraction(r['delta' if key=='actual' else 'forecast_delta'])-value)<TOLERANCE
            if key=='actual' and expected!='':
                assert r["severe"] == str(int(expected=='1' and number(m, 'prev_op')>0>number(m,'op')))
        for key in stages:
            assert r[key]==str(opt(lambda: stage(q,b,key))), (key,c,y)
    output=[]
    for panel,source,methods in [('common','common.csv',names),('paired','metrics.csv',stages)]:
        table = {r['method']:r for r in read(ROOT/source) if r['horizon']=='future'}
        for key in methods:
            needed = ['q3own','actual'] + (names+['nineown','frequency','always','q3peer'] if panel=='common' else [key])
            matched = [r for r in rows if all(r[k]!='' for k in needed)]
            check = recount(matched,key)
            assert all(int(table[key][k])==v for k,v in check.items())
            output.append(dict(panel=panel,method=key,**check))
    with (HERE/'recount.csv').open('w',newline='') as fp:
        writer=csv.DictWriter(fp,fieldnames=output[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)


if __name__ == '__main__':
    main()
