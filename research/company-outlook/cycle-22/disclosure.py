"""Read-only disclosure research. Only files for requested dates are retained."""
from pathlib import Path
import hashlib,datetime,re,json,subprocess,csv,math,sys,time,concurrent.futures,collections
from urllib.parse import urlencode
from functools import partial
P=Path('.work/cn')
P.mkdir(parents=True,exist_ok=True)
def read(f):
 with open(f,encoding='utf-8-sig',newline='')as a:return list(csv.DictReader(a))
def save(f,rows):
 rows=list(rows)
 with open(f,'w',newline='')as a:
  w=csv.DictWriter(a,list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def digest(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def guard(f):
 for row in Path(f).read_text().splitlines():
  h,p=row.split('  ',1)
  assert h==digest(p),p
def utc(p):return datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.UTC).isoformat()
def fetch(url,p,kind):
 if p.exists():return p
 for j in range(3):
  tmp=p.with_suffix('.part')
  c=subprocess.run(['curl','-fsSL','--max-time','55',url,'-o',str(tmp)],capture_output=True)
  if not c.returncode:
   try:
    if kind=='pdf':assert tmp.read_bytes()[:4]==b'%PDF'
    else:json.loads(tmp.read_bytes())['data']['list']
    tmp.rename(p);return p
   except Exception:pass
  time.sleep(j+1)
def pool(fn,items,n=6):
 with concurrent.futures.ThreadPoolExecutor(n)as w:return list(w.map(fn,items))
def notices(year,period,codes=None):
 a,b={'q3':('10-01','12-12'),'fy':('01-01','06-30'),'q1':('04-01','06-30'),'h1':('07-01','12-12')}[period]
 yr=year+int(period=='fy')
 def page(i):
  params=dict(sr=-1,page_size=100,page_index=i,ann_type='A',begin_time=f'{yr}-{a}',end_time=f'{yr}-{b}',f_node=1,s_node=1)
  if codes:params['stock_list']=','.join(codes)
  url='https://np-anotice-stock.eastmoney.com/api/security/ann?'+urlencode(params,safe=',')
  path=P/(hashlib.sha256(url.encode()).hexdigest()+'.json')
  if not fetch(url,path,'json'):raise RuntimeError(url)
  d=json.loads(path.read_bytes())['data']
  return dict(url=url,sha256=digest(path),utc=utc(path),n=len(d['list']),population=d['total_hits']),d['list']
 meta,li=page(1);metas=[meta]
 more=pool(page,range(2,math.ceil(meta['population']/100)+1)) if not codes else [page(i)for i in range(2,math.ceil(meta['population']/100)+1)]
 for m,l in more:metas.append(m);li.extend(l)
 assert len(li)==meta['population'],(len(li),meta)
 rows=[]
 for k in li:
  title=k['title'];art=k['art_code']
  if len(k['codes'])!=1:continue
  code=k['codes'][0]['stock_code']
  if not code.startswith(('600','601')):continue
  if codes and code not in codes:continue
  names={'fy':'年度报告全文','q3':'三季度报告全文','q1':'一季度报告全文','h1':'半年度报告全文'}
  if not any(c['column_name']==names[period]for c in k['columns']):continue
  if str(year)not in title or re.search('取消|英文|修订|更新|更正|摘要|补充|修改|修正|勘误|调整',title):continue
  n=re.split(str(year),title)[0].strip(' :：')
  n=re.sub('^'+code+'[:： ]*','',n)
  rows.append(dict(code=code,year=year,period=period,name=n,title=title,art=art,filed=k['notice_date'][:10],time=k['eiTime'],url='https://pdf.dfcfw.com/pdf/H2_'+art+'_1.pdf'))
 return metas,list({r['code']:r for r in sorted(rows,key=lambda r:(r['filed'],r['time'],r['art']),reverse=True)}.values())
def roster():
 guard('universe.sha256')
 families='酒|啤|饮料|茅台 钢|铝|铜|锌|钼|黄金 煤|矿业|石油 水泥|玻璃|建材 汽车|客车|轮胎|动力|重汽 化工|化学|化纤|橡胶|塑料 药|医药|制药 电子|科技|半导体|电路 百货|商城|商场|超市|商业 电力|发电|水电|能源'.split()
 allrows=[];sources=[]
 for year in (2015,2019):
  ms,rs=notices(year,'q3');sources+=ms
  count=collections.Counter()
  for r in rs:r['hash']=hashlib.sha256(f"22-{year}-{r['code']}".encode()).hexdigest()
  for r in sorted(rs,key=lambda x:x['hash']):
   g=next((i for i,f in enumerate(families,1)if re.search(f,r['name'])),None)
   if r['code']=='600519':g=None
   if g:count[g]+=1
   allrows.append(r|dict(sector=g,rank=count[g]if g else None,keep=int(bool(g and count[g]<=10))))
  print(year,len(rs),count,flush=True)
 save('screen.csv',allrows);save('roster.csv',[r for r in allrows if r['keep']]);save('roster_sources.csv',sources)
def docs(what):
 guard('universe.sha256' if what=='inputs'else 'freeze.sha256')
 rs=read('roster.csv')
 out=[];sources=[]
 for y in ('2015','2019'):
  codes=sorted({r['code']for r in rs if r['year']==y})
  if what=='inputs':out.extend({k:v for k,v in r.items()if k not in ['hash','rank','sector','keep']}for r in rs if r['year']==y)
  periods=[(-1,'fy'),(0,'q1'),(0,'h1')]if what=='inputs'else[(1,'fy'),(2,'fy'),(1,'q1')]
  def group(t):return notices(int(y)+t[0],t[1],codes[t[2]:t[2]+15])
  for ms,rows in pool(group,[(j,p,i) for j,p in periods for i in range(0,len(codes),15)],4):
   out+=rows;sources+=ms
 save(what+'_index.csv',out);save(what+'_sources.csv',sources)
def document(r):
 p=P/(r['art']+'.pdf');txt=p.with_suffix('.txt')
 if not fetch(r['url'],p,'pdf'):return r|dict(problem='unavailable')
 if not txt.exists():subprocess.run(['pdftotext','-layout',str(p),str(txt)],capture_output=True,timeout=75)
 return r|dict(sha256=digest(p),utc=utc(p),bytes=p.stat().st_size,textsha=digest(txt)if txt.exists()else '')
def extract(what):
 if what!='inputs':guard('freeze.sha256')
 rows=read(what+'_index.csv')
 assert len({r['art'] for r in rows})==len(rows)
 save(what+'_pdf.csv',pool(document,rows,6))
if __name__=='__main__':
 if sys.argv[1]=='roster':roster()
 else:docs(sys.argv[1]);extract(sys.argv[1])
