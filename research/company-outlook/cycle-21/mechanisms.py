"""Retrospective economic checks. No new decisions, thresholds or probabilities."""
from predict import *
import itertools
from decimal import localcontext
def run():
 with localcontext()as ctx:
  ctx.prec=90
  analyze()
def analyze():
 rows=[r for r in read('ledger.csv')if r['sample']=='US']
 pool={key(r):r for r in rows};error=read('errors.csv');links=defaultdict(list)
 for r in read('rivals.csv'):links[key(r)].append(pool[r['other'],int(r['year'])])
 keys='q1_pp q2_pp q3_pp nine_pp annual_pp q3_margin q3_sales gross_pp peer_pp peer_sales'.split()
 derived=['cash_margin','ppe_margin','after_margin']
 amendments={r['acc']:number(r['ytd_sales_thousands'])for r in read('../cycle-17/printed_sources.csv')if r['ytd_sales_thousands']}
 revenue={}
 for r in read('../cycle-16/inputs.csv'):
  if r['period']!='Q3':continue
  sales=number(r['ytd_sales'])
  if r['acc']in amendments and sales!=None:sales=amendments[r['acc']]*1000
  if not set(r['ytd_tags'].split())&set(r['prev_ytd_tags'].split()):continue
  revenue[r['cik'],int(r['year'])]=sales
 def value(r,f):
  get=lambda k:number(r[k])
  if f not in derived:return get(f)
  den=revenue.get(key(r))
  if den==None or den<=0:return
  if get('nine_margin')!=None and get('m9_op')!=None:assert abs(100*get('m9_op')/den-get('nine_margin'))<D('1e-12')
  cash,capex=get('m9_cfo'),get('m9_ppe')
  v=cash if f=='cash_margin'else capex if f=='ppe_margin'else None if None in(cash,capex)else cash-capex
  if v!=None:return 100*v/den
 # Each focal error gets at most one difference per measure. Reused issuer
 # observations and multiple focal firms in each cell limit inference.
 out=[];agg=[]
 for f in keys+derived:
  for status in ('fp','miss_severe'):
   a=[r for r in error if r['status']==status]
   gaps=[]
   for r in a:
    x=value(r,f);other=[(i['id'],value(i,f))for i in links[key(r)]]
    seen=[v for k,v in other if v!=None];y=median(seen)if seen else None
    d=x-y if None not in(x,y)else None
    if d!=None:gaps.append(d)
    out.append(dict(id=r['id'],year=r['year'],status=status,name=r['name'],measure=f,original=x,other_median=y,gap=d,other_count=len(seen),ids=' '.join(k for k,v in other if v!=None)))
   agg.append(dict(measure=f,status=status,total=len(a),matched=len(gaps),higher=sum(x>0 for x in gaps),lower=sum(x<0 for x in gaps),tied=gaps.count(0),median_gap=median(gaps)if gaps else None))
 save('economic_pairs.csv',out);save('economic_counts.csv',agg)
 # Leave one year, group, sector or company out. Summarize without using
 # any omission as a replacement sample or rule.
 opts=read('omit.csv');out=[]
 for key0,sub in itertools.groupby(sorted(opts,key=lambda r:(r['sample'],r['method'],r['axis'])),lambda r:(r['sample'],r['method'],r['axis'])):
  a=list(sub);d=[number(r['delta'])for r in a];out.append(dict(zip(['sample','method','axis'],key0))|dict(n=len(a),low=min(d),high=max(d),losses=sum(int(r['lost'])>int(r['gained'])for r in a),severe_loss=sum(int(r['severe_lost'])>0 for r in a),not_fewer=sum(int(r['added'])>=int(r['removed'])for r in a)))
 save('omission_ranges.csv',out)
if __name__=='__main__':run()
