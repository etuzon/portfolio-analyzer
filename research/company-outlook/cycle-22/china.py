"""International transfer from the locked calendar-year study. No target access."""
from methods import *
def calls(y):
 guard('protocol.sha256')
 if y=='2019':guard('first.sha256')
 f={(r['code'],r['period']):r for r in read('facts'+y+'.csv')}
 prod={r['code']:r['product']for r in read('products'+y+'.csv')}
 classes={r['code']:r['sector'] for r in read('industry.csv') if r['year']==y}
 frame=[r for r in read('roster.csv')if r['year']==y]
 models=json.loads(Path('../cycle-20/fits.json').read_text())
 rs=[];books={}
 for r in frame:
  c=r['code']
  book={}
  for period,src,pfx in [('annual','fy',''),('q1','q1',''),('q2','h1',''),('q3','q3',''),('nine','q3','nine_')]:
   doc=f.get((c,src),{})
   a={prefix+k:number(doc.get(pfx+prefix+k))for k in ['sales','net','op','cost','cfo','ppe']for prefix in ('','prev_')}
   if period=='q2':
    prev=book['q1'][1]
    a={k:v-prev[k]if None not in (v,prev[k])else None for k,v in a.items()}
   for t in ('','prev_'):
    s,z=a[t+'sales'],a[t+'cost']
    a[t+'gross']=s-z if None not in (s,z) else None
   book[period]=doc,a
  book['oldnine']=book['previous']=({},form({}))
  books[c]=book
 for r in frame:
  c=r['code'];b=books[c];q=b['q3'][1];seen={signature(q)};peers=[]
  for j,z in books.items():
   doc,x=z['q3']
   if j==c or not classes[c] or classes[c]!=classes[j]or signature(x)in seen or growth(x,'margin')==None:continue
   seen.add(signature(x));peers.append((j,doc,x))
  block='C'if r['sector']in['1','7','9']else'I'if r['sector']=='10'else'M'
  a=compute(dict(sample='CN',id=c,year=y,name=r['name'],sector=classes[c],group=classes[c]or c,block=block,fold=-1,decision=y+'-12-12',product=prod[c]),b,peers,{})
  if y=='2019':a.update(apply(a,models))
  a.update({'raw_'+k:v for k,v in q.items()})
  a['gross_pp']=growth(dict(q,op=q['gross'],prev_op=q['prev_gross']),'margin')
  a['m9_op']=b['nine'][1]['op'];a['fy_op']=b['annual'][1]['op']
  a['op_check']=decline([a['fy_op'],a['m9_op']])
  a['receipts']=b['q3'][0].get('receipts');a['prev_receipts']=b['q3'][0].get('prev_receipts')
  a['fcf_check']=a['cross']=None
  for k in metrics:
   x,z=[a['c_'+k+'_'+p]for p in ('annual','q3')]
   a['c_'+k+'_shared']=None if None in (x,z)else min([x,z],key=abs) if x*z>0 else D(0)
  a.update(consensus=flag(a['c_margin_shared']),c_sales_sector=a['peer_sales'],c_margin_sector=a['peer_pp'])
  pp=[growth(x,'margin')for j,doc,x in peers]
  a['peer_changes']=' '.join(map(str,pp))
  a['peer_max']=max(pp)if len(pp)>=2 else None
  a['peer_min']=min(pp)if len(pp)>=2 else None
  for k in ['split','breadth','pressure','exchange','joint','red','color']:a[k]=None
  if a['base']!=None:
   base=bool(a['base']);only=base and not a['isolated']
   split=only and a['peer_max']>D('.5000000001')and all(a['nine_'+k]!=None and a['nine_'+k]>=0 for k in ('pp','sales'))and (a['nine_margin']or 0)>0
   wide=only and flag(a['peer_max'])!=1
   add='1'in a['path'][:2]and (a['q3_sales']<0 or(a['gross_pp']or 0)<0)
   red=base and (a['q3_margin']<0 or a['q3']and a['nine']==1)and (a['q3_sales']<0 or (a['peer_sales']or 0)<0)
   a.update(split=int(base and not split),breadth=int(base and not wide),pressure=int(base or add),exchange=int((base and not split)or add),joint=int(base and not(a['op_check']==0 and a['consensus']==0)),red=int(red),color='R'if red else 'Y'if base else'G')
  rs.append(a)
 return enrich(rs)
if __name__=='__main__':
 y=sys.argv[1];rs=calls(y)
 save('calls'+y+'.csv',rs)
 for k in ['base','pressure','product_signal','priority','op_check','earned','collected']:print(k,Counter(i[k]for i in rs))
