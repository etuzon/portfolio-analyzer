"""Offline checks of the historical publisher-specific extractors."""
import csv
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from scripts import public_issuer_reports as reports


MICROSOFT = b"""
REDMOND, Wash. &mdash; April 29, 2026 &mdash;
<table>
<tr><td>MICROSOFT CORPORATION</td><td>INCOME STATEMENTS</td></tr>
<tr><td>(In millions, except per share amounts) (Unaudited)</td></tr>
<tr><td>Three Months Ended March 31,</td><td>Nine Months Ended March 31,</td></tr>
<tr><td>2026</td><td>2025</td><td>2026</td><td>2025</td></tr>
<tr><th>Revenue:</th></tr>
<tr><th>Total revenue</th><td>82,886</td><td>70,066</td><td>241,832</td><td>205,283</td></tr>
<tr><th>Operating income</th><td>38,398</td><td>32,000</td><td>114,634</td><td>94,205</td></tr>
<tr><th>Net income</th><td>$31,778</td><td>$25,824</td><td>$97,983</td><td>$74,599</td></tr>
</table>
"""
APPLE = b"""Apple Inc.
CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS (Unaudited)
(In millions, except number of shares, which are reflected in thousands, and per-share amounts)
Three Months Ended Twelve Months Ended
September 26, September 27, September 26, September 27,
2026 2025 2026 2025
Net sales:
Total net sales (1)
114,477 102,466 478,834 416,161
Operating income 35,631 32,427 158,063 133,050
Net income $ 30,711 $ 27,466 $ 132,175 $ 112,010
"""


def test_msft_quarter_and_comparative_exclude_ytd():
    assert reports.extract("MSFT", 4, MICROSOFT) == ((82886, 38398, 31778), (70066, 32000, 25824))


@pytest.mark.parametrize("before,after", [
    (b"March 31", b"March 30"), (b"2026</td><td>2025", b"2025</td><td>2026"),
    (b"millions", b"thousands"), (b"MICROSOFT", b"OTHER"), (b"Three Months", b"Six Months"),
    (b"April 29", b"April 28"), (b"82,886", b""), (b"31,778", b"(31,778)"),
    (b"Net income", b"Adjusted net income"), (b"70,066", b"70.066"),
])
def test_header_or_value_drift_fails_closed(before, after):
    with pytest.raises(ValueError):
        reports.extract("MSFT", 4, MICROSOFT.replace(before, after))


def test_ambiguous_statement():
    with pytest.raises(ValueError):
        reports.extract("MSFT", 4, MICROSOFT + MICROSOFT)


def test_apple_split_line_quarter_and_exact_dates(monkeypatch):
    monkeypatch.setattr(reports.subprocess, "run", lambda *a, **kw: SimpleNamespace(stdout=APPLE))
    assert reports.extract("AAPL", 6, b"fixture") == ((114477, 35631, 30711), (102466, 32427, 27466))
    with pytest.raises(ValueError):
        reports.extract("AAPL", 2, b"fixture")


def test_meta_first_quarter_compact_markup():
    page = b"""<span class="evergreen-news-date-text">April 29, 2026</span>
    <table><tr><td>META PLATFORMS, INC.</td></tr><tr><td>CONDENSED CONSOLIDATED STATEMENTS OF INCOME</td></tr>
    <tr><td>(In millions, except per share amounts)</td><td>(Unaudited)</td></tr>
    <tr><td>Three Months Ended March 31,</td><td>2026</td><td>2025</td></tr>
    <tr><td>Revenue</td><td>$ 56,311</td><td></td><td>$ 42,314</td></tr>
    <tr><td>Income from operations</td><td>22,872</td><td>17,555</td></tr>
    <tr><td>Net income</td><td>26,773</td><td>16,644</td></tr></table>"""
    assert reports.extract("META", 4, page) == ((56311, 22872, 26773), (42314, 17555, 16644))


def test_no_redirect(tmp_path, monkeypatch):
    monkeypatch.setattr(reports.time, "sleep", lambda _: None)
    def redirect(request):
        return httpx.Response(302, headers={"Location": "https://other.invalid/"})
    with httpx.Client(transport=httpx.MockTransport(redirect)) as client, pytest.raises(ValueError):
        reports.download(client, reports.release("META", 0)[-1], tmp_path / "page")
    assert not (tmp_path / "page").exists()


def test_mismatched_comparative_blocks_csv_and_preserves_prior_run(tmp_path, monkeypatch):
    monkeypatch.setattr(reports, "ROOT", tmp_path)
    monkeypatch.setattr(reports, "DATES", {"MSFT": reports.DATES["MSFT"]})
    monkeypatch.setattr(reports, "download", lambda *a: b"synthetic")
    monkeypatch.setattr(reports, "extract", lambda *a: ((1, 2, 3), (1, 2, 3)))
    reports.run()
    prior, = tmp_path.glob("*/quarterly.csv")
    before = prior.read_bytes()
    monkeypatch.setattr(reports, "extract", lambda *a: ((1, 2, 3), (1, 2, 4)))
    with pytest.raises(ValueError, match="prior quarter differs"):
        reports.run()
    assert list(tmp_path.glob("*/quarterly.csv")) == [prior] and prior.read_bytes() == before


def test_exported_historical_sample_has_only_reviewed_releases():
    path = Path(__file__).resolve().parents[1] / "docs/public-issuer-reports/quarterly.csv"
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len({row["release_url"] for row in rows}) == 21
    assert {row["issuer"] for row in rows} == {"AAPL", "MSFT", "META"}
    for issuer in reports.DATES:
        series = [row for row in rows if row["issuer"] == issuer]
        assert len(series) == 7
        for i, row in enumerate(series):
            end = reports.period(issuer, i)
            released, fy, q, url = reports.release(issuer, i)
            assert row["release_url"] == url
            assert row["quarter_end"] == end.strftime("%d/%m/%Y")
            assert row["fiscal_period"] == f"FY{fy} Q{q}"
            assert row["released"] == released.strftime("%d/%m/%Y")
            assert end < released < datetime(2026, 12, 12).date()
            assert row["statement_url"].startswith(("https://www.apple.com/newsroom/pdfs/"
                                                    if issuer == "AAPL" else url))
            assert len(row["statement_sha256"]) == len(row["release_sha256"]) == 64
