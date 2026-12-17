"""Separate reconciliation of the company's lease sensitivity, USD thousands."""
from csv import DictReader
from decimal import Decimal as D
from planning import HERE, keep

with (HERE / 'israel_inputs.csv').open() as src:
    vals = {(r['field'], r['period']):D(r['value']) for r in DictReader(src)
            if r['company'] == "Ham-Let" and r['units'] == "USD_000"}
out = []
for metric in ('op_cash', 'op_profit'):
    current, old, alt = vals[metric,'2019'], vals[metric,'2018'], vals[metric + '_no_ifrs16','2019']
    out.append(dict(metric=metric, unit="USD_000", reported_2018=old, reported_2019=current,
                    without_ifrs16_2019=alt, ifrs16_effect=current-alt, change_reported=current-old,
                    change_ex_ifrs16=alt-old))
keep('leases.csv',out)
