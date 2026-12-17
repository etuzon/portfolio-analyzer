"""Match dates to published EDGAR accessions. Never query the application."""
from panel import read,save,H,gzip,hashlib,json
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import csv
def metadata():
    by_id={r['cik']:r for r in read('../../cycle-16/sources.csv') if r['kind']=='filings' and '-submissions-' not in r['url']}
    keys={}
    filings={}
    events=[]
    sources=[]
    pcar={
    '0000950170-23-054708':('2023-10-24 08:10:13','https://www.sec.gov/Archives/edgar/data/75362/000095017023054708/0000950170-23-054708-index.htm','pcar-ex99_1.htm'),
    '0000950170-23-058179':('2023-11-02 16:07:20','https://www.sec.gov/Archives/edgar/data/75362/000095017023058179/0000950170-23-058179-index.htm','pcar-20230930.htm'),
    '0000950170-25-023145':('2025-02-19 16:05:48','https://www.sec.gov/Archives/edgar/data/75362/0000950170-25-023145-index.htm','pcar-20241231.htm')}
    for row in read('filings.psv',sep='|'):
        j,yr,doc,lines,section=row.values()
        cik,raw,filename=doc.split('/')[6:]
        c=cik.zfill(10)
        acc='-'.join([raw[:10],raw[10:12],raw[12:]])
        if c=='0000075362':
            local,u,leaf=pcar[acc]
            assert filename==leaf
            accepted=datetime.fromisoformat(local).replace(tzinfo=ZoneInfo('America/New_York')).astimezone(timezone.utc).isoformat()
            filed=local[:10];digest=''
        else:
            ref=by_id[c];u=ref['url'];digest=ref['sha256']
            if c not in filings:
                rawfil=gzip.decompress((H.parents[3]/'.runtime'/ref['path']).read_bytes())
                assert hashlib.sha256(rawfil).hexdigest()==digest
                filings[c]=json.loads(rawfil)['filings']['recent']
            f=filings[c]
            i,=[i for i,a in enumerate(f['accessionNumber']) if a==acc]
            assert filename==f['primaryDocument'][i]
            filed=f['filingDate'][i];accepted=f['acceptanceDateTime'][i]
            if (c,yr) not in keys:
                keys[c,yr]=True
                for i,d in enumerate(f['filingDate']):
                    if yr+'-09-30'<d<=yr+'-12-12' and f['form'][i] in ('10-Q','10-Q/A','8-K','8-K/A'):
                        events.append(dict(id=c,date=d,accepted=f['acceptanceDateTime'][i],form=f['form'][i],items=f['items'][i],url='https://www.sec.gov/Archives/edgar/data/'+cik+'/'+f['accessionNumber'][i].replace('-','')+'/'+f['primaryDocument'][i],metadata=u,digest=digest))
        sources.append(dict(identifier=j,id=c,decision=yr+'-12-12',known=int(filed<=yr+'-12-12' and accepted[:10]<=yr+'-12-12'),filed=filed,accepted_utc=accepted,accession=acc,url=doc,lines=lines,section=section,reader_window_utc='2026-12-15 15:27–15:57',filing_source=u,filing_metadata_sha256=digest))
    save('sources.csv',sources)
    save('amendments.csv',events)
if __name__=='__main__':metadata()
