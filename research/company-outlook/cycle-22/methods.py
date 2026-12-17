from disclosure import *
sys.path.insert(0,'../cycle-21')
from predict import *
import itertools
def first_us(p):
 with open('../cycle-21/'+p+'.csv',newline='')as f:r=list(itertools.islice(csv.DictReader(f),781))
 assert len(r)==781 and {i['sample'] for i in r}=={'US'}
 return r
def us_map():
 # Only historical target peers at the same decision, grouped for diagnostic comparison.
 groups=dict(shale='7332 1070412 895126',frac='1680247 1688476 1694028 1881487',aggregates='916076 1396009 1955520',powertrain='908255 1411207 1735707 1062231 1968915',solar='1274494 1463101 1831651',localtv='39899 43196 832428 912752 1142417',radio='1058623 1099160 1784254',gaspipe='76063 99250 110019',regulated='66756 104918 107833 755001 96271',casino='789570 911147 921738 1590895 1747079 891482',hospitals='352915 860730 1108109',payments='1123360 1136893 1720592 1794669 1559865 935036',trial='1478242 1610950 1613859',games='718877 1439404 1828016 1886894',digitalads='1454938 1828791 1595974 1842718')
 return {c.zfill(10):g for g,v in groups.items()for c in v.split()}
def enrich(rs):
 for r in rs:
  v=lambda k:number(r.get(k))
  r['product_ids']=''
  pool1=[];seen=set()
  def sig(a):return tuple(number(a.get('raw_'+k))for k in ['sales','op','prev_sales','prev_op'])
  seen.add(sig(r))
  if r['product']:
   for a in rs:
    if a['year']==r['year']and a['product']==r['product']and a['id']!=r['id'] and number(a['q3_pp'])!=None and sig(a) not in seen:
     pool1.append(a);seen.add(sig(a))
  r['product_ids']=' '.join(x['id'] for x in pool1)
  for k in metrics:
   data=[number(x['c_'+k+'_q3'])for x in pool1]
   r['c_'+k+'_product']=avg(data)if len(data)>=2 else None
  r['product_signal']=flag(r['c_margin_product'])
  available=v('peer')!=None and r['product_signal']!=None
  r['both_peers']=int(available)
  for key_,x,y in [('gp_down',v('raw_gross'),v('raw_prev_gross')),('receipts_down',v('receipts'),v('prev_receipts'))]:
   r[key_]=int(x<y)if None not in [x,y] else None
  r.update(product_rule=None,earned=None,collected=None,priority=None,light=None,no_q2=None)
  if v('base')==None:continue
  earlier='1'in r['path'][:2]
  add=earlier and (v('q3_sales')<0 or (v('gross_pp')or 0)<0)
  assert int(bool(v('base') or add))==v('pressure')
  r['product_rule']=int(bool(v('isolated') or add or r['product_signal']))if available else int(v('pressure'))
  for method,check_ in [('earned','gp_down'),('collected','receipts_down')]:
   if method=='collected' and r['sample']=='US':continue
   r[method]=int(bool(v('base')or earlier and r[check_])) if r[check_]!=None else int(v('pressure'))
  r['no_q2']=int(bool(v('base')or (r['path'][0]=='1' and add)))
  if None not in [r['gp_down'],r['receipts_down']]:
   r['priority']=int(bool(v('pressure') and (v('q3_margin')<0 or v('q3')==1) and r['gp_down'] and r['receipts_down']))
  r['light']='R'if r['priority'] else'Y'if v('pressure')else'G'
 return rs
if __name__=='__main__':
 guard('protocol.sha256')
 us=first_us('predictions');m=us_map()
 for r in us:r['product']=m.get(r['id'],'')
 save('us_calls.csv',enrich(us))
