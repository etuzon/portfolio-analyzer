"""Independent sales, income, margin, EPS, Q4 and timing audit. No forecast code imports."""
from audit import *
def compiled(side,printed):
    base=index(load(side,OLD),'cik period year')
    cells=index(load(side+'_facts',PREV),'cik period year')
    prior={}
    for k in cells:
        left=base[k]
        r=left|cells[k]
        if printed and k in printed:
            for col in ('sales','prev_sales','ytd_sales','prev_ytd_sales'):
                v=printed[k][col+'_thousands']
                if v and left.get(col,'') not in ('','conflict'):r[col]=str(D(v)*1000)
        prior[k]=r
    return prior

def amounts(v,t,p=''):
    ok(v and not v['problem'])
    a=revenue(v,p)
    k=t.removesuffix('margin')
    x=num(v,p+k,True) if k!='sales' else a
    return a,x

def result(t,current,previous):
    a,x=current
    b,y=previous
    ok(a>0 and b>0)
    if t=='sales':return 100*(a-b)/b
    if t.endswith('margin'):return 100*(b*x-a*y)/a/b
    return x-y

def point(t,r,p=''):
    overlap((r,p),(r,'prev_'+p))
    return result(t,amounts(r,t,p),amounts(r,t,'prev_'+p))

def estimate(t,h,q,p,a,b):
    if t=='eps' or h=='q1':return point(t,q,'ytd_')
    anchors=[(q,'ytd_'),(q,'prev_ytd_'),(p,'ytd_')]
    overlap(*anchors)
    now=amounts(q,t,'ytd_')
    old=amounts(p,t,'ytd_')
    ok(old==amounts(q,t,'prev_ytd_'))
    def less_9m(fy,interim,addback):
        ok(fy[0]>interim[0])
        return tuple(a-b+c for a,b,c in zip(fy,interim,addback))
    if h=='long':
        overlap(*anchors,(p,'prev_ytd_'))
        oldest=amounts(p,t,'prev_ytd_')
        if t=='sales':return 100*(((now[0]/oldest[0]).sqrt())-1)
        return result(t,now,oldest)/2
    annual=amounts(a,t)
    overlap(*anchors,(a,''))
    x=less_9m(annual,old,now)
    if h=='current':return result(t,x,annual)
    overlap(*anchors,(a,''),(a,'prev_'),(p,'prev_ytd_'),(b,''))
    ok(amounts(a,t,'prev_')==amounts(b,t))
    y=less_9m(amounts(b,t),amounts(p,t,'prev_ytd_'),old)
    return result(t,x,y)

def tests(printed):
    before=compiled('inputs',printed)
    after=compiled('later',printed)
    for r in load('ledger'):
        c,h,y=r['cik'],r['horizon'],int(r['year'])
        q,p,a,b=(before.get((c,k,str(y-j)),{}) for k,j in [('Q3',0),('Q3',1),('FY',1),('FY',2)])
        t=after.get((c,'Q1' if h=='q1' else 'FY',str(y+dict(q1=1,current=0,future=1,long=2)[h])),{})
        fields={}
        if h=='current':fields['q4']=attempt(lambda:final_q(t,a,q,p))
        for name in ('sales','op','opmargin','net','netmargin','eps'):
            for suffix,base in [('out',t),('q3',q),('annual',a)]:
                fields[name+'_'+suffix]=attempt(lambda:point(name,base))
            fields[name+'_trend']=attempt(lambda:estimate(name,h,q,p,a,b))
        yield r,fields

def main():
    flags=index(load('printed',PREV),'cik period year')
    old=index(load('ledger',PREV),'cik horizon year')
    for r,values in tests({}):
        key=(r['cik'],r['horizon'],r['year'])
        check(old[key],**values)
    print('Reproduced prior growth fields and Q4',SEEN)
    diff=[]
    changed=Counter()
    wrong=[]
    for r,values in tests(flags):
        key=(r['cik'],r['horizon'],r['year'])
        prior=old[key]
        for name,v in values.items():
            if (v is None)==(prior[name]=='') and (v is None or isclose(float(v),float(prior[name]),rel_tol=1e-10,abs_tol=1e-8)):continue
            changed[name]+=1
            assert r['printed']=='1'
            diff.append(dict(cik=key[0],horizon=key[1],year=key[2],field=name,prior=prior[name],new=int(v) if type(v)==bool else v,
                invoices=r['invoices'],partial=r['partial']))
        try:check(r,**values)
        except AssertionError as ex:wrong.append(str(ex))
    print('Changed printed amounts',changed,'Uncorrected rows',len(wrong),wrong[:2])
    with (HERE/'growth_reconciliation.csv').open('w') as fh:
        w=csv.DictWriter(fh,fieldnames=diff[0],lineterminator='\n')
        w.writeheader()
        w.writerows(diff)
    assert not wrong
    audit=index(load('growth_audit'),'cik horizon year column')
    for r in diff:
        t=audit.pop((r['cik'],r['horizon'],r['year'],r['field']))
        check(t,old=r['prior'],applied=r['new'])
    assert not audit
    originals={r['url']:r for phase in ['inputs','later'] for r in load(phase)}
    for m in load('pipeline_checks'):
        z=originals[m['url']]
        check(z,cik=m['cik'],period=m['period'],year=m['year'])
        for k in ['sales','prev_sales','ytd_sales','prev_ytd_sales']:
            if m[k+'_thousands']:check(z,**{k:D(m[k+'_thousands'])*1000})
    originals=index(load('printed_sources',PREV)+load('pipeline_checks'),'cik year period')
    refs=index(load('pipelines',HERE),'cik year period')
    assert len(originals)==len(refs)==28
    for key,m in refs.items():
        source=originals[key]
        fields='sales prev_sales ytd_sales prev_ytd_sales'.split()
        v=[source[k+'_thousands'] for k in fields if source[k+'_thousands']]
        assert v==m['printed_thousands'].split()
        if m['reader_check']=='direct':assert m['url']==source['url']
        else:
            assert key==('0000099250','2019','FY')
            assert m['url']==originals['0000099250','2020','FY']['url']
    print('Reconciled',len(diff),'changes',len(load('pipeline_checks')),'later printed statements')

if __name__=='__main__':main()
