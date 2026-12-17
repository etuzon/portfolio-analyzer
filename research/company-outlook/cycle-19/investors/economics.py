"""Independent arithmetic on deliberately selected decisions. No forecasts, tuning or live data."""
import csv
from pathlib import Path
from decimal import Decimal as D
from datetime import date

ROOT=Path(__file__).resolve().parent
with (ROOT/'sources.csv').open() as f:
    sources={r['id'] for r in csv.DictReader(f)}
out=[]
def put(source,metric,value,units):
    assert set(source.split('+')) <= sources and D(str(value)).is_finite()
    out.append([source,metric,f'{value:.6f}',units])
data={}
with (ROOT/'amounts.csv').open() as f:
    for row in csv.DictReader(f):
        assert None not in row and None not in row.values()
        issuer,period=row['issuer'],row['period']
        key=(issuer,period)
        assert key not in data
        data[key]=r={k:D(v) for k,v in list(row.items())[4:] if v}
        label=f'{issuer} {period}'
        def emit(name,v,u):put(row['source'],label+' '+name,v,u)
        assert r['sales']>0
        emit('reported operating margin',100*r['op']/r['sales'],'pct')
        if 'gross' in r:
            emit('gross margin',100*r['gross']/r['sales'],'pct')
        if 'diluted_m' in r:
            x=r['owner_income']/r['diluted_m']
            # Compare the attributable amount with the numerator printed in the EPS note.
            eps_note=D({'2023':'59.954','2024':'36.424','2025':'42.711'}[period])
            gap=abs(x-r['reported_diluted_eps'])
            assert (gap>=D('0.005'))==(period=='2023')
            emit('EPS note numerator less owner income',eps_note-r['owner_income'],'USDm')
            emit('EPS note numerator per diluted share',eps_note/r['diluted_m'],'USD')
            for basis,n in [('owner',r['owner_income']),('note',eps_note)]:
                # Printed inputs in thousands may each be rounded by half a thousand.
                upper=(n+D('.0005'))/(r['diluted_m']-D('.0005'))
                emit('upper EPS after input rounding '+basis,upper,'USD')
            emit('owner profit per diluted share',x,'USD')
        if 'late_1' in r:
            gap=r['late_1']+r['late_2']+r['late_3']-r['late_stated']
            assert gap== (D('0.001') if period=='2022' else D(0))
            emit('ageing component excess over published total',gap,row['unit'])
        if 'cash_ppe' in r:
            x=r['cfo']-r['cash_ppe']
            if issuer=='MER':
                x-=r['cash_intangibles']  # Cash interest already in CFO.
            emit('after cash capital spending',x,row['unit'])
            x-=r['lease_principal']
            if issuer=='BSEL':
                x-=r['financing_interest']
            emit('after cash capital spending lease principal and interest',x,row['unit'])
for k in ['sales','op']:
    for y in ['2024','2025']:
        assert sum(data['BSEL',f'Q{i}_'+y][k] for i in [1,2,3])==data['BSEL','9m_'+y][k]
def calc(source):
    def save(label,num,unit='USDm'):
        put(source,label,num,unit)
    return save
def margin(r):return r['op']/r['sales']
b23,b24,b25=[data['BSEL',str(y)] for y in range(2023,2026)]
for year,previous,current in [(2024,b23,b24),(2025,b24,b25)]:
    delta=100*(margin(current)-margin(previous))
    assert delta<D('-0.5')
    put(f'B{year%100}','BSEL change '+str(year),delta,'pp')
for first,second,period in [('B23Q','B24Q','Q3'),('B25Q1','B25Q1','Q1'),('B25Q2','B25Q2','Q2'),('B24Q','B25Q3','Q3'),('B25Q3','B25Q3','9m')]:
    yr=2024 if second=='B24Q' else 2025
    diff=margin(data['BSEL',f'{period}_{yr}'])-margin(data['BSEL',f'{period}_{yr-1}'])
    put(first+'+'+second,'BSEL change '+period+' '+str(yr),100*diff,'pp')
a=calc('B20Q1+B20H+B20Q3+B21')
base=data['BSEL','2019']['sales']
actual=data['BSEL','2020']['sales']
assert D('48.806')+D('33.386')==D('82.192') and D('82.192')+D('26.468')==D('108.660')
for stage,booked in [('H2','82.192'),('Q4','108.660')]:
    a('2020 '+stage+' low end of remaining sales',base*D('0.80')-D(booked))
    a('2020 '+stage+' high end of remaining sales',base*D('0.85')-D(booked))
    a('2020 '+stage+' actual remaining sales',actual-D(booked))
a('2020 realized annual sales change',100*(actual/base-1),'pct')
a('2020 actual less guidance midpoint',actual-base*D('.825'))
a('2020 Q1 margin change',100*(D('4.761')/D('48.806')-D('6.934')/D('38.900')),'pp')
a('2020 Q1 change without prior bargain gain',100*(D('4.761')/D('48.806')-D('3.227')/D('38.900')),'pp')
a('2020 Q2 change',100*(D('3.127')/D('33.386')-D('4.837')/D('42.204')),'pp')
a=calc('B23+B24')
assert D('45.218')+D('.002')==D('45.220')
for op,r,year in [(D('22.745'),b23,2023),(D('48.446'),b24,2024)]:
    a(f'Operating margin before property per board {year}',100*op/r['sales'],'pct')
    a(f'Board property attribution {year}',r['op']-op)
a('2023 net disposal lines',D('83.364')-D('19.471'))
a('2023 other property vs board gap',D('65.627')-D('83.364')+D('19.471'))
a('2023 land receipts net of taxes and costs paid in year',D('82.903')-D('17.881')-D('3.293'))
a('2023 dividend beyond operating cash less capex interest and lease',D('45.220')-(D('18.633')-D('5.544')-D('5.148')-D('0.547')))
a('2024 operating profit needed to avoid reported event',(margin(b23)-D('0.005'))*b24['sales'])
a=calc('B24a+B24+B25')
assert 169+74==243 and 185+84==269
a('Increased schedule for 2025',269-243)
for year,variable,fixed in [(2024,D('122.386'),D('88.325')),(2025,D('148.476'),D('109.380'))]:
    r=data['BSEL',str(year)]
    a(f'Revenue less allocated costs less operating profit {year}',r['sales']-variable-fixed-r['op'])
a('Fixed cost increase including consolidation',D('109.380')-D('88.325'))
a('Fixed cost increase before consolidation',D('35.260')+D('71.374')-D('23.093')-D('63.983'))
a('Variable cost increase in engines from table',D('59.886')-D('37.761'))
cm=1-D('122.386')/b24['sales']
a('2024 average contribution rate diagnostic',cm*100,'pct')
a('2024 extra volume revenue at 2024 mix covering 8m additional fixed costs',8/cm)
target=margin(b24)-D('0.005')
shortfall=b25['sales']*target-b25['op']
a('Additional profit to avert FY25 margin event at actual sales',shortfall)
a('Additional fixed-unit price to avert event',shortfall/(1-target))
a('Additional volume sales at 2024 mix to avert event',shortfall/(cm-target))
a('FY25 margin excluding expected fire compensation only',100*(b25['op']-D('3.224'))/b25['sales'],'pct')
a('Underlying 2025 sales after acquisition subtraction',b25['sales']-D('26.133'))
a('Underlying 2025 operating profit after acquisition subtraction',b25['op']-D('5.565'))
a('Underlying margin after acquisition subtraction',100*(b25['op']-D('5.565'))/(b25['sales']-D('26.133')),'pct')
a('FY25 operating profit benefit from smaller ECL expense',b24['credit_expense']-b25['credit_expense'])
a('Overdue balance increase',b25['late_stated']-b24['late_stated'])
a('Derecognized balance contraction',b24['bank_transfers']-b25['bank_transfers'])
a('Loss needed at fixed FY24 sales for half point',D('.005')*b24['sales'])
a('Implied share of 2024 unprovided overdue balance',100*D('.005')*b24['sales']/b24['late_stated'],'pct')
a('Turbine Standard net cash paid',D('33.300')-D('0.368')-D('0.036'))
assert D('32.932')+D('8.233')-D('23.399')==D('17.766')
assert D('62.697')-D('0.676')==D('62.021')
a('Equity placement gross',D('0.296300')*675,'ILSm')
a('Existing holder relative dilution from issuance alone',100*D('0.296300')/(D('9.472')-D('0.383')),'pct')
a('Cash balance change before issuance and minor flows',D('30.177')-D('23.951')-D('5.386')-D('0.845')-D('32.896')-D('15.410')-D('7.465')-D('1.533'))
assert -D('57.309')+D('62.021')+D('0.485')+D('0.372')-D('0.250')+D('0.192')==D('5.511')
for tax in (D('0.20'),D('0.30')):
    a(f'TS ten month operating return proxy at {tax} tax',100*D('5.565')*(1-tax)/(D('32.932')+D('8.233')+D('0.925')+D('3.658')-D('0.036')),'pct')
for lab,now,old in [('Hebrew B','32.214','32.023'),('English B','39.380','32.023'),('Hebrew C','39.380','44.938'),('English C','32.214','44.938')]:
    put('B25+B25en',lab+' change',D(now)-D(old),'USDm')
put('B25Q2+B25','Q2 publication to annual publication',(date(2026,3,25)-date(2025,8,17)).days,'days')
put('B23L+B23Q','Land disclosure to Q3 publication',(date(2023,11,29)-date(2023,8,29)).days,'days')
a=calc('M22+M23')
a('Equity cushion under waiver before cures',D('76.762')-75,'ILSm')
a('After-tax loss of equity as share of over 120 day balances exhausting cushion',100*D('1.762')/D('8.166'),'pct')
a('Operating improvement 2023 before fair value',D('38.936')-D('22.524'),'ILSm')
for y,total,current,oldest,allowance in [(2021,'94.138','73.301','9.519','4.371'),(2022,'93.897','75.962','8.166','1.758'),(2024,'118.900','104.096','5.462','3.274'),(2025,'126.040','95.193','5.952','3.262')]:
    emit=calc('M22' if y<2024 else 'M25')
    emit(f'Mer separate allowance {y}',D(allowance),'ILSm')
    emit(f'Mer overdue {y}',D(total)-D(current),'ILSm')
    emit(f'Mer over 120 days as share of overdue {y}',D(oldest)*100/(D(total)-D(current)),'pct')
for year,reported,received in [(2023,'41.306','36.000'),(2024,'70.161','57.000'),(2025,'90.104','82.595')]:
    put('M25','Mer project D '+str(year)+' cumulative gap',D(reported)-D(received),'EURm')
a=calc('W07')
assert 270-111==159 and 1079-570==509
a('FlightSafety incremental profit per net fixed assets',100*159/509,'pct')
a('FlightSafety unbridged fixed asset movement',570+1635-923-1079)
a('FlightSafety incremental profit per excess capex',100*159/(1635-923),'pct')
a=calc('W94+W96+F96')
a('USAir preferred annual dividend',D('358')*D('0.0925'))
a('USAir writedown',358-D('89.5'))
a=calc('W93+W94')
a('Capital Cities after tax gain',(630-D('172.50'))*D('.65'))
a('Capital Cities forgone gross appreciation',10*(D('85.25')-63))
a('Capital Cities gross appreciation on sale proceeds',100*(D('85.25')/63-1),'pct')
a=calc('W07+W08')
a('ConocoPhillips 2008 price less cost',4398-7008)
a('ConocoPhillips price gap as share of position cost',100*(4398/7008-1),'pct')
a('ConocoPhillips change in shares',84896273-17508700,'shares')
with (ROOT/'calculations.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['source','calculation','result','unit'])
    w.writerows(out)
