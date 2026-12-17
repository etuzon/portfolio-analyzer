"""Label reader-facing CSV columns, retaining stable keys and all original numeric cells."""
from disclosure import *
from labels import N
N.update(fcf_both=['Cash after equipment, two years','תזרים לאחר ציוד בשנתיים'],fcf_persistent=['Cash persistence','התמדה בתזרים'],unavailable=['Unavailable','לא זמין'])
files='pairs summary common slices omit checks quality quality_checks extra_quality growth diagnostic_panels'.split()
labels=set()
for name in files:
 path=name+'.csv'
 rows=read(path)
 for row in rows:
  for column in ('method','ref'):
   k=row.get(column)
   if not k:continue
   labels.add(k)
   for lang,title in zip(('en','he'),N[k],strict=True):
    row[column+'_'+lang]=title
 save(path,rows)
save('method_key.csv',[dict(method=m,english=N[m][0],hebrew=N[m][1],new_22=int('*'in N[m][0]))for m in sorted(labels)])
