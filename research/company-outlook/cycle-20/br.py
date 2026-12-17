"""Compact regulator extracts. Only consume dated originals for the indicated block."""
from shared import *
from functools import lru_cache
names={'3.01':('sales','Receita de Venda de Bens e/ou Serviços'),'3.05':('op','Resultado Antes do Resultado Financeiro e dos Tributos'),'3.11':('net','Lucro/Prejuízo Consolidado do Período'),'3.03':('gross','Resultado Bruto')}
bounds={'q1':('01-01','03-31'),'q2':('04-01','06-30'),'q3':('07-01','09-30'),'nine':('01-01','09-30'),'fy':('01-01','12-31')}
@lru_cache(None)
def annual_file(t,y):
 if y<2011:return {},{},{}
 docs={}
 for r in br_csv(t,y):
  if r['VERSAO']!='1':continue
  k=(r['CNPJ_CIA'],r['DT_REFER'])
  assert k not in docs and r['CATEG_DOC']==t.upper(),k
  docs[k]=r
 am=defaultdict(set);flags=defaultdict(set)
 for r in br_csv(t,y,'DRE_con_'):
  tag=r['CD_CONTA']
  if tag not in names:continue
  k=r['CNPJ_CIA'],r['DT_REFER']
  flags[k].add(r['VERSAO'])
  if r['VERSAO']!='1' or k not in docs or docs[k]['CD_CVM']!=r['CD_CVM']:continue
  if r['MOEDA']!='REAL' or r['ESCALA_MOEDA']!='MIL' or r['ST_CONTA_FIXA']!='S' or r['DS_CONTA']!=names[tag][1]:continue
  kk=k+(r['DT_INI_EXERC'],r['DT_FIM_EXERC'],r['ORDEM_EXERC'],names[tag][0])
  am[kk].add(number(r['VL_CONTA']))
 return docs,am,flags
def get(c,code,y,p):
 a,b=bounds[p];t='dfp' if p=='fy' else 'itr'
 docs,am,flags=annual_file(t,y)
 dt=f'{y}-{b}'
 k=c,dt
 d=docs.get(k,{})
 day=d.get('DT_RECEB','')
 problem=('no_v1' if not d else 'identity' if d['CD_CVM']!=code else 'time' if not dt<day<=(f'{y+1}-06-30' if p=='fy' else f'{y}-12-12') else 'revised' if flags[k] and '1'not in flags[k]else 'no_consolidated' if not flags[k] else '')
 out=dict(id=c,year=y,period=p,code=code,version=' '.join(sorted(flags[k])),doc=d.get('ID_DOC'),filed=day,url=docurl(d['ID_DOC']) if d else '',problem=problem)
 for prefix,offset in [('',0),('prev_',1)]:
  j=y-offset
  for met,_ in names.values():
   z=am.get(k+(f'{j}-{a}',f'{j}-{b}','PENÚLTIMO' if offset else 'ÚLTIMO',met),set())
   val=next(iter(z)) if len(z)==1 and not problem else None
   out[prefix+met]=val
 if not problem and growth(form(out),'margin') is None:out['problem']='basis'
 return out
def extract(ys,kind):
 book={}
 for r in read('roster.csv'):
  c,y=key(r)
  if y not in ys:continue
  req=[(y,p) for p in ('q1','q2','q3','nine')]+[(y-1,'nine'),(y-1,'fy'),(y-2,'fy')] if kind=='input' else [(y+1,'fy')] if kind=='train' else [(y+1,p) for p in ('q1','q2','q3','fy')]+[(y,'fy')]+([(y+2,'fy')] if y<=2019 else [])
  for j,p in req:
   if j<2011: continue
   k=c,j,p
   if k in book:assert book[k]['code']==r['code'];continue
   book[k]=get(c,r['code'],j,p)
 return list(book.values())
if __name__=='__main__':
 import sys
 check('protocol.sha256')
 phase=sys.argv[1]
 for line in Path('acquisition.txt').read_text().splitlines():
  name,h,_,_=line.split()
  assert hashlib.sha256((Path('.work')/name).read_bytes()).hexdigest()==h
 if phase=='train':
  save('br_train_input.csv',extract(dev,'input'))
  save('br_train_target.csv',extract(dev,'train'))
 if phase in ['first','second']:
  if phase=='second':check('first.sha256')
  save('br_'+phase+'_input.csv',extract([2017,2018] if phase=='first'else[2019,2020],'input'))
 if phase=='target':
  check('freeze.sha256')
  save('br_target.csv',extract(test,'out'))
