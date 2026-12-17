"""Read the complete exposed Cycle 17 research snapshot, never an application store."""
from pathlib import Path
import hashlib,csv,sqlite3,json
here=Path(__file__).resolve().parent
d=here.parent/'cycle-17'
db=sqlite3.connect((d/'evidence.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
result=[]
for table,src,n,h in db.execute('select * from source_manifest order by dataset'):
    assert table.isidentifier() and (d/src).resolve().is_relative_to(d.parent)
    assert hashlib.sha256((d/src).read_bytes()).hexdigest()==h
    with (d/src).open(encoding='utf-8-sig',newline='') as f:
        r=csv.reader(f); cur=db.execute('select * from '+table)
        assert next(r)==[c[0] for c in cur.description]
        count=0
        for row,source in zip(cur,r,strict=True):
            assert list(row)==[s or None for s in source]
            count+=1
        assert n==count
        result.append([table,src,n,len(cur.description),n*len(cur.description),h])
f=d/'factors.json'
assert db.execute('select * from methods').fetchall()==[(r['id'],r['group'],*r['name'],*r['formula'],*r['caution']) for r in json.loads(f.read_text())]
result.append(['methods','factors.json',53,8,424,hashlib.sha256(f.read_bytes()).hexdigest()])
dec=db.execute("select * from decisions").fetchall()
errors=db.execute('select * from annual_errors').fetchall()
assert len(dec)==3100 and len(errors)==267
with open('history_check.csv','w') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow('table source rows fields cells sha256'.split());w.writerows(result)
print(len(result),sum(r[2] for r in result),sum(r[4] for r in result),len(dec),len(errors))
