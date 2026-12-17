"""Read the tagged issuer PDFs' text layers by code/year/type and page, or keyword."""
import re,csv,sys,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent.parent
q={(r['code'],r['year'],r['period']):r for p in ['inputs_pdf.csv','targets_index.csv'] for r in csv.DictReader((D/p).open())}
def doc(c,y,p):
 r=q[c,y,p]
 return r,(D/'.work/cn'/(r['art']+'.txt'))
def show(key,query):
 c,y,p=key.split('.')
 if (c,y,p)not in q:return
 r,f=doc(c,y,p)
 print(r['code'],r['name'],r['filed'],r['url'])
 if not f.exists():print('pending');return
 for i,t in enumerate(f.read_text().split('\f'),1):
  if query.startswith('#'):
   if str(i)in query[1:].split(','):print(i,t)
  else:
   for line in t.splitlines():
    if re.search(query,re.sub(r'\s','',line)):print(i,line.strip()[:170])
if __name__=='__main__':
 for k in sys.argv[1].split(','):show(k,sys.argv[2])
