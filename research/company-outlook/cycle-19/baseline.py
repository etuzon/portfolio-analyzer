"""Read only the published US tables of the Cycle 18 research export."""
import csv,sqlite3,hashlib
from pathlib import Path
from collections import Counter
def read(name):
    with open(name,newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def save(name,rows):
    rows=list(rows)
    with open(name,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def key(r):return r['cik'],r['year']
def k3(r):return r['horizon'],*key(r)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
if __name__=='__main__':
    db=sqlite3.connect('file:../cycle-18/evidence.sqlite3?mode=ro&immutable=1',uri=True)
    db.row_factory=sqlite3.Row
    for f in ['switches','calls','ledger','notes','inputs','later','matched','pairs','ranking']:
        p='../cycle-18/'+f+'.csv'
        n,h=db.execute('select records,sha256 from source_manifest where dataset=?',(f,)).fetchone()
        data=read(p)
        assert h==sha(p) and n==len(data)
        for r,s in zip(db.execute('select * from '+f),data,strict=True):
            assert {k:v or '' for k,v in dict(r).items()}==s
    sw={key(r):r for r in read('../cycle-18/switches.csv')}
    year=list(db.execute('select * from matched_year'))
    assert len(sw)==len(year)==len({key(r) for r in year})==69
    assert tuple(db.execute("select count(*),count(warning),sum(common_forecast),sum(event) from decisions where horizon='future'").fetchone())==(781,87,72,262)
    rows=[]
    for r in year:
        s=sw[key(r)]
        for a,b in zip('warning event q3 cycle17 v6 v7 severe'.split(),'stream actual q3own early v6 v7 severe'.split()):
            assert r[a]==int(s[b])
        assert r['q3_source']==s['url'] and r['result_source']==s['outcome']
    for k in ['v6','v7','early','stream','q3own','annual','never','always']:
        x=list(sw.values())
        if k in ['never','always']:
            for r in x:r[k]=str(int(k=='always'))
        a=sum(r[k]==r['actual'] for r in x)
        b=sum(r[k]==r['actual']=='1' for r in x)
        c=sum(r[k]==r['severe']=='1' for r in x)
        d=sum(r[k]=='1' and r['actual']=='0' for r in x)
        v=[sum(r[k]!=r['stream']==i and r['actual']==j for r in x) for i,j in ('11','01','10','00')]
        print(k,a,b,c,d,v)
        rows.append(dict(reference=k,n=len(x),correct=a,detected=b,turns_caught=c,false_alarms=d,c18_found=v[0],c18_lost=v[1],c18_added=v[2],c18_removed=v[3]))
    save('baseline.csv',rows)
    for r in sw.values():
        if r['stream']!=r['q3own'] or r['stream']!=r['v6'] or r['severe']=='1':
            print(r['year'],r['name'][:23].ljust(23),''.join(r[k] for k in ['stream','q3own','v6','actual','severe']),round(float(r['delta']),2))
    save('roster.csv',({k:r[k] for k in 'horizon cik year name sector members disjoint fresh macro q_acc filed'.split()} for r in read('../cycle-18/calls.csv')))
