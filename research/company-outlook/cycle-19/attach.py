from issue import *
def verify(f):
    for l in Path(f).read_text().splitlines():
        h,n=l.split('  ')
        assert sha(n)==h,n
def attach():
    for f in ['freeze','roster','protocol']:verify(f+'.sha256')
    led=take('../cycle-18/ledger.csv',k3)
    new=take('notes.csv',key)
    years=take('../cycle-18/later.csv',basis)
    ref={(r['cik'],r['period'],r['year']):r for r in years.values()}
    fixed=take('../cycle-17/printed_sources.csv',basis)
    out=[];support=[];native=defaultdict(list)
    for z in read('../cycle-16/ledger.csv'):
        native[z['h']].append(z)
    hist=[]
    for h,rows in native.items():
        for k in ('v6','v7','q3','nine','persistence','neutral'):
            x=[r for r in rows if r[k] and r['actual']]
            hist.append(dict(horizon=h,model=k,attempts=len(rows),graded=len(x),correct=sum(r[k]==r['actual'] for r in x),negative=sum(r[k]=='down' for r in x)))
    save('native.csv',hist)
    for r in read('predictions.csv'):
        t=led[k3(r)]
        assert all(r[k]==t[k] for k in bench if k!='sectorcall')
        for k in 'cluster strict printed outcome actual delta severe lower_op lower_net shortfall q4 op_failure fcf_failure missing published lead turn cashflip stress2 stress5 stress10 insolvent trigger op_last op_both fcf_last fcf_both'.split():r[k]=t[k]
        h,c,y=k3(r)
        q=ref.get((c,'Q1' if h=='q1' else 'FY',str(int(y)+dict(q1=1,current=0,future=1,long=2)[h])),{}).copy()
        if q and basis(q) in fixed:
            p=fixed[basis(q)]
            for m in ('sales','prev_sales'):
                if q[m] not in ('','conflict'):q[m]=str(int(p[m+'_thousands'])*1000)
        if r['actual']:
            assert q and q['url']==r['outcome'] and q['filed']==r['published'] and q['accepted'][:10]<=q['cut']
            a,b=sales(q)
            x=num(q,'op',True);z=num(q,'prev_op',True)
            assert int(r['actual'])==(200*(x*b-z*a)<-a*b) and int(r['severe'])==(r['actual']=='1' and z>0>x)
            assert abs(delta(q)-D(r['delta']))<D('1e-9')
        r['outcome_accepted']=q.get('accepted','')
        for k in ['op','prev_op','sales','prev_sales','cfo','prev_cfo','net','prev_net']:
            r['reported_'+k]=q.get(k,'')
        if h=='future' and r['wrate']:
            support.append(new[key(r)]|{k:r[k] for k in 'sector cluster early stream actual delta severe turn stress5 lower_net published outcome outcome_accepted reported_op reported_prev_op reported_sales reported_prev_sales reported_cfo reported_prev_cfo'.split()})
        out.append(r)
    save('ledger.csv',out)
    save('collections.csv',support)
if __name__=='__main__':attach()
