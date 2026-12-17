"""Historical hypotheses. Reads only prior inputs, historical forecasts and original pipeline checks."""
from extract import *
class Unknown(Exception):pass
def need(x,why):
    if not x:raise Unknown(why)
def number(b,k,signed=False):
    s=b.get(k)
    need(s and s!='conflict',k+'_'+(s or 'missing'))
    z=D(s)
    need(z.is_finite() and (signed or z>=0),k+'_domain')
    return z
def optional(f):
    try:
        n=f()
        return int(n) if type(n)==bool else n
    except Unknown:return ''
def total(b):
    direct=b.get('total','')
    need(direct!='conflict','total_conflict')
    if direct:
        n=number(b,'total')
        if b['current'] and b['noncurrent']:need(n==number(b,'current')+number(b,'noncurrent'),'components')
        for k in ['current','noncurrent']:
            if b[k]:need(n>=number(b,k),'part_exceeds_total')
        return n
    return number(b,'current')+number(b,'noncurrent')
def sales(b,k=''):
    n=number(b,k+'sales')
    need(n>0 and b[k+'tags'],'sales_domain')
    return n
def check_sales(q,p):
    need(set(q['ytd_tags'].split()) & set(q['prev_ytd_tags'].split()) & set(p.get('ytd_tags','').split()),'concept')
    need(sales(p,'ytd_')==sales(q,'prev_ytd_'),'recast')
def bill(q,p,fy,old,full):
    check_sales(q,p)
    def amount(r,b):
        v=sales(r,'ytd_')+total(r)-total(b)
        if full:v-=number(r,'asset')-number(b,'asset')
        return v
    t,u=amount(q,fy),amount(p,old)
    need(u>0,'base_billings')
    return 100*(t/u-1)
def flow(q,fy,old,ratio=False):
    a,b=number(q,'convert'),number(q,'prev_convert')
    x,y=total(fy),total(old)
    need(a<=x and b<=y,'exceeds_opening')
    if not ratio:return a<b
    need(min(x,y)>0,'zero')
    return a*y<b*x
def strict(q,p,fy,old):
    v=flow(q,fy,old)
    need(number(q,'prev_convert')==number(p,'convert'),'prior_period')
    for b in (q,p):
        if b.get('total') and b.get('current') and b.get('noncurrent'):total(b)
    return v
methods='stream rawflow repeat opening fraction balance remaining asset assetcur unbilled passed obligation cost stockloss warranty loss baddebt catchup invoices partial'.split()
controls='early q3own nineown annual v6 v7 frequency always never'.split()
ident='horizon cik year name sector members disjoint fresh macro'.split()
def build():
    check('protocol.sha256')
    data={key(r):r for r in read('inputs.csv')}
    # Total sales only where already available on the printed input side
    for r in read('../cycle-17/printed.csv'):
        if key(r) in data and r['ytd_sales_thousands']:
            for k in ('ytd_sales','prev_ytd_sales'):
                if data[key(r)][k] not in ('','conflict'):data[key(r)][k]=str(D(r[k+'_thousands'])*1000)
    # Prior calls are copied separately. The grading pass attaches the previous printed sensitivity.
    out=[]
    for r in read('../cycle-17/predictions.csv'):
        c,y=r['cik'],int(r['year'])
        q,p,fy,old=[data.get((c,k,j),{}) for k,j in [('Q3',y),('Q3',y-1),('FY',y-1),('FY',y-2)]]
        assert q and q['url']==r['url'] and q['filed']<=str(y)+'-12-12'
        a={k:r[k] for k in ident}
        for label,b in zip(['q','p','fy','old'],[q,p,fy,old]):
            a[label+'_acc']=b.get('acc','')
            a[label+'_total']=optional(lambda:total(b))
        a.update(filed=q['filed'],available=max(x.get('filed','') for x in (q,fy,old)),convert=q['convert'],prior=q['prev_convert'])
        try:a.update(stream=int(flow(q,fy,old)),reason='')
        except Unknown as e:a.update(stream='',reason=str(e))
        a.update(rawflow=optional(lambda:number(q,'convert')<number(q,'prev_convert')),
                 repeat=optional(lambda:strict(q,p,fy,old)),opening=optional(lambda:total(fy)<total(old)),
                 fraction=optional(lambda:flow(q,fy,old,True)),balance=optional(lambda:total(q)<total(p)),
                 remaining=optional(lambda:number(q,'rpo')<number(p,'rpo')))
        for k in 'asset assetcur unbilled obligation cost'.split():a[k]=optional(lambda:number(q,k)>number(p,k))
        for k in 'passed stockloss warranty baddebt'.split():a[k]=optional(lambda:(number(q,k)-number(q,'prev_'+k))*(-1 if k=='passed' else 1)>0)
        a.update(loss=optional(lambda:number(q,'loss',True)>0),catchup=optional(lambda:number(q,'catchup',True)<0))
        for k in ['invoices','partial']:
            g=a[k+'_pct']=optional(lambda:bill(q,p,fy,old,k=='invoices'))
            a[k]=int(g<0) if g!='' else ''
        for k in controls+['op_last','op_both','fcf_last','fcf_both']:a[k]=r[k]
        out.append(a)
    save('calls.csv',out)
if __name__=='__main__':build()
