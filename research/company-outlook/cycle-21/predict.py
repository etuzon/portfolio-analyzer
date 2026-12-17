"""Historical fixed calls only, with no annual or Q1 evaluation labels."""
import sys
sys.path.insert(0,'../cycle-20')
from issue import *
def newcalls():
 us=read('../cycle-20/calls_us.csv')
 models=json.loads(Path('../cycle-20/fits.json').read_text())
 brrows=[r|apply(r,models)for r in brazil('new',[2022])]
 names={r['id']:r['new'] for r in read('roster.csv')}
 b={(r['id'],r['period']):r for r in read('br_new_input.csv')}
 a={(r['cik'],int(r['year']),r['period']):r for r in read('../cycle-16/inputs.csv')}
 extra={r['acc']:r for r in read('../cycle-17/inputs_facts.csv')if r['acc']}
 fix={r['acc']:r for r in read('../cycle-17/printed_sources.csv')}
 peers=defaultdict(dict)
 for r in read('../cycle-19/sector_inputs.csv'):peers[r['target'],int(r['origin'])][r['peer']]=r
 for r in us+brrows:
  c,y=key(r);usa=r['sample']=='US'
  if usa:
   q=a[c,y,'Q3'];f=a[c,y-1,'FY'];e=extra.get(q['acc'],{})
   q=q.copy()
   for t in ['sales','prev_sales']:
    x=fix.get(q['acc'],{}).get(t+'_thousands')
    if x and q[t]:q[t]=str(D(x)*1000)
   q=us_form(q)
   no=number(e.get('ytd_op'));nc,nppe=map(number,[e.get('ytd_cfo'),e.get('ytd_ppe')])
  else:
   q=form(b[c,'q3']);f=b[c,'fy'];no=number(b[c,'nine']['op']);nc=nppe=None
  def num(n):return number(r.get(n))
  def yes(n):return num(n)==1
  r['new']=None if usa else names[c]
  for k,x in q.items():
   if k not in ['net','prev_net','cfo','prev_cfo','ppe','prev_ppe']:r['raw_'+k]=x
  r['m9_op']=no;r['m9_cfo']=nc;r['m9_ppe']=nppe
  r['fy_op']=number(f['op']);r['fy_cfo']=number(f.get('cfo'));r['fy_ppe']=number(f.get('ppe'))
  if num('q3_pp')!=None:assert abs(growth(q,'margin')-num('q3_pp'))<D('1e-12'),(c,y)
  r['gross_pp']=growth(dict(q,op=q['gross'],prev_op=q['prev_gross']),'margin')
  r['op_check']=decline([r['fy_op'],no])
  r['fcf_check']=decline([fcf(form(f)),fcf(dict(cfo=nc,ppe=nppe))])
  r['cross']=max(r['op_check'],r['fcf_check'])if None not in (r['op_check'],r['fcf_check'])else None
  for k in metrics:
   x,z=[num('c_'+k+'_'+p)for p in ('annual','q3')]
   r['c_'+k+'_shared']=None if None in (x,z)else min([x,z],key=abs)if x*z>0 else D(0)
  r['consensus']=flag(r['c_margin_shared'])
  r['c_sales_sector']=num('peer_sales');r['c_margin_sector']=num('peer_pp')
  pp=[]
  for j in r['peer_ids'].split():
   v=us_form(peers[c,y][j])if usa else form(b[j,'q3'])
   pp.append(growth(v,'margin'))
  r['peer_changes']=' '.join(str(x)if x!=None else '?'for x in pp)
  r['peer_min']=r['peer_max']=None
  if num('peer_pp')!=None:
   assert None not in pp and len(pp)>=2 and abs(median(pp)-num('peer_pp'))<D('1e-12')
   r['peer_min']=min(pp);r['peer_max']=max(pp)
  r['split']=r['breadth']=r['pressure']=r['exchange']=r['joint']=r['red']=r['color']=None
  if num('base')!=None:
   base=yes('base');only=base and not yes('isolated')
   if only:assert r['peer_max']!=None
   split=only and r['peer_max']>D('.5000000001')and all(num('nine_'+k)!=None and num('nine_'+k)>=0 for k in ('pp','sales'))and (num('nine_margin')or 0)>0
   wide=only and flag(r['peer_max'])!=1
   add='1' in r['path'][:2]and(num('q3_sales')<0 or (r['gross_pp']or 0)<0)
   joint=r['op_check']==0 and r['consensus']==0
   red=base and (num('q3_margin')<0 or (yes('q3')and yes('nine')))and (num('q3_sales')<0 or (num('peer_sales')or 0)<0)
   r.update(split=int(base and not split),breadth=int(base and not wide),pressure=int(base or add),exchange=int((base and not split)or add),joint=int(base and not joint),red=int(red),color='R'if red else'Y'if base else'G')
  yield r
def follow(color,ev,sales,margin,delta):
 if not color or ev==None or None in (sales,margin,delta):return None,None,None
 escalate=color=='Y'and ev==1 and (sales<0 or margin<0)
 recover=color!='G'and margin>0 and delta>=0 and sales>=0
 return ('R'if escalate else'G'if recover else color),int(escalate),int(recover)
if __name__=='__main__':
 check('protocol.sha256')
 rows=list(newcalls());assert len(rows)==len(set((r['sample'],*key(r)) for r in rows))
 save('predictions.csv',rows)
 print(Counter((r['sample'],r['color']) for r in rows))
