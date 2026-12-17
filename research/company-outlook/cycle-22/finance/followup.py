"""Independent recheck from the exposed US ledger. Keep future windows separate."""
from panel import *
def event(t):
    if not t or not t['actual']: return None
    x,y,u,v=[D(t[k]) for k in ('sales','prev_sales','op','prev_op')]
    assert min(x,y)>0 and t['published']>t['decision']
    flag=200*(u*y-v*x)<-x*y
    assert int(flag)==int(t['actual']) and int(flag and u<0<v)==int(t['severe'])
    return flag,flag and u<0<v
def run():
    rows=read('../../cycle-21/ledger.csv',781)
    pool={key(t):t for t in rows}
    assert len(pool)==781 and all(t['sample']=='US' for t in rows)
    out=[]
    for t in rows:
        z=event(t)
        if z is None or z[0] or not t['pressure']: continue
        f=pool.get((t['id'],str(int(t['year'])+1)))
        n=event(f)
        if n is None: continue
        out.append(dict(id=t['id'],year=t['year'],issuer=t['name'],group=t['group'],warn=int(t['pressure']),sales=t['sales'],profit=t['op'],url=t['outcome'],date=t['published'],next_cut=f['decision'],new_warning=f['pressure'],event=int(n[0]),serious=int(n[1]),next_url=f['outcome'],next_date=f['published'],next_sales=f['sales'],next_profit=f['op'],recast=int(any(t[k]!=f['prev_'+k] for k in ['op','sales'])),next_previous_sales=f['prev_sales'],next_previous_profit=f['prev_op']))
    save('later.csv',out)
    for bit in [1,0]:
        a=[r for r in out if r['warn']==bit]
        print('Warn',bit,'n',len(a),'issuer',len(set(r['id'] for r in a)),'group',len(set(r['group'] for r in a)),'recasts',sum(r['recast'] for r in a),'prior target published after next decision',sum(r['date']>r['next_cut'] for r in a))
        print('Year/serious',Counter((r['year'],r['serious']) for r in a))
        print('New warning/serious',Counter((r['new_warning'],r['serious']) for r in a))
        print('Non-recast',Counter(r['serious'] for r in a if not r['recast']))
        for r in a:
            if r['serious']: print(*[r[k] for k in ['year','issuer','group','recast','new_warning','url','next_url']])
if __name__=='__main__':run()
