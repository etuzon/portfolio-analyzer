"""Count taxonomy coverage on first original input filings alone, never select by outcome."""
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
import sys
from files14 import read,save,PREV
sys.path.insert(0,str(PREV))
from extract13 import raw

def jobs():
    sources={r['cik']:r for r in read(PREV/'receipts.csv') if r['sample']=='exposed' and 'companyfacts/' in r['url']}
    amounts={(r['cik'],r['period'],int(r['year'])):r for r in read(PREV/'amounts.csv') if r['sample']=='exposed'}
    work=defaultdict(dict)
    for r in read(PREV/'population.csv'):
        if r['sample']!='exposed': continue
        y,c=int(r['year']),r['cik']
        for p in ['Q3','FY']:
            for j in range(2):
                k=y-j-int(p=='FY')
                a=amounts[c,p,k]
                assert a['cut']<=f'{y}-12-12'
                work[c][p,k]=a
    return [(sources[c],list(ledger.values())) for c,ledger in sorted(work.items())]
def facts(source):
    doc=raw(source['path'],source['sha256'])
    assert str(doc['cik']).zfill(10)==source['cik']
    return doc['facts']['us-gaap']
def available(job):
    s,ledger=job
    f=facts(s)
    valid={a['acc']:a for a in ledger if not a['problem']}
    return Counter((tag,p) for tag,v in f.items() for acc,p in {(x['accn'],x['fp']) for x in v['units'].get('USD',[]) if x.get('accn') in valid and x.get('end')==valid[x['accn']]['end']})
if __name__=='__main__':
    c=Counter()
    with ProcessPoolExecutor(4) as pool:
        for z in pool.map(available,jobs(),chunksize=4):c.update(z)
    save('taxonomy.csv',[dict(tag=t,q3=c[t,'Q3'],annual=c[t,'FY']) for t in sorted({t for t,p in c})])
