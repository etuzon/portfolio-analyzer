"""Synthetic grid from raw USD statements. Freeze decimal expectations before running v6."""
from decimal import Decimal as D
from itertools import product
import sys

from forecast import confirm, entries, forecast, hypotheses, main, member, origin, save_rows

PEER = (10000, 10, 10, 30, '1.2')


def amounts(sales, margin, cash, debt, liquidity):
    # Both constant peers have sales 10,000, net income 1,000, OCF 1,500,
    # capex 500, long-term debt 3,000, current assets 1,200 and liabilities 1,000.
    return dict(sales=sales, income=D(str(margin))*sales/100, ocf=500+D(cash)*sales/100,
                capex=500, debt=D(debt)*sales/100, assets=D(liquidity)*1000, liabilities=1000)


def oracle(row):
    sales, income, ocf, capex, debt, assets, liabilities = map(D, row.values())
    margin = income*100/sales
    components = [
        (6 + (sales/100-100)*D('.3'), 12),
        (5 + (income/10-100)/6, 10),
        (5 + (margin-10)/4, 10),
        (D('2.5') + ((ocf-capex)*100/sales-10)/6, 5),
        (1 + (30-debt*100/sales)/30, 2),
        (D('.5') + (assets/liabilities-D('1.2'))*D('.625'), 1),
        (D('2.5') + (margin-10)/2, 5)]
    total = sum(round(min(D(limit), max(D(0), value)), 1) for value, limit in components)
    score = round(total*100/45, 1)
    v6 = 'negative' if score < 35 else 'positive' if score >= 65 else 'neutral'
    agrees = (v6=='positive' and margin>D('10.5')) or (v6=='negative' and margin<D('9.5'))
    return dict(expected_score=score, expected_v6=v6, expected_margin=v6 if agrees else 'neutral')


def inputs():
    cases = []
    for vals in product([6000,8000,9000,10000,11000,12000,14000], [-5,5,9.5,10,10.5,15,25],
                        [-5,10,25], [0,30,60], ['0.4','1.2','2']):
        row = amounts(*vals)
        cases.append({**row, **oracle(row)})
    save_rows('simulations.csv', cases)


def mock_report(cik, row):
    annual = [dict(fiscalDateEnding='2018-12-31', filingDate='2019-02-15', reportedCurrency='USD',
                   totalRevenue=10000, netIncome=1000),
              dict(fiscalDateEnding='2019-12-31', filingDate='2020-02-15', reportedCurrency='USD',
                   totalRevenue=row['sales'], netIncome=row['income'], operatingCashFlow=row['ocf'],
                   capitalExpenditures=row['capex'], longTermDebt=row['debt'],
                   totalCurrentAssets=row['assets'], totalCurrentLiabilities=row['liabilities'])]
    reports = main._annual_report_rows({'income_statement': {'annualReports':annual}}, 6, origin(2020))
    return dict(profile={'cik':cik, 'sic':'3559', 'industry':'SIC 3559'}, symbol=cik, reports=reports, latest=reports[0])


def run():
    peers = ['2','3']
    reports = {k:mock_report(k, amounts(*PEER)) for k in peers}
    cases = list(entries('simulations.csv'))
    assert len({tuple(list(r.values())[:7]) for r in cases}) == len(cases) >= 1000
    outcomes = []
    for i, row in enumerate(cases, 1):
        reports['1'] = mock_report('1', row)
        result = forecast(reports, '1', peers, origin(2020))
        calls = hypotheses(result['direction'], [member(reports[k]) for k in ['1',*peers]], 2020, '3559')
        observed = result['score'], calls['v6'], calls['margin']
        expected = float(row['expected_score']), row['expected_v6'], row['expected_margin']
        assert observed == expected, (i, row, observed)
        outcomes.append(dict(case=i, score=observed[0], v6=observed[1], margin=observed[2], passed=True))
    save_rows('simulation-results.csv', outcomes)
    for field in ('debt','ocf','capex','liabilities','assets','income','sales'):
        reports['1'] = mock_report('1', {**amounts(*PEER), field:None})
        assert forecast(reports, '1', peers, origin(2020))['score'] is None
    for sign, v6 in [(1,'positive'),(-1,'negative')]:
        for delta, expected in [(0,'neutral'),(.5,'neutral'),(.5+1e-11,'neutral'),(.5+1e-9,v6)]:
            assert confirm(v6, sign*delta, .5) == expected
        assert confirm(v6, None, .5) is None
    print(len(outcomes), 'grid cases passed, plus missing and equality checks')


if __name__ == '__main__':
    inputs() if sys.argv[1] == 'freeze' else run()
