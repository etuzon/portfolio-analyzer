"""Financial bridges for selected cases and retrospective guidance checks. No projection or score updates."""
import csv
from datetime import date
from fractions import Fraction as F
from pathlib import Path

here = Path(__file__).resolve().parent
assert __debug__


def rows(file):
    with (here/file).open() as f:
        return list(csv.DictReader(f))


def save(file, data):
    with (here/file).open('w', newline='') as f:
        w = csv.DictWriter(f, list(data[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(data)


sources = {r['id']: r for path in ('sources.csv','cases.csv') for r in rows(path)}
annual = {r['id']:r for r in rows('annual.csv')}
guidance = []
for item in rows('guidance.csv'):
    y = int(item['year'])
    opening, update, final = (date.fromisoformat(sources[item[k]]['published']) for k in ['first','q3','fy'])
    assert date(y,1,1)<opening<date(y,4,1)<date(y,9,30)<update<date(y,12,12)<date(y,12,31)<final
    lo,hi,lq,hq,m9,fy,q4 = (int(item[k]) for k in 'low high low_q high_q reported9 reported reported4'.split())
    assert lo < hi and lq < hq and abs(fy-m9-q4) <= 1
    guidance.append(dict(year=y,first=opening,update=update,final=final,q4_low=lq-m9,q4_high=hq-m9,
        q4=q4,rounding_gap=fy-m9-q4,first_inside=int(lo<=fy<=hi),latest_inside=int(lq<=fy<=hq),
        q4_inside=int(lq-m9<=q4<=hq-m9),first_mid_error=abs((lo+hi)/2-fy),latest_mid_error=abs((lq+hq)/2-fy),
        q4_mid_error=abs((lq+hq)/2-m9-q4)))
save('guidance_check.csv',guidance)

results=[]
def log(code,source_ids,description,value,unit='USDm'):
    assert all(i in sources for i in source_ids.split())
    results.append(dict(case=code,ids=source_ids,measure=description,value=round(float(value),6),unit=unit))


def delta(a,b):
    return 100*(F(a)/F(b)-1)


z23 = 'ZIM2023F ZIM2023Y'
z = annual['ZIM2023F']
o = F(z['op'])
dr = F(z['revenue'])-F(z['revenuePrior'])
drivers = F('-7003.8')-F('485.7')+F('226.1')
log('ZIM',z23,'FY23 residual outside three named sales drivers',dr-drivers)
log('ZIM',z23,'FY23 group sales delta',dr)
log('ZIM',z23,'FY23 OP adding back impairment only',o+F('2034.9')+F('28.5'))
for year,cash,principal,interest,capex in [(2022,'6110.1','1449.4','221.0','345.5'),(2023,'1020','1713.1','380.7','115.7')]:
    assert F(cash)==F(z['cfo' if year==2023 else 'cfoPrior'])
    log('ZIM',z23,str(year)+' operating cash less principal repaid and paid interest',F(cash)-F(principal)-F(interest))
    log('ZIM',z23,str(year)+' also less acquisitions and capitalized expenditures',F(cash)-F(principal)-F(interest)-F(capex))
log('ZIM','ZIM2022Q','Q3 2022 lease liabilities',F('3020.0')+F('1424.7'))
log('ZIM','ZQ1 ZQ2','Q2 2022 sequential realized freight',delta(3596,3848),'%')
log('ZIM','ZIM2023F','2023 change from rates at 2022 quantity',F((1203-3240)*3380,1000))
log('ZIM','ZIM2023F','2023 change from quantity at 2023 rates',F((3281-3380)*1203,1000))
log('ICL','ICL2022Q','Q3 2022 potash segment less internal and other in nine months',2600-148-310)
log('ICL','ICL2023F','FY23 external potash revenue delta',1693-2710)
log('ICL','ICL2023F','FY23 CIF delta',delta(393,682),'%')
log('ICL','ICL2023F','FY23 reported potash sales volume delta',delta(4683,4499),'%')
assert F(annual['ICL2023F']['cfo']) + 125 - 10 == F(annual['ICL2024F']['cfoPrior']) == 1710
log('ICL','ICL2023F ICL2024Y','2023 OCF on recast classification',1595+125-10)
log('ICL','ICL2023F ICL2024Y','2024 OCF on earlier classification',1468-122+17)
log('ICL','ICL2024F','FY24 OCF change with consistent comparative',delta(1468,1710),'%')
log('ICL','ICL2023F ICL2024F','FY24 OCF change with invalid splice',delta(1468,1595),'%')
log('ICL','ICL2025Y','FY25 adjusted operating profit',580+54+131+28+80)
log('ICL','ICL2025Y','FY24 adjusted operating profit',775+57+35+4+2)
log('ICL','ICL2025Y','FY25 margin change with prior-year water provision alone added back',100*(F(580+80,7153)-F(775,6841)),'pp')
log('ICL','ICL2025Y','FY25 adjusted margin change',100*(F(873,7153)-F(873,6841)),'pp')
log('Tefron','T06','Q3 2006 margin change',100*(F(5324,39001)-F(4330,40007)),'pp')
log('Tefron','T06Y','Q4 2006 growth',delta(50007,45999),'%')
log('Tefron','T07Q1','Q1 2007 margin change',100*(F(4990,48751)-F(7489,49367)),'pp')
log('Tefron','T07Q1 T07Q3','Q2 2007 sales derived from year to date',F(119721-48751-30347,1000))
log('Tefron','T07Q1 T06Y','Q2 2007 sales needed at May guidance approximation',F(188104-49367-39001-50007,1000)*F(88,100))
log('Tefron','T07F','FY07 sales change',delta(158614,188104),'%')
log('Tefron','T07Y T07F','Nike and Victoria decline relative to total sales decline',100*F(16800+10500,188104-158614),'%')
log('Tefron','T07F','FY07 margin change',100*(F(1752,158614)-F(25883,188104)),'pp')
log('Tefron','T07F','FY07 OP change',F(19467-42960-17715+17077,1000))
log('Tefron','T07F','Q4 2007 OP after adding obsolete inventory back',F(-2756+700,1000))
for origin,name in [('2006-11-07','T06'),('2007-02-20','T06Y'),('2007-05-07','T07Q1'),('2007-07-05','T07')]:
    log('Tefron',name+' T07Q3',origin+' to reported Q3 loss',(date(2007,11,15)-date.fromisoformat(origin)).days,'days')
log('Tefron','T09Y','Rights plus private placement gross proceeds',F(2867+1133,1000))
log('Lipman','LC','FY05 reported sales growth',delta(2354,1806),'%')
log('Partner','PARTY','FY12 cellular service revenue change',delta(3592,4248),'%')
log('Partner','PARTY','FY12 cellular operating profit change',delta(742,1287),'%')
save('bridges.csv',results)
