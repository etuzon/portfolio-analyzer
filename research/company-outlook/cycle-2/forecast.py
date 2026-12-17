"""Create immutable paired calls before opening their outcomes. No live writes."""
import csv
from datetime import date, timedelta
import io
from itertools import batched, groupby
from math import log
from statistics import median
import sys

from evidence import HERE, digest, origin, read, save
from engine import direction, forecast, main, report
from app.outlook_scoring import OUTLOOK_METRICS, exceeds_tolerance

LABOR = {int(r['year']): float(r['may_unemployment_sa_pct'])
         for r in csv.DictReader((HERE / 'labor.csv').read_text().splitlines())}
RULES = {'sales': ('revenue_growth_percent', 1), 'earnings': ('net_income_growth_percent', 0),
         'margin': ('profit_margin_percent', .5), 'cash': ('free_cash_flow_margin_percent', 0),
         'leverage': ('debt_to_revenue_percent', 0), 'liquidity': ('current_ratio', 0),
         'change': ('net_margin_change_percent', 0), 'service': ('interest_coverage', 0)}
VARIANTS = ['v6', 'margin', 'neutral', 'persistence', 'sales', 'earnings', 'cash', 'leverage',
            'liquidity', 'change', 'service', 'sector', 'cycle', 'other_peers']


def display(day):
    if isinstance(day, str):
        day = date.fromisoformat(day)
    return day.strftime('%d/%m/%Y')


def save_rows(name, rows):
    text = io.StringIO()
    columns = dict.fromkeys(k for r in rows for k in r)
    writer = csv.DictWriter(text, fieldnames=list(columns), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    save(HERE / name, text.getvalue().encode())


def entries(name):
    with (HERE / name).open() as file:
        yield from csv.DictReader(file)


def predictions(group):
    return entries(f'{group}-predictions.csv')


def check_hashes(name):
    for line in (HERE / name).read_text().splitlines():
        expected, filename = line.split('  ')
        if digest(HERE / filename) != expected:
            raise ValueError('changed input: ' + filename)


def verify_seal(group):
    check_hashes('protocol.sha256')
    check_hashes(f'{group}.sha256')


def confirm(v6, delta, threshold):
    if delta is None:
        return None
    if v6 == 'positive' and exceeds_tolerance(delta, threshold):
        return v6
    if v6 == 'negative' and exceeds_tolerance(-delta, threshold):
        return v6
    return 'neutral'


def member(data):
    company = main._outlook_company(data['symbol'], data)
    latest = data['latest']
    op, interest = latest.get('operating_income'), latest.get('interest_expense')
    company['interest_coverage'] = op / interest if op is not None and interest and interest > 0 else None
    company['gaps'] = [key for key, *_ in OUTLOOK_METRICS if company.get(key) is None]
    return company


def comparable(company):
    return company['revenue_growth_percent'] is not None and company['net_margin_percent'] is not None


def hypotheses(v6, companies, year, sic):
    calls = dict(v6=v6, neutral='neutral', persistence=direction(companies))
    for variant, (key, boundary) in RULES.items():
        values = [c[key] for c in companies]
        spread = None if None in values else values[0] - median(values[1:])
        if variant == 'leverage' and spread is not None:
            spread = -spread
        calls[variant] = confirm(v6, spread, boundary)
        calls[variant + '_spread'] = spread
    calls['sector'] = calls['cash'] if 10 <= int(sic[:2]) <= 39 else v6
    calls['cycle'] = None if year not in LABOR else (calls['cash'] if LABOR[year] >= 5 else v6)
    return calls


def make_calls(group):
    check_hashes('protocol.sha256')
    records = list(read(HERE / f'{group}-baseline.jsonl.gz'))
    key = lambda r: (r['year'], r['sic'])
    attempts, calls = [], []
    for (year, sic), cohort in groupby(sorted(records, key=key), key):
        rows = {r['cik']: r for r in cohort}
        reports = {k: report(v) for k, v in rows.items()}
        companies = {k: member(v) for k, v in reports.items()}
        day = origin(year)
        for number, batch in enumerate(batched(sorted(rows), 10), 1):
            for cik in batch:
                c = companies[cik]
                row = rows[cik]
                trial = dict(year=year, batch=f'{year}-{sic}-{number}', sic=sic, cik=cik, name=row['name'],
                             accession=row['accession'], gaps=' '.join(c['gaps']), unfiltered='', reason='')
                attempts.append(trial)
                if not comparable(c):
                    trial['reason'] = row.get('reason', 'no_comparable_baseline')
                    continue
                pool = [k for k, p in companies.items() if k != cik and comparable(p)]
                ordered = sorted(pool, key=lambda k: (abs(log(companies[k]['revenue'] / c['revenue'])), k))
                trial['unfiltered'] = ' '.join(ordered[:3])
                trial['unfiltered_scored'] = int(len(ordered) >= 2 and not c['gaps']
                                                  and all(not companies[k]['gaps'] for k in ordered[:3]))
                if c['gaps']:
                    trial['reason'] = 'target_missing_metrics'
                    continue
                complete = [k for k in ordered if not companies[k]['gaps']]
                if len(complete) < 2:
                    trial['reason'] = 'too_few_comparable' if len(ordered) < 2 else 'too_few_complete'
                    continue
                peers, alternative = complete[:3], sorted(complete)[:3]
                base = forecast(reports, cik, peers, day)
                alternate = forecast(reports, cik, alternative, day)
                assert base['score'] is not None and alternate['score'] is not None
                assert base['coverage']['usable_peer_count'] == len(peers)
                assert base['coverage']['available_weight'] == 45
                trial['reason'] = 'forecast'
                call = dict(year=year, batch=trial['batch'], as_of=display(day), deadline=display(day + timedelta(days=450)),
                            cik=cik, name=row['name'], sic=sic, fiscal=display(row['end']), filed=display(row['filed']),
                            accession=row['accession'], peers=' '.join(peers), score=base['score'],
                            confidence=base['confidence'], other_group=' '.join(alternative),
                            other_peers=alternate['direction'])
                call.update(hypotheses(base['direction'], [c, *(companies[p] for p in peers)], year, sic))
                calls.append(call)
    assert len(records) == len(attempts) == len({(r['year'], r['cik']) for r in attempts})
    save_rows(f'{group}-attempts.csv', attempts)
    save_rows(f'{group}-predictions.csv', calls)
    files = ['protocol.sha256', 'evidence.py', 'engine.py', 'forecast.py', 'evaluate.py', 'metrics.py',
             f'{group}-baseline.jsonl.gz', f'{group}-attempts.csv', f'{group}-predictions.csv']
    save(HERE / f'{group}.sha256', ''.join(f'{digest(HERE / f)}  {f}\n' for f in files).encode())
    print(group, len(attempts), 'attempts,', len(calls), 'sealed forecasts')


if __name__ == '__main__':
    make_calls(sys.argv[1])
