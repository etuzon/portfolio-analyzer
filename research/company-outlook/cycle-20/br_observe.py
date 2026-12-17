"""Reject ambiguous metadata before delegating to the immutable first-original parser."""
import br
from shared import *
def unique(t,y,table=''):
 if table:
  yield from br_csv(t,y,table);return
 rows=list(br_csv(t,y));count=Counter((r['CNPJ_CIA'],r['DT_REFER'])for r in rows if r['VERSAO']=='1')
 for r in rows:
  if r['VERSAO']=='1'and count[r['CNPJ_CIA'],r['DT_REFER']]>1:
   dup.append(r)
  else:yield r
if __name__=='__main__':
 check('first.sha256');check('freeze.sha256')
 dup=[];br.br_csv=unique
 save('br_target.csv',br.extract(test,'out'))
 save('ambiguous.csv',dup)
