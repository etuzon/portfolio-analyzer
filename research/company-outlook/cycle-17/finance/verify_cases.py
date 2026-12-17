"""Tie two hand-read sets of SEC statements (USD thousands) to exposed predictions."""
import csv
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(file):
    with file.open() as fp:
        return list(csv.DictReader(fp))


def pair(row, prefix="reported_"):
    return (int(row[prefix+"sales"]), int(row[prefix+"op"]))


def splice(fy, new, old):
    return tuple(a+b-c for a,b,c in zip(fy, new, old))


def margin(pair):
    return 100*Fraction(pair[1],pair[0])


def main():
    reports = {r['id']:r for r in read(HERE/'filing_checks.csv')}
    predictions = {int(r['cik']):r for r in read(HERE.parent/'ledger.csv')
                   if r['year']=='2023' and r['horizon']=='future'}
    for prefix, cik in [('sri',1043337), ('fslr',1274494)]:
        first, second, q2, q3, outcome = (reports[prefix+str(j)] for j in range(5))
        assert all(r['public'][:10] <= '2023-12-12' for r in (first,second,q2,q3))
        assert '2023-12-12' < outcome['public'][:10] <= '2025-06-30'
        assert pair(q2) == pair(q3,'prior_')
        now = splice(pair(second), pair(q3), pair(q2))
        before = splice(pair(first), pair(q2), pair(q2,'prior_'))
        trailing = margin(now) - margin(before)
        latest = margin(pair(q3,'q3_')) - margin(pair(q2,'q3_'))
        change = margin(pair(outcome)) - margin(pair(outcome,'prior_'))
        wip = [100*Fraction(int(r['wip']), int(r['q3_sales'])) for r in (q2,q3)]
        r = predictions[cik]
        for field,v in [('forecast_delta',trailing), ('delta',change)]:
            assert abs(Fraction(r[field])-v)<Fraction(1,10**10)
        for field,v in [('early',trailing), ('q3own',latest), ('actual',change)]:
            assert int(r[field]) == int(v < Fraction(-1,2))
        assert int(r['wip']) == int(wip[1] > wip[0])
        print(first['issuer'], "trailing, Q3, FY change in pp and WIP/sales (%) in Q3 2022, Q3 2023",
              [round(float(v),5) for v in (trailing,latest,change,*wip)])


if __name__ == '__main__':
    main()
