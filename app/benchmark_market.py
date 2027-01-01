"""Read-only benchmark evidence. Only market caches may be filled automatically."""
from bisect import bisect_right
from datetime import date
from functools import cached_property, partial
from math import isfinite

from .banner_catalog import CATALOG
from .benchmark import BENCHMARKS, MAX_LEVEL_AGE_DAYS, MAX_ROWS

# Existing index adapters use these exact price indexes, never an ETF proxy.
PROVIDER_SYMBOLS = {entry["id"]: entry["symbol"] for entry in BENCHMARKS if "symbol" in entry}
# TASE publishes these as gross total return indexes (index 142 and 137).
# https://market.tase.co.il/he/market_data/index/142/about
# https://market.tase.co.il/en/market_data/index/137/about
TASE_INDEXES = {"ta35", "ta125"}
PROVIDER_SYMBOLS.update({row["id"]: row["symbol"] for row in CATALOG if row["id"] in TASE_INDEXES})


def eligible_providers(key):
    return {"yahoo_finance"} if key in TASE_INDEXES else {"financial_modeling_prep", "yahoo_finance"}


def index_basis(key):
    return "total_return" if key in TASE_INDEXES else "price"


def _cache_name(provider, currency):
    # Israeli index levels are points, never the agorot-normalized price
    # of a similarly named TASE listing.
    return f"{provider.name}:index:ILS" if currency == "ILS" else provider.name


def _lookback(day):
    return date.fromordinal(max(1, day.toordinal() - MAX_LEVEL_AGE_DAYS))


def _covered(days, required):
    for target in required:
        index = bisect_right(days, target) - 1
        if index < 0 or days[index] < _lookback(target):
            return False
    return True


def index_prices(provider, symbol, start, end, currency):
    reader = getattr(provider, "index_prices", None)
    rows = reader(symbol, start, end, currency) if reader else provider.prices(symbol, start, end)
    return [row for row in rows if start <= row.date <= end and isfinite(row.close) and 0 < row.close <= 1e15]


def _fetch_index(providers, symbol, currency, start, end, required):
    # Only validated closes enter the market cache. A provider failure must
    # never discard local evidence or expose the provider's error body.
    for provider in providers:
        try:
            rows = index_prices(provider, symbol, start, end, currency)
            if not rows:
                continue
            if hasattr(provider, "cache"):
                name = _cache_name(provider, currency)
                provider.cache.set_prices(name, symbol, rows)
                rows = provider.cache.get_prices(name, symbol, start, end)
            if _covered(sorted(row.date for row in rows), required):
                break
        except Exception:
            continue


class BenchmarkMarket:
    def __init__(self, hub_factory, saved_fx):
        self.hub_factory = hub_factory
        self.saved_fx = saved_fx
        self.histories = None
        self.rates = {}
        self.gaps = {}
        self.jobs = {}

    @cached_property
    def hub(self):
        return self.hub_factory() if self.hub_factory else None

    def quote(self, code, day):
        if code == "ILS":
            return {"currency": code, "rate": 1.0, "date": day}
        if self.histories is None:
            self.histories = self.saved_fx()
        history = self.histories.get(code, {})
        if history.get("invalid"):
            return None
        if code not in self.rates:
            cached = getattr(self.hub, "cached_period_fx", None)
            rows = cached(code, date.min, date.today()) if cached else []
            rates = {row["date"]: row["rate"] for row in rows}
            rates.update((row["date"], row["rate"]) for row in history.get("rates", []))
            self.rates[code] = sorted(rates), rates
        days, rates = self.rates[code]
        index = bisect_right(days, day) - 1
        target = date.fromisoformat(day)
        if index >= 0 and days[index] >= _lookback(target).isoformat():
            observed = days[index]
            rate = rates[observed]
            if isfinite(rate) and rate > 0:
                return {"currency": code, "rate": rate, "date": observed}
        if getattr(self.hub, "backfill_period_fx", None):
            self.gaps.setdefault(code, set()).add(target)
        return None

    def rate(self, code, day):
        quote = self.quote(code, day.isoformat())
        return quote["rate"] if quote else None

    def index(self, key, saved, required, chart):
        symbol = PROVIDER_SYMBOLS.get(key)
        if not symbol or not self.hub_factory:
            return saved
        entry = next(item for item in BENCHMARKS if item["id"] == key)
        if min(required) < entry.get("valid_from", min(required)):
            return saved
        allowed = eligible_providers(key)
        if saved:
            # A user-supplied series might be rebased, converted or include
            # dividends. Only extend an adapter's own native price series.
            if saved["basis"] != index_basis(key) or saved["currency"] != entry["currency"]:
                return saved
            allowed = allowed.intersection({saved.get("market_provider")})
            if not allowed:
                return saved
        providers = [p for p in self.hub.providers if p.name in allowed]
        if not providers:
            return saved
        dates = sorted({date.fromisoformat(day) for day in required})
        chart_days = {date.fromisoformat(row["date"]) for row in chart}
        start, end = _lookback(dates[0]), dates[-1]
        if entry.get("valid_from"):
            start = max(start, date.fromisoformat(entry["valid_from"]))
        if (end - start).days > 36525:
            return saved
        best, best_score = saved, (-1, -1)
        for provider in providers:
            rows = self.hub.cache.get_prices(_cache_name(provider, entry["currency"]), symbol, start, end)
            levels = {row.date: row.close for row in rows if isfinite(row.close) and 0 < row.close <= 1e15}
            if saved:
                levels.update((date.fromisoformat(row["date"]), row["level"]) for row in saved["levels"])
            available = sorted(levels)
            # Only a close on or before a plotted/required date can be used.
            used = {available[pos - 1] for day in chart_days.union(dates)
                    if (pos := bisect_right(available, day)) and available[pos - 1] >= _lookback(day)}
            if not used or len(used) > MAX_ROWS:
                continue
            candidate = {"id": key, "name": entry["name"], "currency": entry["currency"], "basis": index_basis(key),
                         "source": f"{provider.name}: {symbol}",
                         "levels": [{"date": d.isoformat(), "level": levels[d]} for d in sorted(used)]}
            complete = _covered(available, dates)
            if complete and _covered(available, chart_days):
                return candidate
            score = (complete, len(used))
            if score > best_score:
                best, best_score = candidate, score
        self.jobs[("benchmark", symbol, start, end, tuple(dates))] = partial(
            _fetch_index, providers, symbol, entry["currency"], start, end, dates + list(chart_days))
        return best

    def backfills(self):
        for code, missing in self.gaps.items():
            start, end = _lookback(min(missing)), max(missing)
            if (end - start).days <= 36525:
                self.jobs[("benchmark-fx", code, start, end)] = partial(self.hub.backfill_period_fx, code, start, end)
        return self.jobs
