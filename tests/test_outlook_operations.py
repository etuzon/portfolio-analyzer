"""Rehearse administrator checks with public plans and throwaway releases only."""
from datetime import date, timedelta
import hashlib
import json
import os
import subprocess
import sys

import httpx
import pytest

from isolated_runtime import require_pytest_runtime
require_pytest_runtime()

from scripts import outlook_preflight as ops
from test_monitor_release_drill import drill, RELEASES, WINDOWS, FINAL, encode, opens_for_release
from test_accounts_manager_rename_qa import _deployment_module, _container, fake_docker

DOCS = ops.ROOT / "docs/outlook-acceptance"
KEY = "c8-q1-1"


def check(*args, now=FINAL):
    return ops.report(ops.parser().parse_args(list(map(str, args))), now)


def test_public_schedule_templates_match_independent_contract():
    data = json.loads((DOCS / "calendar.json").read_text())
    rows = [line.strip("|").split("|") for line in (DOCS / "calendar.md").read_text().splitlines()
            if line.startswith("| `c") and line.split("`")[1] in WINDOWS]
    assert len(rows) == len(data) == len(WINDOWS) == 30
    assert {row[0].strip(" `") for row in rows} == set(WINDOWS)
    trust = json.loads((DOCS / "trust.template.json").read_text())
    assert trust["keys"] == dict.fromkeys(ops.protocol._ROLES)
    assert trust["windows"].keys() == RELEASES.keys()
    def display(day):
        return date.fromisoformat(day).strftime("%d/%m/%Y")
    for w in data:
        key = w["key"]
        first = w.pop("earliest_certification")
        assert w == WINDOWS[key]
        assert first == ((date.fromisoformat(w["close"]) + timedelta(days=1)).isoformat() if key in RELEASES else None)
        row, = (r for r in rows if r[0].strip(" `") == key)
        assert int(row[1]) == w["count"]
        assert row[2].strip() == (display(w["open"]) if w["open"] else "After recording")
        assert row[3].strip() == display(w["close"])
        if w["announcement"]:
            assert display(w["announcement"]) in row[4]
        assert row[5].strip("* ") == (display(first) if first else "Never")
        if key in RELEASES:
            assert trust["windows"][key] == dict(lock=None, panels=[] if w["cycle"] == 12 else [w["count"]])


def test_no_ambient_discovery_and_sanitized_output():
    env = dict(os.environ, OUTLOOK_RELEASE_DIR="/forbidden", OUTLOOK_TRUST_SHA256="fake-secret",
               OUTLOOK_SEC_USER_AGENT="fake-secret", ACCOUNTS_OUTLOOK_HANDOFF="/forbidden")
    result = subprocess.run([sys.executable, "-B", "-m", "scripts.outlook_preflight"],
                            cwd=ops.ROOT, env=env, capture_output=True, timeout=10)
    assert result.returncode == 2 and not result.stderr
    assert b"forbidden" not in result.stdout and b"fake-secret" not in result.stdout
    data = json.loads(result.stdout)
    assert not data["deployment_authorized"]
    assert data["checks"]["manifest_pin_scope_and_layout"] == ops.ABSENT
    assert data["checks"]["calendar_counts"] == ops.PASS
    assert data["checks"]["incident_clearance"] == ops.HUMAN
    assert data["checks"]["live_provider_access_and_throttling"] == ops.UNKNOWN


@pytest.mark.parametrize("arg,value", [("sec-rate",11), ("sec-rate",0), ("schedulers",2),
    ("memory-mib",500), ("contact","Placeholder contact@example.local"), ("contact","BAD\nHeader"),
    ("pin","a"*64), ("inventory-pin","a"*64), ("root","/"), ("free-bytes",0)])
def test_reject_partial_or_unsafe_plan(arg, value):
    report = check("--" + arg, value)
    assert ops.FAIL in report["checks"].values()
    assert "Placeholder" not in str(report)


def test_scratch_budget_and_unavailable_sync(tmp_path, monkeypatch):
    directory = tmp_path / "outlook-preflight-scratch"
    directory.mkdir()
    args = ("--scratch", directory, "--free-bytes", 1, "--memory-mib", 8000, "--required-mib", 7000,
            "--sec-rate", 10, "--schedulers", 1, "--contact", "Synthetic Lab mail@unit.example.edu")
    data = check(*args)
    assert sum(v == ops.PASS for k,v in data["checks"].items() if k.startswith(("scratch", "declared", "sec_"))) == 5
    assert not list(directory.iterdir())
    assert ops.FAIL in check(*args, "--required-mib", 9000)["checks"].values()
    assert ops.FAIL in check(*args, "--free-bytes", 2**65)["checks"].values()
    def blocked(*_):
        raise OSError("private path omitted")
    monkeypatch.setattr(ops.protocol, "_sync_parent", blocked)
    assert check(*args)["checks"]["scratch_space_link_sync_replay"] == ops.FAIL
    assert not list(directory.iterdir())


def prepare(root):
    (root / "trust.json").chmod(0o400)
    return ("--root",root,"--pin",os.environ["OUTLOOK_TRUST_SHA256"])


def inventory(root, records, day=FINAL):
    path = root.parent / "inventory.json"
    data = encode(dict(as_of=day.isoformat().replace("+00:00","Z"),
                       manifest_sha256=os.environ["OUTLOOK_TRUST_SHA256"],releases=records))
    path.write_bytes(data)
    path.chmod(0o400)
    return ("--inventory",path,"--inventory-pin",hashlib.sha256(data).hexdigest())


def test_all_releases_reconcile_and_missing_both_is_detected(drill, monkeypatch):
    root, issue = drill
    args = prepare(root)
    records = {}
    for key, w in RELEASES.items():
        issue(key)
        canonical = (root / "inbox" / (key+".json")).read_bytes()
        records[key] = dict(sha256=hashlib.sha256(canonical).hexdigest(),
                            released_at=opens_for_release(w).strftime("%Y-%m-%dT%H:%M:%SZ"))
    args += inventory(root, records)
    assert ops.protocol.ingest(FINAL) == {"accepted":29,"rejected":0}
    name = "archive_matches_supplied_inventory"
    read = ops.protocol._read
    def observe(path):
        assert "inbox" not in path.parts
        return read(path)
    monkeypatch.setattr(ops.protocol,"_read",observe)
    assert check(*args)["verified_release_pairs"] == 29
    assert check(*args,"--inventory-pin","0"*64)["checks"][name] == ops.FAIL
    assert check(*args,"--pin","0"*64)["checks"][name] == ops.UNKNOWN
    for suffix in (".json",".sha256"):
        (root/"archive"/(KEY+suffix)).unlink()
    assert len(ops.protocol.calendar_today(FINAL)[1]) == 28
    assert check(*args)["checks"][name] == ops.FAIL


@pytest.mark.parametrize("damage",["wrong_digest","wrong_time","altered","extra","early","empty","link"])
def test_external_reconciliation_is_fail_closed(drill, damage, monkeypatch):
    root, issue = drill
    args = prepare(root)
    issue(KEY)
    day = opens_for_release(RELEASES[KEY])
    now = day - timedelta(microseconds=1) if damage == "early" else day
    if damage == "empty":
        result = check(*args,*inventory(root,{},now), now=now)
        assert result["verified_release_pairs"] == 0
        assert result["checks"]["signed_pair_verification"] == ops.UNKNOWN
        return
    assert ops.protocol.ingest(day)["accepted"] == 1
    path = root/"archive"/(KEY+".json")
    data = path.read_bytes()
    if damage == "link":
        (root.parent/"alias").hardlink_to(path)
    if damage == "altered":
        body = json.loads(data)
        body["grading"]["signature"] = "0"*128
        data = encode(body)
        for member, raw in [(path,data),(path.with_suffix(".sha256"),ops.protocol._receipt(data))]:
            member.chmod(0o600)
            member.write_bytes(raw)
            member.chmod(0o400)
    record = dict(sha256="0"*64 if damage=="wrong_digest" else hashlib.sha256(data).hexdigest(),
                  released_at="2027-06-30T00:00:00Z" if damage=="wrong_time" else "2027-07-01T00:00:00Z")
    args += inventory(root,{} if damage == "extra" else {KEY:record},now)
    if damage == "early":
        monkeypatch.setattr(ops.protocol,"_archived",lambda *_:pytest.fail("premature read"))
    assert check(*args,now=now)["checks"]["archive_matches_supplied_inventory"] == ops.FAIL


def test_opt_in_deployment_continuity_with_fake_docker(drill, fake_docker, monkeypatch):
    module = _deployment_module()
    seed, state = fake_docker
    root, _ = drill
    assert module.WIZARD_STATE == root.parent / "synthetic-wizard"
    module.WIZARD_STATE.mkdir()
    marker = module.WIZARD_STATE / "source.json"
    marker.write_text('{"mode":"unsupported"}')
    with pytest.raises(RuntimeError, match="Invalid Linux wizard"):
        module.wizard_overlays()
    marker.unlink()
    assert module.outlook_overlay() == {}
    prepare(root)
    pin = os.environ["OUTLOOK_TRUST_SHA256"]
    monkeypatch.setenv("ACCOUNTS_OUTLOOK_HANDOFF", str(root))
    with pytest.raises(ValueError):
        module.outlook_overlay()
    monkeypatch.setenv("ACCOUNTS_OUTLOOK_PIN", pin)
    monkeypatch.setenv("ACCOUNTS_OUTLOOK_CONTACT", "Synthetic Lab mail@unit.example.edu")
    current = _container(module.NAME)
    seed({module.NAME:current})
    monkeypatch.setattr(module,"wait_for_health",lambda v:dict(status="ok",version=v))
    assert module.deploy([])["status"] == "ok"
    plan = module.outlook_overlay()
    for step in state()["overrides"]:
        data = step["payload"]["services"][module.NAME]
        assert data["environment"] == plan["environment"]
        assert data["volumes"][-3:] == plan["volumes"]
    assert [v["read_only"] for v in plan["volumes"]] == [True,True,False]
    current["mounts"].extend(dict(Type="bind",Source=v["source"],Destination=v["target"],RW=not v["read_only"])
                             for v in plan["volumes"])
    current["env"].extend(f"{k}={v}" for k,v in plan["environment"].items())
    module.validate_container(current,module.NAME,plan)
    with pytest.raises(RuntimeError):
        module.validate_container(current,module.NAME,{})
    current["mounts"][-2]["RW"] = True
    with pytest.raises(RuntimeError):
        module.validate_container(current,module.NAME,plan)


@pytest.mark.parametrize("failure",[403,429,503,"timeout"])
def test_sec_failure_does_not_poison_cache_and_recovery_is_identified(monkeypatch,failure):
    from app import providers
    from test_sec_report_refresh import sec_facts
    class Cache:
        def get(self,*args,**kwargs):
            return None
        def set(self,key,value):
            writes.append(value)
    writes, requests = [], []
    def respond(request):
        requests.append(request)
        if len(requests) == 1:
            if failure=="timeout":
                raise httpx.ReadTimeout("synthetic",request=request)
            return httpx.Response(failure,headers={"Retry-After":"60"})
        return httpx.Response(200,json=sec_facts())
    contact = "Synthetic Lab synthetic@example.invalid"
    monkeypatch.setenv("OUTLOOK_SEC_USER_AGENT",contact)
    client = httpx.Client
    monkeypatch.setattr(providers.httpx,"Client",lambda **kw:client(transport=httpx.MockTransport(respond),**kw))
    provider = providers.SecCompanyFactsProvider({},Cache())
    with pytest.raises(httpx.HTTPError):
        provider._company_facts("0000000001")
    assert not writes and len(requests)==1
    assert provider._company_facts("0000000001") == sec_facts() and writes == [sec_facts()]
    assert all(r.headers["User-Agent"]==contact for r in requests)


@pytest.mark.parametrize("address", ["..@-bad-.org", ".@unit.co", "qa@-unit.co", "qa@unit-.co", "qa@sub.example.com"])
def test_contact_rejects_invalid_mailboxes_and_reserved_subdomains(address):
    assert check("--contact", "Ops " + address)["checks"]["sec_contact_format"] == ops.FAIL


def test_bad_options_are_sanitized():
    result = subprocess.run([sys.executable, "-B", "-m", "scripts.outlook_preflight", "--sec-rate", "private-value"],
                            cwd=ops.ROOT, capture_output=True, timeout=10)
    assert result.returncode == 1 and b"private-value" not in result.stdout + result.stderr
    assert json.loads(result.stderr)["checks"]["arguments"] == ops.FAIL


def test_inventory_cannot_share_inode_or_scratch_with_delivery(drill, monkeypatch):
    root, _ = drill
    args = prepare(root) + inventory(root, {})
    (root/"inbox"/"alias").hardlink_to(root.parent/"inventory.json")
    def no_probe(*args, **kwargs):
        pytest.fail("must reject overlap before creating scratch files")
    monkeypatch.setattr(ops.tempfile, "TemporaryDirectory", no_probe)
    for parent in (root/"inbox", root/"archive", root.parent):
        scratch = parent / "outlook-preflight-scratch"
        scratch.mkdir()
        data = check(*args, "--scratch", scratch, "--free-bytes", 1)
        assert data["checks"]["archive_matches_supplied_inventory"] == ops.FAIL
        assert data["checks"]["scratch_space_link_sync_replay"] == ops.FAIL


def test_deployment_refuses_overlapping_storage(drill, fake_docker, monkeypatch):
    root, _ = drill
    module = _deployment_module()
    monkeypatch.setenv("ACCOUNTS_OUTLOOK_HANDOFF", str(root))
    monkeypatch.setenv("ACCOUNTS_OUTLOOK_PIN", prepare(root)[-1])
    plan = module.outlook_overlay()
    for location in (root.parent, root, root/"inbox", root/"archive"):
        current = _container(module.NAME)
        current["mounts"][0]["Source"] = str(location)
        with pytest.raises(ValueError):
            module.validate_container(current, module.NAME, plan)
        monkeypatch.setenv("PORTFOLIO_CODEX_DIR", str(location))
        with pytest.raises(ValueError):
            module.outlook_overlay()
