"""Rebuild forensic exhibits. No external data, network, registrations or grade changes."""
from datetime import date
from trading import read, write, returns

def summaries():
    y,qr={},[]
    for r in read("years"):
        t=r['ticker']
        year=int(r['year'])
        def value(k):return int(r[k])
        s,g,o=map(value,('sales','gross','operating'))
        cfo,lease,div=map(value,('cfo','lease_principal','paid_common'))
        capex=value('cash_capex')+(value('cash_intangible') if t!='POLP' else 0)
        ans=dict(ticker=t,year=year,gross_pct=g/s*100,operating_pct=o/s*100,net_pct=value('net')/s*100,
                 op_change_pp=None,decline=None,severe=None,change_sales_pct=None,change_op=None,change_parent=None,
                 change_gross=None,change_below_gross_cost=None,after_cash_capex=cfo-capex,after_lease=cfo-capex-lease,
                 after_lease_and_common=cfo-capex-lease-div,fixed_cost_cut_to_boundary=None,price_recovery_to_boundary=None,
                 contribution_proxy=None,proxy_rate_pct=None,sales_break_even=None,additional_sales_to_boundary=None,
                 composite_unit_revenue_pct=None,composite_unit_variable_pct=None,composite_unit_spread_pct=None)
        p=y.get((t,year-1))
        if p:
            os,og,oo,opar,oprev=p
            hurdle=oo/os-.005
            gap=max(0.,hurdle*s-o)
            assert s>0 and os>0 and hurdle<1
            ans.update(op_change_pp=100*(o/s-oo/os),decline=int(200*(o*os-oo*s)<-s*os),
                       severe=int(oo>0 and o<0),change_sales_pct=100*(s/os-1),change_op=o-oo,change_parent=value('parent')-opar,
                       change_gross=g-og,change_below_gross_cost=(g-o)-(og-oo),
                       fixed_cost_cut_to_boundary=gap,price_recovery_to_boundary=gap/(1-hurdle))
        v=None
        if r['fixed']:
            if not r['variable']:
                assert (t,year)==('RIMO',2022)
                v=s-value('fixed')-51698 # rm23 p10. Published variable row garbled.
            else:
                v=value('variable')
            contrib=s-v
            base=g if t=='POLP' else {2022:51698,2023:48590,2024:40898,2025:40015}[year]
            assert contrib-value('fixed')==base
            c=contrib/s
            # Hold all deductions after disclosed variable costs fixed at current absolute amount.
            ans.update(contribution_proxy=contrib,proxy_rate_pct=100*c,sales_break_even=(contrib-o)/c)
            if p and c>hurdle:
                ans.update(additional_sales_to_boundary=gap/(c-hurdle))
        if r['sales_volume_change_pct']:
            q=1+float(r['sales_volume_change_pct'])/100
            ans.update(composite_unit_revenue_pct=100*(s/os/q-1),composite_unit_variable_pct=100*(v/oprev/q-1),
                       composite_unit_spread_pct=100*(contrib/(os-oprev)/q-1))
        y[t,year]=(s,g,o,value('parent'),v)
        qr.append(ans)
    write('annual_calculations',qr)
    prev={}
    out=[]
    for r in read('quarters'):
        t=r['ticker'];year=int(r['year'])
        k=int(r['scale_ils'])/1000
        s=[int(r[f's{i}'])*k for i in range(1,5)]
        o=[int(r[f'o{i}'])*k for i in range(1,5)]
        assert abs(y[t,year][0]-sum(s))<=(500 if k==1000 else 0)
        assert abs(y[t,year][2]-sum(o))<=(500 if k==1000 else 0)
        for i,(sales,profit) in enumerate(zip(s,o),1):
            m=100*profit/sales
            old=prev.get((t,year-1,i))
            out.append(dict(ticker=t,period=f'{year}Q{i}',rounding_ils=int(r['scale_ils']),margin_pct=m,
                            yoy_pp=m-old if old is not None else None))
            prev[t,year,i]=m
    write('quarter_calculations',out)
    write('positions',returns())

def bridges():
    # Hard-coded one-off inputs are transcriptions from the locations in the output.
    a=[]
    def add(name,metric,v,src,unit='ILS thousands'):
        a.append(dict(name=name,metric=metric,value=v,unit=unit,evidence=src))
    def pp(p1,s1,p0,s0):return 100*(p1/s1-p0/s0)
    for t,s1,o1,s0,o0,n1,n0,k1,k0,source in [
      ('Polyram',266773,33535,250533,29660,777646,769406,103095,85191,'poq24 p17'),
      ('Rimoni',46761,10610,52233,12239,142704,165217,34881,37847,'rmq24 p27'),
      ('Palram',490313,80962,439127,65254,1419291,1294374,235508,143096,'paq24 p29')]:
        add(t,'Q3 2024 margin change',pp(o1,s1,o0,s0),source,'pp')
        add(t,'9M 2024 margin change',pp(k1,n1,k0,n0),source,'pp')
    def po(m,v,src,u='ILS thousands'): add('Polyram',m,v,src,u)
    po('Q3 2024 compounds change',pp(17641,150009,22852,147932),'poq24 pp29–30','pp')
    po('Q3 2024 Bondyram change',pp(13419,89491,5110,78113),'poq24 pp29–30','pp')
    po('Q3 operating change without Bondyram',(33535-29660)-(13419-5110),'poq24 pp29–30')
    po('Q4 2025 operating profit from costs',34516-742-13318-5740-38,'po25 pp51 and 161')
    assert 34516-742-13318-5740-38==92291-77613==7808+6870==14678
    po('Q4 2025 discrepancy',14678-12673,'po25 pp51 and 161')
    po('Bondyram gross drop share',100*(74166-48969)/(214085-180304),'po25 p141','%')
    po('Bondyram operating improvement from other cost decrease',(74166-43070)-(48969-25523),'po25 p141')
    po('Bondyram proxy prior used tonnes',57000*.65,'po24 p25','annual rate tonnes')
    po('Bondyram proxy new used tonnes',67000*.52,'po25 p25','annual rate tonnes')
    po('Bondyram implied utilization at constant prior output',100*57000*.65/67000,'po24 p25 and po25 p25','%')
    po('Thailand construction excess',100*(6/5-1),'thai and po25 p3','%')
    po('Q3 2025 Asia sales change',100*(16493/25339-1),'poq25 p33','%')
    po('Difference in prior US sales difference',242680-254979,'po25 p142 vs poq25 p33')
    po('Difference in prior Asia sales difference',78916-80727,'po25 p142 vs poq25 p33')
    po('Outside Israel 2025',100*(925563-167057)/925563,'po25 p142','%')
    po('2025 sales US outside local manufacturing',100*.26*(1-.83),'po25 p76','% approximation')
    po('2025 acquisition cash',47850-2794,'po25 p99')
    x=100471-60896-13730-30000-45056-18428
    po('After purchases leases distribution acquisition and principal',x,'po25 pp73–74')
    assert x+60742-7116==38277-52290
    po('Conditional EBITDA compression limit at fixed net debt',100*(1-2.34/4),'po25 pp33 and 110–111','%')
    po('30-day gross uses 2024',191982+44014,'po25 p134')
    po('30-day gross uses 2025',81537+242872,'po25 p134')
    po('30-day gross uses less cash 2025',81537+242872-38277,'po25 pp74 and 134')
    po('Nominal domestic and overseas unused',440000-309000+21000,'po25 p33')
    po('Repricing cost at 1 pp for one year on 2025 short loans',.01*(69051+94561+96717),'po25 p109')
    po('Hypothetical remaining uses excluding rollover or receipts and crediting only unused lines',81537+242872-38277-(440000-309000+21000),'po25 pp33,74,134')
    po('Book borrowings ex leases',273534+40960,'po25 p67')
    po('Unallocated change vs rounded domestic utilization',273534+40960-309000,'po25 pp33,67')
    po('Gross overdue 2024',3301+5736+18208,'po25 p94')
    po('Gross overdue 2025',2817+7257+9888,'po25 p93')
    po('Unprovided 90+ change',(2817-782)-(3301-1806),'po25 pp93–94')
    po('Unprovided 90+ all lost 2025 as sales share',100*(2817-782)/925563,'po25 pp68,93','%')
    po('Operating cash change excluding working capital',(100471+1407)-(40336+83193),'po25 p73')
    po('Fee per year',1500,'po25 p166')
    def rm(m,v,src,u='ILS thousands'): add('Rimoni',m,v,src,u)
    rm('2025 change excluding all other gain in both years',pp(40302-287,181844,43151-2254,182974),'rm25 p72','pp')
    rm('2025 change subtracting only 2024 compensation',pp(40302,181844,43151-1600,182974),'rm25 pp51 and 72','pp approximate')
    rm('2024 overstatement if using front table',46000-43151,'rm25 pp8,72 and 114')
    rm('2025 pre-tax discrepancy',39768-(40302-1534),'rm25 pp72 and 113')
    assert 1603+2988-14081+9801==1216-905==311
    assert 2484+3685-12477+7911==3186-1583==1603
    rm('2025 contract asset net change',311-1603,'rm25 p91')
    rm('2025 contract profit improvement',796+2460,'rm25 p105')
    rm('2025 cost overrun at unchanged revenue to erase contract profit',100*796/11991,'rm25 p105','% of recognized cost')
    rm('Injection segment operating change',39218-43358,'rm25 pp113–114')
    assert 43156-1704-1+35-204-1144-45465+178-2334==14050-21533
    rm('Net cash after reported flows and currency',43156-1704-1+35-204-1144-45465+178-2334,'rm25 p75')
    rm('2025 non-domestic target market share',100*41985/181844,'rm25 p115','%')
    rm('2025 exposure using major customer share',100*21225/181844,'rm25 p115','%')
    rm('Days if joined to large customer',365*8417/21225,'rm25 pp89,115','days invalid join')
    rm('Days if joined to related party',365*8417/7372,'rm25 pp89,111','days invalid join')
    rm('Total past due 2024',1815+373+15,'rm25 p90')
    rm('Total past due 2025',1237+340+147,'rm25 p90')
    rm('Over 60 days relative to 2025 sales',100*147/181844,'rm25 pp72,90','%')
    rm('Share of all arrears needed to cause a half-point loss',.005*181844/1724*100,'rm25 pp72,90','%')
    rm('2020 cost per share using rounded stake',150000000/(.3753*8403800),'rm21 p3 and rm23 p7','ILS')
    rm('2022 gross FIMI seller proceeds',673526*.0805,'rm23 p7')
    rm('2020 adjusted base consideration',3153949*.0470624,'rm25 p112')
    rm('2022 gross spread on block vs base only',673526*(.0805-.0470624),'rm23 p7 and rm25 p112')
    rm('Illustrative contingent amount using full pretax land gain',15100*3153949/8403800,'rm25 p112 and rm21a p104')
    rm('2022 sale volume vs market volume',673526/290,'rm23 p7 and r5q','times daily volume')
    rm('2025 other seller price multiplication',200000*.055,'rm25 p6')
    rm('2025 cash payout over net income',100*45465/34321,'rm25 pp72,75','%')
    rm('2025 total cash decrease',14050-21533,'rm25 p70')
    rm('2022 carried dividend',2.50*8403.8,'rm21a p8')
    def pa(m,v,src,u='ILS thousands'): add('Palram',m,v,src,u)
    pa('2025 foreign client share',100*(1725552-172480)/1725552,'pa25 p138','%')
    pa('2025 polycarbonate used capacity change',46000*(.87-.92),'pa24 p13 and pa25 p13','tonnes approximate')
    pa('2025 operating change by five segments',sum([88274-134851,40594-64499,19466-31967,77540-71206,1252-2414]),'pa25 pp135–136')
    assert a[-1]['value']==227126-304937
    pa('Share of operating fall from polycarbonate and PVC',100*((134851-88274)+(64499-40594))/(304937-227126),'pa25 pp135–136','%')
    pa('Gross overdue 2024',314204-251750,'pa25 p113')
    pa('Gross overdue 2025',264695-228958,'pa25 p113')
    assert 3658+1517-1094-416+419==4084 and 4084+1532-614-211-194==4597
    pa('Change in credit provision less reversals for collection',(1532-211)-(1517-416),'pa25 p112')
    pa('Change in cash absorbed by inventory and receivables',39710+20987+39820+62284,'pa25 p88')
    pa('Operating cash change excluding inventory and receivables',(273195-39710-20987)-(220063+39820+62284),'pa25 p88')
    pa('Home Depot change low endpoint',1725552*.095-1868407*.115,'pa24 p11 and pa25 p11')
    pa('Home Depot change high endpoint',1725552*.105-1868407*.105,'pa24 p11 and pa25 p11')
    pa('Implied contribution limit from halving HD if 11% initial share',100*(304937/1868407+.005*(1-.055)/.055),'pa24 p11 and pa25 p84','%')
    pa('Operating cash change excluding all listed working capital',(273195-17985)-(220063+79971),'pa25 p88')
    pa('After ordinary purchases leases minorities acquisitions and common',201148-8675-45618-8575-100000,'pa25 p89')
    assert 201148-8675-45618-8575-100000+571+8749-203-1587==301501-255691
    pa('Cash greater than current liabilities',301501-271046,'pa25 pp82–83')
    def hd(m,v,u='USD million'):add('Home Depot',m,v,'h3, h4, h5, h6',u)
    hd('2024 comparable sales actual less November guide',-1.8+2.5,'pp')
    hd('2025 comparable sales actual less original guide',.3-1,'pp')
    hd('2025 reported margin',100*20890/164683,'%')
    hd('2025 margin change',pp(20890,164683,21526,159514),'pp')
    for horizon,f,m,e in [('original',1.028,.13,.97),('November',1.03,.126,.94)]:
        hd(horizon+' sales',159514*f)
        hd(horizon+' implied operating',159514*f*m)
        hd(horizon+' implied diluted EPS',14.91*e,'USD per share')
        hd(horizon+' sales miss actual minus guide',164683-159514*f)
        hd(horizon+' op miss actual minus guide',20890-159514*f*m)
        hd(horizon+' EPS miss actual minus guide',14.23-14.91*e,'USD per share')
    hd('November implied final 13 weeks sales',159514*1.03-126485)
    hd('November implied final 13 weeks op',159514*1.03*.126-17041)
    assert 164683-126485==38198 and 20890-17041==3849
    add('Covestro','PM EBITDA change stripped of two adverse movements',375-569+111+43,'cv PM segment','EUR million')
    add('Covestro','PM EBITDA margin change',pp(375,6128,569,6970),'cv PM segment','pp')
    def us(n,m,v,src,u='USD million'):add(n,m,v,src,u)
    us('Oakwood','June 2002 repossession inventory increase',100*(6772/5033-1),'o1','%')
    us('Oakwood','2002 nine months loss excluding tax benefit',-99.5-72.2,'o1')
    us('Oakwood','Days from Q3 release to Chapter 11',(date(2002,11,15)-date(2002,8,6)).days,'o1, o2','days')
    us('Oakwood','FY2002 unsold property increase',100*(7063/5940-1),'o3','%')
    us('Clayton','Q2 2009 actual pretax change',47-86,'b09q pp30–31')
    us('Clayton','Q2 2009 pretax change holding provisions flat',(47+42)-86,'b09q pp30–31')
    us('Clayton','Net loss rate change 2008 to 2009',1.86-1.17,'b2010 p15','pp')
    us('Clayton','2012 revenue bridge',129-47,'b12a p82')
    us('Clayton','2012 pretax change',255-154,'b12a p82')
    us('Champion','Q1 pretax change excluding listed items',(-18.6-3.6)-(-20.9+13.9),'c1')
    us('Champion','Q2 2009 operating margin change',pp(-8491,129538,7641,289184),'c2','pp')
    us('Champion','Repurchase loss to paid cash',100*.6/2.4,'c2','%')
    us('Champion','Liquidity shortfall',35-(26.5+.5),'c2')
    us('Champion','Adjusted EBITDA shortfall',6.4+.7,'c2')
    us('Champion','Days from April warning to petition',(date(2009,11,15)-date(2009,4,24)).days,'c1, c3','days')
    us('Champion','Days from August report to petition',(date(2009,11,15)-date(2009,8,13)).days,'c2m, c3','days')
    us('Berkshire','Irish banks mark',27-244,'b2008 p15')
    us('Berkshire','Irish banks mark as share of cost',100*(27/244-1),'b2008 p15','%')
    write('bridges',a)
if __name__=='__main__':
    summaries();bridges()
