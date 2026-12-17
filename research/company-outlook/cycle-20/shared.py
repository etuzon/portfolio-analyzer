"""Research files only. No app imports. Run inside cycle-20/."""
import csv, io, json, hashlib, datetime, zipfile, os
from pathlib import Path
from collections import Counter, defaultdict
from statistics import median,mean
from decimal import Decimal as D
from datetime import date
def read(name):
 with open(name,newline='',encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def save(name,rows):
 rows=list(rows)
 assert rows,name
 with open(name,'w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n')
  w.writeheader();w.writerows(rows)
def check(filename):
 for line in Path(filename).read_text().splitlines():
  h,n=line.split('  ',1)
  assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
dev=range(2012,2016)
test=range(2017,2021)
def br_csv(t,y,table=''):
 fn=f'{t}_cia_aberta_{y}'
 path='.work/'+('stock.zip' if t=='itr' else fn+'.zip')
 with zipfile.ZipFile(path) as z:
  member=(fn+'/' if t=='itr' else '')+f'{t}_cia_aberta_{table}{y}.csv'
  with z.open(member) as f:
   yield from csv.DictReader(io.TextIOWrapper(f,encoding='latin1',newline=''),delimiter=';')
def docurl(n):
 return 'https://www.rad.cvm.gov.br/ENETCONSULTA/frmDownloadDocumento.aspx?CodigoInstituicao=1&NumeroSequencialDocumento='+n
def key(r): return r['id'],int(r['year'])
def fold(c):return int(hashlib.sha256(c.encode()).hexdigest(),16)%3
def number(x):
 return D(x) if x not in [None,'','conflict']and D(x).is_finite()else None
def dday(a,b):return (date.fromisoformat(a)-date.fromisoformat(b)).days if a and b else None
def flag(x):return int(x<D('-.5000000001'))if x is not None else None
def avg(x):return median(x) if x and None not in x else None
def form(r,k=''):
 return {n:number(r.get(p+k+j)) for p,s in [('',''),('prev_','prev_')] for j in ('sales','op','net','gross','cfo','ppe') for n in (s+j,)}
def growth(r,k):
 a,b=r['sales'],r['prev_sales']
 if not (a and b and min(a,b)>0):return
 if k=='sales':return 100*(a-b)/b
 t='op'if k in ('profit','margin')else 'net'
 x,y=r[t],r['prev_'+t]
 if None in (x,y):return
 return 100*((x*b-y*a)/(a*b)if k.endswith('margin')else(x-y)/b)
def outcome(r):
 d=growth(r,'margin');a=flag(d)
 if d is not None:assert a==(200*(r['op']*r['prev_sales']-r['prev_op']*r['sales'])< -r['sales']*r['prev_sales'])
 return dict(actual=a,severe=int(a and r['prev_op']>0>r['op']) if a!=None else None,delta=d)
mnames='base safe isolated durable repeat demand memory rescue logit tree industry v6 v7 early stream wrate q3 nine annual peer always never'.split()
metrics='sales margin netmargin profit net'.split()
