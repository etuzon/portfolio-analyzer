"""Isolated daily market fixtures. No provider network, credentials or account data."""

from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app import technical_analysis as ta
from app.technical_patterns import alert_values, indicators, pattern_events


def candle(i, close=100, **updates):
    return dict(
        {
            "date": (date(2025, 1, 1) + timedelta(days=i)).isoformat(),
            "open": close,
            "high": close + 1,
            "low": close - 1,
            "close": close,
            "volume": 100,
        },
        **updates,
    )


def sessions(end, count):
    days = [end]
    for _ in range(count - 1):
        days.append(ta._previous(days[-1]))
    return days[::-1]


class FixtureCache(dict):
    def set(self, key, value):
        self[key] = value


def alpha(end, count=160):
    days = sessions(end, count)
    daily = {
        day.isoformat(): {
            "1. open": "100",
            "2. high": "101",
            "3. low": "99",
            "4. close": "100",
            "5. adjusted close": "100",
            "6. volume": "100",
            "7. dividend amount": "0",
            "8. split coefficient": "1",
        }
        for day in days
    }
    daily[end.isoformat()].update({"2. high": "103", "4. close": "102", "5. adjusted close": "102"})
    cache = FixtureCache(
        {
            "av:overview:ABC": {
                "Symbol": "ABC",
                "Currency": "USD",
                "AssetType": "Common Stock",
                "Exchange": "NYSE",
            },
            "av:prices:ABC": {"Meta Data": {"2. Symbol": "ABC"}, "Time Series (Daily)": daily},
        }
    )
    provider = SimpleNamespace(name="alpha_vantage", cache=cache)
    return SimpleNamespace(providers=[provider]), cache


def test_session_holidays_and_cutoff():
    assert ta.completed_session(datetime(2026, 7, 6, 16, 14, tzinfo=ta.NY)) == date(2026, 7, 2)
    assert ta.completed_session(datetime(2026, 7, 6, 16, 15, tzinfo=ta.NY)) == date(2026, 7, 6)
    assert ta.completed_session(datetime(2026, 12, 25, 18, tzinfo=ta.NY)) == date(2026, 12, 24)


@pytest.mark.parametrize("close,hit", [(99, 0), (100, 0), (101, 0), (102, 1)])
def test_intraday_touch_tie_or_confirmed_close(close, hit):
    rows = indicators([candle(i) for i in range(20)] + [candle(20, close, high=103)])
    markers = pattern_events(rows)
    assert alert_values(rows, markers)["technical_breakout"] == hit
    assert [e["level"] for e in markers if e["rule"] == "breakout"] == [101] * hit
    if hit:
        later = indicators(rows + [candle(21, 100)])
        (event,) = [x for x in pattern_events(later) if x["rule"] == "breakout"]
        assert event["confirmed_on"] == rows[-1]["date"] and event["status"] == "failed"
        assert event["status_date"] == later[-1]["date"]


def test_developing_hammer_lifecycle():
    bars = [candle(0, 105), candle(1, 103), candle(2, 101), candle(3, 100, open=99, low=96)]

    def hammer(extra):
        return next(m for m in pattern_events(indicators(bars + extra)) if m["rule"] == "hammer")

    assert hammer([])["status"] == "developing"
    assert hammer([candle(4, 95)])["status"] == "failed"
    assert hammer([candle(i) for i in range(4, 9)])["status"] == "expired"
    event = hammer([candle(4, 101), candle(5, 102)])
    assert event["date"] == event["confirmed_on"] == candle(5)["date"]
    assert event["anchor"] == bars[-1]["date"]


def test_causal_double_top_no_backdating_and_neckline():
    closes = [94, 96, 98, 100, 98, 96, 97, 100, 98, 96, 94]
    rows = indicators([candle(i, c) for i, c in enumerate(closes)])

    def tops(n):
        return [m for m in pattern_events(rows[:n]) if m["rule"] == "double_top"]

    assert not tops(9)
    assert tops(10)[0]["status"] == "developing"
    (event,) = tops(11)
    assert event["level"] == 95 and event["invalidation"] == 101
    assert event["date"] == rows[10]["date"] and event["anchor"] == rows[7]["date"]
    assert alert_values(rows, tops(11))["technical_double_top"] == 1


def test_warmup_and_wilder_true_range():
    bars = [candle(i, 100, high=102, low=99) for i in range(35)]
    rows = indicators(bars)
    assert rows[13]["atr14"] is None and rows[14]["atr14"] == 3
    assert rows[32]["signal"] is None and rows[33]["signal"] == 0
    assert rows[-1]["rsi14"] is None and rows[-1]["relative_volume"] == 1
    assert rows[-1]["upper"] == rows[-1]["lower"] == 100
    bars[15].update(open=105, high=107, low=104, close=106)
    bars[18]["volume"] = None
    rows = indicators(bars)
    assert rows[15]["true_range"] == 7 and rows[15]["atr14"] == pytest.approx(46 / 14)
    assert rows[15]["rsi14"] == 100
    assert "technical_volume_spike" not in alert_values(rows, pattern_events(rows))


def test_history_integrity_and_actions():
    end = date(2026, 7, 20)
    raw = [(d, [99, 101, 98, 100, 25, 0, 1, 100]) for d in sessions(end, 10)]
    raw[1][1][4] = 0
    raw[2][1][6] = 2
    raw[3][1][5] = 0.5
    raw[5][1][1] = 90
    raw[6][1][0] = None
    raw[7][1][:4] = [99] * 4
    del raw[4]
    groups, reasons = ta.split_history(raw, end)
    assert [len(g) for g in groups] == [2, 2, 2]
    assert groups[0][1]["volume"] is None and groups[1][1]["dividend"] == 0.5
    assert reasons == {"invalid_bar", "action", "missing_volume"}
    with pytest.raises(ValueError):
        ta.split_history(raw + raw, end)
    assert ta.split_history(raw[:1] + raw[-1:], end)[1] == {"gap"}


def test_identity_staleness_and_shared_alerts(monkeypatch):
    end = date(2026, 7, 20)
    hub, cache = alpha(end)
    monkeypatch.setattr(ta, "completed_session", lambda now: end)
    reading = ta.analyze(hub, "ABC", "NYSE")
    assert reading["state"] == "ok" and reading["study"]["forecast"] is None
    assert any(m["rule"] == "breakout" and m["confirmed_on"] == reading["as_of"] for m in reading["markers"])
    assert ta.technical_alerts(hub, "ABC", "NYSE")["technical_breakout"] == 1
    assert ta.technical_alerts(hub, "ABC", "NASDAQ") == {}
    assert ta.technical_alerts(hub, "ABC", "TASE") == {}
    cache["av:prices:ABC"]["Time Series (Daily)"][end.isoformat()]["1. open"] = None
    assert ta.analyze(hub, "ABC", "US")["state"] == "stale"
    assert ta.technical_alerts(hub, "ABC", "US") == {}
    cache["av:overview:ABC"]["Currency"] = "EUR"
    assert ta.analyze(hub, "ABC", "US")["reasons"] == ["unverified"]


def test_yahoo_fields_not_filled_from_close(monkeypatch):
    end = date(2026, 7, 20)
    monkeypatch.setattr(ta, "completed_session", lambda now: end)
    stamp = [datetime.combine(d, datetime.min.time(), ta.NY).timestamp() for d in sessions(end, 3)]
    result = {
        "meta": {
            "symbol": "ABC",
            "exchangeName": "NMS",
            "exchangeTimezoneName": ta.NY.key,
            "dataGranularity": "1d",
            "currency": "USD",
            "instrumentType": "EQUITY",
        },
        "timestamp": stamp,
        "indicators": {
            "quote": [{"open": [101, None, 101], "high": [102] * 3, "low": [99] * 3, "close": [100] * 3}],
            "adjclose": [{"adjclose": [100] * 3}],
        },
    }
    provider = SimpleNamespace(
        name="yahoo_finance",
        cache={
            "technical:yahoo_finance:ABC:session": str(end),
            "technical:yahoo_finance:ABC": {"chart": {"result": [result]}},
        },
    )
    data = ta.analyze(SimpleNamespace(providers=[provider]), "ABC", "NASDAQ")
    assert [r["segment"] for r in data["series"]] == [1, 2]
    assert "missing_volume" in data["reasons"] and "invalid_bar" in data["reasons"]

    # A reported split remains relevant to locally supplied chart prices
    # even if the provider omits that date and its candle entirely.
    result["events"] = {"splits": {"missing": {"date": stamp.pop(1)}, "future": {"date": stamp[-1] + 86400}}}
    for group in result["indicators"].values():
        for values in group[0].values():
            values.pop(1)
    updated = ta.analyze(SimpleNamespace(providers=[provider]), "ABC", "NASDAQ")
    assert updated["action_dates"] == [sessions(end, 3)[1].isoformat()]
    assert updated["series"] == data["series"]
    assert updated["snapshot"] == data["snapshot"]
    result["events"] = {"capitalGains": {"gain": {"date": stamp[-1]}}}
    distribution = ta.analyze(SimpleNamespace(providers=[provider]), "ABC", "NASDAQ")
    assert distribution["action_dates"] == []
    assert "action" in distribution["reasons"]


def test_http_permissions_replay_and_snapshot_conflict(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    end = date(2026, 7, 20)
    hub, cache = alpha(end)
    monkeypatch.setattr(ta, "completed_session", lambda now: end)
    monkeypatch.setattr(main, "hub", lambda: hub)
    session = {"user": {"role": "Viewer", "must_change_password": False}, "csrf_token": "test"}
    monkeypatch.setattr(main, "auth_store", SimpleNamespace(session=lambda _: None))
    client = TestClient(main.app)
    path = "/api/security/technical"
    assert client.get(path + "?symbol=ABC").status_code == 401
    monkeypatch.setattr(main.auth_store, "session", lambda _: session)
    assert client.get(path + "?symbol=ABC&side=oops").status_code == 422
    data = client.get(path + "?symbol=ABC").json()
    assert "predictions" not in data["study"]["horizons"][0]
    assert data["study"]["horizons"][0]["prediction_count"] > 0
    summary = client.get(path + "?symbol=ABC&summary=true").json()
    assert len(summary["series"]) == 1 and "study" not in summary
    url = path + "/archive?symbol=ABC&snapshot=" + data["snapshot"]
    headers = {"X-CSRF-Token": "test"}
    assert client.post(url, headers=headers).status_code == 403
    session["user"]["role"] = "Operator"
    assert client.post(url).status_code == 403
    assert client.post(url, headers=headers).json()["created"]
    assert not client.post(url, headers=headers).json()["created"]
    cache["av:prices:ABC"]["Time Series (Daily)"][end.isoformat()]["2. high"] = "105"
    assert client.post(url, headers=headers).status_code == 409


def test_exact_decimal_wick_range_and_atr_bin():
    bars = [candle(i, c) for i, c in enumerate([105, 104, 103])]
    bars.append(candle(3, 100.01, open=100, high=100.02, low=99.98))
    assert "hammer" in {m["rule"] for m in pattern_events(indicators(bars))}
    bars = [candle(i, 100, low=100, high=100.01) for i in range(15)]
    bars.append(candle(15, 100, low=100, high=100.02))
    assert "atr_spike" in {m["rule"] for m in pattern_events(indicators(bars))}
    rows = indicators([candle(i, 100.01, low=100.01, high=100.02) for i in range(30)])
    assert ta.technical_study([rows])["setup"]["group"] == "0-1"


def test_partial_snapshot_cannot_confirm_after_the_session(monkeypatch):
    end = date(2026, 3, 4)
    hub, cache = alpha(end)
    monkeypatch.setattr(ta, "completed_session", lambda now: end)
    hub.providers[0].api_key = "fixture"
    hub.providers[0].base = "fixture"
    hub.providers[0]._get_json = lambda *args, **kwargs: cache["av:prices:ABC"]
    meta = cache["av:prices:ABC"]["Meta Data"]
    meta["3. Last Refreshed"] = "2026-03-04 12:14:31"
    assert ta.technical_alerts(hub, "ABC", "NYSE") == {}
    assert ta.analyze(hub, "ABC", "NYSE")["as_of"] == "2026-03-03"
    meta["3. Last Refreshed"] = "2026-03-04 16:00:00"
    assert ta.technical_alerts(hub, "ABC", "NYSE")["technical_breakout"] == 1


def test_partial_responses_do_not_block_retry_and_verified_results_are_reused():
    now = datetime(2026, 12, 24, 16, 15, tzinfo=ta.NY)
    provider = SimpleNamespace(name="yahoo_finance", cache=FixtureCache(), calls=[])
    provider._refresh_slot = lambda *args: True

    def get(url, params, key, force_refresh):
        provider.calls.append(url)
        ts = now.replace(hour=12, minute=59) if len(provider.calls) == 1 else now.replace(hour=13, minute=0)
        result = {
            "meta": {
                "symbol": "ABC",
                "exchangeName": "NMS",
                "exchangeTimezoneName": ta.NY.key,
                "regularMarketTime": ts.timestamp(),
                "dataGranularity": "1d",
                "currency": "USD",
                "instrumentType": "EQUITY",
            },
            "timestamp": [ts.timestamp() - 86400, ts.timestamp()],
            "indicators": {
                "quote": [{"open": [100] * 2, "high": [102] * 2, "low": [99] * 2, "close": [101] * 2}],
                "adjclose": [{"adjclose": [101] * 2}],
            },
        }
        provider.cache.set(key, {"chart": {"result": [result]}})
        return provider.cache[key]

    provider._get_json = get
    hub = SimpleNamespace(providers=[provider])
    assert [ta.analyze(hub, "ABC", "NASDAQ", now=now)["state"] for _ in range(3)] == ["stale", "ok", "ok"]
    assert len(provider.calls) == len(provider.cache) == 2


@pytest.mark.parametrize(
    "day,hour,minute,complete",
    [(24, 12, 59, False), (24, 13, 0, True), (23, 13, 0, False), (23, 15, 59, False), (23, 16, 0, True)],
)
def test_provider_cutoffs_follow_exchange_early_closes(monkeypatch, day, hour, minute, complete):
    print_time = datetime(2026, 12, day, hour, minute, tzinfo=ta.NY)
    end = print_time.date()
    expected = end if complete else ta._previous(end)
    assert ta.completed_session(print_time) == ta._previous(end)
    assert ta.completed_session(print_time.replace(hour=16, minute=15)) == end
    assert ta._alpha_cutoff({"3. Last Refreshed": print_time.strftime("%Y-%m-%d %H:%M:%S")}, end) == expected
    result = {
        "meta": {
            "symbol": "ABC",
            "exchangeName": "NMS",
            "exchangeTimezoneName": ta.NY.key,
            "regularMarketTime": print_time.timestamp(),
            "dataGranularity": "1d",
            "currency": "USD",
            "instrumentType": "EQUITY",
        },
        "timestamp": [print_time.timestamp()],
        "indicators": {
            "quote": [{"open": [100], "high": [102], "low": [99], "close": [101]}],
            "adjclose": [{"adjclose": [101]}],
        },
    }
    monkeypatch.setattr(ta, "_session_payload", lambda *_: {"chart": {"result": [result]}})
    assert len(ta._yahoo(None, "ABC", end)[1]) == int(complete)


def test_all_pattern_families_match_alerts_at_first_confirmation_without_later_data():
    import random

    from app.technical_patterns import RULES

    rng = random.Random(14)
    days = sessions(date(2026, 12, 23), 2500)
    bars, close = [], 100
    for day in days:
        opening = round(close * rng.uniform(0.985, 1.015), 2)
        close = round(opening * rng.uniform(0.965, 1.035), 2)
        bars.append(
            {
                "date": day.isoformat(),
                "open": opening,
                "close": close,
                "high": round(max(opening, close) * rng.uniform(1, 1.015), 2),
                "low": round(min(opening, close) * rng.uniform(0.985, 1), 2),
                "volume": rng.randrange(50, 500),
            }
        )
    confirmations = {}
    for event in pattern_events(indicators(bars)):
        if event["confirmed_on"]:
            confirmations.setdefault(event["rule"], event)
    assert confirmations.keys() == RULES.keys()
    for rule, event in confirmations.items():
        i = days.index(date.fromisoformat(event["confirmed_on"]))
        rows = indicators(bars[: i + 1])
        current = pattern_events(rows)
        assert alert_values(rows, current)["technical_" + rule] == 1
        assert any(
            m["rule"] == rule and m["date"] == event["date"] and m["status"] == "confirmed" for m in current
        )
        previous = rows[:-1]
        assert not alert_values(previous, pattern_events(previous)).get("technical_" + rule)
