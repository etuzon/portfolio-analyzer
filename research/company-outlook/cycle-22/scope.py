"""Disposition of changed issuer scope. Keep the original attempts and financial disclosures."""
from disclosure import *
def compare_names():
 rows=[]
 for r in read('targets_index.csv'):
  y=int(r['year'])
  if r['period']!='fy':continue
  p=P/(r['art']+'.txt')
  if not p.exists():continue
  ls=p.read_text().split('\n')
  for i,l in enumerate(ls):
   if re.search('反向购买|借壳上市|重大资产置换|主营业务.{0,8}(变更为|变为|更换为|发生重大变化)|置出全部|重整计划.{0,10}执行完毕',l):
    rows.append(dict(code=r['code'],year=y,art=r['art'],line=i+1,url=r['url'],lead=l.strip()[:100]))
 return rows
if __name__=='__main__':
 rows=compare_names()
 print(collections.Counter((r['code'],r['year'])for r in rows).most_common(30));save('scope_leads.csv',rows)
