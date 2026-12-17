"""Exploratory target-only diagnostic, independent of the sealed model outputs."""
from evidence import HERE, read
from engine import report
from forecast import predictions, entries, save_rows


def probe(group):
    before = {(str(r['year']), r['cik']): r for r in read(HERE / f'{group}-baseline.jsonl.gz')}
    calls = []
    for row in predictions(group):
        data = before[row['year'],row['cik']]
        latest = report(data)['latest']
        op, expense = latest['operating_income'], latest['interest_expense']
        if op is None or expense is None or expense <= 0:
            continue
        calls.append(dict(year=row['year'], cik=row['cik'], op=op, expense=expense, cover=op/expense,
                          v6=row['v6'], stress='neutral' if op < expense and row['v6']=='positive' else row['v6']))
    save_rows(f'{group}-interest.csv', calls)


if __name__ == '__main__':
    for group in ('early', 'final'):
        probe(group)
