"""Exercise the research ledger with fictitious future releases. Never write real grades."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import followup
from engine import main
from evidence import HERE, digest, read
from forecast import entries
from followup import frozen, review


class Clock(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2027, 3, 31, tzinfo=timezone.utc)


def fake(cik, old):
    revenue = int(old['revenue'])
    return dict(cik=cik, year=2026, end='2026-12-31', filed='2027-02-16', accession='synthetic',
                facts=[['Revenues','2025-01-01','2025-12-31',revenue],
                       ['Revenues','2026-01-01','2026-12-31',revenue],
                       ['NetIncomeLoss','2026-01-01','2026-12-31',revenue/10]])


def run():
    before = digest(HERE / 'forward-predictions.csv')
    calls = frozen()
    ciks = {r['cik'] for r in calls}
    assert all(set(c['peers'].split()) <= ciks for c in calls)
    original = {r['cik']: followup.report(r)['latest'] for r in read(HERE / 'forward-baseline.jsonl.gz')
                if r['cik'] in ciks}
    made_up = {k: fake(k, v) for k,v in original.items()}
    today = Clock.now().date()
    with patch.object(main, 'datetime', Clock), patch.object(followup,'datetime',Clock):
        missing = calls[0]['peers'].split()[0]
        records = [r if k!=missing else dict(cik=k, year=2026, reason='no_next_annual_by_deadline')
                   for k, r in made_up.items()]
        results, counts, stats = review(calls, records, today)
        assert results[0]['status'].startswith('pending_peer_') and results[0]['actual']==''
        assert counts['graded'] == sum(missing not in [r['cik'], *r['peers'].split()] for r in calls)
        for invalid in [dict(records[0], filed='2027-04-01'), dict(records[0], filed='2026-12-12'), records[-1]]:
            try:
                review(calls, [invalid, *records[1:]], today)
            except ValueError:
                continue
            raise AssertionError('invalid observation accepted')
        with TemporaryDirectory() as tmp, patch.object(followup,'HISTORY',Path(tmp)):
            with (patch.object(followup, 'retrieve', lambda keys, path: dict.fromkeys(keys)),
                  patch.object(followup, 'observation', lambda key, *args: made_up[key])):
                followup.run(refresh=True)
            assert followup.previously_observed()==made_up
            path, = Path(tmp).glob('*/grades.csv')
            grades = list(entries(path))
            assert len(grades)==len(calls) and all(g['actual']=='neutral' for g in grades)
            path.write_text('corrupt')
            try:
                followup.previously_observed()
            except AssertionError:
                pass
            else:
                raise AssertionError('changed results accepted')
    assert before == digest(HERE / 'forward-predictions.csv')
    print('Synthetic missing peer, invalid dates, duplicate, reload, tamper and outcome checks passed.')


if __name__ == '__main__':
    run()
