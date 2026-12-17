"""Access only original public June 10-Qs of C19 historical attempts in the exposed archive."""
from shared import *
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,'../cycle-16')
import archive as a
def get(job):
 c,years,src=job
 a.WINDOWS['Q2']=('04-01','06-30','12-12')
 h,missing=a.history(c,[x for x in src if x['kind']=='filings'])
 docs=[a.first(c,'Q2',y,h,missing) for y in years]
 facts=a.raw(next(x for x in src if x['kind']=='facts'))['facts'].get('us-gaap',{})
 tab=a.index(facts,{q['acc']for q in docs if q['acc']})
 out=[]
 for q in docs:
  x=a.enrich(q,tab)
  out.append({k:x[k]for k in 'cik year end cut filed accepted acc url problem tags prev_tags sales prev_sales op prev_op net prev_net gross prev_gross'.split()})
 return out
if __name__=='__main__':
 check('protocol.sha256')
 post=sys.argv[1]=='target'
 if post:check('freeze.sha256')
 years=defaultdict(set);src=defaultdict(list)
 for r in read('../cycle-19/predictions.csv'):
  if r['horizon']=='future':years[r['cik']].add(int(r['year'])+int(post))
 for r in read('../cycle-16/sources.csv'):
  if r['cik']in years:src[r['cik']].append(r)
 with ProcessPoolExecutor(4)as pool:
  save('us_june_'+sys.argv[1]+'.csv',[r for rows in pool.map(get,[(c,sorted(y),src[c])for c,y in sorted(years.items())],chunksize=5)for r in rows])
