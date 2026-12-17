"""Post-result accounting sensitivity checks, not inclusion rules or model estimates."""
from decimal import Decimal as D
from pathlib import Path
import csv
here = Path(__file__).resolve().parent
with (here/'local.csv').open(encoding='utf8',newline='') as f:
    cells = {(r['case'],r['metric']):tuple(D(r[k]) if r[k] else None for k in ('earlier','later'))
             for r in csv.DictReader(f)}
answers = []
def row(case,item):
    return cells[case,item]
def add(case,title,value,unit):
    answers.append([case,title,f'{value:.6f}',unit])
def diff(x):
    return x[1]-x[0]
def growth(x):
    assert x[0]>0
    return 100*diff(x)/x[0]
def margin(x,y):
    return [100*n/d for n,d in zip(x,y,strict=True)]
def combine(x,y,sign=1):
    return [a+sign*b for a,b in zip(x,y,strict=True)]

c='Tadir'
for name in ('operating','net_finance','continuing','discontinued','net'):
    add(c,name+'_change',diff(row(c,name)),'USDm')
assert tuple(combine(row(c,'operating'),row(c,'net_finance')))==row(c,'continuing')
assert tuple(combine(row(c,'continuing'),row(c,'discontinued')))==row(c,'net')

c='Strauss'
for measure in ['sales','op']:
    original = row(c,'Israel_ex_coffee_'+measure)[0]
    coffee = row(c,'coffee_'+measure)
    recast = row(c,'Israel_with_coffee_'+measure)
    assert original+coffee[0]==recast[0]
    add(c,'recast_'+measure+'_growth_rounded_inputs',growth(recast),'pct')
    add(c,'unmatched_'+measure+'_growth_rounded_inputs',growth((original,recast[1])),'pct')
    add(c,'coffee_'+measure+'_growth_rounded_inputs',growth(coffee),'pct')
s=row(c,'snacks_sales')
add(c,'snacks_rounded_inputs',growth(s),'pct')
add(c,'snacks_fixed_basis_rounded_inputs',growth((s[0]+row(c,'energy_reclassified')[0],s[1])),'pct')

c='GilatCash'
fcf=combine(row(c,'operations'),row(c,'cash_PPE_outlay'),-1)
trade=diff(row(c,'trade_receivables_cash_effect'))
for key,value in [('prior',fcf[0]),('later',fcf[1]),('change',diff(fcf)),('trade_change',trade),
                  ('all_other_changes',diff(fcf)-trade)]:
    add(c,key,value,'USDm')

c='GilatMerger'
op=row(c,'operating')[1]
new=op-row(c,'merger_net_benefit')[1]
outcome=row(c,'subsequent_op')[1]
for key,value in [('line_removed',new),('repeat_error',abs(op-outcome)),('line_removed_error',abs(new-outcome))]:
    add(c,key,value,'USDm')

c='GilatDataPath'
for k in ['segment_sales','segment_gross','consolidated_sales','consolidated_op']:
    add(c,k+'_change',diff(row(c,k)),'USDm')
for k,n,d in [('gross','segment_gross','segment_sales'),('op','consolidated_op','consolidated_sales')]:
    add(c,k+'_margin_change',diff(margin(row(c,n),row(c,d))),'pp')

c='Etsy'
for k in ('','pro_forma_'):
    add(c,k+'growth',growth(row(c,k+'Q3_sales')),'pct')
    add(c,k+'margin',margin(row(c,k+'Q3_earnings'),row(c,k+'Q3_sales'))[1],'pct')

with (here/'bridges.csv').open('w',encoding='utf8',newline='') as f:
    csv.writer(f,lineterminator='\n').writerows([['case','item','value','unit']]+answers)
