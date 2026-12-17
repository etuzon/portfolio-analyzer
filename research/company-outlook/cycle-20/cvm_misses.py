"""Supplemental filing check after the lock. Review every missed BR severe case."""
from cvm_focus import *
from regulator_check import record
if __name__=='__main__':
 misses=[r for r in read('ledger.csv') if r['sample']=='BR' and r['severe']=='1' and r['base']=='0']
 docs={r[k].split('=')[-1]:(r,k)for r in misses for k in ('q3_url','outcome')}
 assert len(docs)==8
 with ThreadPoolExecutor(3)as pool:
  log=[];am=[]
  for entry in pool.map(load,list(docs)):
   d=entry['doc'];r,k=docs[d]
   log.append(entry);save('cvm_misses.csv',log)
   if entry['result']!='complete_inner':continue
   items=record(d,root/(d+'.packet'))
   assert items and items[0]['cnpj']==''.join(i for i in r['id'] if i.isdigit())
   am.extend(items);save('cvm_missed_fields.csv',am)
   if k=='outcome':
    for cache,code in [('sales','3.01'),('op','3.05')]:
     for j,p in [(1,''),(0,'prev_')]:
      a,=[number(i['amount'])for i in items if i['code']==code and i['start']==str(int(r['year'])+j)+'-01-01']
      assert a==number(r[p+cache])
