"""Independent audit helpers. No imports from any research model or application."""
from csv import DictReader, DictWriter
from datetime import date, datetime, timezone
from fractions import Fraction
from hashlib import sha256
from math import sqrt
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = STUDY.parents[2]


def utc():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def digest(path):
    with path.open('rb') as f:
        out = sha256()
        for data in iter(lambda: f.read(1024 * 1024), b''):
            out.update(data)
        return out.hexdigest()


def verify(path, base=None):
    files = []
    for line in path.read_text().splitlines():
        expected, name = line.split('  ', 1)
        source = (base or path.parent) / name
        assert digest(source) == expected, name
        files.append(name)
    return files


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        yield from DictReader(f)


def encode(x):
    if type(x) is bool:
        return int(x)
    if isinstance(x, Fraction):
        return float(x)
    return x


def render(data, names=None):
    from io import StringIO
    s = StringIO()
    w = DictWriter(s, fieldnames=names or list(data[0]), lineterminator='\n')
    w.writeheader()
    for row in data:
        w.writerow({k:encode(x) for k,x in row.items()})
    return s.getvalue().encode('utf8')


def retain(name, data):
    path = HERE / name
    if isinstance(data, str):
        data = data.encode('utf8')
    if path.exists():
        assert path.read_bytes() == data, 'frozen data differ: ' + name
    else:
        path.write_bytes(data)


def numeric(v):
    if type(v) is bool:
        raise TypeError('boolean')
    return None if v in (None, '', 'conflict') else Fraction(v)


def decline(x):
    if x is not None:
        exact = 2*x < -1
        assert exact == (x < Fraction('-0.5000000001')), ('within tolerance',x)
        return int(exact)


def event(op, sales, prev_op, prev_sales):
    if None in (op,sales,prev_op,prev_sales) or min(sales,prev_sales) <= 0:
        return None, None, None
    numerator = 200*(op*prev_sales - prev_op*sales)
    denominator = sales*prev_sales
    pp = Fraction(numerator,2*denominator)
    bad = int(numerator < -denominator)
    assert decline(pp) == bad
    return bad, int(bad and op < 0 < prev_op), pp


def wilson(hits,n):
    if n == 0:
        return None
    z = 1.959963984540054
    return (hits + z*z/2 - z*sqrt(hits*(n-hits)/n + z*z/4))/(n + z*z)


def cutoff(hits,n):
    return n>=30 and hits/n >= .75 and wilson(hits,n) >= .75


def pct(a,b):
    return 100*a/b if b else None


def metrics(graded, k, benchmark):
    take = [r for r in graded if r[k] is not None and r[benchmark] is not None]
    g = [r for r in take if r['actual'] is not None]
    count = lambda prediction,label: sum(r[k]==prediction and r['actual']==label for r in g)
    tp,tn,fp,fn = count(1,1),count(0,0),count(1,0),count(0,1)
    n=len(g)
    assert n == tp+tn+fp+fn
    recall = pct(tp,tp+fn)
    specificity = pct(tn,tn+fp)
    change = [r for r in take if r[k]!=r[benchmark]]
    changes=lambda field,which: sum(r[k]==which and r[field]==1 for r in change)
    severe = sum(r['severe'] for r in g)
    return dict(method=k, comparator=benchmark, attempts=len(graded), issued=sum(r[k] is not None for r in graded),
        paired=len(take), n=n, tp=tp, tn=tn, fp=fp, fn=fn, severe=severe,
        severe_hits=sum(r['severe']*r[k] for r in g), correct=tp+tn, precision=pct(tp,tp+fp), recall=recall,
        fpr=pct(fp,fp+tn), accuracy=pct(tp+tn,n), wilson_pct=100*wilson(tp+tn,n) if n else None,
        balanced=(recall+specificity)/2 if None not in (recall,specificity) else None,
        alerts=tp+fp, caught=changes('actual',1), lost=changes('actual',0), severe_new=changes('severe',1),
        severe_lost=changes('severe',0), fp_added=sum(r['actual']==0 and r[k]==1 for r in change),
        fp_cleared=sum(r['actual']==0 and r[k]==0 for r in change), ungraded_changes=sum(r['actual'] is None for r in change))


if __name__=='__main__':
    for args,e,s in [((45,1000,50,1000),0,0), ((44,1000,50,1000),1,0), ((-1,1000,1,1000),0,0),
                     ((-6,1000,0,1000),1,0), ((-1,95,5,100),1,1), ((-4,0,5,100),None,None),
                     ((-4,-10,5,100),None,None), ((None,100,5,100),None,None)]:
        assert event(*args)[:2] == (e,s)
    for h,n,passed in [(0,0,False),(29,29,False),(27,30,False),(28,30,True),(75,100,False)]:
        assert cutoff(h,n) == passed
        print(h,n,wilson(h,n),passed)
    assert metrics([dict(base=0,actual=0,severe=0)],'base','base')['precision'] is None
    print('Eight event tests, five Wilson tests and zero-warning precision passed. No validation observations.')
