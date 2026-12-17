"""Diagnostic after discovering that tags can denote whole-period rollforwards."""
from study import *
a=read('ledger.csv')
future=[r for r in a if r['horizon']=='future']
rows=[r for r in future if r['stream']!='']
notes=[]
for r,b in zip(rows,read('locators.csv'),strict=True):
    assert r['url']==b['url']
    notes.append(b|{k:r[k] for k in 'name cik year filed convert prior fy_total old_total stream repeat actual severe q3own annual q_acc'.split()}|dict(tie=int(r['convert']==r['prior']),common=int(bool(sample([r],controls)))))
save('notes.csv',notes)
index={z['url']:z for z in notes}
results=[]
for case in 'mechanical no_allison explicit plus_runoff whole distinct rechecked'.split():
    def include(r):
        n=index[r['url']]
        if case=='no_allison':return 'ALLISON' not in r['name']
        if case=='mechanical':return True
        if n['scope']=='movement':return False
        if case=='plus_runoff':return True
        if n['scope']=='runoff':return False
        if case=='explicit':return True
        if n['scope']=='limited':return False
        if case=='whole':return True
        if n['tie']:return False
        if case=='distinct':return True
        return r['repeat']!='' and r['strict']=='1'
    g=sample(list(filter(include,rows)),controls)
    for m in ['stream','fraction',*controls]:
        results.append(dict(scope=case,**measure(g,m,'q3own')))
save('note_metrics.csv',results)
for r in results:
    if r['method'] in ['stream','q3own','early']:print(*(r[k] for k in 'scope method n tp fp fn tn severe correct gained lost added removed'.split()))
