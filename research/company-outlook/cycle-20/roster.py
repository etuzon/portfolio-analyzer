"""Roster from metadata only. Keep receipt and classification attrition."""
from shared import *
check('history.sha256')
sectors={r['source']:r for r in read('sectors.csv')}
rows=[]
for y in (*dev,*test):
 refs={r['ID_DOC']:r for r in br_csv('fca',y)}
 names={}
 for r in br_csv('fca',y,'geral_'):
  h=refs.get(r['ID_Documento'])
  if not h:continue
  assert h['CNPJ_CIA']==r['CNPJ_Companhia'] and h['VERSAO']==r['Versao']and h['DT_REFER']==r['Data_Referencia']
  if h['DT_RECEB']>f'{y}-12-12' or h['DT_REFER']>f'{y}-12-12':continue
  c=r['CNPJ_Companhia']
  if c not in names or names[c][0]['DT_RECEB']<h['DT_RECEB']:names[c]=(h,r)
 for h in br_csv('itr',y):
  if h['DT_REFER']!=f'{y}-09-30' or h['VERSAO']!='1':continue
  c=h['CNPJ_CIA'];d,r=names.get(c,({},{}))
  s=sectors.get(r.get('Setor_Atividade'),{})
  reason=('date' if not h['DT_REFER']<h['DT_RECEB']<=f'{y}-12-12' else 'classification' if not r else
    'calendar' if (r['Dia_Encerramento_Exercicio_Social'],r['Mes_Encerramento_Exercicio_Social'])!=('31','12')else
    'industry'if not s else '')
  rows.append(dict(id=c,code=h['CD_CVM'],year=y,name=h['DENOM_CIA'],q3_id=h['ID_DOC'],q3_date=h['DT_RECEB'],fca_id=d.get('ID_DOC'),fca_date=d.get('DT_RECEB'),fca_version=d.get('VERSAO'),sector=s.get('key'),block=s.get('block'),fold=fold(c),exclude=reason))
assert len(rows)==len(set(map(key,rows)))
save('screen.csv',rows)
save('roster.csv',[r for r in rows if not r['exclude']])
for ys in (dev,test):print(ys,Counter(r['exclude'] for r in rows if r['year']in ys))
