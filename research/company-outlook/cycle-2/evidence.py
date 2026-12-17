"""Reduce public Company Facts into portable, accession-specific v6 input fixtures."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from hashlib import sha256
import argparse
import csv
import gzip
import json
import sys

from collect import CACHE, HERE
from roster import panel

sys.path.insert(0, str(HERE.parents[2]))
from app.providers import SecCompanyFactsProvider, _sec_fact_rows

INCOME = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet',
          'GrossInvestmentIncomeOperating', 'InvestmentIncomeNet', 'NetIncomeLoss', 'ProfitLoss',
          'NetIncomeLossAvailableToCommonStockholdersBasic']
TAGS = INCOME + ['InterestIncomeExpenseNet', 'NoninterestIncome', 'NonoperatingIncomeExpense',
                 'NetCashProvidedByUsedInOperatingActivities', 'PaymentsToAcquirePropertyPlantAndEquipment',
                 'PaymentsToAcquireProductiveAssets', 'AssetsCurrent', 'LiabilitiesCurrent',
                 'LongTermDebt', 'LongTermDebtCurrent', 'LongTermDebtNoncurrent',
                 'OperatingIncomeLoss', 'InterestExpenseNonoperating', 'InterestExpenseDebt']
PROVIDER = object.__new__(SecCompanyFactsProvider)  # pure parser, no cache, service or session
FORWARD = date(2026, 12, 12)


def origin(year):
    return FORWARD if year == 2026 else date(year, 6, 30)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'will not replace different frozen evidence at {path}')
    else:
        with path.open('xb') as f:
            f.write(data)


def pack(path, records):
    data = ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n'
                   for r in records).encode()
    save(path, gzip.compress(data, compresslevel=9, mtime=0))


def read(path):
    with gzip.open(path, 'rt') as f:
        for line in f:
            yield json.loads(line)


def facts_for(record):
    # All retained facts belong to one original USD annual filing.
    annual = {}
    for tag, start, end, value in record.get('facts', []):
        fact = dict(form='10-K', fp='FY', accn=record['accession'], filed=record['filed'],
                    start=start, end=end, val=value)
        annual.setdefault(tag, {'units': {'USD': []}})['units']['USD'].append(fact)
    return {'cik': record['cik'], 'facts': {'us-gaap': annual}}


def normalized(record):
    if not record.get('facts'):
        return []
    cutoff = date.fromisoformat(record['filed'])
    source = PROVIDER._fundamentals_from_facts(facts_for(record), {}, cutoff)
    return source['income_statement']['annualReports']


def next_annual(anchors, baseline, start):
    valid = [r for r in anchors if 335 <= (date.fromisoformat(r['end']) - baseline).days <= 395
             and date.fromisoformat(r['filed']) <= start + timedelta(days=450)]
    if not valid:
        return {'reason': 'no_next_annual_by_deadline'}
    first = min(valid, key=lambda r: (r['end'], r['filed'], r['accn']))
    if first['filed'] <= start.isoformat():
        return {'reason': 'already_known'}
    return dict(end=first['end'], filed=first['filed'], accession=first['accn'])


def extract(job):
    cik, rows, mode, expected = job
    source = CACHE / (cik + '.gz')
    if not source.exists():
        if expected:
            raise ValueError(f'missing frozen source {cik}')
        return [dict(row, reason='no_source') for row in rows]
    raw = gzip.decompress(source.read_bytes())
    assert sha256(raw).hexdigest() == expected
    facts = json.loads(raw)
    assert str(facts['cik']).zfill(10) == cik
    annual = defaultdict(list)
    gaap = facts.get('facts', {}).get('us-gaap', {})
    for tag in TAGS:
        units = gaap.get(tag, {}).get('units', {})
        for item in units.get('USD') or units.get('usd') or ():
            if item.get('fp') == 'FY' and item.get('form') == '10-K' and item.get('accn'):
                annual[item['accn'], item['filed']].append(
                    [tag, item.get('start'), item['end'], item['val']])
    anchors = _sec_fact_rows(gaap, INCOME) if mode == 'actual' else []
    result = []
    for row in rows:
        year = row['year']
        if mode == 'actual':
            selected = next_annual(anchors, date(year-1, 12, 31), origin(year))
            record = dict(year=year, cik=cik, **selected)
        else:
            record = dict(row, filed=date.fromisoformat(row['filed']).isoformat(),
                          end=date.fromisoformat(row['end']).isoformat())
            assert record['filed'] <= origin(year).isoformat()
        if 'accession' in record:
            record['facts'] = annual.get((record['accession'], record['filed']), [])
            if not record['facts']:
                record['reason'] = 'no_original_facts'
        result.append(record)
    return result


def source_list():
    with (CACHE / 'observations.csv').open() as f:
        return {row[0]: row for row in csv.reader(f)}


def build(mode, grouping):
    sources = source_list()
    if mode == 'actual':
        # Release outcomes only against the exact set of pre-saved forecasts.
        from forecast import verify_seal, predictions
        verify_seal(grouping)
        roster = {(int(r['year']), cik) for r in predictions(grouping)
                  for cik in [r['cik'], *r['peers'].split()]}
    groups = defaultdict(list)
    for row in panel():
        if split(row['year']) != grouping:
            continue
        if mode == 'actual' and (row['year'], row['cik']) not in roster:
            continue
        groups[row['cik']].append(row)
    jobs = [(k, v, mode, sources[k][-1] if k in sources else None) for k, v in sorted(groups.items())]
    with ProcessPoolExecutor(5) as pool:
        items = [r for chunk in pool.map(extract, jobs, chunksize=4) for r in chunk]
    path = HERE / f'{grouping}-{mode}.jsonl.gz'
    pack(path, sorted(items, key=lambda r: (r['year'], r['cik'])))
    print(path.name, len(items), digest(path))


def split(year):
    return 'early' if year <= 2021 else 'final' if year < 2026 else 'forward'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('group', choices=['early', 'final', 'forward'])
    parser.add_argument('mode', choices=['baseline', 'actual'])
    args = parser.parse_args()
    if args.group == 'forward' and args.mode == 'actual':
        parser.error('forward outcomes are not due yet')
    build(args.mode, args.group)
