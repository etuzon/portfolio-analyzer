"""Local research export only. Keep text precision, NULL abstentions and leading zeros."""
from baseline import *
import json,os
def qi(k):return '"'+k.replace('"','""')+'"'
def files():
    for folder in ['.','finance','investors','qa','qa/challenge','as_tagged']:
        for p in sorted(Path(folder).iterdir()):
            if p.is_file() and p.suffix in ['.csv','.psv','.json']:
                yield p
def data(p):
    if p.suffix=='.json':
        x=json.loads(p.read_text())
        return ['id','payload'],[[str(k),json.dumps(v,ensure_ascii=False,separators=(',',':'))] for k,v in (x.items() if isinstance(x,dict) else enumerate(x))]
    with p.open(encoding='utf-8-sig',newline='') as f:
        it=csv.reader(f,delimiter='|' if p.suffix=='.psv' else ',')
        return next(it),[[x or None for x in row] for row in it]
def build():
    assert Path('request.md').is_file() and Path.cwd().name=='cycle-19'
    p=Path('evidence.build');assert not p.exists()
    db=sqlite3.connect(p)
    try:
        db.execute('CREATE TABLE source_manifest (dataset TEXT PRIMARY KEY, path TEXT UNIQUE, records INTEGER, fields INTEGER, sha256 TEXT)')
        for path in files():
            name='_'.join(path.with_suffix('').parts)+('_json' if path.suffix=='.json' else '')
            cols,rows=data(path)
            assert len(set(s.lower() for s in cols))==len(cols) and all(len(row)==len(cols) for row in rows),path
            db.execute('CREATE TABLE '+qi(name)+' ('+', '.join(qi(s)+' TEXT' for s in cols)+')')
            db.executemany('INSERT INTO '+qi(name)+' VALUES ('+','.join('?'*len(cols))+')',rows)
            db.execute('INSERT INTO source_manifest VALUES(?,?,?,?,?)',(name,str(path),len(rows),len(cols),sha(path)))
        db.executescript("""
          CREATE UNIQUE INDEX decision_key ON ledger(horizon,cik,year);
          CREATE UNIQUE INDEX forecast_key ON predictions(horizon,cik,year);
          CREATE UNIQUE INDEX statement_key ON inputs(cik,year);
          CREATE UNIQUE INDEX chronology_key ON timeline(cik,year);
          CREATE VIEW decisions AS SELECT l.*,t.origQ1, t.origQ1_date, t.both_quiet,
             t.first_target AS partial_grid_target, t.first_target_basis AS partial_grid_period, t.to_annual, t.next_weekday
             FROM ledger l LEFT JOIN timeline t USING(cik,year) WHERE horizon='future';
          CREATE VIEW joint_misses AS SELECT d.*,c.first_located,c.days,c.release,c.exhibit,c.signal,c.result,c.test
             FROM decisions d JOIN causes c USING(cik,year) WHERE d.both_quiet='1' AND d.severe='1';
          CREATE VIEW writeoff_actions AS SELECT c.*,r.entry_symbol,r.entry,r.exit,r.net_pct,r.cash_minus_net
             FROM collections c LEFT JOIN returns r USING(id);
          CREATE VIEW graded_pairs AS SELECT * FROM pairs WHERE horizon='future' AND CAST(n AS INTEGER)>0;
        """)
        db.commit()
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        for ds,path,n,m,s in db.execute('select * from source_manifest'):
            cols,rows=data(Path(path));t=db.execute('select * from '+qi(ds)+' order by rowid')
            assert [q[0] for q in t.description]==cols and sha(path)==s and len(rows)==n
            assert all(list(a)==b for a,b in zip(t,rows,strict=True)),ds
        assert db.execute("select count(*),count(actual),sum(severe),sum(both_quiet),sum(actual) from decisions").fetchone()==(781,667,53,260,262)
        assert db.execute("select count(*),count(wrate) from joint_misses").fetchone()==(13,1)
        assert db.execute('select count(*),count(net_pct) from writeoff_actions').fetchone()==(46,23)
        print(db.execute('select count(*),sum(records),sum(records*fields) from source_manifest').fetchone())
        db.close()
        os.replace(p,'evidence.sqlite3')
    finally:
        db.close()
        if p.exists():p.unlink()
if __name__=='__main__':build()
