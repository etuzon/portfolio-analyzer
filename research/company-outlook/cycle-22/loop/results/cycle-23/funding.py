"""Transparent conditional liquidity arithmetic. Amounts in millions of US dollars."""
import csv
from decimal import Decimal as D
from pathlib import Path

reserve = sum(map(D, ('216.8','35','300','1.7','130','10','4','10.7','50.3')))
assert reserve == D('758.5')
assert D('299.6')+D('34.2')+D('1.7')==D('335.5')
core = (D('612.8')+D('70.4')+215)/9
assert core == D('99.8')
assert D('213.8')+300-D('137.6')==D('376.2')
assert D('213.8')+305-D('137.6')==D('381.2')
rows = []
for label, releases, tax, costs in [
    ('core, no tax receipt',0,0,[300,400]),
    ('core with tax receipt',0,300,[300,400]),
    ('pension included and tax separate',130,300,[300,400]),
    ('both pension and tax already in use',130,0,[300,400]),
    ('historical cash use less Boeing support',0,0,[12*core]),
    ('high monthly use',0,0,[12*120]),
    ('historical, restructuring overlaps',35,0,[12*core]),
    ('historical, lower Q4 use',100,0,[12*core]),
]:
    for annual in costs:
        envelope = 2000-reserve+releases
        rows.append(dict(scenario=label,proforma=2000,gross_reserve=reserve,release=releases,
                         envelope=envelope,annual_use=annual,assumed_added_tax_cash=tax,
                         residual=envelope-annual+tax,
                         months_if_smooth_and_no_later_receipt=round(envelope*12/annual,4) if not tax and annual>envelope else ''))
with Path(__file__).with_name('funding.csv').open('w',newline='') as f:
    w = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
