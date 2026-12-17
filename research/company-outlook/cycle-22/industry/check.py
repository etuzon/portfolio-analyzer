"""Recompute the Shanghai diagnostic exhibits only. No model training or scoring writes."""
from decimal import Decimal as D
from functools import lru_cache
from read import doc
from pathlib import Path
from datetime import date
import csv, hashlib, sys

base=Path(__file__).parent
src={}
@lru_cache(None)
def report(key):
    c,y,t=key.split('.')
    r,f=doc(c,y,t)
    raw=f.read_bytes()
    src[key]=[r['filed'],r['url'],hashlib.sha256(raw).hexdigest(),set()]
    return raw.decode().split('\f')
def filed(key,page,values):
    pages=[int(i) for i in str(page).split(',')]
    s=' '.join(report(key)[i-1] for i in pages).replace(',','')
    src[key][3].update(pages)
    for value in values.split():
        assert value in s, (key,page,value)
    return map(D,values.split())
def out(label,*vals):
    print(label,*[round(v,5) if isinstance(v,D) else v for v in vals])
def growth(new,old):
    return 100*(new/old-1)
def delta(r1,r0,p1,p0):
    return 100*(p1/r1-p0/r0)
def margins(key,page,values):
    r1,r0,p1,p0=filed(key,page,values)
    d=delta(r1,r0,p1,p0)
    out(key,'old%, new%, change pp',100*p0/r0,100*p1/r1,d)
    return d
if __name__=='__main__':
    for line in (base/'margins.txt').read_text().splitlines():
        if line and line[0]!='#':
            k,p,v=line.split(' ',2)
            margins(k,p,v)
    beer='600573.2016.fy'
    b1,b0,c1,c0=filed(beer,104,'611302679.49 739630693.68 406422245.37 486320861.05')
    hi,lo=filed(beer,14,'211226.07 23542.49')
    vol1=hi+lo
    (change,)=filed(beer,10,'-16.48')
    vol0=vol1/(1+change/100)
    g0,g1=b0-c0,b1-c1
    out('Beer sold kL, FY15 estimated',vol0,vol1)
    for x0,x1 in ((b0,b1),(c0,c1),(g0,g1)):
        out('Beer per kL, price/mix then cost then GP',x0/vol0,x1/vol1)
    out('Volume and unit GP effects, total',g0*(vol1/vol0-1),g1-g0*vol1/vol0,g1-g0)
    op,i=filed(beer,57,'6552883.31 11508469.72')
    raw,pack=filed(beer,10,'82443902.98 156596926.27')
    out('Beer price fall %, inputs inflation %, required uplift ex bank CNY/kL',100*op/b1,100*op/(raw+pack),(i-op)/vol1)
    r0,ni0=filed('600573.2014.fy','55,56','829008363.38 31159102.80')
    r1,ni1=filed(beer,'57,58','751548181.38 22455774.12')
    out('Beer realized growth %, miss vs 10 pp',growth(r1,r0),growth(ni1,ni0),growth(r1,r0)-10,growth(ni1,ni0)-10)
    o,g=filed('600573.2017.fy','9,55','41371048.66 75290078.32')
    out('FY17 ex disposal',o-g)
    for a,b in [('600702.2020.fy','2129440252.77 291979569.44 7015.64 -3.31 -24.24'), ('600809.2020.fy','12629035337.67 3352899530.16 100455.30 22.64 18.19')]:
        r,c,v,rchg,vchg=filed(a,'14,19' if '702' in a else '12',b)
        out(a,'price, cost, implied price/mix %',r/v,c/v,growth(100+rchg,100+vchg))
    t,old,now=filed('600809.2020.fy',6,'11880073342.11 9444337822.85 11892584392.29')
    (prior,)=filed('600809.2018.fy',5,'9381937874.31')
    out('Fenjiu cross filing and restated growth %',growth(t,prior),growth(now,old))
    h='600744.2020.fy'
    a1,b1,a0,b0=filed(h,105,'1848693478.05 83128943.89 2355844059.10 33863999.22')
    out('Trade AR gross, provision increase, net change',a1-a0,b1-b0,a1-a0-(b1-b0))
    money,restr,bank,mature,bond,cfo,cap,pay,cash=filed(h,'12,13,67,68,132','1356056941.01 40456598.62 3666621858.92 1417966228.01 1000000000.00 2376423603.90 552553298.25 436665984.70 1315600342.39')
    assert money-restr==cash
    op,fuel=filed(h,'10,65','102832820.91 4258995215.77')
    out('Huayin fuel cost tolerance %',100*op/fuel)
    total=bank+mature+bond
    out('Current debt proxy, FY20 run-rate residue, annual gap',total,cfo-cap-pay,total-cash-(cfo-cap-pay))
    for rollover in [0,D('.5'),1]:
        out('Illustrative quarter-end cash, renewal '+str(rollover),*[cash+(cfo-cap-pay-total*(1-rollover))*j/4 for j in range(1,5)])
    cf,inv,fin,end=filed('600744.2021.fy','9,73','-893852305.39 -1037082295.10 1551440635.52 936106377.42')
    out('FY21 before, after financing',cash+cf+inv,cash+cf+inv+fin)
    assert cash+cf+inv+fin==end
    for yr,p,values in [(2020,15,'7325658.20 4497716652.53 2787968995.42 2669391.52 2826177672.88'),(2021,18,'7393526.40 5932773624.18 3434076457.11 2583428.66 3688815451.99')]:
        q,r,c,qw,rw=filed(f'600971.{yr}.fy',p,values)
        out('Hengyuan per tonne '+str(yr)+' price / COGS / GP / washed price',r/q,c/q,(r-c)/q,rw/qw)
    (rev,vol)=filed('600006.2020.fy','16,58','13520140618.02 160117')
    out('Dongfeng plan errors, %',growth(rev,D(15360000000)),growth(vol,D(164000)))
    op,i,r,rm=filed('600006.2020.fy','10,12,58,59','600093257.09 452328646.83 13662101862.22 10925417189.52')
    out('Auto sales / RM shock, all in and ex investment %',100*op/r,100*op/rm,100*(op-i)/r,100*(op-i)/rm)
    for k,p,v in [
        ('600562.2014.fy',96,'577432859.70 208386529.93 404312586.24 381506803.39'),
        ('600562.2016.fy',90,'1014611426.91 428988511.03 683061055.19 760538882.75'),
        ('600562.2017.fy',92,'1248249352.59 527327723.32 915818111.30 859653991.14 104973.47')]:
        cost,gp,billed,wip,*loss=filed(k,p,v)
        assert cost+gp-billed-sum(loss)==wip
        out(k,'work done and unbilled',wip)
    a,b,c,d=filed('600562.2016.fy',48,'253154072.51 103885628.09 505376823.38 498465408.45')
    out('Guorui net trade and bills increase, bill share %',a+c-b-d,100*(a-b)/(a+c-b-d))
    r,r0,c,c0=filed('600258.2015.q3',15,'339008067.16 757911827.27 51753056.30 529622021.36')
    out('BTG quarterly gross profit change',r-c-r0+c0)
    r,r0,p,new,g,paid,cap,oldcap,earn=filed('600258.2016.fy','6,19,92,183,184','6522779197.52 1332799606.39 467268419.88 5221525692.94 4517509779.12 7542549755.52 679785627.00 231400000.00 210938549.20')
    out('BTG revenue outside purchased group, gap vs prior, goodwill %, residual shares %, annual profit / closing count',r-new,r-new-r0,100*g/paid,100*oldcap/cap,earn/cap)
    r,r0,p,p0,cost,main=filed('600559.2016.fy','54,108','2438332546.52 2335805290.45 168568583.76 171347981.62 2163953206.39 2320187897.27')
    out('Laobaigan excess operating profit above strict boundary, plan gaps sales and cost',p-r*(p0/r0-D('.005')),main-2278000000,cost-2117000000)
    r,v,pr,pv=filed('600559.2016.fy',16,'204666.87 58017.05 197207.70 43815.87')
    out('Wholesale realization CNY per litre, then change %',10*pr/pv,10*r/v,growth(r/v,pr/pv))
    a,b,op,old=filed('600559.2016.fy','10,51','841153387.79 446538796.98 797119797.04 335746542.54')
    out('Advances up / CFO increase %',100*(a-b)/(op-old))
    late,paid=filed('600559.2017.fy',100,'6092774.43 6072774.43')
    out('Laobaigan overdue notes subsequent recovery % and unconfirmed remainder',100*paid/late,late-paid)
    rate,occ=filed('600258.2017.fy',20,'171 86.6')
    out('Homeinns mature annual revenue per available room',rate*occ/100)
    for row in (base/'pages.txt').read_text().splitlines():
        k,pages=row.split()
        filed(k,pages,'')
    with (base/'sources.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['report','publication','pdf','text_sha256','pdf_pages'])
        for k,(day,url,sha,pages) in sorted(src.items()):
            w.writerow([k,date.fromisoformat(day).strftime('%d/%m/%Y'),url,sha,' '.join(map(str,sorted(pages)))])
