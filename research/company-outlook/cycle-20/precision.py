"""Independent sensitivity for the Q4 case extrapolation. Keep original estimates and errors."""
from shared import *
from fractions import Fraction as F
obs=read('finance/growth_errors.csv')
rows=[]
for r in read('finance/scenarios.csv'):
 t=r['issuer']
 inputs={s['window']:s for s in read('finance/inputs.csv') if s['issuer']==t}
 R=F(r['q4']);gross=F(int(inputs['Q3']['G1']),int(inputs['Q3']['R1']))
 G=R*gross;O=G-int(r['overhead'])
 N=O+int(inputs['Q3']['N1'])-int(inputs['Q3']['O1'])
 x=inputs['9M'];sales=R+int(x['R1'])
 for field,value in [('G',G),('O',O),('N',N)]:
  k=field+'_pp'
  change=100*(value/R-(int(x[field+'1'])+value)/sales)
  old,=[a for a in obs if a['issuer']==t and a['method']=='Q4_run'and a['metric']==k]
  diff=float(change)-float(old['projection'])
  threshold=-.5 if field=='O'else 0
  assert round(float(change),2)==round(float(old['projection']),2)
  assert (float(change)<threshold)==(float(old['projection'])<threshold)
  rows.append(dict(issuer=t,field=k,locked=old['projection'],exact_n=change.numerator,exact_d=change.denominator,full=float(change),change_pp=diff,actual=old['actual'],locked_error=old['error'],full_error=float(change)-float(old['actual'])))
assert sum(abs(r['change_pp'])>1e-9 for r in rows)==6
save('corrections/precision.csv',rows)
