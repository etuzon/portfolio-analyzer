import sys,csv,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'blind'))
import collect
from prior11 import subs,R
D=Path(__file__).resolve().parent
collect.ROOT=D;collect.VAULT=R/'f011-cycle11/second-vault'
def choose():
    ids=set((D.parent/'excluded.txt').read_text().split())|{r['k'] for r in csv.DictReader((D.parent/'blind/population.csv').open())}
    roster={}
    for r in subs():
        if r['form']!='10-Q' or r['fp']!='Q2' or not r['period'].endswith('0630'):continue
        y=int(r['period'][:4]);k=r['cik'].zfill(10)
        if not f'{y}0701'<=r['filed']<=f'{y}0915':continue
        sic=r['sic'].zfill(4)
        reason='exposed' if k in ids else 'joint' if r['nciks']!='1' else 'sector' if not ('0100'<=sic<'6000' or '7000'<=sic<'9000') else ''
        v=dict(y=y,k=k,sic=sic,name=r['name'],filed=r['filed'],accept=r['accepted'],acc=r['adsh'],reason=reason)
        if (y,k) not in roster or v['accept']<roster[y,k]['accept']:roster[y,k]=v
    z=sorted(roster.values(),key=lambda v:(v['y'],v['k']))
    n=collections.Counter((r['y'],r['sic']) for r in z if not r['reason'])
    for r in z:
        if not r['reason'] and n[r['y'],r['sic']]<3:r['reason']='sparse'
    collect.tab('population.csv',z)
    print(collections.Counter(r['y'] for r in z if not r['reason']))
if __name__=='__main__':
    if sys.argv[1]=='choose':choose()
    else:
        collect.VAULT.mkdir(exist_ok=True)
        collect.verify=None
        collect.fetch()
