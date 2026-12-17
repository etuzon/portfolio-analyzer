"""Run maintained v6 calculations with only in-memory reports and no application data."""
import os
import tempfile
from datetime import date
from unittest.mock import patch

from evidence import HERE, normalized

isolated = tempfile.TemporaryDirectory(prefix='f011-replay-')
os.environ.update(CONFIG_PATH=str(HERE.parents[2] / 'config.example.yaml'), DATA_DIR=isolated.name)
with (patch('app.alerts.AlertStore'), patch('app.local_portfolio.LocalPortfolioStore'),
      patch('app.auth.AuthStore')):
    from app import main
from app.outlook_scoring import OUTLOOK_MODEL_VERSION, evaluation_contract, observed_direction

assert OUTLOOK_MODEL_VERSION == 'report-outlook-v6'
assert evaluation_contract()['version'] == 'peer-revenue-margin-v1'


def report(record):
    cik = record['cik']
    sic = record.get('sic')
    profile = dict(cik=cik, name=record.get('name', cik), sic=sic, industry=f'SIC {sic}')
    source = {'income_statement': {'annualReports': normalized(record)}}
    rows = main._annual_report_rows(source, 6, date.fromisoformat(record['filed'])) if record.get('facts') else []
    if not rows or rows[0]['fiscal_date'] != record['end']:
        rows = []
    return dict(symbol=cik, profile=profile, reports=rows, latest=rows[0] if rows else {},
                provider_status={'sec': 'ok'}, summary={'years': len(rows)})


def forecast(reports, cik, peers, day):
    assert peers and cik not in peers and len(set(peers)) == len(peers)
    def load(key, n, cutoff):
        assert cutoff == day.isoformat()
        return reports[key]
    with patch.object(main, '_finance_report_payload', load):
        return main._company_outlook_payload(cik, dict(peers=peers, as_of_date=day.isoformat(), save_prediction=False))


def direction(companies):
    return observed_direction(companies[0], companies[1:], evaluation_contract())
