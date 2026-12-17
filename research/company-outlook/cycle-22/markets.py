"""Product cohorts. A missing contemporaneous mention never assigns an industry."""
from extraction import *
families={
 'lager':('啤酒','600090 600573 600600 600132'),
 'baijiu':('白酒','600809 600199 600559 600702'),
 'steel':('钢材|钢铁|钢板','600282 600507 601005 600581 600022 600307 601003 600010 600808 600117'),
 'coal':('煤炭|原煤','601225 600971 600121 600188 600508 600403 600157 601101 600758 601001 601666'),
 'cement':('水泥','600802 600585 600449'),
 'pharmacy':('中成药|中药','600557 600422 600329 600285 600222 600566 600750 600479'),
 'retail':('百货|零售','600729 600712 600306 600785 600280 600828'),
 'thermal':('火电|燃煤','600795 600578 600744 601991'),
 'bus':('客车','600066 600686 600213'),
 'gold':('黄金','600489 600547 601899'),
 'iron':('铁矿','600882 600532 601969'),
 'viscose':('粘胶|黏胶','600889 600409')}
def assign(year):
 if year=='2019':guard('first.sha256')
 info={r['code']:r for r in read('facts'+year+'.csv')if r['period']=='fy'}
 mp=[]
 for r in read('roster.csv'):
  if r['year']!=year:continue
  c=r['code'];ar=info.get(c,{})
  row=dict(code=c,name=r['name'],year=year,filed=ar.get('filed'),url=ar.get('url'),candidate='',product='',page='',mentions='',evidence='')
  for g,(kw,codes)in families.items():
   if c not in codes.split():continue
   row['candidate']=g
   if not ar:continue
   p=P/(ar['art']+'.txt')
   if not p.exists():continue
   s=p.read_text().split('\f')
   hits=[(i+1,norm(t))for i,txt in enumerate(s)for t in txt.splitlines() if re.search(kw,norm(t)) and re.search('产量|营销|经营|价格|成本|主营|市[场占]|供应|产能|行业|消费|业务|生产|销量|销售|采购',norm(t))and len(norm(t))>18]
   if hits:
    page,t=max(hits,key=lambda z: (int(any(k in z[1] for k in ['销量','主营业务为','主要从事','营业收入'])),int('指' not in z[1]),len(z[1])));row.update(page=page,mentions=len(hits),evidence=t[:95],product=g)
  mp.append(row)
 save('products'+year+'.csv',mp)
if __name__=='__main__':assign(sys.argv[1])
