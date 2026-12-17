"""Historical Finnish challenge. This program has no path to outcome files."""
import csv
from datetime import date, datetime
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CUTOFF = date(2023, 12, 12)
NAMES = ('q3', 'nine', 'stock', 'annual', 'trailing', 'always', 'never')


def read(file):
    with (ROOT/file).open(encoding='utf8') as handle:
        return list(csv.DictReader(handle))


def display(x):
    return '' if x is None else f'{float(x):.6f}'


def margin(sales, op):
    if sales <= 0:
        raise ValueError("Revenue is not positive")
    return 100 * op / sales


def warning(r):
    x = {k: F(v) for k, v in r.items() if k not in ('id', 'issuer', 'scope') and v != ''}
    if r['id'] == '6':
        assert x == {'comparable': 0}
        return {}
    assert len(x) == 23 and min(x['stock23'], x['stock22']) >= 0

    def m(period):
        return margin(x[period+'s'], x[period+'p'])

    def trailing(fiscal, old, new):
        return margin(*(x[fiscal+k] - x[old+k] + x[new+k] for k in ('s', 'p')))

    if r['id'] == '12':
        # No annual column in Nokia's Q3 statement. Reconcile to Q4 amounts on FY2022 p14.
        assert x['oldf22s'] == x['n22s']+7449 and x['oldf22p'] == x['n22p']+882
        assert x['oldf21s'] == x['n21s']+6414 and x['oldf21p'] == x['n21p']+740
    tie = all(x['old'+k+v] == x[k+v] for k in ('n22', 'f22', 'f21') for v in ('s', 'p'))
    assert tie == bool(x['comparable'])
    diffs = dict(q3=m('q23')-m('q22'), nine=m('n23')-m('n22'),
                 stock=None, annual=None, trailing=None)
    if tie:
        diffs.update(stock=100*(x['stock23']/x['q23s']-x['stock22']/x['q22s']),
                     annual=m('f22')-m('f21'),
                     trailing=trailing('f22', 'n22', 'n23')-trailing('f21', 'n21', 'n22'))
    flags = {k: '' if v is None else int(v > 0 if k == 'stock' else v < F(-1, 2))
             for k, v in diffs.items()}
    return {**{k+'_pp': display(v) for k,v in diffs.items()}, **flags, 'always': 1, 'never': 0}


def predict():
    origin = read('input.csv')
    assert [int(r['id']) for r in origin] == list(range(1, 13))
    expected = {(r['id'], t) for r in origin if r['id'] != '6'
                for t in ('Q32022','FY2022','Q32023')}
    for r in read('input_sources.csv'):
        expected.remove((r['id'], r['period']))
        d = datetime.strptime(r['published'], '%d/%m/%Y').date()
        yr = int(r['period'][-4:])
        period_end = date(yr, 12, 31) if r['period'].startswith('FY') else date(yr, 9, 30)
        assert period_end < d <= CUTOFF and (d - period_end).days < 100
        assert r['unit'] == 'EUR million'
    assert not expected
    return [{'id': r['id'], 'issuer': r['issuer'], **warning(r)} for r in origin]


if __name__ == '__main__':
    rows = predict()
    with (ROOT/'warning.csv').open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
