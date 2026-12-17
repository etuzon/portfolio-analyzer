"""Inputs for Brazil. No financial reads except 2022 ITR and 2021 DFP."""
import sys
sys.path.insert(0,'../cycle-20')
import br
from shared import *
from functools import lru_cache
check('protocol.sha256')
for line in Path('input_sources.txt').read_text().splitlines():
 n,h,_,_=line.split()
 assert hashlib.sha256((Path('.work')/n).read_bytes()).hexdigest()==h
sectors={r['source']:r for r in read('../cycle-20/sectors.csv')}
fca={}
for year in (2021,2022):
 docs={r['ID_DOC']:r for r in br_csv('fca',year)}
 for r in br_csv('fca',year,'geral_'):
  h=docs[r['ID_Documento']]
  c=r['CNPJ_Companhia']
  assert c==h['CNPJ_CIA'] and h['VERSAO']==r['Versao'] and h['DT_REFER']==r['Data_Referencia']
  if max(h['DT_REFER'],h['DT_RECEB'])>'2022-12-12':continue
  rank=(h['DT_RECEB'],int(h['ID_DOC']))
  if c not in fca or rank>fca[c][0]:fca[c]=rank,h,r
def duplicates(t,y):
 return {k for k,n in Counter((r['CNPJ_CIA'],r['DT_REFER'])for r in br_csv(t,y)if r['VERSAO']=='1').items() if n>1}
dups={('itr',2022):duplicates('itr',2022),('dfp',2021):duplicates('dfp',2021)}
def clean(t,y,table=''):
 for v in br_csv(t,y,table):
  if (v['CNPJ_CIA'],v['DT_REFER']) not in dups[t,y]:yield v
br.br_csv=clean
old={r['id'] for r in read('../cycle-20/roster.csv')}
screen=[];raw=[]
for h in br_csv('itr',2022):
 if h['VERSAO']!='1'or h['DT_REFER']!='2022-09-30':continue
 c=h['CNPJ_CIA'];_,f,r=fca.get(c,(None,{},{}))
 s=sectors.get(r.get('Setor_Atividade'),{})
 why=('ambiguous'if(c,h['DT_REFER'])in dups['itr',2022]else'date'if not '2022-09-30'<h['DT_RECEB']<='2022-12-12'else'classification'if not f else'calendar'if(r['Dia_Encerramento_Exercicio_Social'],r['Mes_Encerramento_Exercicio_Social'])!=('31','12')else'industry'if not s else'')
 screen.append(dict(id=c,code=h['CD_CVM'],year=2022,name=h['DENOM_CIA'],q3_id=h['ID_DOC'],q3_date=h['DT_RECEB'],fca_id=f.get('ID_DOC'),fca_date=f.get('DT_RECEB'),fca_version=f.get('VERSAO'),sector=s.get('key'),block=s.get('block'),fold=fold(c),new=int(c not in old),exclude=why))
 if not why:
  for p in ['q1','q2','q3','nine','fy']:raw.append(br.get(c,h['CD_CVM'],2021 if p=='fy'else 2022,p))
save('screen.csv',screen)
save('roster.csv',[x for x in screen if not x['exclude']])
save('br_new_input.csv',raw)
print(dups,Counter(r['exclude']for r in screen),Counter(r['problem'] for r in raw))
