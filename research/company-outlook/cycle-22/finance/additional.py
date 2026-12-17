"""Additional public disclosure context. Outcomes already exposed in the Cycle 21 ledger."""
from panel import read,save,key,H,Counter,gzip,json,hashlib

def run():
    us=read('../../cycle-21/ledger.csv',781)
    old={key(t) for t in read('context.csv')}
    models='base exchange memory release'.split()
    disagreements=[t for t in us if t['pressure'] and any(t[s] and t[s]!=t['pressure'] for s in models)]
    d=[t for t in disagreements if key(t) not in old]
    q={key(t):t for t in read('../../cycle-19/inputs.csv')}
    readings=read('additional.psv',sep='|')
    stamps=read('additional_dates.psv',sep='|')
    out=[]
    for i,(r,s,t) in enumerate(zip(d,stamps,readings,strict=True)):
        a=q[key(r)]
        assert int(t['index'])==i and key(s)==key(r) and r['sample']=='US'
        assert r['q3_date']==a['filed']<=r['decision'] and a['accepted'][:10]<=r['decision'] and a['url']==r['q3_url']
        assert all(t[x] for x in ['en','he','lines']) and s['reader_time']
        z={x:r[x] for x in 'id year name sector q3_url q3_date decision pressure base exchange memory release actual severe next1_url next1_date outcome published'.split()}
        z.update(acc=a['acc'],accepted=a['accepted'],note_url=r['q3_url'],note_accepted=a['accepted'],reader_time=s['reader_time'])
        if i==25:
            # 10-Q HTML unavailable. Verify the associated 8-K for this specific reading.
            ref,=[u for u in read('../../cycle-16/sources.csv') if u['kind']=='filings' and '-submissions-' not in u['url'] and u['cik']==r['id']]
            raw=gzip.decompress((H.parents[3]/'.runtime'/ref['path']).read_bytes())
            assert hashlib.sha256(raw).hexdigest()==ref['sha256']
            f=json.loads(raw)['filings']['recent']
            j,=[j for j,k in enumerate(f['accessionNumber']) if k=='0000275053-21-000035']
            z.update(note_url='https://www.sec.gov/Archives/edgar/data/275053/000027505321000035/natrq32021earningsrelease.htm',note_accepted=f['acceptanceDateTime'][j])
            assert f['form'][j]=='8-K' and f['filingDate'][j]==a['filed'] and z['note_accepted'][:10]<=r['decision']
        out.append(z|{x:t[x] for x in ['en','he','lines']})
    assert len(out)==120 and len(old|set(map(key,out)))==465
    save('additional.csv',out)
    print('Disagreeing',len(disagreements),'included in context',len(disagreements)-len(d),'additional',len(d),'ungraded additional',sum(not x['actual'] for x in d))
if __name__=='__main__':run()
