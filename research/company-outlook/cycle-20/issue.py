"""Apply frozen methods to disclosed US inputs and historical CVM filings. No evaluation labels."""
from shared import *
from learners import models,apply
import sys
extra='arload absorption overhead gross remaining debtgap creditgap'.split()
methods=mnames+['central','market','prior']+extra
def binary(x):return None if x in ('',None) else int(x)
def us_form(r,k=''):
 z=form(r,k)
 if not set(r.get(k+'tags','').split())&set(r.get('prev_'+k+'tags','').split()):
  z['sales']=z['prev_sales']=None
 return z
def signature(x):return tuple(x[k]for k in ('sales','op','prev_sales','prev_op'))
def br_early(arr):
 a,b,n,l=arr
 if any(None in signature(r) for r in arr):return
 if signature(a)[2:]!=signature(b)[:2] or signature(n)[2:]!=signature(l)[:2]:return
 if min(a['sales']-l['sales'],b['sales']-l['prev_sales'],n['sales'],l['sales'],l['prev_sales'])<=0:return
 z={}
 for k in ['sales','op']:
  z[k]=a[k]-l[k]+n[k]
  z['prev_'+k]=b[k]-l['prev_'+k]+l[k]
 return flag(growth(z,'margin'))
def decline(values):return int(min(values)<=0) if None not in values else None
def fcf(v):
 if v['cfo']!=None and v['ppe']!=None and v['ppe']>=0:return v['cfo']-v['ppe']
def compute(row,book,peer,controls):
 named=['q1','q2','q3','nine','annual']
 v={k:r[1]for k,r in book.items()}
 for k in named:
  doc,amt=book[k]
  row[k+'_date']=doc.get('filed','')
  row[k+'_url']=doc.get('url','')
  row[k+'_pp']=growth(amt,'margin')
  row[k+'_sales']=growth(amt,'sales')
  row[k+'_margin']=100*amt['op']/amt['sales'] if amt['sales']and amt['sales']>0 and amt['op']!=None else None
  if doc.get('filed'):assert doc['filed']<=row['decision'] or doc.get('problem')
 for k in metrics:
  for p in named:row['c_'+k+'_'+p]=growth(v[p],k)
  row['c_'+k+'_median']=avg([row['c_'+k+'_'+p] for p in named[:3]])
  row['c_'+k+'_flat']=0
 for met,get,checks in [('op',lambda z:z['op'],named[:3]),('fcf',fcf,['nine'])]:
  a=[get(v['annual']),get(v['previous'])]
  for k,vals in [('last',a[:1]),('both',a),('persistent',a+[get(v[p])for p in checks])]:
   row[met+'_'+k]=decline(vals)
 row['peer_n']=len(peer)
 row['peer_ids']=' '.join(c for c,doc,x in peer)
 row['peer_pp']=avg([growth(x,'margin')for c,doc,x in peer]) if len(peer)>=2 else None
 row['peer_sales']=avg([growth(x,'sales')for c,doc,x in peer]) if row['peer_pp']!=None else None
 row['peer_date']=max((doc['filed']for c,doc,x in peer),default='') if row['peer_pp']!=None else ''
 z={k:None for k in methods}
 z.update(always=1,never=0,peer=flag(row['peer_pp']),central=flag(row['c_margin_median']))
 for k in named[2:]:z[k]=flag(row[k+'_pp'])
 if not controls:
  z['early']=br_early([v[k]for k in ['annual','previous','nine','oldnine']])
 else:
  assert z['peer']==binary(controls['sectorcall']),row['id']
  for k in ['v6','v7','early','stream','wrate',*extra]:
   z[k]=binary(controls[k])
  for k,sub in [('q3','q3own'),('annual','annual'),('nine','nineown')]:
   if controls[sub]:assert z[k]==int(controls[sub]),(row['id'],row['year'],k,z[k],controls[sub])
   z[k]=binary(controls[sub])
  for k in ['op_last','op_both','fcf_last','fcf_both']:
   assert row[k]==binary(controls[k]),(row['id'],k)
 q=[flag(row[p+'_pp'])for p in named[:3]]
 row['path']=''.join('?'if a==None else str(a)for a in q)
 z['repeat']=int(sum(q)>=2) if None not in q else None
 def evidence(p):
  a,b,c=(row[p+'_'+s] for s in ('pp','sales','margin'))
  return None not in (a,b,c) and a>=0 and b>=0 and c>0
 row['proof']=int(all(evidence(p) for p in named[:3]))
 row['complete']=int(None not in q)
 primary=z['v6'] if controls else z['annual']
 if z['q3']!=None:
  z['market']=int(z['q3'] or z['peer']==1)
  if primary!=None:
   z['isolated']=z['prior']=max(primary,z['q3'])
   z['base']=max(primary,z['market'])
   z['safe']=int(z['base'] and not row['proof'])
   z['durable']=int(z['base']and not all(evidence(p)for p in ('q2','q3')))
   z['demand']=int(z['prior']or (z['peer']==1 and row['peer_sales']<0))
   z['memory']=int(z['base']or 1 in q[:2])
   z['rescue']=int(z['safe']or(1 in q[:2]and row['q3_margin']<=D('.5')))
 return row|z
def brazil(section,ys):
 book={(*key(r),r['period']):r for r in read('br_'+section+'_input.csv')}
 rs=[r for r in read('roster.csv')if int(r['year'])in ys]
 groups=defaultdict(list)
 for r in rs:
  c,y=key(r);doc=book[c,y,'q3']
  assert r['q3_id']==doc['doc'] and r['q3_date']==doc['filed']
  a=form(doc)
  if growth(a,'margin')!=None:groups[y,r['sector']].append((c,doc,a))
 for r in rs:
  c,y=key(r)
  row=dict(sample='BR',id=c,year=y,name=r['name'],sector=r['sector'],group=r['sector'],block=r['block'],fold=int(r['fold']),decision=f'{y}-12-12')
  b={}
  for k,offset,p in [(n,0,n) for n in ('q1','q2','q3','nine')]+[('annual',1,'fy'),('previous',2,'fy'),('oldnine',1,'nine')]:
   doc=book.get((c,y-offset,p),{})
   b[k]=doc,form(doc)
  seen={signature(b['q3'][1])};peers=[]
  for j,doc,a in groups[y,r['sector']]:
   if j==c or signature(a) in seen:continue
   seen.add(signature(a));peers.append((j,doc,a))
  yield compute(row,b,peers,{})
def us():
 pred=read('../cycle-19/predictions.csv')
 p=defaultdict(list)
 for r in read('../cycle-19/sector_inputs.csv'):p[r['target'],int(r['origin'])].append((r['peer'],r,us_form(r)))
 controls={(r['cik'],int(r['year'])):r for r in read('../cycle-17/predictions.csv') if r['horizon']=='future'}
 fix={r['acc']:r for r in read('../cycle-17/printed_sources.csv')}
 jun={(r['cik'],int(r['year'])):r for r in read('us_june_input.csv')}
 adds={r['acc']:r for r in read('../cycle-17/inputs_facts.csv')if r['acc']}
 b={};rows=[]
 for r in read('../cycle-16/inputs.csv'):
  c,y=r['cik'],int(r['year'])
  if r['acc']in fix:
   for k in ('sales','prev_sales','ytd_sales','prev_ytd_sales'):
    val=fix[r['acc']][k+'_thousands']
    if val and number(r[k])!=None:r[k]=str(D(val)*1000)
  b[c,y,r['period']]=r|adds.get(r['acc'],{})
 parent={}
 def root(k):
  parent.setdefault(k,k)
  while parent[k]!=k:k=parent[k]
  return k
 for r in pred:
  for c in sorted([r['cik'],*r['members'].split()]):parent[root(c)]=root(r['cik'])
 for r in pred:
  if r['horizon']!='future':continue
  c,y=r['cik'],int(r['year']);sic=int(r['sector'])
  block='I' if 4000<=sic<5000 else 'M' if sic<4000 and sic//100 not in [20,21,23,27]and sic//10!=283 else 'C'
  row=dict(sample='US',id=c,year=y,name=r['name'],sector=r['sector'],group=root(c),block=block,fold=-1,decision=r['decision'])
  q=b[c,y,'Q3'];w={}
  assert q['acc']==r['q_acc']
  for k,d in [('q1',b[c,y,'Q1']),('q2',jun[c,y]),('q3',q),('nine',q),('annual',b[c,y-1,'FY']),('previous',b[c,y-2,'FY'])]:
   z=us_form(d,'ytd_' if k=='nine'else '')
   if k=='q2' and c in {'0000099250','0000110019'}:z['sales']=z['prev_sales']=None
   w[k]=d,z
  peers=p[c,y]
  assert [e[0]for e in peers]==r['members'].split()
  if len(set([q['acc']]+[e[1]['acc']for e in peers]))!=len(peers)+1:peers=[]
  out=compute(row,w,peers,r|{k:controls[c,y][k]for k in ('op_last','op_both','fcf_last','fcf_both')})
  rows.append(out)
 return rows
def train():
 train=list(brazil('train',dev))
 target={key(r):r for r in read('br_train_target.csv')}
 for r in train:
  c,y=key(r);d=target[c,y+1]
  r.update(outcome(form(d)))
  if r['actual']!=None:assert d['filed']<='2017-06-30'
 save('training.csv',train)
 m=models(train)
 Path('fits.json').write_text(json.dumps(m,indent=2)+'\n')
 print({k:(v['rows'],v['issuers'])for k,v in m.items()})
 return m
if __name__=='__main__':
 check('protocol.sha256');check('history.sha256')
 if sys.argv[1]=='first':
  m=train()
  for k,data in [('us',us()),('first',list(brazil('first',[2017,2018])))]:
   save('calls_'+k+'.csv',[r|apply(r,m)for r in data])
 else:
  check('first.sha256')
  m=json.loads(Path('fits.json').read_text())
  save('calls_second.csv',[r|apply(r,m)for r in brazil('second',[2019,2020])])
  save('predictions.csv',[r for k in ('us','first','second')for r in read('calls_'+k+'.csv')])
