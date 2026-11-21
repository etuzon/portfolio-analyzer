"""Opt-in ordinary-stock Internet acceptance through isolated authenticated REST.

No application imports, store access, runtime portfolio reads or private config.
Each invocation starts one bounded research request, with no automatic retry.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace

import httpx


CASES = {
    "bsm": {"symbol": "BSM", "name": "Black Stone Minerals, L.P.", "issuer_id": "sec:1621434",
            "sic": "1311", "sic_description": "Crude Petroleum & Natural Gas"},
    "aht": {"symbol": "AHT", "name": "Ashford Hospitality Trust, Inc.", "issuer_id": "sec:1232582",
            "sic": "6798", "sic_description": "Real Estate Investment Trusts"},
}


def execute(case, output, mode="api_then_ai"):
    root = Path(__file__).resolve().parents[1]
    bridge = os.environ.get("PORTFOLIO_CODEX_SOCKET") or str(root / ".runtime/portfolio-codex/bridge.sock")
    if mode != "api" and not Path(bridge).is_socket():
        raise RuntimeError("Application AI bridge unavailable")
    selected = list(CASES.values()) if case == "both" else [CASES[case]]
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    password = "Synthetic-Stock-Exposure-QA-2026!"
    with TemporaryDirectory(prefix="stock-exposure-rest-qa-") as directory:
        temporary = Path(directory)
        config = temporary / "synthetic-config.yaml"
        config.write_text(json.dumps({
            "market_data": {"primary": "none", "fallback": [], "experimental_fallback": []},
            "llm": {"enabled": mode != "api", "provider": "local_codex", "codex_socket": bridge},
            "price_agent": {"provider": "codex", "max_model_calls": 8, "max_rest_calls": 8, "max_web_calls": 8},
        }))
        environment = {**os.environ, "DATA_DIR": str(temporary / "data"), "CONFIG_PATH": str(config)}
        cert, key = temporary / "cert.pem", temporary / "key.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
            "-subj", "/CN=localhost", "-keyout", str(key), "-out", str(cert)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        with socket.socket() as available:
            available.bind(("127.0.0.1", 0))
            port = available.getsockname()[1]
        with (output.parent / (output.stem + "-server.log")).open("w") as logs:
            process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                "--port", str(port), "--ssl-keyfile", str(key), "--ssl-certfile", str(cert)],
                cwd=root, env=environment, stdout=logs, stderr=subprocess.STDOUT)
            try:
                with httpx.Client(base_url=f"https://127.0.0.1:{port}", verify=False, timeout=30) as client:
                    for _ in range(150):
                        try:
                            if client.get("/api/health").status_code == 200:
                                break
                        except httpx.HTTPError:
                            pass
                        if process.poll() is not None:
                            raise RuntimeError("Isolated application failed to start")
                        time.sleep(.1)
                    else:
                        raise RuntimeError("Isolated health check timed out")

                    def call(method, path, body=None):
                        response = client.request(method, path, json=body)
                        if response.status_code >= 400:
                            raise RuntimeError(f"REST {method} {path.split('?')[0]} returned {response.status_code}")
                        return response.json()

                    assert client.get("/api/securities/enrichment/status").status_code == 401
                    login = call("POST", "/api/auth/login", {"username": "admin", "password": "admin"})
                    client.headers["X-CSRF-Token"] = login["csrf_token"]
                    changed = call("POST", "/api/auth/change-password", {"current_password": "admin",
                        "new_password": password, "confirm_password": password})
                    client.headers["X-CSRF-Token"] = changed["csrf_token"]
                    account = call("POST", "/api/local/accounts", {"account_id": "isolated-stock-exposure-qa",
                        "username": "Synthetic Reviewer", "type": "Investment", "location": "USA", "currency": "USD",
                        "initial_cash": 0, "persons": [{"name": "Synthetic Reviewer", "birth_date": "01/01/1980"}]})
                    for candidate in selected:
                        security = call("POST", "/api/local/manual-securities", {"symbol": candidate["symbol"],
                            "name": candidate["name"], "stock_market": "NYSE", "currency": "USD",
                            "asset_class": "EQUITY", "instrument_type": "STOCK", "location": "USA", "manual_only": True})
                        call("POST", "/api/local/securities", {"account_db_id": account["id"], "security_id": security["id"],
                            "symbol": candidate["symbol"], "stock_market": "NYSE", "currency": "USD", "asset_class": "EQUITY",
                            "location": "USA", "action": "BUY", "quantity": 1, "price_input": 1,
                            "trade_date": datetime.now(timezone.utc).strftime("%d/%m/%Y"), "allow_manual": True})
                        # Existing user choices must survive Internet research.
                        partial = candidate["symbol"] == "AHT"
                        call("PUT", "/api/local/security-exposure-profiles", {"symbol": candidate["symbol"], "stock_market": "NYSE",
                            "profile": {"asset_focus": "money_market", "geography": "Canada", "sector_exposure": "Local sector",
                                "fx_basis": "estimated" if partial else "unknown", "fx_reference_currency": "" if partial else "EUR",
                                "currency_exposures": [{"currency": "EUR", "percent": 25}] if partial else [],
                                "fx_policy_limit_percent": 120, "as_of": "2026-09-15", "source_note": "Synthetic existing user choice"}})
                    before = {"positions": call("GET", "/api/local/securities"),
                              "profiles": call("GET", "/api/local/security-exposure-profiles")}
                    call("PUT", "/api/settings/api-access", {"mode": "read_write"})
                    credential = call("POST", "/api/auth/token", {"username": "admin", "password": password})
                    client.headers.pop("X-CSRF-Token", None)
                    client.cookies.clear()
                    client.headers["Authorization"] = "Bearer " + credential["access_token"]
                    spec = importlib.util.spec_from_file_location("stock_qa_rest_runner", root / "scripts/research-risk-inputs.py")
                    runner = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(runner)
                    options = SimpleNamespace(request_id=None, resume_request_id=None, position_scope="open",
                        security_key=[row["symbol"] + "|NYSE|USD" for row in selected], refresh_policy="stale",
                        mode=mode, wait_timeout=900, poll_interval=2)
                    if mode == "api":
                        prefix = "/api/securities/risk-inputs/retrieval"
                        job = call("POST", prefix, {"security_keys": options.security_key, "mode": "api", "position_scope": "open", "refresh_policy": "stale"})
                        deadline = time.monotonic() + 120
                        while job["status"] in {"queued", "running"} and time.monotonic() < deadline:
                            time.sleep(.2)
                            job = call("GET", prefix + "/" + job["request_id"])
                        receipt = {"status": job["status"], "request_id": job["request_id"], "job": job}
                    else:
                        receipt = runner.run(client, options, emit=lambda row: print(json.dumps(row), flush=True))
                    portfolio = call("GET", "/api/portfolio")
                    deadline = time.monotonic() + 30
                    while (not portfolio.get("items") or portfolio.get("refresh_pending")) and time.monotonic() < deadline:
                        time.sleep(.2)
                        portfolio = call("GET", "/api/portfolio")
                    observed = []
                    for candidate in selected:
                        risk = call("GET", "/api/securities/risk-inputs?symbol=" + candidate["symbol"] + "&stock_market=NYSE&currency=USD")
                        country = risk.get("country") or {}
                        evidence = [row for row in risk.get("source_evidence", []) if row.get("field") == "country_code"
                                    and row.get("basis") == "reported_operating_country"]
                        dashboard_item = next((row for row in portfolio.get("items", [])
                            if (row.get("holding") or {}).get("symbol") == candidate["symbol"]), {})
                        dashboard_country = (dashboard_item.get("stress_risk") or {}).get("country") or {}
                        checks = {"issuer_identity": risk.get("issuer_id") == candidate["issuer_id"],
                            "operating_country": country.get("country_code") == "US" and country.get("basis") == "economic_exposure",
                            "same_observation_date": bool(evidence) and all(row.get("as_of") == "2026-09-30" for row in evidence),
                            "primary_source": bool(evidence) and all("sec.gov/Archives/edgar/data/" in row.get("source_url", "") for row in evidence),
                            "economic_fx_unknown": risk.get("currency_exposures") is None,
                            "dashboard_operating_country": dashboard_country.get("country_code") == "US" and dashboard_country.get("basis") == "economic_exposure"}
                        if mode == "api":
                            expected = {"scheme": "SEC_SIC", "code": candidate["sic"], "description": candidate["sic_description"]}
                            classifications = [row for row in risk.get("source_evidence", []) if row.get("field") == "industry_classification"]
                            record = classifications[0] if len(classifications) == 1 else {}
                            dashboard_records = (dashboard_item.get("stress_risk") or {}).get("source_evidence", [])
                            expected_url = "https://data.sec.gov/submissions/CIK" + candidate["issuer_id"].split(":")[1].zfill(10) + ".json"
                            checks = {"issuer_identity": checks["issuer_identity"], "literal_sec_sic": record.get("value") == expected,
                                "sic_provenance": record.get("basis") == "sec_company_classification" and record.get("source_kind") == "regulatory"
                                    and record.get("source_url") == expected_url and record.get("verification_status") == "verified",
                                "sic_retrieval_is_not_observation": record.get("as_of") is None and str(record.get("retrieved_at", "")).startswith(datetime.now(timezone.utc).date().isoformat()),
                                "dashboard_sic": any(row.get("field") == "industry_classification" and row.get("value") == expected for row in dashboard_records),
                                "economic_weights_unknown": risk.get("currency_exposures") is None and risk.get("country_exposures") is None,
                                "api_only_no_model": receipt["job"].get("counts", {}).get("model_requests", 0) == 0}
                        observed.append({"symbol": candidate["symbol"], "risk_inputs": risk, "checks": checks})
                    after = {"positions": call("GET", "/api/local/securities"),
                             "profiles": call("GET", "/api/local/security-exposure-profiles")}
                    receipt.update(environment="isolated synthetic portfolio; real HTTPS/auth/Internet/REST finalization", mode=mode,
                                   observed=observed, portfolio_unchanged=before == after, reloaded_portfolio=portfolio)
                    runner.write_receipt(output, receipt)
                    passed = receipt["job"]["status"] == "completed" and before == after and all(all(row["checks"].values()) for row in observed)
                    print(json.dumps({"case": case, "passed": passed, "receipt": str(output),
                        "checks": [{"symbol": row["symbol"], **row["checks"]} for row in observed]}), flush=True)
                    return passed
            finally:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=["bsm", "aht", "both"], default="bsm")
    parser.add_argument("--mode", choices=["api", "api_then_ai"], default="api_then_ai")
    parser.add_argument("--output", required=True)
    arguments = parser.parse_args()
    raise SystemExit(0 if execute(arguments.case, arguments.output, arguments.mode) else 2)
