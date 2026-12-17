"""Opt-in, temporary-volume disaster drill. No production paths or live credentials."""
import shutil
from time import perf_counter

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import local_portfolio, main, outlook_monitor
from test_outlook_validation import save_forecast, evaluate, baseline
from test_scheduling import schedule_environment


def test_cold_volume_recovery(schedule_environment, monkeypatch, tmp_path):
    client, _, _, root = schedule_environment
    assert root.resolve() == tmp_path.resolve()
    volume = tmp_path / "synthetic-installation"
    monkeypatch.setenv("DATA_DIR", str(volume))
    store = local_portfolio.LocalPortfolioStore()
    monkeypatch.setattr(main, "local_store", store)
    clock = {}
    monkeypatch.setattr(local_portfolio, "_now", lambda: clock["now"])
    for i in range(100000):
        clock["now"] = "2025-06-01T12:00:00Z"
        base = baseline()
        for j, member in enumerate([base["target"], *base["peers"]]):
            member.update(revenue=100, net_income=10, revenue_growth_percent=10, net_margin_percent=10,
                          gross_margin_percent=20, operating_margin_percent=12, sector="Components")
        forecast = save_forecast(store, f"ONLYTEST{i}", baseline=base)
        evaluate(store, clock, forecast, correct=(i % 3 != 0))
    outlook_monitor.periodic(store)
    url = "/api/company-outlook/monitor"
    original = client.get(url)
    assert original.status_code == 200
    gate = original.json()["gate"]
    assert (gate["eligible_count"],gate["matched_count"]) == (100000, 66666)
    # No lifespan workers. All test writers have returned and closed their handles.
    # Exercise only an opaque, entire temporary volume as an infrastructure snapshot.
    size = sum(f.stat().st_size for f in volume.iterdir() if f.is_file())
    assert size > main.MAX_FULL_BACKUP_UNCOMPRESSED_BYTES
    start = perf_counter()
    snapshot = shutil.copytree(volume, tmp_path / "immutable-copy")
    taken = perf_counter()
    restored = shutil.copytree(snapshot, tmp_path / "fresh-volume")
    copied = perf_counter()
    monkeypatch.setenv("DATA_DIR", str(restored))
    monkeypatch.setattr(main, "local_store", local_portfolio.LocalPortfolioStore())
    response = client.get(url)
    end = perf_counter()
    assert response.status_code == 200 and response.content == original.content
    print("RESTORE", dict(bytes=size, backup_s=taken-start, restore_copy_s=copied-taken,
                          reopen_to_response_s=end-copied, total_recovery_s=end-taken), flush=True)
