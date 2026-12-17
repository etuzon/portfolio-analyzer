"""Manual spot checks against original SEC HTML tables, read 15/12/2026."""
from csv import DictWriter
from decimal import Decimal as D
from pathlib import Path
from audit import read, old

# Issuer, observation date, dollar multiplier, observed sales, operating profit,
# September inventory, nine months sales and op, raw materials, finished goods, service parts.
data = [
    ('0001081745', 'FY', 2021, 1, 11460265, 964988),
    ('0001081745', 'Q3', 2022, 1, 3859627, 458003, 74540, 9978782, 416779),
    ('0001081745', 'FY', 2022, 1, 14016928, 827321),
    ('0001081745', 'Q3', 2023, 1, 4248429, 345555, 95170, 12693692, 925942),
    ('0001081745', 'FY', 2023, 1, 16886381, 1107469),
    ('0001081745', 'FY', 2024, 1, 18018373, -173505),
    ('0000082020', 'Q3', 2022, 1000, 66457, 19047, 17652, 177858, 42512, 4361, 2391, 10900),
    ('0000082020', 'Q3', 2023, 1000, 74878, 23800, 23778, 215638, 66452, 7271, 3153, 13354),
    ('0000082020', 'FY', 2024, 1000, 317721, 124923),
    ('0001463101', 'Q3', 2022, 1000, 634713, 135441, 146451, 1606201, 291301, 42125, 104326),
    ('0001463101', 'Q3', 2023, 1000, 551082, 117989, 174114, 1988216, 455972, 28497, 145617),
    ('0001463101', 'FY', 2024, 1000, 1330383, 77292),
]
comparatives = {
    ('0001081745','Q3',2022):dict(prev_ytd_sales=8716227,prev_ytd_op=825918),
    ('0000082020','FY',2024):dict(prev_sales=281330,prev_op=85422),
    ('0001463101','FY',2024):dict(prev_sales=2290786,prev_op=445741),
}
keys=['sales','op','inventory','ytd_sales','ytd_op','raw','finished','service_parts']
names={'0001081745':'Intellinetics','0000082020':'United States Lime & Minerals','0001463101':'Enphase Energy'}
sources={}
for file in ('inputs','later'):
    me={r['acc']:r for r in read(file+'_facts')}
    for line in read(file,old):
        sources[line['cik'],line['period'],int(line['year'])]=line|me.get(line['acc'],{})
out=[]
verified=0
for cik,period,y,scale,*values in data:
    source=sources[cik,period,y]
    figures=dict(zip(keys,values))
    if 'raw' in figures:
        assert figures['inventory']==figures['raw']+figures['finished']+figures.get('service_parts',0)
    figures.update(comparatives.get((cik,period,y),{}))
    for field,num in figures.items():
        if field=='service_parts':
            continue
        tag=field+'_net' if field in ('raw','finished') and cik=='0000082020' else field
        assert D(source[tag])==num*scale,(cik,y,period,tag,num,source[tag])
        verified+=1
    out.append(dict(issuer=names[cik],cik=cik,period=period,year=y,USD_per_unit=scale,
                    filed=source['filed'],accession=source['acc'],url=source['url'],**figures))
with Path(__file__).with_name('originals.csv').open('w',newline='') as f:
    w=DictWriter(f,fieldnames=list(dict.fromkeys(k for r in out for k in r)),lineterminator='\n')
    w.writeheader()
    w.writerows(out)
print(len(out),'SEC reports',verified,'direct checks plus inventory component reconciliations')
