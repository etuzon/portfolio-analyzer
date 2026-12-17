"""Local fixtures. No real Codex process, public network, repo state or application imports."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPConnection
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from agents import Problem
from backlog import publish
from contracts import check_comparisons, reliability, validate
from controller import change, pause_reason, reserve, work
from storage import Journal, SETTINGS, fresh, now, package


BACKLOG = """## Features in progress

| ID | Short summary |
| --- | --- |
| F-011 | Old |
| F-012 | Old |
| F-013 | Unrelated |

### F-011 — Annual
<!-- F-011 research start -->
<!-- F-011 research end -->
Manual evidence
### F-012 — Q1
<!-- F-012 research start -->
<!-- F-012 research end -->
## Features
Keep these edits
"""


class Run(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        binary = self.root / "codex"
        shutil.copyfile(ROOT / "tests" / "stub.py", binary)
        binary.chmod(0o700)
        env = patch.dict(os.environ, {"PATH": str(self.root)+os.pathsep+os.environ["PATH"]})
        env.start()
        self.addCleanup(env.stop)
        self.assertEqual(shutil.which("codex"), str(binary))
        self.j = Journal(self.root / "journal")

    def setflag(self, name, on=True):
        if on:
            (self.root / name).touch()
        else:
            (self.root / name).unlink(missing_ok=True)

    def calls(self):
        return (self.root / "calls").read_text().splitlines()

    def wait(self, status=None, name=None):
        for _ in range(400):
            s = self.j.snapshot()
            if name and (self.root / (name + ".json")).is_file():
                return s
            if status and s["status"] == status:
                return s
            time.sleep(.025)
        self.fail(str((s["status"], s["stage"], s["reason"])))

    def act(self, what, **body):
        return change(self.j, what, body)

    def settings(self, **edits):
        self.act("settings", **(SETTINGS | edits))

    def cli(self, *args):
        return json.loads(subprocess.check_output(
            [sys.executable, "-B", ROOT / "run.py", "--state-dir", self.j.folder, *args]))

    def copy_loop(self):
        # Exercise the actual worker and its default journal inside a disposable repo.
        loop = self.root / "research/company-outlook/cycle-22/loop"
        loop.mkdir(parents=True)
        for file in [*ROOT.glob("*.py"), ROOT / "seed.md", ROOT / "default-prompt.md",
                     ROOT / "charter.md", ROOT / "comparison-history.md"]:
            shutil.copy(file, loop)
        self.j = Journal(loop / ".work/state")
        return [sys.executable, "-B", loop / "run.py"]

    def test_default_prompt_and_saved_correction(self):
        default = (ROOT / "default-prompt.md").read_text()
        self.assertIn("Warren Buffett and Ishay Davidi", default)
        self.assertIn("BACKLOG.md", default)
        self.assertNotRegex(default, r"Cycle \d+")
        self.assertEqual(self.cli("status")["next_prompt"], default)
        with self.j.edit() as (s, _):
            s["next_prompt"] = (ROOT / "seed.md").read_text()
        self.assertEqual(self.cli("status")["next_prompt"], default)
        self.setflag("reject")
        self.settings(auto_continue=False)
        self.act("start", prompt=" \n\t")
        s = self.wait("paused")
        self.assertEqual(json.loads((self.root / "23-research.json").read_text())["prompt"], default)
        self.assertEqual(s["next_prompt"], "Correct source")
        self.cli("resume")
        self.wait("paused")
        data = json.loads((self.root / "24-research.json").read_text())
        self.assertEqual(data["prompt"], "Correct source")
        self.assertEqual(data["context"]["default_prompt"], default)
        with ZipFile(BytesIO(self.j.download(24))) as z:
            self.assertEqual(z.read("prompt.md"), b"Correct source")

    def test_prompt_file_and_blank_fallback(self):
        default = (ROOT / "default-prompt.md").read_text()
        self.setflag("reject")
        for i, value in enumerate(("", "   ", " My own public question.\n")):
            with self.subTest(value=value):
                self.j = Journal(self.root / f"journal-{i}")
                path = self.root / "question.md"
                path.write_text(value)
                self.settings(auto_continue=False)
                self.cli("start", "--prompt-file", path)
                self.wait("paused")
                data = json.loads((self.root / "23-research.json").read_text())
                self.assertEqual(data["prompt"], value if value.strip() else default)
                if value.strip():
                    self.cli("resume")
                    self.wait("paused")
                    resumed = json.loads((self.root / "24-research.json").read_text())
                    self.assertNotIn("default_prompt", resumed["context"])

    def test_omitted_prompt_and_invalid_requests(self):
        for body in ({"prompt": None}, {"prompt": "bad\0text"}, {"prompt":"x"*16001}, {"other":1}):
            with self.assertRaises(Problem):
                self.act("start", **body)
        self.assertFalse((self.root / "calls").exists())
        self.setflag("reject")
        self.act("start")
        self.wait("paused")
        data = json.loads((self.root / "23-research.json").read_text())
        self.assertEqual(data["prompt"], (ROOT / "default-prompt.md").read_text())

    def test_legacy_default_and_custom_runs_keep_their_choice(self):
        self.setflag("reject")
        for default, prompt in [(True, (ROOT / "seed.md").read_text()), (False, "My own study")]:
            with self.subTest(default=default):
                self.j = Journal(self.root / f"legacy-{default}")
                self.settings(auto_continue=False)
                self.act("start", prompt=prompt)
                self.wait("paused")
                with self.j.edit() as (state, _):
                    del state["use_default_prompt"]
                self.cli("resume")
                self.wait("paused")
                data = json.loads((self.root / "24-research.json").read_text())
                self.assertEqual(data["prompt"], "Correct source")
                self.assertEqual("default_prompt" in data["context"], default)

    def test_backlog_every_commit_and_repair(self):
        cli = self.copy_loop()
        path = self.root / "BACKLOG.md"
        path.write_text(BACKLOG)
        path.chmod(0o640)
        self.settings(max_cycles=2)
        self.setflag("hold-24-research")
        subprocess.check_output([*cli, "start"])
        self.wait(name="24-research")
        self.assertIn("Cycle 23 · QA passed · Director recommends Continue.", path.read_text())
        self.assertNotIn("- Cycle 24", path.read_text())
        self.setflag("reject")
        self.setflag("hold-24-research", False)
        self.wait("paused")
        # A different journal here cannot publish, even if it polls the worker.
        for _ in range(100):
            if "Cycle 24 · QA rejected" in path.read_text():
                break
            time.sleep(.01)
        text = path.read_text()
        self.assertEqual(4, text.count("Cycle 24 · QA rejected · Director recommends Correct."))
        self.assertEqual(1, text.count("- Cycle 23 ·"))
        self.assertEqual(1, text.count("- Cycle 24 ·"))
        for preserved in ("| F-013 | Unrelated |", "Manual evidence", "Keep these edits"):
            self.assertIn(preserved, text)
        for private in ("Synthetic", "Correct source", "investigate 24"):
            self.assertNotIn(private, text)
        self.assertEqual(0o640, path.stat().st_mode & 0o777)
        before = path.stat().st_ino
        subprocess.check_output([*cli, "sync-backlog"])
        self.assertEqual(before, path.stat().st_ino)
        self.assertEqual(6, len(self.calls()))

    def test_backlog_recovers_without_research(self):
        cli = self.copy_loop()
        path = self.root / "BACKLOG.md"
        damaged = BACKLOG.replace("<!-- F-012 research end -->", "")
        path.write_text(damaged)
        self.setflag("empty")
        subprocess.check_output([*cli, "start"])
        state = self.wait("paused")
        self.assertEqual("blocked", state["history"][0]["status"])
        self.assertTrue(json.loads(subprocess.check_output([*cli, "status"]))["backlog_pending"])
        self.assertEqual(damaged, path.read_text())
        path.write_text(BACKLOG)
        fixed = json.loads(subprocess.check_output([*cli, "status"]))
        self.assertFalse(fixed.get("backlog_pending"))
        self.assertIn("Cycle 23 · QA blocked", path.read_text())
        self.assertEqual(state["history"], fixed["history"])
        self.assertEqual(3, len(self.calls()))

    def test_custom_state_never_publishes(self):
        cli = self.copy_loop()
        path = self.root / "BACKLOG.md"
        path.write_text(BACKLOG)
        self.j = Journal(self.root / "test")
        self.setflag("reject")
        subprocess.check_output([*cli, "--state-dir", self.j.folder, "start"])
        self.wait("paused")
        self.assertIsNone(self.j.backlog)
        self.assertEqual(BACKLOG, path.read_text())

    def test_backlog_write_failure_preserves_file(self):
        path = self.root / "BACKLOG.md"
        path.write_text(BACKLOG)
        with patch("backlog.os.replace", side_effect=OSError), self.assertRaises(OSError):
            publish(path, [dict(cycle=23, status="passed", finished_at=now(), archive_sha256="a"*64)])
        self.assertEqual(BACKLOG, path.read_text())
        self.assertFalse(list(self.root.glob(".BACKLOG-*")))

    def test_newer_and_divergent_backlog_protected(self):
        cli = self.copy_loop()
        path = self.root / "BACKLOG.md"
        path.write_text(BACKLOG)
        self.setflag("exhausted")
        subprocess.check_output([*cli, "start"])
        current = self.wait("paused")
        self.assertEqual(current["reason"], "no_evidence")
        subprocess.check_output([*cli, "status"])
        self.assertNotIn("Continue in", path.read_text())
        archive = current["history"][0]
        # A different archive on the same day with the same verdict is still a conflict.
        with self.assertRaises(ValueError):
            publish(path, [dict(archive, archive_sha256="0"*64)])
        publish(path, [archive, dict(archive, cycle=24, archive_sha256="1"*64)])
        newer = path.read_bytes()
        attempt = subprocess.run([*cli, "sync-backlog"], capture_output=True)
        self.assertNotEqual(0, attempt.returncode)
        self.assertIn(b"backlog_pending", attempt.stderr)
        self.assertEqual(newer, path.read_bytes())
        self.assertEqual(24, json.loads(subprocess.check_output([*cli, "compare"]))["controller"]["backlog_conflict"])
        # Simulate a checkout without its private journal.
        self.j.folder.rename(self.root / "original")
        result = json.loads(subprocess.check_output([*cli, "compare"]))["controller"]
        self.assertEqual(24, result["backlog_conflict"])
        self.assertNotIn("next_prompt", result)
        for action in ("start", "resume"):
            attempt = subprocess.run([*cli, action], capture_output=True)
            self.assertIn(b"backlog_conflict", attempt.stderr)
        self.assertEqual(3, len(self.calls()))

    def test_divergent_backlog_during_director_blocks_auto_correction(self):
        cli = self.copy_loop()
        path = self.root/"BACKLOG.md"
        path.write_text(BACKLOG)
        self.setflag("hold-23-director")
        self.setflag("reject")
        subprocess.check_output([*cli, "start"])
        self.wait(name="23-director")
        conflict = BACKLOG.replace("<!-- F-011 research end -->",
                                   f"<!-- archive 27 {'a'*64} -->\n<!-- F-011 research end -->")
        path.write_text(conflict)
        self.setflag("hold-23-director", False)
        state = self.wait("paused")
        self.assertEqual(("backlog_conflict", 1, 3, False),
                         (state["reason"], len(state["history"]), len(self.calls()), state["checkpoint"]))
        self.assertEqual(conflict, path.read_text())
        self.assertEqual(27, json.loads(subprocess.check_output([*cli, "compare"]))["controller"]["backlog_conflict"])
        self.assertEqual("Correct source", state["next_prompt"])

    def test_local_links_and_origin_checks(self):
        with subprocess.Popen([sys.executable, "-B", ROOT / "run.py", "--state-dir",
                               self.j.folder, "serve"], stdout=subprocess.PIPE, text=True) as panel:
            try:
                address = panel.stdout.readline().strip()
                port = int(address.rstrip("/").rsplit(":", 1)[-1])

                def get(host, path, **headers):
                    client = HTTPConnection("127.0.0.1", port, timeout=3)
                    try:
                        client.request("GET", path, headers={"Host": host, **headers})
                        response = client.getresponse()
                        return response.status, response.read()
                    finally:
                        client.close()

                for name in ("localhost", "127.0.0.1"):
                    host = f"{name}:{port}"
                    status, html = get(host, "/?from=chat")
                    self.assertEqual(status, 200)
                    token = re.search(b'name="loop-token" content="([^"]+)"', html)[1].decode()
                    self.assertEqual(get(host, "/app.js?v=1")[0], 200)
                    self.assertEqual(get(host, "/api/state")[0], 403)
                    headers = {"X-Loop-Token": token, "Origin": "http://" + host}
                    status, payload = get(host, "/api/state", **headers)
                    self.assertEqual((status, json.loads(payload)["status"]), (200, "idle"))
                    self.assertEqual(get(host, "/api/state?x=1", **headers)[0], 400)
                    headers["Origin"] = "http://elsewhere.invalid"
                    self.assertEqual(get(host, "/api/state", **headers)[0], 403)
                self.assertEqual(get(f"localhost.invalid:{port}", "/")[0], 403)
                self.assertEqual(get(f"localhost:{port + 1}", "/")[0], 403)
                self.assertFalse((self.root / "calls").exists())
            finally:
                panel.terminate()

    def test_soft_stop_archive_resume(self):
        self.setflag("hold-23-research")
        self.setflag("hold-23-qa")
        self.cli("start")
        self.wait(name="23-research")
        self.cli("steer", "Investigate receivables")
        self.assertEqual("stopping", self.cli("stop")["status"])
        self.assertEqual("stopping", self.cli("stop")["status"])
        self.assertTrue(Journal(self.j.folder).snapshot()["stop_requested"])
        self.setflag("hold-23-research", False)
        s = self.wait(name="23-qa")
        self.assertEqual(("stopping", "qa", []), (s["status"], s["stage"], s["history"]))
        self.setflag("hold-23-qa", False)
        s = self.wait("stopped")
        self.assertEqual((24, "user_stop", 45), (s["cycle"], s["reason"], s["session"]["tokens"]))
        self.assertEqual(3, len(self.calls()))
        blob = self.j.download(23)
        self.assertEqual(sha256(blob).hexdigest(), s["history"][0]["archive_sha256"])
        with ZipFile(BytesIO(blob)) as z:
            self.assertEqual("investigate 24", z.read("next-prompt.md").decode())
            self.assertEqual(0, json.loads(z.read("cycle.json"))["validation"]["eligible"])
            self.assertEqual(s["charter_sha256"], sha256(z.read("charter.md")).hexdigest())
            for call in json.loads(z.read("run.json"))["calls"]:
                self.assertEqual(0 if call["role"] == "director" else 1, call["web_actions"])
                self.assertEqual(call["sha256"], sha256(z.read(call["role"]+".json")).hexdigest())
            for line in z.read("manifest.sha256").decode().splitlines():
                digest, name = line.split("  ")
                self.assertEqual(digest, sha256(z.read(name)).hexdigest())
        self.settings(auto_continue=False, model="gpt-6.2-sol", effort="high")
        self.cli("resume")
        s = self.wait("paused")
        self.assertEqual("single_cycle", s["reason"])
        data = json.loads((self.root / "24-research.json").read_text())
        self.assertEqual(("investigate 24", "Investigate receivables"),
                         (data["prompt"], data["steering"]))
        self.assertEqual("", s["steering"])
        self.assertEqual("23", data["context"]["latest_reviewed_experiments"]["A"]["version"])
        self.assertEqual("24-qa gpt-6.2-sol", self.calls()[-2])
        self.assertEqual("24-director gpt-6.3-astra", self.calls()[-1])
        self.assertEqual(blob, self.j.download(23))

    def test_parallel_starts_and_stop_while_qa_fails(self):
        self.setflag("hold-23-qa")
        def launch(i):
            try:
                return self.act("start", prompt=str(i))["status"]
            except Problem as e:
                return str(e)
        with ThreadPoolExecutor(5) as pool:
            starts = list(pool.map(launch, range(5)))
        self.assertEqual(4, starts.count("busy"))
        self.wait(name="23-qa")
        self.setflag("fail-23-qa")
        self.act("stop")
        self.setflag("hold-23-qa", False)
        s = self.wait("failed")
        self.assertTrue(s["stop_requested"])
        self.assertEqual("qa_error", s["reason"])
        self.setflag("fail-23-qa", False)
        self.cli("resume")
        self.wait("stopped")
        self.assertEqual(["23-research","23-qa","23-qa","23-director"], [x.split()[0] for x in self.calls()])

    def test_soft_stop_during_compression(self):
        fd = self.j.lease()
        with self.j.edit() as (s, db):
            reserve(s, db)
            s.update(status="starting")
            s["session"]["started_at"] = now()
        compressing, release = Event(), Event()

        def hold(active, info):
            compressing.set()
            if not release.wait(5):
                raise TimeoutError
            return package(active, info)

        with patch("controller.package", hold), ThreadPoolExecutor(2) as pool:
            task = pool.submit(work, self.j, fd)
            try:
                self.assertTrue(compressing.wait(5))
                stop = pool.submit(self.act, "stop")
                self.assertEqual("stopping", stop.result(timeout=2)["status"])
            finally:
                release.set()
            task.result(timeout=5)
        s = self.j.snapshot()
        self.assertEqual(("stopped", 1, 3), (s["status"], len(s["history"]), len(self.calls())))
        with ZipFile(BytesIO(self.j.download(23))) as z:
            self.assertTrue(json.loads(z.read("cycle.json"))["stop_requested"])

    def test_director_and_repeat(self):
        self.setflag("repeat")
        self.settings(stagnation_limit=2)
        self.act("start", prompt="Test")
        s = self.wait("paused")
        self.assertEqual(("stagnation", "Test new cause"), (s["reason"], s["next_prompt"]))
        self.assertEqual(3, len(s["history"]))
        self.assertEqual(135, s["session"]["tokens"])
        self.assertIn("25-director", self.calls()[-1])

    def test_repeated_rejection_keeps_repair_and_stagnation_limit(self):
        self.setflag("reject")
        self.act("start", prompt="Test")
        s = self.wait("paused")
        self.assertEqual(("stagnation", "rejected", "Correct source", "Revise"),
                         (s["reason"], s["history"][0]["status"], s["next_prompt"],
                          s["history"][0]["recommendation"]))
        self.assertEqual(fresh()["best"], s["best"])
        self.assertEqual(3, len(s["history"]))
        self.assertTrue(all(h["director"]["action"] == "correct" and
                            h["status"] == "rejected" and not h["progress"] for h in s["history"]))
        self.assertIsNone(s["history"][0]["comparison"])
        self.assertEqual("not_comparable", self.cli("compare")["cycles_since_22"][0]["effects"])

    def test_automatic_correction_and_fresh_review(self):
        self.settings(max_cycles=2)
        self.setflag("reject")
        self.setflag("hold-24-research")
        self.cli("start")
        self.wait(name="24-research")
        first = self.cli("compare")["cycles_since_22"][0]
        self.assertEqual(("rejected", "correct", "", False),
                         (first["qa"], first["director"]["action"], first["pause_reason"],
                          first["research_progress"]))
        payload = json.loads((self.root/"24-research.json").read_text())
        self.assertEqual("Correct source", payload["prompt"])
        self.assertEqual(first["director"], payload["context"]["previous_director"])
        self.assertEqual({}, payload["context"]["latest_reviewed_experiments"])
        self.setflag("reject", False)
        self.setflag("hold-24-research", False)
        state = self.wait("paused")
        self.assertEqual("cycle_limit", state["reason"])
        self.assertEqual(["rejected", "passed"], [x["status"] for x in state["history"]])
        self.assertEqual(["23-research","23-qa","23-director","24-research","24-qa","24-director"],
                         [line.split()[0] for line in self.calls()])
        with ZipFile(BytesIO(self.j.download(23))) as z:
            self.assertEqual("rejected", json.loads(z.read("qa.json"))["verdict"])
            self.assertEqual(first["director"], json.loads(z.read("director.json")))
            self.assertEqual(b"Correct source", z.read("next-prompt.md"))
            self.assertFalse(json.loads(z.read("cycle.json"))["promotion"])

    def test_director_routes(self):
        for action in ("abandon", "redirect"):
            with self.subTest(action=action):
                self.j = Journal(self.root/f"route-{action}")
                self.settings(max_cycles=2)
                (self.root/"action").write_text(action)
                self.setflag("redirect")
                self.cli("start")
                state = self.wait("paused")
                self.assertEqual("cycle_limit", state["reason"])
                self.assertEqual(2, len(state["history"]))
                payload = json.loads((self.root/"24-research.json").read_text())
                self.assertEqual("Test new cause", payload["prompt"])
                self.assertEqual(action, payload["context"]["previous_director"]["action"])

    def test_director_cannot_override_controls(self):
        for i, (flag, action, reason) in enumerate((
                ("blocked", "correct", "qa_blocked"), ("reject", "continue", "qa_blocked"),
                ("reject", "redirect", "qa_blocked"), ("stop", "abandon", "review_stop"),
                ("exhausted", "stop", "no_evidence"), ("reject", "escalate", "director_escalate"),
                ("passed", "stop", "director_stop"), ("passed", "escalate", "director_escalate"))):
            with self.subTest(flag=flag, action=action):
                self.j = Journal(self.root/f"guard-{i}")
                self.setflag(flag)
                (self.root/"action").write_text(action)
                self.cli("start")
                state = self.wait("paused")
                self.assertEqual(reason, state["reason"])
                self.assertEqual(1, len(state["history"]))
                self.assertFalse(state["checkpoint"])
                self.setflag(flag, False)

    def test_exhausted_line_redirects_after_pass_only(self):
        for action in ("abandon", "redirect"):
            self.j = Journal(self.root/f"exhaust-{action}")
            self.settings(max_cycles=2)
            self.setflag("exhausted")
            (self.root/"action").write_text(action)
            self.cli("start")
            s = self.wait("paused")
            self.assertEqual(("cycle_limit", 2, 2), (s["reason"], s["stagnation"], len(s["history"])))
            data = json.loads((self.root/"24-research.json").read_text())
            self.assertIn("Payment timing 23",data["context"]["retired_lines"])
            self.assertEqual("Test new cause", data["prompt"])
            self.assertTrue(s["history"][0]["line_exhausted"])
            self.assertEqual("new cause", self.cli("compare")["cycles_since_22"][0]["director"]["alternatives"][0]["mechanism"])

    def test_ranked_alternative_does_not_reset_limit(self):
        self.settings(stagnation_limit=1)
        self.setflag("exhausted")
        (self.root/"action").write_text("abandon")
        self.cli("start")
        s = self.wait("paused")
        self.assertEqual(("stagnation", 1, "Test new cause"), (s["reason"],len(s["history"]),s["next_prompt"]))

    def test_full_mechanism_and_exhausted_line(self):
        options = [dict(objective=k, mechanism=m, viable=True, rationale="test")
                   for k,m in zip("ABC", ("EBIT","EBITDA","Sales growth"))]
        decision = dict(action="redirect", alternatives=options, current_line="Orders",
                        next_prompt="Test EBITDA alone", stop_when="Missing history", rationale="test")
        with self.assertRaises(Problem):
            validate("director",decision)
        validate("director",dict(decision,next_prompt="Test EBIT, by issuer"))
        with self.assertRaises(Problem):
            validate("director",dict(decision,action="stop"))
        self.setflag("exhausted")
        (self.root/"action").write_text("continue")
        self.cli("start")
        self.assertEqual("invalid_director",self.wait("failed")["detail"])
        (self.root/"action").write_text("stop")
        self.cli("resume")
        self.assertEqual("no_evidence", self.wait("paused")["reason"])
        self.assertEqual(4,len(self.calls()))

    def test_bad_ranking_requires_director_retry(self):
        self.setflag("invalid-ranking")
        self.cli("start")
        self.assertEqual("invalid_director", self.wait("failed")["detail"])
        self.setflag("invalid-ranking",False)
        (self.root/"action").write_text("stop")
        self.cli("resume")
        s = self.wait("paused")
        self.assertEqual("director_stop",s["reason"])
        self.assertEqual(4,len(self.calls()))

    def test_explicit_redirect_preserves_old_archive_and_correction(self):
        with self.assertRaisesRegex(Problem, "invalid_state"):
            self.act("redirect", prompt="new")
        self.setflag("reject")
        self.setflag("stop")
        self.cli("start")
        s = self.wait("paused")
        original = self.j.download(23)
        for prompt in (" ", s["next_prompt"], (ROOT/"default-prompt.md").read_text().upper(), "x"*16001):
            with self.assertRaisesRegex(Problem, "invalid_prompt"):
                self.act("redirect", prompt=prompt)
        path=self.root/"direction.md"
        path.write_text("A different public question")
        self.setflag("hold-24-research")
        self.cli("redirect", "--prompt-file", path)
        self.wait(name="24-research")
        data=json.loads((self.root/"24-research.json").read_text())
        self.assertEqual(path.read_text(),data["prompt"])
        self.assertNotIn("previous_director",data["context"])
        self.assertEqual("rejected",data["context"]["operator_redirect"]["prior_verdict"])
        self.assertEqual(1,self.j.snapshot()["stagnation"])
        self.assertEqual(s["next_prompt"],self.j.snapshot()["history"][0]["next_prompt"])
        self.assertEqual(original,self.j.download(23))
        self.setflag("fail-24-research")
        self.setflag("hold-24-research",False)
        self.wait("failed")
        with self.assertRaisesRegex(Problem, "invalid_state"):
            self.act("redirect",prompt="discard checkpoint")

    def test_director_checkpoint_and_stop(self):
        self.setflag("hold-23-director")
        self.setflag("fail-23-director")
        self.cli("start")
        state = self.wait(name="23-director")
        self.assertEqual("director", state["stage"])
        self.cli("stop")
        self.setflag("hold-23-director", False)
        state = self.wait("failed")
        self.assertEqual("director_error", state["reason"])
        self.assertTrue(state["stop_requested"])
        self.assertFalse(state["history"])
        self.setflag("fail-23-director", False)
        for flag in ("overlong", "leak", "invalid"):
            if flag == "invalid":
                (self.root/"action").write_text("approve")
            self.setflag(flag)
            self.cli("resume")
            failed = self.wait("failed")
            self.assertEqual("invalid_director", failed["detail"])
            self.assertEqual("director", failed["stage"])
            self.assertTrue(failed["checkpoint"])
            self.setflag(flag, False)
        (self.root/"action").write_text("continue")
        self.cli("resume")
        state = self.wait("stopped")
        self.assertEqual("user_stop", state["reason"])
        self.assertEqual(["23-research", "23-qa"] + ["23-director"]*5,
                         [line.split()[0] for line in self.calls()])
        with ZipFile(BytesIO(self.j.download(23))) as z:
            run = json.loads(z.read("run.json"))
            self.assertEqual(4, len(run["failures"]))
            self.assertEqual(3, len(run["calls"]))
            self.assertEqual("high", run["calls"][-1]["effort"])
            self.assertEqual(45, state["history"][0]["tokens"])

    def test_comparison_all_cycles_beyond_detail_window(self):
        self.settings(max_cycles=22)
        self.setflag("mixed")
        self.cli("start")
        s = self.wait("paused")
        self.assertEqual("cycle_limit", s["reason"])
        data = json.loads((self.root / "44-research.json").read_text())["context"]
        self.assertEqual(20, len(data["lessons"]))
        earlier = data["comparison_history"]
        self.assertEqual(list(range(23, 44)), [h["cycle"] for h in earlier["cycles_since_22"]])
        self.assertEqual("mixed", earlier["cycles_since_22"][0]["A"]["effect"])
        report = self.cli("compare")
        self.assertEqual(list(range(1, 23)), [int(n) for n in re.findall(
            r"^\| \[(\d+)\]", report["cycles_1_to_22"], re.M)])
        self.assertEqual(22, len(report["cycles_since_22"]))
        latest = report["cycles_since_22"][-1]
        self.assertTrue(latest["research_progress"])
        self.assertEqual("not_comparable", latest["B"]["effect"])
        self.assertEqual(12, latest["A"]["pairs"])
        self.assertEqual("No dated source remains", latest["stop_when"])
        self.assertEqual(0, report["prospective_credit"])
        self.assertEqual(66, len(self.calls()))

    def test_review_pauses_before_next_cycle(self):
        for i, advice in enumerate(("stop", "redirect")):
            self.setflag(advice)
            self.cli("resume" if i else "start")
            s = self.wait("paused")
            self.assertEqual("review_" + advice, s["reason"])
            self.assertEqual(24+i, s["cycle"])
            self.assertFalse(s["checkpoint"])
            self.assertEqual(3*(1+i), len(self.calls()))
            self.assertEqual(advice, s["history"][-1]["comparison"]["advice"])
            self.setflag(advice, False)

    def test_unsupported_gain_requires_new_review_only(self):
        self.setflag("unsupported")
        self.cli("start")
        s = self.wait("failed")
        self.assertEqual("invalid_review", s["detail"])
        self.assertFalse(s["history"])
        self.setflag("unsupported", False)
        self.setflag("stop")
        self.cli("resume")
        self.assertEqual("review_stop", self.wait("paused")["reason"])
        self.assertEqual(4, len(self.calls()))

    def test_same_count_is_not_a_matched_comparison(self):
        review = dict(A=dict(pairs=5, rows=[1,2]), B=dict(pairs=0), C=dict(pairs=0))
        base = dict(control="combined", objective="A", population="US", matched="5",
                    candidate="New", result="One miss")
        pressure = dict(base, control="pressure")
        check_comparisons(review, [base, pressure])
        for change in (dict(control="other"), dict(control="combined"), dict(candidate="Older"),
                       dict(population="Brazil"), dict(result="unavailable"), dict(matched="4")):
            with self.assertRaises(Problem):
                check_comparisons(review, [base, pressure | change])

    def test_empty_or_invalid(self):
        for flag, command in (("malformed", "start"), ("bad-date", "resume"),
                              ("offline", "resume"), ("empty", "resume")):
            self.setflag(flag)
            self.cli(command)
            s = self.wait("paused" if flag == "empty" else "failed")
            self.assertEqual("qa_blocked" if flag == "empty" else "invalid_output", s["reason"])
            self.setflag(flag, False)
        self.assertEqual(1, len(s["history"]))

    def test_repair_prompt_is_required_only_for_adverse_review(self):
        self.settings(auto_continue=False)
        self.setflag("empty-correction")
        self.act("start", prompt="Test")
        s = self.wait("paused")
        self.assertEqual("investigate 24", s["next_prompt"])
        self.setflag("reject")
        self.cli("resume")
        s = self.wait("failed")
        self.assertEqual("invalid_review", s["detail"])
        self.setflag("empty-correction", False)
        self.cli("resume")
        s = self.wait("paused")
        self.assertEqual("Correct source", s["next_prompt"])
        with ZipFile(BytesIO(self.j.download(24))) as z:
            self.assertEqual("invalid_review", json.loads(z.read("run.json"))["failures"][0]["detail"])

    def test_model_version_reuse(self):
        self.setflag("duplicate")
        self.act("start", prompt="Test")
        s = self.wait("failed")
        self.assertEqual(1, len(s["history"]))
        self.assertEqual("invalid_output", s["reason"])

    def test_abandoned_worker_is_not_started_by_poll(self):
        fd = self.j.lease()
        with self.j.edit() as (s, db):
            reserve(s, db)
            s.update(status="running", stage="research", stop_requested=True)
        os.close(fd)
        s = self.j.snapshot()
        self.assertEqual("interrupted", s["status"])
        self.assertTrue(s["stop_requested"])
        self.assertFalse((self.root/"calls").exists())
        self.cli("resume")
        self.wait("stopped")

    def test_limits(self):
        self.settings(max_cycles=2)
        self.cli("start")
        self.assertEqual("cycle_limit", self.wait("paused")["reason"])
        self.settings(max_tokens=40)
        self.cli("resume")
        self.assertEqual("token_limit", self.wait("paused")["reason"])
        self.setflag("unmetered")
        self.cli("resume")
        self.assertEqual("usage_unknown", self.wait("paused")["reason"])
        self.setflag("exhausted")
        self.cli("resume")
        self.assertEqual("no_evidence", self.wait("paused")["reason"])
        s = fresh()
        s["session"]["started_at"] = "2020-01-01T00:00:00+00:00"
        s["settings"]["max_minutes"] = 1
        s["active"] = {"research": {"exhausted":False}}
        self.assertEqual("time_limit", pause_reason(s, {"status":"passed"}))

    def test_settings_stale_integrity(self):
        for edit in ({"max_cycles":True}, {"model":"bad"}, {"effort":"bogus"}, {"max_cycles":0}):
            with self.assertRaisesRegex(Problem,"invalid_settings"):
                self.settings(**edit)
        v = self.j.snapshot()["revision"]
        self.act("steer", text="New")
        with self.assertRaisesRegex(Problem, "stale"):
            change(self.j,"steer",{"text":"Old"}, v)
        with sqlite3.connect(self.j.path) as db:
            db.execute("UPDATE control SET body=?", (b"{}",))
        with self.assertRaisesRegex(Problem,"integrity"):
            self.j.snapshot()

    def test_arithmetic_only(self):
        self.assertFalse(reliability(27,30)["arithmetic_pass"])
        self.assertTrue(reliability(28,30)["arithmetic_pass"])
        self.assertFalse(reliability(29,29)["arithmetic_pass"])
        self.assertAlmostEqual(.7363,reliability(392,506)["wilson_lower"],places=4)
        self.assertIsNone(reliability(0,0)["accuracy"])


if __name__ == "__main__":
    unittest.main()
