"""Store calls must release connections without depending on cyclic GC."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

from app.local_portfolio import LocalPortfolioStore


@pytest.mark.parametrize("store_kind", ["portfolio", "auth", "market"])
@pytest.mark.parametrize("pause_gc", [False, True])
def test_repeated_store_operations_fit_small_descriptor_limit(tmp_path, store_kind, pause_gc):
    if sys.platform != "linux":
        pytest.skip("Linux descriptor accounting and resource limits required")
    program = textwrap.dedent("""
        import gc, json, os, resource, sys
        from pathlib import Path
        from app.local_portfolio import LocalPortfolioStore
        from app.auth import AuthStore
        from app.providers import SqliteCache

        root, kind, pause_gc = Path(sys.argv[1]), sys.argv[2], sys.argv[3] == 'True'
        if kind == 'portfolio':
            store = LocalPortfolioStore(root/'portfolio.sqlite')
            store.set_preference('lifecycle-probe', {'value': 1})
            def operation(index):
                assert store.list_accounts() == []
                assert store.get_preference('lifecycle-probe') == {'value': 1}
                store.set_preference('last-operation', index)
        elif kind == 'auth':
            store = AuthStore(root/'auth.sqlite')
            store.initialize()
            def operation(index):
                assert len(store.list_users()) == 1
                assert store.api_access()['mode'] in {'disabled', 'read_only', 'read_write'}
        else:
            store = SqliteCache(root/'market.sqlite', ttl_hours=1)
            def operation(index):
                store.set('lifecycle-probe', {'value': index})
                assert store.get('lifecycle-probe') == {'value': index}
                assert store.get_security_snapshot('probe', 'EXAMPLE', 'profile') is None
        gc.collect()
        if pause_gc:
            gc.disable()
        baseline = len(os.listdir('/proc/self/fd'))
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        resource.setrlimit(resource.RLIMIT_NOFILE, (min(128, soft), hard))
        peak = baseline
        for index in range(300):
            operation(index)
            peak = max(peak, len(os.listdir('/proc/self/fd')))
        assert peak <= baseline + 3, (baseline, peak)
        print(json.dumps({'operations': 300, 'baseline_fds': baseline, 'peak_fds': peak}))
    """)
    result = subprocess.run([sys.executable, "-c", program, str(tmp_path), store_kind, str(pause_gc)],
                            cwd=Path(__file__).resolve().parents[1], env=os.environ.copy(),
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["operations"] == 300


def test_price_batch_rolls_back_failed_borrowed_connection_and_can_retry(tmp_path):
    store = LocalPortfolioStore(tmp_path / "portfolio.sqlite")
    first = {"symbol": "EXAMPLE", "stock_market": "YAHOO", "price_date": "2026-01-01", "price_input": 10}
    with pytest.raises(ValueError, match="Symbol is required"):
        store.save_prices([first, {**first, "symbol": "", "price_date": "2026-01-02"}])
    assert store.price_history("EXAMPLE", "YAHOO") == []
    saved = store.save_prices([first, {**first, "price_date": "2026-01-02", "price_input": 11}])
    assert [row["price"] for row in saved] == [10, 11]
    assert len(store.price_history("EXAMPLE", "YAHOO")) == 2


def test_parallel_preference_updates_preserve_commits_and_rejected_transform(tmp_path):
    store = LocalPortfolioStore(tmp_path / "portfolio.sqlite")
    store.set_preference("counter", 0)
    def increment(_):
        store.update_preference("counter", lambda current: current + 1)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(increment, range(100)))
    assert store.get_preference("counter") == 100
    def reject(_):
        raise ValueError("rejected transform")
    with pytest.raises(ValueError, match="rejected transform"):
        store.update_preference("counter", reject)
    assert store.get_preference("counter") == 100
    store.update_preference("counter", lambda current: current + 1)
    assert store.get_preference("counter") == 101
