from types import SimpleNamespace

import pytest

from app import instrument_lookup


class ReferenceCache(dict):
    def get(self, key, *, require_fresh=False):
        assert require_fresh
        return super().get(key)

    def set(self, key, value):
        self[key] = value


def test_bond_reference_requires_exact_issue_and_formats_maturity(monkeypatch):
    calls = []
    fixture = {
        "cusip": "594918AM6",
        "symbol": "594918AM6-BOND",
        "bondType": "CORPORATE",
        "description": "Microsoft Corp. 5.3%, 02/08/2041",
        "maturityDate": "2041-02-08",
    }

    def document(url, settings):
        calls.append(url)
        return {"structured_data": [{**fixture, "cusip": "594918AX2"}, fixture]}

    monkeypatch.setattr(instrument_lookup, "fetch_research_document", document)
    hub = SimpleNamespace(cache=ReferenceCache())
    expected = {
        "name": "Microsoft Corp. 5.3%",
        "maturity_date": "2041-02-08",
        "instrument_type": "BOND",
        "source_url": "https://public.com/bonds/594918am6",
    }
    assert instrument_lookup.lookup_instrument(hub, "594918AM6", "", "STOCK") == expected
    assert instrument_lookup.lookup_instrument(hub, "US594918AM64", "MANUAL", "BOND") == expected
    assert instrument_lookup.lookup_instrument(hub, "594918AM6", "OTC", "BOND") == expected
    assert instrument_lookup.lookup_instrument(hub, "US594918AM64", "OTC", "STOCK") == expected
    assert instrument_lookup.lookup_instrument(hub, "594918AM6", "OTCMKTS", "BOND") == expected
    assert instrument_lookup.lookup_instrument(hub, "594918AM0", "", "BOND") == {}
    assert instrument_lookup.lookup_instrument(hub, "594918AM6", "NASDAQ", "BOND") == {}
    assert calls == [expected["source_url"]]


@pytest.mark.parametrize("market,instrument_type,expected", [
    ("", "STOCK", {"name": "Microsoft Corporation", "stock_market": "NASDAQ", "instrument_type": "STOCK"}),
    ("NASDAQ", "STOCK", {"name": "Microsoft Corporation", "stock_market": "NASDAQ", "instrument_type": "STOCK"}),
    ("NYSE", "STOCK", {}),
    ("NASDAQ", "ETF", {}),
])
def test_exchange_directory_uses_exact_ticker_exchange_and_type(monkeypatch, market, instrument_type, expected):
    def document(url, settings):
        if url.endswith("nasdaqlisted.txt"):
            return {"text": "Symbol|Security Name|Test Issue|ETF\nMSFTA|Prefix|N|N\nMSFT|Microsoft Corporation - Common Stock|N|N\n"}
        return {"text": "ACT Symbol|Security Name|Exchange|Test Issue|ETF\nMSFT|Test instrument|N|Y|N\n"}

    monkeypatch.setattr(instrument_lookup, "fetch_research_document", document)
    hub = SimpleNamespace(cache=ReferenceCache(), market_screener=lambda _: ([], {}))
    assert instrument_lookup.lookup_instrument(hub, "MSFT", market, instrument_type) == expected
