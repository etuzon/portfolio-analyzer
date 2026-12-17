"""End-to-end isolated HTTP and recovery drills with invented issuers and statements."""
from datetime import datetime, timezone

import pytest

from isolated_runtime import require_pytest_runtime

require_pytest_runtime()

from app import main, local_portfolio, outlook_monitor, outlook_journal
from test_outlook_scoring_v5 import raw_reports
from test_scheduling import schedule_environment
from test_monitor_release_drill import drill, RELEASES


ROOT = "/api/company-outlook"
MONITOR = ROOT + "/monitor"


@pytest.fixture
def timeline(schedule_environment, monkeypatch):
    client, _, session, _ = schedule_environment
    state = dict(day="2026-06-01", case="", year=2026)
    headers = {"X-CSRF-Token":session["csrf_token"]}

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            instant = cls.fromisoformat(state["day"] + "T12:00:00Z")
            return instant.astimezone(tz) if tz else instant.replace(tzinfo=None)

    for module in (main, outlook_monitor, outlook_journal):
        monkeypatch.setattr(module, "datetime", Clock)
    monkeypatch.setattr(local_portfolio, "_now", lambda: Clock.now(timezone.utc).isoformat())

    def provider(symbol, limit, cutoff):
        year = state["year"]
        case = state["case"] if cutoff else ""
        cik = {"FAC": 901, "FOO": 902, "BAR": 903}[symbol]
        if case == "delisted" and symbol == "FAC":
            raise main.HTTPException(503, "synthetic unavailable")
        if case == "acquired" and symbol == "FAC":
            cik = 999
        target = symbol == "FAC"
        statements = []
        for fy in (year-2, year-1, year):
            row = dict(raw_reports()[0], fiscalDateEnding=f"{fy}-12-31",
                       filingDate=f"{fy+1}-02-15", reportedCurrency="USD", accountingStandard="US-GAAP")
            if fy == year:
                if case == "delayed" or (case == "missing" and symbol == "BAR"):
                    continue
                if case == "late" and target:
                    row["filingDate"] = f"{fy+1}-07-01"
                if case == "currency" and symbol == "FOO":
                    row["reportedCurrency"] = "CAD"
                if case == "accounting" and target:
                    row["accountingStandard"] = "IFRS"
                if case == "amendment_only" and target:
                    row["form"] = "10-K/A"
                if case == "stub" and target:
                    row["periodStart"] = f"{fy}-05-01"
                if target and case in ("miss", "amended"):
                    row.update(totalRevenue=120, netIncome=24)
                if target and case == "amended":
                    statements.append(dict(row, filingDate=f"{fy+1}-03-10", totalRevenue=80, netIncome=1))
                if (target and case == "conflict") or (symbol == "BAR" and case == "peer_conflict"):
                    statements.append(dict(row, totalRevenue=130, netIncome=24))
            statements.append(row)
        rows = main._annual_report_rows({"income_statement":statements}, limit, Clock.now().date() if not cutoff
                                       else datetime.fromisoformat(cutoff).date())
        return dict(profile={"name":symbol,"industry":"Components","cik":cik},
                    reports=rows, latest=rows[0] if rows else {}, provider_status={"fixture":"ok"})

    monkeypatch.setattr(main, "_finance_report_payload", provider)
    def issue(year):
        state.update(day=f"{year}-06-01", year=year, case="")
        response = client.post(ROOT+"/FAC", headers=headers, json={"peers":["FOO","BAR"],"industry":"Components"})
        assert response.status_code == 200
        data = response.json()
        assert data["score"] == 50 and data["direction"] == "neutral"
        return data["prediction_record"]["id"]
    def check(key, case):
        state.update(day=f'{state["year"]+1}-04-01', case=case)
        return client.post(ROOT+f"/predictions/{key}/evaluate", headers=headers)
    return client, state, issue, check


def test_accumulated_http_history_and_separate_signed_windows(timeline, drill, monkeypatch):
    client, state, issue, check = timeline
    archive, sign = drill
    for key in RELEASES:
        sign(key)
    assert not client.get(MONITOR).json()["releases"]
    for year, case in enumerate(("amended", "", "miss", "", ""), 2026):
        key = issue(year)
        report = check(key, case).json()
        assert report["accuracy_score"] == (0 if case else 100)
        assert check(key, "").json()["actual_direction"] == ("positive" if case else "neutral")
        main._review_outlook()
        main._review_outlook()
        data = client.get(MONITOR).json()
        assert len(data["reviews"]) == year-2025
        assert data["gate"]["eligible_count"] == year-2025
        assert len(data["releases"]) == sum(w["close"] < state["day"] for w in RELEASES.values())
    assert len(data["releases"]) == 29
    live, shadow = data["studies"][:2]
    assert live["stats"]["v6"]["accuracy"] == 60
    assert live["stats"]["v6"]["issuers"] == 1
    assert shadow["comparisons"]["prior"]["n"] == 5
    assert data["director"]["campaign"] == "review_stop" and not data["director"]["promotion"]
    assert not data["gate"]["passed"] and not data["director"]["independently_replicated"]
    assert any(s["type"] == "revision" for s in live["rows"][0]["sources"])
    # Archive validation must bypass the in-process live statistics cache.
    (archive/"archive/c2-annual.json").unlink()
    again = client.get(MONITOR).json()
    assert len(again["releases"]) == 28 and again["gate"] == data["gate"]
    assert next(w for w in again["windows"] if w["key"]=="c2-annual")["verification_error"]


@pytest.mark.parametrize("case", ["delisted","acquired","missing","delayed","late","stub","currency","conflict","peer_conflict","accounting","amendment_only"])
def test_incomplete_or_conflicting_original_cannot_earn_credit(timeline, case):
    client, _, issue, check = timeline
    key = issue(2026)
    before = client.get(MONITOR).json()
    assert before["studies"][0]["rows"][0]["reason"] == "pending"
    report = check(key, case)
    if case == "delisted":
        assert report.status_code == 503
    else:
        assert report.status_code == 200 and report.json()["accuracy_score"] is None
    data = client.get(MONITOR).json()
    assert data["gate"]["eligible_count"] == 0 and data["gate"]["excluded_count"] == 1
    assert data["studies"][0]["stats"]["v6"]["attempts"] == 1
    if case in ("missing", "delayed"):
        assert check(key, "").json()["accuracy_score"] == 100
        assert client.get(MONITOR).json()["gate"]["eligible_count"] == 1


def test_application_full_backup_restores_audit_and_requires_new_session(tmp_path, monkeypatch):
    # All storage and configuration belong to the disposable application.
    # Transfer the opaque ZIP between HTTP endpoints without opening its contents.
    from fastapi.testclient import TestClient
    from app.auth import AuthStore
    monkeypatch.setenv("DATA_DIR", str(tmp_path/"isolated"))
    path = tmp_path/"synthetic.yaml"
    path.write_text("dashboard:\n  base_currency: USD\n")
    monkeypatch.setenv("CONFIG_PATH", str(path))
    monkeypatch.setattr(main, "config", main.load_config())
    monkeypatch.setattr(main, "scheduler", None)
    monkeypatch.setattr(main, "local_store", main.LocalPortfolioStore())
    monkeypatch.setattr(main, "auth_store", AuthStore(main.local_store.path))
    main.auth_store.initialize()
    client = TestClient(main.app, base_url="https://localhost:6443")
    login = "/api/auth/login"
    credentials = {"username":"admin","password":"admin"}
    auth = client.post(login,json=credentials).json()
    headers = {"X-CSRF-Token":auth["csrf_token"]}
    credentials["password"] = "Synthetic-Only-Drill-2026!"
    auth = client.post("/api/auth/change-password",headers=headers,
        json={"current_password":"admin","new_password":credentials["password"],
              "confirm_password":credentials["password"]}).json()
    headers["X-CSRF-Token"] = auth["csrf_token"]
    main._review_outlook()
    from test_outlook_validation import save_forecast, evaluate
    clock = {"now":"2025-06-01T12:00:00Z"}
    monkeypatch.setattr(local_portfolio, "_now", lambda: clock["now"])
    row = save_forecast(main.local_store)
    evaluate(main.local_store, clock, row, correct=False)
    before = client.get(MONITOR).json()
    assert before["gate"]["eligible_count"] == 1 and before["gate"]["matched_count"] == 0
    endpoint = "/api/local/backups"
    name = client.post(endpoint, headers=headers).json()["filename"]
    archive = client.get(endpoint+"/"+name)
    assert archive.status_code == 200
    assert client.post(endpoint+"/inspect", headers=headers, content=archive.content).status_code == 200
    assert client.delete(ROOT+"/predictions/"+row["id"], headers=headers).status_code == 200
    assert client.get(MONITOR).json()["studies"][0]["rows"][0]["removed"]
    restore = client.post(endpoint+"/restore", headers={**headers,"X-Restore-Confirm":main.FULL_RESTORE_CONFIRMATION},
                          content=archive.content)
    assert restore.status_code == 200 and restore.json()["restart_required"]
    assert client.get(MONITOR).status_code == 401
    monkeypatch.setattr(main, "local_store", main.LocalPortfolioStore())
    assert client.post(login,json=credentials).status_code == 200
    assert client.get(MONITOR).json() == before


def test_original_conflicts_do_not_contaminate_later_clean_comparisons():
    from datetime import date
    rows = raw_reports()
    disputed = dict(rows[0], netIncome=200)
    for order in ([disputed, *rows], [*rows, disputed]):
        latest, previous, first = main._annual_report_rows({"income_statement":order}, 6, date(2026,6,1))
        assert not outlook_journal.original_evidence(first)
        assert not outlook_journal.original_evidence(previous)
        assert outlook_journal.original_evidence(latest)


@pytest.mark.parametrize("key", ["filingDate", "firstFilingDate", "fiscalDateEnding", "periodStart"])
def test_provider_days_do_not_accept_trailing_junk(key):
    from datetime import date
    from app.providers import _provider_date
    raw = raw_reports()[0]
    raw[key] = ("2023-01-01" if key == "periodStart" else raw.get(key, raw["filingDate"])) + " junk"
    assert not main._annual_report_rows({"income_statement":[raw]}, 6, date(2026,6,1))
    assert _provider_date(raw[key]) is None
    assert main._report_date("2026-02-01T12:34:56Z") == "2026-02-01"


@pytest.mark.parametrize("change", ["disabled", "transferred", "revoked"])
def test_scheduled_scan_rechecks_authority_between_forecasts(schedule_environment, change):
    from app.company_outlook_report_checks import CompanyOutlookReportChecks, _new_run, SCHEDULE_KEY
    from test_outlook_validation import save_forecast
    store = main.local_store
    settings = dict(enabled=True, owner_id="synthetic")
    store.set_preference(SCHEDULE_KEY, settings)
    for symbol in ("X1", "X2"):
        save_forecast(store, symbol)
    checks = []

    def evaluate(row, *args, **kwargs):
        checks.append(row["id"])
        if change == "disabled":
            store.set_preference(SCHEDULE_KEY, dict(settings,enabled=False))
        if change == "transferred":
            store.set_preference(SCHEDULE_KEY, dict(settings,owner_id="replacement"))
        return row

    checker = CompanyOutlookReportChecks(lambda:store,lambda:None,
        lambda owner: owner=="synthetic" and (not checks or change!="revoked"),evaluate)
    run = dict(_new_run("scheduled"),owner_id="synthetic")
    checker._run_checks(run,None)
    assert len(checks) == run["checked"] == 1
    assert run["status"] == ("failed" if change=="revoked" else "skipped")


def test_operator_can_identify_sec_client_without_disclosing_invalid_header(monkeypatch):
    from app.providers import ProviderError, SecCompanyFactsProvider
    provider = SecCompanyFactsProvider({}, None)
    public = "SyntheticOrganization contact@example.invalid"
    monkeypatch.setenv("OUTLOOK_SEC_USER_AGENT", public)
    assert provider._headers()["User-Agent"] == public
    monkeypatch.setenv("OUTLOOK_SEC_USER_AGENT", public+"\r\nInjected: value")
    with pytest.raises(ProviderError, match="^Invalid SEC request identification$"):
        provider._headers()
