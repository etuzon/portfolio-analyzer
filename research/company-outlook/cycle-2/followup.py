"""Read sealed forward calls. Optional later public checks save a new local snapshot."""
import argparse
import csv
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from unittest.mock import patch

import httpx
import collect
import evidence
from engine import report
from evaluate import grade
from evidence import CACHE, FORWARD, HERE, digest, extract, pack, read, save
from forecast import entries, predictions, save_rows, verify_seal
from metrics import paired

HISTORY = CACHE / 'followups'


def frozen():
    verify_seal('forward')
    receipt = json.loads((HERE / 'forward-record.json').read_text())
    assert datetime.fromisoformat(receipt['recorded_utc']).date() == FORWARD
    assert digest(HERE / 'forward.sha256') == receipt['forecast_sha256']
    assert digest(HERE / 'forward.py') == receipt['script_sha256']
    calls = list(predictions('forward'))
    assert len(calls) == len({r['cik'] for r in calls}) == receipt['pending']
    return calls


def retrieve(ciks, folder):
    # Snapshot each run separately. Never refresh the original research inputs.
    with (patch.object(collect, 'CACHE', folder),
          httpx.Client(headers={'User-Agent':os.environ.get('SEC_USER_AGENT','Accounts Manager public financial research')},
                       timeout=45) as client):
        for cik in sorted(ciks):
            collect.fetch(client, cik, collect.FACTS.format(cik))
    with (folder / 'observations.csv').open() as file:
        return {r[0]: r[-1] for r in csv.reader(file)}


def observation(cik, checksum, folder, today):
    with patch.object(evidence, 'CACHE', folder):
        record, = extract((cik, [dict(year=2026, cik=cik)], 'actual', checksum))
    if record.get('filed') and record['filed'] > today.isoformat():
        raise ValueError('future evidence')
    return record


def review(calls, records, today):
    baseline = {(2026, r['cik']): report(r) for r in read(HERE/'forward-baseline.jsonl.gz')}
    actuals = {}
    for r in records:
        if r['year'] != 2026 or (2026, r['cik']) in actuals:
            raise ValueError('wrong year or duplicate identity')
        if r.get('filed') and not FORWARD.isoformat() < r['filed'] <= today.isoformat():
            raise ValueError('invalid publication date')
        actuals[2026, r['cik']] = r, report(r)
    trials, results = [], []
    for call in calls:
        outcome = grade(call, baseline, actuals)
        if outcome['actual']:
            trials.append({**call, 'actual':outcome['actual']})
        elif today < FORWARD + timedelta(days=450):
            outcome['status'] = 'pending_' + outcome['status']
        results.append(outcome)
    counts = Counter(r['status'] for r in results)
    stats = [dict(model=k, **paired(trials, k)) for k in ['v6','margin','neutral','persistence','cash']] if trials else []
    return results, counts, stats


def previously_observed():
    fixed = {}
    for receipt in sorted(HISTORY.glob('*/complete.json')):
        hashes = json.loads(receipt.read_text())
        for name, sha in hashes.items():
            assert digest(receipt.parent / name) == sha
        assert hashes['forward.sha256'] == digest(HERE/'forward.sha256')
        for record in read(receipt.parent/'observed.jsonl.gz'):
            if record.get('facts'):
                previous = fixed.setdefault(record['cik'], record)
                if previous != record:
                    raise ValueError('prior observations disagree')
    return fixed


def run(refresh):
    calls = frozen()
    ciks = {k for r in calls for k in [r['cik'], *r['peers'].split()]}
    if not refresh:
        folder, today, fixed = CACHE, FORWARD, {}
        hashes = {r['cik_or_quarter']:r['sha256_raw_json_or_sub_txt'] for r in entries('sources.csv')}
    else:
        stamp = datetime.now(timezone.utc)
        today = stamp.date()
        if today <= FORWARD:
            raise ValueError('the next observation must be later than the forecast day')
        fixed = previously_observed()
        folder = HISTORY / stamp.strftime('%Y%m%dT%H%M%SZ')
        folder.mkdir(parents=True)
        hashes = retrieve(ciks - fixed.keys(), folder) if ciks - fixed.keys() else {}
    actuals = [fixed[cik] if cik in fixed else observation(cik, hashes[cik], folder, today) for cik in sorted(ciks)]
    results, counts, stats = review(calls, actuals, today)
    if not refresh:
        assert not stats and len(results) == len(calls)
        save_rows('forward-initial-check.csv', results)
    else:
        pack(folder / 'observed.jsonl.gz', actuals)
        save_rows(folder / 'grades.csv', results)
        if stats:
            save_rows(folder / 'metrics.csv', stats)
        save(folder / 'forward.sha256', (HERE / 'forward.sha256').read_bytes())
        files = {p.name:digest(p) for p in folder.iterdir() if not p.name.endswith('.gz') or p.name=='observed.jsonl.gz'}
        save(folder/'complete.json', json.dumps(files, sort_keys=True, indent=2).encode())
    print(today.strftime('%d/%m/%Y'), dict(counts))
    for model in stats:
        print(model['model'], model['hits'], '/', model['n'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh', action='store_true', help='new public SEC observation after the freeze date')
    run(parser.parse_args().refresh)
