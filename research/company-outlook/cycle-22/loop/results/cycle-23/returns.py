"""Descriptive paired historical sensitivities using the Cycle 22 price protocol."""
import csv
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
with (here/'timing.csv').open() as f:
    full=[r for r in csv.DictReader(f) if r['timing']=='fell' and r['pressure']=='1']
assert len(full)==163
data=[]
for cohort in ('all','TP','FP','serious'):
    pool=[r for r in full if cohort=='all' or r['cell']==cohort or (cohort=='serious' and r['severe']=='1')]
    rows=[r for r in pool if r['hold'] and r['spy'] and r['coverage']=='original']
    missing=len(pool)-len(rows)
    assert not any(r['hold'] and r['coverage']!='original' for r in pool)
    groups=sorted({r['group'] for r in rows})
    years=sorted({r['year'] for r in rows})
    g,y=len(groups),len(years)
    assert g>=2 and y>=2
    rng=np.random.default_rng(2212)
    def draw(n):
        return rng.multinomial(n,[1/n]*n,size=5000)
    weights=draw(g)[:,:,None]*draw(y)[:,None,:]
    for suffix in ('','_50'):
        for reference in ('cash','spy'):
            delta=np.array([float(r['hold'+suffix])-(0 if reference=='cash' else float(r['spy'+suffix])) for r in rows])
            cells=np.zeros((g,y,2))
            for row,excess in zip(rows,delta):
                cells[groups.index(row['group']),years.index(row['year'])]+=[1,excess]
            sums=weights.reshape(5000,-1) @ cells.reshape(-1,2)
            valid=sums[sums[:,0]>0]
            lo,hi=np.quantile(valid[:,1]/valid[:,0],[.025,.975])
            data.append(dict(cohort=cohort,comparator=reference,bp_per_side=50 if suffix else 10,
                             eligible=len(pool),priced=len(rows),unpriced=missing,groups=g,years=y,
                             mean_excess_pp=delta.mean(),median_excess_pp=np.median(delta),
                             low=lo,high=hi,valid_draws=len(valid),
                             missing_mean_excess_to_tie_pp=-delta.sum()/missing if missing else '',
                             positive_count=int(sum(delta>0)),negative_count=int(sum(delta<0)),
                             missed_gains_per_one_dollar_per_row=sum(delta[delta>0])/100,
                             avoided_losses_per_one_dollar_per_row=-sum(delta[delta<0])/100))
with (here/'returns.csv').open('w',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
