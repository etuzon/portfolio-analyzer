"""Arithmetic for dated explanatory cases. No parameter fitting or predictions."""
from panel import H,D,read,save
from datetime import date
def nums(s):return [D(v) for v in s.split()]
def show(name,*values):
    print(name, *(f'{x:.6f}' if isinstance(x,D) else x for x in values))
def pct(a,b):return D(a)*100/D(b)
def shock(s,o,e,c,v,p,q,i):
    assert 0<e<=s and 0<c<=1 and 0<=v<=e*(1-c) and 0<=p<=1 and 0<=q<=1 and i>=0
    return s-e*(p+q-p*q),o-e*(p*(1-q)+c*q)-v*(1-q)*i
assert shock(*nums('100 4 80 .25 20 .02 .05 .10'))==tuple(nums('94.48 -.42'))
sources={r['identifier']:r for r in read('sources.csv')}
rows=read('comparison_year.csv')
def event(i):
    u=sources[f'{i}_q3']
    r,=[r for r in rows if r['id']==u['id'] and r['decision']==u['decision']]
    assert r['q3_url']==u['url']
    if f'{i}_outcome' in sources: assert r['outcome']==sources[f'{i}_outcome']['url']
    s0,o0,s,o=[D(r[k])/10**6 for k in 'prev_sales prev_op sales op'.split()]
    b=o0/s0-D('.005')
    assert (o<b*s)==bool(int(r['actual']))
    show(r['name'],r['year'],'sales, profit then and now, delta pp, boundary, shortfall',s0,o0,s,o,(o/s-o0/s0)*100,b*s,b*s-o)
    return s0,o0,s,o,b

def beasley():
    s0,o0,s,o,b=event(10)
    markets='Atlanta Augusta Boston Charlotte Detroit Fayetteville FortMyers LasVegas Middlesex Philadelphia Tampa WestPalm Wilmington'.split()
    book=nums('.832300 6.113075 137.856160 56.418151 29.978201 8.974679 9.555146 34.689500 21.896900 119.674192 61.787351 2.791900 17.990800')
    excess=nums('35.9 86.2 7.5 13.0 16.1 36.2 12.1 .9 4.7 18.1 32.1 .3 2.2')
    rows=[]
    for m,v,x in zip(markets,book,excess,strict=True):
        r=dict(source='10_annual',market=m,carrying_USD_m=v,excess_pct=x,drop_to_book_pct=round(pct(x,100+x),5))
        for h in (5,10,15,20):r['charge_'+str(h)+'pct']=max(0,v*(1-(1+x/100)*(1-D(h)/100)))
        rows.append(r)
    show('Historical market values total carrying and losses 5,10,15,20%',sum(book),*(sum(r['charge_'+str(h)+'pct'] for r in rows) for h in (5,10,15,20)))
    newer=nums('65.2 98.9 17.6 31.8 27.1 43.7 15.0 10.3 23.6 32.6 39.2 20.7 7.9')
    book[11]=D('2.647458')
    for r,v,x in zip(rows,book,newer,strict=True):
        r.update(later_source='10_base',revised_carrying=v,revised_excess_pct=x)
        for h in (5,10,15,20):r['later_charge_'+str(h)+'pct']=max(0,v*(1-(1+x/100)*(1-D(h)/100)))
    save('licenses.csv',rows)
    show('Revised market values in later filing total carrying, losses 5,10,15,20%',sum(book),*(sum(r['later_charge_'+str(h)+'pct'] for r in rows) for h in (5,10,15,20)))
    coupon=D('300')*D('.08625')/2
    cash=D('48.141758')
    show('FCF proxy, coupon and cash after 1, 2 coupons',-D('5.977001')-D('3.704750'),coupon,cash-coupon,cash-2*coupon)
    parts=nums('1.9 2.8 5.9 19.2 8.9 1.5 12.8')
    reported=D('52.874470')
    show('Rounded charges and residual, profit reversing only radio licenses, profit and distance reversing total',sum(parts),reported-sum(parts),o+sum(parts[j] for j in [0,1,3]),o+reported,o+reported-s*b)

def tss():
    event(11)
    s0,s,g0,g,o0,o=nums('20.763 4.587 2.773 1.921 .966 .228')
    show('Q3 sales decline %, resale fraction %, GP change, GP margin pp, OI margin pp',pct(s0-s,s0),pct('15.2',s0-s),g-g0,pct(g,s)-pct(g0,s0),pct(o,s)-pct(o0,s0))
    show('Net receivables change',D('1.087')-D('.007')-(D('.922')-D('.007')))
    for v,f in [('23.6','.035'),('9.3','.043'),('42.3','.069'),('22.2','.100'),('37.3','.177'),('87.8','.810')]:
        show('Fee percentage for transferred amount, fee',v,f,pct(f,v))
    show('Fee increase / FY22 profit % for scale',pct(D('.810')-D('.177'),'.914'))
    start,principal,pik,fee=nums('11.987 1.595 .449 .0025')
    origin=date(2021,9,30)
    rows=[]
    for vendors in nums('9.232 10.581'):
        for collect in nums('0 1.080'):
            for interest in ('principal','plus_PIK'):
                face=principal+pik
                running=start-vendors+collect-D('1.5')*fee*92/365
                last=origin
                for t in ('2021-12-31','2022-03-31','2022-06-30','2022-07-19'):
                    now=date.fromisoformat(t)
                    basis=principal if interest=='principal' else face
                    charge=basis*D('.06')*(now-last).days/365
                    last=now
                    face+=charge
                    repayment=face if now==date(2022,7,19) else 0
                    running-=charge+repayment
                    rows.append(dict(source='11_q3',scenario='sensitivity only',basis=interest,opening_vendor_or_accruals=vendors,receipt=collect,date=t,period_cash_interest=round(charge,6),debt_pre_settlement=round(face,6),principal_plus_pik_paid=round(repayment,6),cash=round(running,6),december_cash_above_proxy=round(running-D('1.5'),6) if now.year==2021 else ''))
                show('Vendors, collections, interest, cash from Dec to July',vendors,collect,interest,*(r['cash'] for r in rows[-4:]))
    save('funding.csv',rows)
def trucks():
    s0,o0,s,o,b=event(21)
    event(33)
    assert sum(nums('5.488 7.647 1.241 -7.864'))==D('6.512')
    assert sum(nums('7.522 5.416 .908 -7.983'))==D('5.863')
    assert sum(nums('-7.404 -1.748 -3.472 -.593'))==o-o0
    show('Q3 controls OI change %, revenue including intersegment margin pp, 9m OI change %',pct('5.488','7.522')-100,pct('5.488','90.077')-pct('7.522','89.375'),pct('12.649','18.416')-100)
    show('Restoring controls OI alone, margin boundary gap, theoretical undrawn room without facility conditions',o+D('7.404'),o+D('7.404')-b*s,275-D('183.918')-D('1.586'))
    auto=D('52.9')
    assert sum(nums('-49.459 -10.499 -7.565'))==s-s0
    show('If replacing $52.9m: contribution % to cover loss / pass historic margin boundary',pct(-o,auto),pct(b*(s+auto)-o,auto))
    show('Electronics residual and controls residual',D('-10.499')-sum(nums('-14.4 -2.3 -1.8 -1.4 -1.3 6.2 2.0 1.3 1.4')),D('-49.459')-sum(nums('-52.9 -5.3 3.7 2.6 2.3 .9 -.7')))
    for label,old,new in [('Inventory','2198.8','2622.4'),('CFO','1778.2','3003.3'),('Net income','2090.3','3183.5'),('Europe market','343.3','316.1'),('Europe deliveries','63.2','45.4'),('US/Canada market','297','268.1'),('US/Canada deliveries','109.1','106.4')]:
        show('PACCAR '+label+' change %',pct(new,old)-100)
    gp0,gp,s0,s=nums('4405.8 3448.6 26846.4 24838.4')
    assert gp-gp0==sum(nums('-457.6 155.6 -557.1 -18.6 -44.8 -34.7'))
    assert s-s0==sum(nums('-2107.6 155.6 61.5 -117.5'))
    show('Truck GP change and observed volume component % vs prior GP margin, per missing delivery USD',gp-gp0,pct('457.6','2107.6'),pct(gp0,s0),D('457600')/D('18.9'))
    rows=[]
    for name,yr,unit,r in [
        ('US Canada Class 8',2023,'k units','295 315 297'),('US Canada Class 8',2024,'k units','260 300 268.1'),
        ('Europe >16t',2023,'k units','310 330 343.3'),('Europe >16t',2024,'k units','260 300 316.1'),
        ('Capital investment',2023,'USD m','650 675 698.3'),('Capital investment',2024,'USD m','675 725 795.8'),
        ('R&D',2023,'USD m','410 420 410.9'),('R&D',2024,'USD m','470 520 452.9')]:
        lo,hi,actual=nums(r)
        delta=actual-(lo+hi)/2
        same=rows[-1]['actual'] if yr==2024 else None
        rows.append(dict(source='34_release 34_q3',outcome='34_outcome',measure=name,year=yr,units=unit,low=lo,high=hi,actual=actual,actual_less_midpoint=delta,actual_less_nearest_bound_if_outside=actual-min(max(actual,lo),hi),actual_less_later_prior_year=actual-same if same else ''))
    save('guidance.csv',rows)
def primoris():
    event(24)
    fixed=sum(nums('3575 3647.2 -2594.6')); total=fixed+D('2059.3')
    assert fixed==D('4627.6') and total==D('6686.9')
    follow=sum(nums('2099.297 -1577.291 1673.451'))
    sales=sum(nums('5715.309 -4199.760 4625.508'))
    show('Implied 4Q MSA sales, gap, gap %, 4Q total sales, 69% of total backlog',follow,follow-D('2059.3'),pct(follow,'2059.3')-100,sales,total*D('.69'))
    for h in nums('0 .10 .25 .50 1'):
        loss=D('164.6')*h; o=D('178.230')-loss;s=D('4199.760')-loss
        show('Recognized modification cut %, OI, margin %',100*h,o,pct(o,s))
def contrasts():
    for i in [18,28,19,20]:event(i)
    _,_,s,o,b=event(17)
    show('Myers rounded sales residual, profit after goodwill reversal, distance',s-D('813.067')-sum(nums('102.7 -60.2 -18.9 -.4')),o+22,o+22-b*s)
    _,_,s,o,b=event(23)
    x=o-sum(nums('34.6 33 12.9 9'))
    show('Avient profit without expense relief, distance',x,x-b*s)
def kronos():
    s0,o0,s,o,b=event(35)
    rows=[]
    for y,sales,output,util,rev,op in [
      (2024,[130,134,130,504],[121,137,141,535],[87,99,92,97],nums('478.8 500.5 484.7')+[s0],nums('19.5 35.9 38.9')+[o0]),
      (2025,[136,132,126,512],[143,125,126,480],[93,81,80,55],nums('489.8 494.4 456.9')+[s],nums('38.4 7.4 -19.2')+[o])]:
        for col in (sales,output,rev,op):col[3]-=sum(col[:3])
        for j in range(4):
            rows.append(dict(year=y,quarter=j+1,source=['35_next','35_q2','35_q3b','35_outcome less first three'][j],sales_kt=sales[j],production_kt=output[j],difference_kt=output[j]-sales[j],utilization_pct=util[j],sales_USD_m=rev[j],oi_USD_m=op[j]))
    save('kronos.csv',rows)
    show('KRO old euro coupon, post-exchange annual coupon, replacement increment, new annualized amount',400*D('.0375'),D('351.174')*D('.095')+75*D('.0375'),75*D('.0575'),D('426.174')*D('.095'))
    show('KRO CFO after PPE, dividends 2024 and 2025',*[(c-p,c-p-d) for c,p,d in [nums('72.5 29.5 55.2'),nums('2.5 42.9 23')]])
    show('KRO Q3 USD per tonne price headroom, all revenue price shock %',D('38900')/130,pct('38.9','484.7'))
    # All revenue is a mechanical sensitivity only. A specific product price base is not established.
    for c in nums('.2 .3 .4'):
        e=D('484.7'); current=D('38.9'); bill=D('150')
        sn,on=shock(e,current,e,c,bill,*nums('.04 .10 .05'))
        show('Illustration: c, break-even volume loss %, sales, OI, break-even raw bill inflation %, combined sales, OI',c,pct(current,e*c),e-current/c,current,pct(current,bill),sn,on)
    show('2025 OI after extra underabsorption reversal, distance, price per tonne to break even',o+99,o+99-b*s,-o*1000/512)
if __name__=='__main__':
    for f in (beasley,tss,trucks,primoris,contrasts,kronos):f()
