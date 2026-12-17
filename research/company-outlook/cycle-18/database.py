"""Create a standalone historical archive from an explicit list. No application imports or database."""
from pathlib import Path
import csv, hashlib, json, sqlite3, tempfile, os
root=Path(__file__).resolve().parent
FILES={
    '': """annual_checks annual_readings attrition builders builders_inputs builders_metrics builders_outcomes calls first_review
    growth growth_audit growth_excluding growth_original history_check initial_locators inputs later ledger locators losses market market_supplement
    matched note_metrics notes pairs pipeline_checks project project_inputs project_metrics quality ranking readings risks
    secondary secondary_original selective statement_screen subsets switches""",
    'finance/':"""annual bridges cancellations cancels cases guidance guidance_check quarters rebuild recount
        reset_metrics resets scopes sources warnings""",
    'qa/':"""amounts annual filings loss_receipts graded growth_reconciliation input_sources omissions order_pairs originals output_sources
        pipelines rates sample warnings""",
    '../cycle-17/':"""printed_sources printed_check later_events training"""
}
def sqlquote(s):
    assert s and '"' not in s and '\n' not in s
    return '"'+s+'"'
def load(db):
    db.execute('CREATE TABLE source_manifest(dataset TEXT PRIMARY KEY, source TEXT UNIQUE, records INTEGER, sha256 TEXT)')
    def table(name,file,header,records):
        assert name.isidentifier() and len({a.lower() for a in header})==len(header)
        db.execute('CREATE TABLE '+sqlquote(name)+'('+','.join(sqlquote(a)+' TEXT' for a in header)+')')
        db.executemany('INSERT INTO '+sqlquote(name)+' VALUES ('+','.join('?'*len(header))+')',
            ([None if v=='' else v for v in r] for r in records))
        n=db.execute('SELECT count(*) FROM '+sqlquote(name)).fetchone()[0]
        db.execute('INSERT INTO source_manifest VALUES (?,?,?,?)',(name,file,n,hashlib.sha256((root/file).read_bytes()).hexdigest()))
    for prefix,stems in FILES.items():
        for stem in stems.split():
            name=prefix.replace('../cycle-17/','c17_').replace('/','_')+stem
            fname=prefix+stem+'.csv'
            with (root/fname).open(encoding='utf-8-sig',newline='') as f:
                r=csv.reader(f)
                table(name,fname,next(r),r)
    facts=json.loads((root/'factors.json').read_text())
    cases=json.loads((root/'stories.json').read_text())
    fields='name category why when false test'.split()
    table('indicators','factors.json',['sequence','method','report_group']+[f+'_'+l for f in fields for l in ['en','he']],
        ([i,r.get('method'),r.get('group')]+[r.get(f,{}).get(l) for f in fields for l in ['en','he']] for i,r in enumerate(facts)))
    table('stories','stories.json',['name','date','en_signal','en_next','en_action','he_signal','he_next','he_action','source_links_json'],
        ([r['name'],r['date']]+[r[l][k] for l in ['en','he'] for k in ['signal','then','action']]+[json.dumps(r['links'],ensure_ascii=False)] for r in cases))
    db.executescript('''
    CREATE UNIQUE INDEX decision_key ON ledger(horizon,cik,year);
    CREATE UNIQUE INDEX forecast_key ON calls(horizon,cik,year);
    CREATE UNIQUE INDEX known_key ON inputs(cik,period,year,acc);
    CREATE UNIQUE INDEX result_key ON later(cik,period,year,acc);
    CREATE UNIQUE INDEX note_key ON notes(cik,year,q_acc);
    CREATE INDEX by_issuer ON ledger(name,year);
    CREATE VIEW decisions AS
    SELECT horizon, cik, name, sector, cluster, year, year||'-12-12' AS decision, filed, published,
           CAST(stream AS INT) AS warning, CAST(q3own AS INT) AS q3, CAST(annual AS INT) AS annual,
           CAST(early AS INT) AS cycle17, CAST(v6 AS INT) AS v6, CAST(v7 AS INT) AS v7,
           CAST(actual AS INT) AS event, CAST(severe AS INT) AS severe, CAST(delta AS REAL) AS change_pp,
           CAST(lead AS INT) AS days_after_decision, url AS q3_source, outcome AS result_source, reason, missing,
           (stream IS NOT NULL AND early IS NOT NULL AND q3own IS NOT NULL AND nineown IS NOT NULL
            AND annual IS NOT NULL AND v6 IS NOT NULL AND v7 IS NOT NULL AND frequency IS NOT NULL
            AND always IS NOT NULL AND never IS NOT NULL) AS common_forecast
    FROM ledger;
    CREATE VIEW matched_year AS SELECT d.*, n.scope AS note_scope,
        CASE WHEN event=1 THEN CASE WHEN warning=1 THEN 'caught' ELSE 'miss' END
             ELSE CASE WHEN warning=1 THEN 'false alarm' ELSE 'quiet' END END AS assessment
        FROM decisions AS d JOIN notes AS n ON d.cik=n.cik AND d.year=n.year AND d.q3_source=n.url
        WHERE horizon='future' AND common_forecast AND event IS NOT NULL;
    CREATE VIEW annual_errors AS SELECT * FROM matched_year WHERE event!=warning;
    CREATE VIEW investor_sources AS SELECT id, published, url FROM finance_sources UNION ALL SELECT id, published, url FROM finance_cases;
    ''')
    assert db.execute('select count(*),sum(event),sum(warning=event),sum(q3=event),sum(cycle17=event),sum(severe and not warning) from matched_year').fetchone()==(69,21,41,38,32,5)
    assert db.execute('select count(*) from annual_errors').fetchone()==(28,)
    assert db.execute("select count(*),count(warning),sum(common_forecast) from decisions where horizon='future'").fetchone()==(781,87,72)
    assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
    db.commit()
    print('Source tables, records', db.execute('SELECT COUNT(*),SUM(records) FROM source_manifest').fetchone())
def main():
    with tempfile.TemporaryDirectory(dir=root) as d:
        dest=Path(d)/'evidence.sqlite3'
        db=sqlite3.connect(dest)
        try:load(db)
        finally:db.close()
        os.replace(dest,root/dest.name)
if __name__=='__main__':main()
