"""Retrospective illustrations. No future outcomes or independent sample access."""
from csv import DictReader
from decimal import Decimal as D
from planning import HERE, keep


def calculate():
    with (HERE / 'israel_inputs.csv').open() as file:
        rows = list(DictReader(file))
    data = {(r['company'], r['period'], r['field']): (D(r['value']), r['units']) for r in rows}
    assert len(data) == len(rows)
    out = []

    def get(day, k, unit='USD_000'):
        value, basis = data[issuer, str(day), k]
        assert value.is_finite() and unit == basis
        return value

    def result(field, unit, amount, period):
        out.append(dict(company=issuer, period=period, measure=field, unit=unit,
                        value=amount.quantize(D('0.0001'))))

    issuer = 'Ham-Let'
    for y in (2018, 2019):
        assert sum(get(y, k) for k in ('raw', 'wip', 'finished')) == get(y, 'total_stock')
        for k in ('gross_profit', 'op_profit', 'finished'):
            result(k + '_to_annual_sales', 'pct', 100 * get(y, k) / get(y, 'sales'), y)
    for k in ('sales', 'finished', 'op_profit'):
        result(k + '_change', 'pct', 100 * (get(2019, k) / get(2018, k) - 1), '2019 vs 2018')
    for k in ('gross_profit', 'op_profit', 'finished'):
        result(k + '_to_annual_sales_change', 'pp',
               100 * (get(2019, k)/get(2019, 'sales') - get(2018, k)/get(2018, 'sales')), '2019 vs 2018')
    for k in ('op_cash', 'finance_expense'):
        result(k + '_change', 'USD_m', (get(2019, k) - get(2018, k))/1000, '2019 vs 2018')
    issuer = 'Gilat'
    result('op_profit_before_restructuring_only', 'USD_m',
           (get(2015, 'op_profit') + get(2015, 'restructuring')) / 1000, 2015)
    issuer = 'Ormat Technologies'
    for k in ('electricity_gp', 'product_gp', 'group_gp'):
        result(k + '_change', 'pp', get(2017, k, 'pct') - get(2016, k, 'pct'), '2017 vs 2016')
    k = 'product_backlog_including_ytd'
    result('reported_backlog_change_unequal_dates', 'USD_m',
           get('26/02/2018', k, 'USD_m') - get('27/02/2017', k, 'USD_m'), '26/02/2018 vs 27/02/2017')
    issuer = 'ISCAR group'
    result('implied_equity_at_same_terms', 'USD_bn',
           100*get('05/07/2006', 'cost', 'USD_bn') / get('05/07/2006', 'stake', 'pct'), '05/07/2006')
    return out


if __name__ == '__main__':
    keep('israel_results.csv', calculate())
