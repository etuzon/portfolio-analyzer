"""Build a research-only SQLite copy from an allowlist of historical public sources."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile

ROOT=Path(__file__).resolve().parent
TABLES = '''ledger inputs_facts inputs_events later_facts later_events printed_sources
printed_check scope_metrics metrics common controls training growth quality other_common
secondary subsets residual outliers probes reinvestment reinvestment_metrics organic
organic_metrics guided_cases guided_metrics transfer_cases transfer_metrics backlog
backlog_notes backlog_metrics nowcast'''.split()
FILES = {t:t+'.csv' for t in TABLES}
FILES.update({'original_'+t:'../cycle-16/'+t+'.csv' for t in ['inputs','later']})
FILES.update({'israel_'+t:'finance/'+t+'.csv' for t in ['notes','statements','sources','metrics']})
KEYS={'ledger':'horizon,cik,year','printed_check':'horizon,cik,year',
      'original_inputs':'cik,period,year','original_later':'cik,period,year',
      'inputs_facts':'cik,period,year,acc','later_facts':'cik,period,year,acc',
      'israel_statements':'id','israel_sources':'id','israel_notes':'issuer,origin'}


def build(path):
    conn=sqlite3.connect(path)
    with conn:
        conn.execute('CREATE TABLE source_manifest(dataset TEXT PRIMARY KEY, source TEXT, rows INTEGER, sha256 TEXT)')
        for table, name in FILES.items():
            src = ROOT/name
            with src.open(newline='',encoding='utf-8-sig') as f:
                reader=csv.reader(f)
                cols = next(reader)
                assert all(k.isidentifier() for k in cols)
                rows=[tuple(value or None for value in r) for r in reader]
            schema=','.join('"'+k+'" TEXT' for k in cols)
            if table in KEYS:
                schema+=', PRIMARY KEY ('+KEYS[table]+')'
            conn.execute(f'CREATE TABLE {table} ({schema})')
            conn.executemany('INSERT INTO '+table+' VALUES ('+','.join('?'*len(cols))+')',rows)
            conn.execute('INSERT INTO source_manifest VALUES(?,?,?,?)',
                         (table,name,len(rows),sha256(src.read_bytes()).hexdigest()))
        conn.execute('CREATE TABLE methods(id TEXT PRIMARY KEY, family TEXT, en TEXT, he TEXT, formula_en TEXT, formula_he TEXT, caution_en TEXT, caution_he TEXT)')
        methods=json.loads((ROOT/'factors.json').read_text())
        conn.executemany('INSERT INTO methods VALUES(?,?,?,?,?,?,?,?)',
                         [(r['id'],r['group'],*r['name'],*r['formula'],*r['caution']) for r in methods])
        conn.executescript("""
          CREATE VIEW decisions AS
          SELECT l.cik, l.name, l.sector, l.horizon, l.year, l.cluster,
          l.url AS q3_source,l.base_url AS annual_source,l.outcome AS result_source,
          CASE WHEN p.cik IS NULL THEN 'automated' ELSE 'pipeline_review' END AS basis,
          l.q3own AS frozen_q3, l.early AS frozen_early, l.actual AS frozen_actual,
          CAST(coalesce(p.q3own_printed,l.q3own) AS INTEGER) AS q3,
          CAST(coalesce(p.annual_printed,l.annual) AS INTEGER) AS annual,
          CAST(coalesce(p.early_printed,l.early) AS INTEGER) AS warning,
          CAST(coalesce(p.actual_printed,l.actual) AS INTEGER) AS actual,
          CAST(coalesce(p.actual_printed_pp,l.delta) AS REAL) AS outcome_pp,
          l.reason AS missing_result,
          CASE WHEN l.actual IS NOT NULL AND l.early IS NOT NULL AND l.frequency IS NOT NULL
            AND l.q3own IS NOT NULL AND l.nineown IS NOT NULL AND l.annual IS NOT NULL
            AND l.v6 IS NOT NULL AND l.v7 IS NOT NULL AND l.q3peer IS NOT NULL
            THEN 1 ELSE 0 END AS common_sample
          FROM ledger l LEFT JOIN printed_check p USING(horizon,cik,year);
          CREATE VIEW annual_errors AS
          SELECT *,CASE WHEN actual=1 THEN 'missed' ELSE 'false_alarm' END AS error
          FROM decisions WHERE horizon='future' AND common_sample=1 AND warning<>actual;
        """)
        assert conn.execute('SELECT count(*) FROM decisions').fetchone()==(3100,)
        assert conn.execute("""SELECT count(*),sum(actual),sum(warning=actual),sum(q3=actual),
             sum(annual=actual),sum(frozen_actual=frozen_q3) FROM decisions
             WHERE horizon='future' AND common_sample=1""").fetchone()==(508,202,241,257,274,255)
        assert conn.execute('SELECT count(*),sum(actual) FROM annual_errors').fetchone()==(267,106)
        assert conn.execute('SELECT count(*) FROM methods').fetchone()==(53,)
        assert conn.execute('''SELECT count(*) FROM israel_notes n
              JOIN israel_sources a ON n.notes_id=a.id JOIN israel_sources b ON n.q3_id=b.id
              JOIN israel_sources c ON n.result_id=c.id''').fetchone()==(15,)
        for phase in ('inputs','later'):
            assert conn.execute(f'''SELECT count(*) FROM {phase}_facts a LEFT JOIN original_{phase} b
                 USING(cik,period,year,acc) WHERE b.cik IS NULL''').fetchone()==(0,)
        assert conn.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
    conn.close()


if __name__=='__main__':
    final=ROOT/'evidence.sqlite3'
    with tempfile.TemporaryDirectory(dir=ROOT) as d:
        stage=Path(d)/'research.db'
        build(stage)
        fingerprint=sha256(stage.read_bytes()).hexdigest()
        if final.exists():
            assert fingerprint==sha256(final.read_bytes()).hexdigest(), 'Refusing to overwrite a different database'
        else:
            stage.rename(final)
        print(len(FILES),'CSV tables plus method definitions, manifest and two views',fingerprint)
