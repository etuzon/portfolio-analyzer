"""After the frozen test. Bound missing grades by reading all three omitted Brazilian switches directly."""
from cvm_focus import *
import re
def record(d,file):
 fn,z,h=parse(file.read_bytes())
 doc=ET.fromstring(z.read('Documento.xml'))
 def v(field):return doc.findtext('.//'+field)
 assert v('NumeroVersaoLiteral')=='1'and v('CodigoMoeda')=='1'and v('CodigoEscalaMoeda')=='2'
 ds=v('DataReferenciaDocumento')[:10]
 year=int(ds[:4])
 assert fn.startswith(v('CodigoCvm')+ds.replace('-',''))
 periods={i.findtext('NumeroIdentificacaoPeriodo'):(i.findtext('DataInicioPeriodo')[:10],i.findtext('DataFimPeriodo')[:10])for i in ET.fromstring(z.read('PeriodoDemonstracaoFinanceira.xml'))}
 out=[]
 for x in z.read('InformacaoFinanceiraDemonstracaoFinanceira.xml').split(b'\n  <InformacaoFinanceiraDemonstracaoFinanceira>')[1:]:
  if not any(b'<NumeroConta>'+k+b'</NumeroConta>'in x for k in (b'3.01',b'3.05',b'3.11',b'3.03',b'3.04.06')):continue
  t=ET.fromstring(b'<InformacaoFinanceiraDemonstracaoFinanceira xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'+x)
  if t.findtext('PlanoConta/VersaoPlanoConta/CodigoTipoInformacaoFinanceira')!='2':continue
  for q in t.find('ColunasInformacaoFinanceiraDemonstracaoFinanceira'):
   period=q.findtext('PeriodoDemonstracaoFinanceira/NumeroIdentificacaoPeriodo')
   a,b=periods[period]
   out.append(dict(document=d,url=docurl(d),inner=fn,sha256=h,reference=ds,cvm=v('CodigoCvm'),cnpj=v('NumeroCnpjCompanhiaAberta'),code=t.findtext('PlanoConta/NumeroConta'),period_id=period,start=a,end=b,amount=q.findtext('ValorConta')))
 return out
def run():
 rows=[];control=[]
 for d in ['102294','89586','93831','81563','102586','100096']:
  f=root/(d+'.packet')
  items=record(d,f)
  assert items,d
  rows+=items
  if not items[0]['inner'].endswith('.dfp'):continue
  x=next(r for r in read('withdrawals.csv')if r['outcome']==docurl(d))
  y=int(x['year'])+1
  assert re.sub(r'\D','',x['id'])==items[0]['cnpj'] and items[0]['reference']==f'{y}-12-31'
  vals={}
  for j,p in [(y,''),(y-1,'prev_')]:
   for code,k in [('3.01','sales'),('3.05','op')]:
    a,=[number(r['amount'])for r in items if r['code']==code and r['start']==f'{j}-01-01'and r['end']==f'{j}-12-31']
    vals[p+k]=a
  v=outcome(vals)
  if x['actual']:assert all(vals[k]==number(x[k])for k in vals)and v['actual']==int(x['actual'])
  control.append(dict(id=x['id'],name=x['name'],year=x['year'],url=x['outcome'],base=x['base'],safe=x['safe'],original_grade=x['actual'],**vals,**v))
 save('cvm_fields.csv',rows)
 save('cvm_sensitivity.csv',control)
if __name__=='__main__':run()
