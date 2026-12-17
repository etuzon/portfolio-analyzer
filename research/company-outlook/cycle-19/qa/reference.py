"""Independent check on the permitted, published US evidence only."""
import sqlite3
import csv
from pathlib import Path
from decimal import Decimal as D

old = Path(__file__).resolve().parents[2] / 'cycle-18'
db = sqlite3.connect(f'file:{old}/evidence.sqlite3?mode=ro&immutable=1',uri=True)
db.row_factory = sqlite3.Row
def rows(table):
    with (old / f'{table}.csv').open() as f:
        values = [{k:v or None for k,v in r.items()} for r in csv.DictReader(f)]
    assert [dict(r) for r in db.execute(f'SELECT * FROM "{table}" ORDER BY rowid')] == values, table
    return values
def key(row):
    return (row['cik'],int(row['year']))
def changed(x):
    return str(int(x < D('-0.5000000001')))
def diff(row):
    return 100*(D(row['op']) / D(row['sales']) - D(row['prev_op'])/D(row['prev_sales']))
a = {key(r):r for r in rows('annual_checks')}
sw = {key(r):r for r in rows('switches')}
ledger = [r for r in rows('ledger') if r['horizon']=='future']
calls = {key(r):r for r in rows('calls') if r['horizon']=='future'}
assert len(calls)==len(ledger)==781 and len(a)==79
for r in ledger:
    changed_fields={k for k,v in calls[key(r)].items() if r[k]!=v}
    assert changed_fields==({'q3own'} if key(r) in [('0000099250',2020),('0000099250',2021)] else set())
    if r['stream'] is not None:
        assert r['stream'] == str(int(D(r['convert'])<D(r['prior'])))
        if r['actual'] is not None:
            z=a[(r['cik'],int(r['year'])+1)]
            assert z['url']==r['outcome'] and r['published']==z['filed']
            assert changed(diff(z))==r['actual'] and abs(D(r['delta'])-diff(z)) < D('1e-20')
            assert r['severe']==str(int(r['actual']=='1' and D(z['op'])<0<D(z['prev_op'])))
controls='q3own annual nineown early v6 v7 frequency always never'.split()
def cohort(method):
    return [r for r in ledger if all(r[k] is not None for k in controls+[method])]
common=cohort('stream')
assert len(common)==72 and sum(r['stream'] is not None for r in ledger)==87
final=[r for r in common if r['actual'] is not None]
assert {key(r) for r in final}==set(sw) and len(final)==len(sw)==69
for r in final:
    assert all(k not in r or r[k]==v for k,v in sw[key(r)].items())
assert sum(r['severe']=='1' for r in final)==8 and sum(r['actual']=='1' for r in final)==21
def counts(rows,method,ref='q3own'):
    return (sum(r[method]==r['actual'] for r in rows),
            sum(r[method]==r['actual']=='1' for r in rows),
            sum(r[method]==r['severe']=='1' for r in rows),
            sum(r[method]=='1' and r['actual']=='0' for r in rows),
            *(sum(r['actual']==event and r[method]==m and r[ref]!=m for r in rows) for event in '10' for m in '10'))
for m,value in dict(v6=(41,3,2,10),early=(32,9,5,25),stream=(41,5,3,12),q3own=(38,12,7,22),never=(48,0,0,0)).items():
    print(m,counts(final,m))
    assert counts(final,m)[:4]==value
assert counts(final,'stream')[4:]==(3,10,7,17)
v=counts(final,'stream','v6')[4:]
assert v[0]-v[1]==v[2]-v[3]==2
print('vs v6',v)
rank={r['method']:r for r in rows('ranking')}
for m,expected in [('baddebt',(36,5,2)),('assetcur',(83,10,15)),('warranty',(31,3,1))]:
    v=[r for r in cohort(m) if r['actual'] is not None]
    result=counts(v,m)
    print(m,len(v),result)
    assert (len(v),result[4]-result[5],result[6]-result[7])==expected
    assert result[4:]==tuple(int(rank[m][k]) for k in ('gained','lost','added','removed'))
