from predict import *
import gzip,re
sources={r['cik']:r for r in read('../cycle-16/sources.csv') if r['kind']=='filings' and r['path'].endswith(r['cik']+'.json.gz')}
def issuer(c):
 r=sources[c];v=gzip.decompress((Path('../../../.runtime')/r['path']).read_bytes())
 assert hashlib.sha256(v).hexdigest()==r['sha256']
 rec=json.loads(v);assert str(rec['cik']).zfill(10)==c
 return rec
if __name__=='__main__':
 err={(r.get('id')or r.get('cik'),r['year'])for r in read('qa/us_errors.csv')}
 out=[]
 for r in read('predictions.csv'):
  if r['sample']!='US' or not r['color']:continue
  c=r['id'];v=issuer(c);t=v['tickers'];doc=r['q3_url'].split('/')[-1].split('-')[0].upper()
  out.append(dict(id=c,year=r['year'],name=r['name'],q3=r['q3_url'],hint=doc,match=doc if doc in t else None,symbols=' '.join(t),handled=int((c,r['year'])in err),url=sources[c]['url']))
 save('symbols.csv',out)
 print(len(out),Counter((r['handled'],bool(r['match']))for r in out))
