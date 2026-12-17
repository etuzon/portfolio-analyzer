"""Isolated two-attempt campaign tests. No live model or research journal."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import campaign
from agents import Problem
import test_loop


class Renewal(unittest.TestCase):
    def setUp(self):
        h = self.h = test_loop.Run()
        h.setUp()
        self.addCleanup(h.doCleanups)
        h.act("start")
        h.wait("paused")
        with h.j.edit() as (s, _):
            self.patch("BASE", s["history"][-1]["archive_sha256"])
        h.setflag("repeat")
        h.act("campaign", cycle=28)
        h.wait("paused")
        with h.j.edit() as (s, _):
            last = s["history"][-1]
            last["reason"] = s["reason"] = "stagnation"
            s["stagnation"] = 6
            self.patch("ANCHOR", last["archive_sha256"])
        self.patch("GATES", {})
        self.patch("ROOT", h.root)
        (h.root/"renewal").mkdir()
        self.gate(29)

    def patch(self, key, value):
        p = patch.object(campaign, key, value)
        p.start()
        self.addCleanup(p.stop)

    def gate(self, n):
        h = self.h
        folder = h.root / "renewal"
        question = (folder if n == 29 else h.root) / f"{n}.md"
        question.write_text(f"Study {n}")
        (folder/"scope.md").write_text("scope")
        (folder/f"{n}-support.txt").write_text("support")
        gate = dict(model="gpt-6.3-astra", effort="high", web=0, cycle=n,
                    previous=h.j.snapshot()["history"][-1]["archive_sha256"],
                    protocol_sha256=sha256(f"scope\nStudy {n}\nsupport".encode()).hexdigest(),
                    decision={"action": "audit" if n == 29 else "test"})
        data = json.dumps(gate).encode()
        (folder/f"{n}-gate.json").write_bytes(data)
        campaign.GATES[n] = sha256(data).hexdigest()
        if n == 30:
            data = b"fixed comparisons"
            (h.root/"30-data.md").write_bytes(data)
            (h.root/"30-data.sha256").write_text(f"{sha256(data).hexdigest()}  campaign/30-data.md")

    def test_preflight_and_opening_pause_are_mandatory(self):
        h = self.h
        with h.j.edit() as (s, _):
            for key, value in (("reason","user_stop"), ("stagnation",5), ("stop_requested",True),
                               ("steering","other"), ("backlog_pending",True)):
                with self.subTest(key=key), self.assertRaises(Problem):
                    campaign.prepare(s | {key:value},29)
        for name in ("29-gate.json", "29-support.txt","29.md","scope.md"):
            path = h.root/"renewal"/name
            data = path.read_bytes()
            path.write_bytes(data+b"changed")
            with self.assertRaises(Problem):
                h.act("campaign", cycle=29)
            path.write_bytes(data)

    def test_budget_retry_and_cap(self):
        h = self.h
        h.setflag("fail-29-qa")
        h.act("campaign", cycle=29)
        before = h.wait("failed")
        self.assertEqual(before["campaign_budget"]["used"], 0)
        h.setflag("fail-29-qa", False)
        h.act("resume")
        after = h.wait("paused")
        self.assertEqual(after["session"]["started_at"], before["session"]["started_at"])
        self.assertEqual((after["stagnation"], after["reason"]), (7, "cycle_limit"))
        self.assertEqual(after["campaign_budget"],dict(used=1,remaining=1,limit=2,
                                                       opening_stagnation=6,stagnation=1))
        with self.assertRaises(Problem):
            h.act("campaign", cycle=30)
        self.gate(30)
        h.act("campaign", cycle=30)
        end = h.wait("paused")
        self.assertEqual((end["stagnation"], end["campaign_budget"]["remaining"]), (8,0))
        self.assertEqual(end["campaign_budget"]["stagnation"],2)
        with self.assertRaises(Problem):
            h.act("campaign", cycle=31)
        with self.assertRaises(Problem):
            h.act("resume")

    def test_no_revival_after_qa_stop_or_rejection(self):
        h = self.h
        h.setflag("stop")
        h.act("campaign", cycle=29)
        self.assertEqual(h.wait("paused")["reason"],"review_stop")
        self.gate(30)
        with self.assertRaises(Problem):
            h.act("campaign", cycle=30)
        with h.j.edit() as (s, _):
            last = s["history"][-1]
            last["reason"] = s["reason"] = "cycle_limit"
            last["status"] = "rejected"
            with self.assertRaises(Problem):
                campaign.prepare(s,30)

    def test_user_stop_wins(self):
        h = self.h
        h.setflag("hold-29-research")
        h.act("campaign", cycle=29)
        h.wait(name="29-research")
        h.act("stop")
        h.setflag("hold-29-research",False)
        end=h.wait("stopped")
        self.assertEqual(end["reason"],"user_stop")
        self.assertEqual(end["campaign_budget"]["used"],1)
        self.assertEqual(end["history"][-1]["status"],"passed")
