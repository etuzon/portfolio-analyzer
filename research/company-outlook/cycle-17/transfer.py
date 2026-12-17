"""Attempt all remaining same-industry issuer periods without back-solving Q4."""
from challenges import numeric, compare, detail, D, read, save, verify
from predict import sales

def run():
    verify('transfer.sha256')
    inputs=detail('inputs')
    options={(r['cik'],r['year']):r for r in numeric() if r['horizon']=='future' and r['sector']=='3674'
                and r['cik'] not in ('0000029002','0001463101')}
    out=[]
    for r in read('guide_transfer.csv'):
        c,y=r['cik'],r['year']
        assert y+'-09-30'<r['filed']<=y+'-12-12'
        b=inputs[c,'Q3',int(y)]
        t=options.pop((c,y))
        q=sales(b)/1000000
        mid=(D(r['low'])+D(r['high']))/2 if r['status']=='available' else ''
        out.append(r|{k:t[k] for k in ['name','horizon','url','outcome','cluster','actual','q3own','annual','early','v6','v7','never','severe','delta']}|
                   dict(quarter=q,mid=mid,guide=int(mid<q) if mid!='' else ''))
    assert not options and len(out)==12
    save('transfer_cases.csv',out)
    save('transfer_metrics.csv',[dict(reference=m,**compare(out,'guide',m,ci=True)) for m in ['q3own','annual','v6','v7','early','never']])
if __name__=='__main__':run()
