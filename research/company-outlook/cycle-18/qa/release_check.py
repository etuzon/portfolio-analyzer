"""Read only the exported research archive and original analysis files."""
from aggregate import *
import json, sqlite3
from itertools import zip_longest

def diagnostic():
    observations=load('ledger')
    base=[r for r in observations if r['horizon']=='future']
    ranked=index(load('ranking'),'method')
    assert len(ranked)==len(factors)
    for k in factors:
        r=ranked[k,]
        group=accepted(base,[k,'actual']+controls)
        measure(r,group,True)
        matches=[m for m in controls if group and all(t[m]==t[k] for t in group)]
        check(r,matches=' '.join(matches),issued_before_controls=len(accepted(base,[k])),
            net_detections=sum(int(t[k])-int(t['q3own']) for t in group if t['actual']=='1'),
            net_alarms=sum(int(t[k])-int(t['q3own']) for t in group if t['actual']=='0'),
            new_severe=sum(t['severe']==t[k]=='1' and t['q3own']=='0' for t in group),
            lost_severe=sum(t['severe']==t['q3own']=='1' and t[k]=='0' for t in group))
    changes=index(load('switches'),'cik year')
    statuses={('0','0'):'quiet',('0','1'):'false alarm',('1','0'):'miss',('1','1'):'caught'}
    for x in accepted(base,['actual','stream']+controls):
        s=changes.pop((x['cik'],x['year']))
        check(s,**{k:x[k] for k in s if k in x},candidate=statuses[x['actual'],x['stream']],quarter=statuses[x['actual'],x['q3own']],
              switched=x['stream']!=x['q3own'])
    assert not changes
    outcomes=index(load('attrition'),'cik year')
    assert len(outcomes)==8
    total=Counter()
    for x in accepted(base,['stream']):
        if x['actual']:continue
        s=outcomes.pop((x['cik'],x['year']))
        check(s,**{k:x[k] for k in s if k in x},all_calls=all(x[k] for k in controls))
        total[s['status']]+=1
        if s['sales']:
            assert s['outcome']
            y,o,u,v=[D(s[k]) for k in ['sales','prev_sales','op','prev_op']]
            delta=100*(u*o-v*y)/o/y
            check(s,diagnostic_pp=delta,diagnostic_event=delta<D('-.5'))
        else:
            check(s,diagnostic_pp=None,diagnostic_event=None)
            assert bool(s['exit_filing'])==(s['status']=='exit')
    assert not outcomes
    costs=load('statement_screen')
    losses=index(load('losses'),'cik')
    checks=index(load('loss_receipts',HERE),'cik')
    negative=[r for r in costs if r['op_pct'] and D(r['op_pct'])<-100]
    assert len(negative)==123 and set(losses)==set(checks)=={(r['cik'],) for r in negative}
    for key,z in losses.items():
        worst=min(D(a['op_pct']) for a in negative if a['cik']==key[0])
        assert D(z['op_pct'])==worst
        selected=next(a for a in negative if a['cik']==key[0] and a['acc']==z['acc'] and a['basis']==z['basis'])
        check(z,**selected)
        r=checks[key]
        check(r,**{k:z[k] for k in ('url','scale','period','year','basis')})
        check(z,sales=D(r['sales'])*D(r['scale']),op=D(r['op'])*D(r['scale']))
    print('Diagnostics 20 rankings, 69 switches or unchanged,',len(losses),'issuer extremes. Missing',total)

def compare_table(d,table,path,total):
    rows=d.execute('SELECT * FROM "'+table+'" ORDER BY rowid')
    assert path.exists()
    if path.suffix=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as fp:
            values=csv.reader(fp)
            assert [col[0] for col in rows.description]==next(values)
            n=0
            for n,(expected,r) in enumerate(zip_longest(values,rows),1):
                assert tuple(v or None for v in expected)==r,(table,n)
            assert n==total
    else:
        values=json.loads(path.read_text())
        assert len(values)==total
        for i,(r,v) in enumerate(zip(rows,values,strict=True)):
            row={column[0]:val for column,val in zip(rows.description,r)}
            if table=='stories':
                assert row.pop('date')==v['date'] and row.pop('name')==v['name']
                assert json.loads(row.pop('source_links_json'))==v['links']
                for name,got in row.items():
                    lang,k=name.split('_')
                    assert got==v[lang][{'next':'then'}.get(k,k)]
            else:
                assert table=='indicators' and row.pop('method')==v.get('method')
                assert int(row.pop('sequence'))==i
                group=row.pop('report_group')
                assert (int(group) if group!=None else None)==v.get('group')
                for name,got in row.items():
                    k,lang=name.split('_')
                    assert got==v.get(k,{}).get(lang)

def database():
    path=BASE/'evidence.sqlite3'
    db=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)
    db.execute('pragma query_only=on')
    assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
    assert db.execute('pragma foreign_key_check').fetchall()==[]
    tables={t[0] for t in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
    manifest=db.execute('SELECT * FROM source_manifest').fetchall()
    assert tables=={t[0] for t in manifest}|{'source_manifest'}
    assert len(manifest)>=73
    measured=0
    for table,file,n,h in manifest:
        source=(BASE/file).resolve()
        assert source.is_relative_to(BASE) or (source.parent==PREV and source.stem in {'printed_sources','printed_check','later_events','training'})
        assert table.isidentifier() and sha256(source.read_bytes()).hexdigest()==h,(table,file)
        compare_table(db,table,source,n)
        measured+=n
    sample=load('ledger')
    records=index(sample,'cik year horizon')
    rows=db.execute('SELECT * FROM decisions')
    for t in rows:
        r=dict(zip([k[0] for k in rows.description],t))
        x=records.pop((r['cik'],r['year'],r['horizon']))
        def integer(k):
            return int(x[k]) if x[k] else None
        assert r['decision']==x['year']+'-12-12'
        for key,field in {'warning':'stream','q3':'q3own','annual':'annual','cycle17':'early','v6':'v6','v7':'v7','event':'actual',
                          'severe':'severe','days_after_decision':'lead'}.items():assert r[key]==integer(field)
        assert (isclose(r['change_pp'],float(x['delta']),rel_tol=1e-14) if x['delta'] else r['change_pp'] is None)
        assert r['common_forecast']==all(x[k] for k in ['stream']+controls)
    assert not records
    switches=index(load('switches'),'cik year')
    for c,y,label in db.execute('SELECT cik,year,assessment FROM matched_year'):
        assert switches.pop((c,y))['candidate']==label
    assert not switches
    errors=dict(db.execute('SELECT assessment,count(*) FROM annual_errors GROUP BY assessment'))
    assert errors=={'false alarm':12,'miss':16}
    links=Counter((r['id'],r['published'],r['url']) for f in ['finance/sources','finance/cases'] for r in load(f))
    assert links==Counter(db.execute('SELECT * FROM investor_sources'))
    db.close()
    print('Research SQLite, verified source tables',len(manifest),'rows',measured,'and four views')

if __name__=='__main__':
    diagnostic()
    database()
