"""Freeze a prospective research ledger with the same May macro input convention."""
from datetime import datetime, timezone
import json

from evidence import HERE, FORWARD, digest, save
from forecast import LABOR, make_calls, verify_seal, predictions

if __name__ == '__main__':
    # BLS, released 05/06/2026 at 08:30 ET. Stored separately from historical vintages.
    # https://www.bls.gov/news.release/archives/empsit_06052026.htm
    LABOR[2026] = 4.3
    path = HERE / 'forward-record.json'
    if not path.exists() and datetime.now(timezone.utc).date() != FORWARD:
        raise ValueError('cannot backdate a new forward ledger')
    make_calls('forward')
    verify_seal('forward')
    receipt = dict(model='report-outlook-v6', candidate='margin-confirm-v1',
                   outcome='peer-revenue-margin-v1', forecast_sha256=digest(HERE / 'forward.sha256'),
                   script_sha256=digest(HERE / 'forward.py'), pending=len(list(predictions('forward'))),
                   validation_credit=0)
    if path.exists():
        record = json.loads(path.read_text())
        recorded = datetime.fromisoformat(record.pop('recorded_utc'))
        assert recorded.date() == FORWARD and record == receipt
    else:
        receipt['recorded_utc'] = datetime.now(timezone.utc).isoformat()
        save(path, (json.dumps(receipt, indent=2)+'\n').encode())
