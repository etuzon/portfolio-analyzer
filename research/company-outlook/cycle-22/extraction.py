"""Conservative text-layer extraction from original Chinese statements, retaining line evidence."""
from disclosure import *
from decimal import Decimal as D
from collections import Counter
def norm(s):return re.sub(r'[ \t\u3000\u00a0]','',s).replace('－','-').replace('−','-').replace('，',',')
def amounts(s):
 s=s.replace('－','-').replace('−','-').replace('，',',')
 return [D(x.replace(',','').replace(' ',''))for x in re.findall(r'(?<![.0-9,])[-]? *(?:[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]{2})?|[0-9]+\.[0-9]{2})(?![.0-9,])',s)]
def findblock(lines,needle):
 for i,t in enumerate(lines):
  if needle not in t or len(t)>25:continue
  head=''.join(lines[i:i+22])
  if (('营业总'in head or '营业收入'in head)if needle=='合并利润表' else '销售商品'in head)and '人民币'in head:return i
def statement(r):
 base={k:r.get(k,'')for k in ['code','year','period','art','filed','url','sha256']}
 p=P/(r['art']+'.txt')
 if not p.exists():return base|dict(reason='no_text')
 s=p.read_text().split('\n');a=[norm(x)for x in s];yr=r['year'];q=r['period']=='q3'
 if r['code']not in ''.join(a[:450]) or yr not in ''.join(a[:100]):return base|dict(reason='cover')
 start=findblock(a,'合并利润表');cf=findblock(a,'合并现金流量表')
 if start==None:return base|dict(reason='no_group')
 def section(pos,k):
  h=''.join(a[pos:pos+18])
  unit=re.search('单位[:：]?(人民币)?(万|百万|千)?元',h)
  if not unit or yr not in h:return None
  base[k+'_page']=1+sum(t.count('\f') for t in s[:pos]);base[k+'_line']=pos+1
  base[k+'_unit']=unit[0]
  return {'万':10000,'千':1000,'百万':1000000,None:1}[unit[2]]
 scale=section(start,'pl')
 if not scale:return base|dict(reason='year_or_scale')
 end=next((i for i in range(start+1,min(len(a),start+220))if '母公司利润表'in a[i]or '每股收益'in a[i] or '综合收益总额'in a[i]),min(len(a),start+200))
 def field(start,end,k,regex,n,scale):
  if not scale:return
  for i in range(start,end):
   if not re.match(regex,a[i]):continue
   ns=amounts(s[i]);j=i
   if not ns and i+1<end:ns=amounts(s[i+1]);j+=1
   if len(ns)!=n or re.search(r'(?<![0-9])\d{1,3}(?:,\d{3})+\.\d(?!\d)',s[j]):return
   if re.search('[（(] *[0-9]{1,3},',s[j]):return
   base[k+'_line']=j+1
   for t,x in zip(['','prev_','nine_','nine_prev_'],ns):base[t+k]=x*scale
   return
 for k,v in dict(total='一[、.]营业总',sales='(其中[:：]?营业(?:收)?(?:入)?|一[、.]营业收入)',cost='(其中[:：]?|减[:：])营业成(?:本)?',op='[二三][.、]营业利(?:润)?',net='[四五][.、]净利润').items():
  field(start,end,k,v,4 if q else 2,scale)
 if cf!=None:
  scale2=section(cf,'cf')
  for k,v in dict(receipts='销售商品',cfo='经营活动产生的现金流量净',investment='购建固定资产').items():
   field(cf,min(cf+90,len(a)),k,v,2,scale2)
 reason=''
 if any(base.get(t+'sales')==None for t in ('','prev_')):reason='sales'
 elif any(base.get(t+'sales')!=base[t+'total']for t in ('','prev_','nine_','nine_prev_') if t+'total'in base):reason='finance'
 elif 'op'not in base:reason='op'
 elif q and not re.search('7[-—~至－–－一﹣]9|第三季度|本期金额|本报告期', ''.join(a[start:start+15])):reason='quarter_order'
 if reason in ('sales','finance','quarter_order'):
  for pfx in ['','prev_','nine_','nine_prev_']:
   for k in ['sales','op','net','cost']:base.pop(pfx+k,None)
 return base|dict(reason=reason)
def csrc():
 q=[]
 for y,src,date in [('2015','c1452013/1452013/files/1616066699533_72958.pdf','2015-10-27'),('2019','c1451997/1451997/files/1616066678064_24727.pdf','2019-10-28')]:
  g='';d={}
  p=Path('.work/'+y+'.pdf');h=digest(p)
  for i,line in enumerate(p.with_suffix('.txt').read_text().splitlines()):
   a=re.search(r'(?<!\d)\d{6}(?!\d)',line)
   if not a:continue
   m=re.search(r'\b(\d\d)\b',line[:a.start()])
   if m:g=m[1]
   d[a[0]]=(g,i+1,line.split(a[0])[1].strip())
  for r in read('roster.csv'):
   if r['year']==y:
    sector,n,name=d.get(r['code'],('','',''))
    q.append(dict(code=r['code'],year=y,sector=sector,line=n,name=name,date=date,url='https://www.csrc.gov.cn/csrc/c100103/'+src,sha256=h))
 save('industry.csv',q)
if __name__=='__main__':
 guard('protocol.sha256')
 y=sys.argv[1]
 if y=='2015':csrc()
 elif y=='2019':guard('first.sha256')
 else:raise ValueError
 arr=read('inputs_pdf.csv')if Path('inputs_pdf.csv').exists()else [r|dict(sha256=digest(P/(r['art']+'.pdf')))for r in read('inputs_index.csv') if (P/(r['art']+'.txt')).exists()]
 out=[statement(r)for r in arr if r['year']in [y,str(int(y)-1)]]
 save('facts'+y+'.csv',out)
 print(Counter((r['period'],r['reason'])for r in out));print(Counter((r['period'],k) for r in out for k in ['gross','net','receipts','cost','cfo','investment'] if k in r))
