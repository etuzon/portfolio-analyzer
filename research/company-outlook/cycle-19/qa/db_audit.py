"""Check the published Cycle 19 database read-only, including newly added study files."""
from us import *
import sqlite3,json
def source_files():
    files=set()
    for base in ['.','qa','qa/challenge','as_tagged','investors','finance']:
        files.update(str(p.relative_to(P)) for p in (P/base).iterdir()
                  if p.is_file() and not p.name.startswith('.') and p.suffix in ('.csv','.psv','.json'))
    return files
def main():
    conn=sqlite3.connect((P/'evidence.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)
    conn.execute('PRAGMA query_only=on')
    assert conn.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
    assert not conn.execute('PRAGMA foreign_key_check').fetchall()
    manifest=conn.execute('SELECT path,dataset,sha256,records,fields FROM source_manifest').fetchall()
    tables={r[0] for r in conn.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name!='source_manifest'")}
    paths={p for p,n,h,c,m in manifest}
    assert paths==source_files(),paths.symmetric_difference(source_files())
    assert len(manifest)==len(tables)==len(paths)
    assert {n for p,n,h,c,m in manifest}==tables
    for name,t,h,n,cols in manifest:
        p=P/name
        assert hashlib.sha256(p.read_bytes()).hexdigest()==h,name
        assert t.replace('_','').isalnum()
        cur=conn.execute(f'SELECT * FROM "{t}" ORDER BY rowid')
        names=[v[0] for v in cur.description]
        assert len(names)==cols
        if p.suffix=='.json':
            ref=json.loads(p.read_text())
            expected=ref if isinstance(ref,dict) else dict(enumerate(ref))
            observed={k:json.loads(v) for k,v in cur}
            assert len(expected)==len(observed)==n and all(observed[str(k)]==v for k,v in expected.items())
            continue
        with p.open(encoding='utf-8-sig',newline='') as f:
            data=csv.DictReader(f,delimiter='|' if p.suffix=='.psv' else ',')
            assert names==data.fieldnames
            count=0
            for raw,row in zip(data,cur,strict=True):
                assert tuple(v if v else None for v in raw.values())==row,(name,count)
                count+=1
            assert n==count
    def one(sql):return conn.execute(sql).fetchone()
    assert one("SELECT count(*),COUNT(DISTINCT cik||'/'||year||'/'||horizon) FROM ledger")== (3100,3100)
    assert one("SELECT count(*) FROM ledger LEFT JOIN predictions USING (horizon,cik,year) WHERE predictions.accepted IS NULL OR ledger.wrate IS NOT predictions.wrate")== (0,)
    assert one("""SELECT count(*),count(actual),sum(actual),sum(severe),count(wrate)
        FROM decisions WHERE both_quiet='1'""")== (260,237,98,13,20)
    assert one("""SELECT count(*),count(wrate),sum(wrate),count(exhibit),count(DISTINCT cik)
        FROM joint_misses""")== (13,1,0,13,13)
    assert one("""SELECT count(*),sum(actual),sum(severe),sum(cast(net_pct as real)<0)
        FROM writeoff_actions WHERE wrate='1' AND entry IS NOT NULL""")== (23,10,2,11)
    assert one("SELECT count(*) FROM writeoff_actions WHERE wrate='0' AND entry IS NOT NULL")== (0,)
    assert one("SELECT count(*) FROM graded_pairs")[0]==sum(x['horizon']=='future' and int(x['n'])>0 for x in rows('pairs'))
    assert one("""SELECT count(*),count(event),count(write),sum(severe)
        FROM qa_challenge_graded""")== (38,30,9,4)
    print('SQLite tables',len(tables),'records',sum(x[3] for x in manifest),'values',sum(x[3]*x[4] for x in manifest),'views checked',4)
    conn.close()
if __name__=='__main__':main()
