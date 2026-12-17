"""Exercise campaign gates with isolated workers and synthetic archives only."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import campaign
import test_loop


class Campaign(unittest.TestCase):
    def setUp(self):
        self.run_loop = test_loop.Run()
        self.run_loop.setUp()
        self.addCleanup(self.run_loop.doCleanups)
        h = self.run_loop
        h.act("start")
        initial = h.wait("paused")
        self.assertEqual(initial["cycle"], 28)
        self.sha = initial["history"][-1]["archive_sha256"]
        p = patch.object(campaign, "BASE", self.sha)
        p.start()
        self.addCleanup(p.stop)

    def test_campaign_limits_and_provenance(self):
        h = self.run_loop
        for i in range(28, 31):
            with self.assertRaisesRegex(campaign.Problem, "invalid_state"):
                h.act("campaign", cycle=i + 1)
            if i == 30:
                with patch.object(campaign, "supplement", return_value="synthetic"):
                    h.act("campaign", cycle=i)
            else:
                h.act("campaign", cycle=i)
            state = h.wait("paused")
            self.assertEqual((i+1, 1, "cycle_limit"),
                             (state["cycle"], state["session"]["cycles"], state["reason"]))
            data = json.loads((h.root / f"{i}-research.json").read_text())
            self.assertIn(f"# {i} ·", data["prompt"])
            self.assertEqual(data["context"]["operator_redirect"]["archive_sha256"],
                             state["history"][-2]["archive_sha256"])
            self.assertEqual(data["context"]["campaign"], "28-30")
            self.assertEqual("previous_director" in data["context"], i > 28)
        with self.assertRaisesRegex(campaign.Problem, "invalid_state"):
            h.act("campaign", cycle=31)

    def test_cannot_bypass_review_stop(self):
        h = self.run_loop
        h.setflag("stop")
        h.act("campaign", cycle=28)
        self.assertEqual(h.wait("paused")["reason"], "review_stop")
        with self.assertRaisesRegex(campaign.Problem, "campaign_paused"):
            h.act("campaign", cycle=29)

    def test_stagnation_and_rejection(self):
        h = self.run_loop
        h.settings(stagnation_limit=1)
        h.setflag("reject")
        h.act("campaign", cycle=28)
        state = h.wait("paused")
        self.assertEqual((state["reason"], state["next_prompt"]), ("stagnation", "Correct source"))
        with self.assertRaisesRegex(campaign.Problem, "campaign_paused"):
            h.act("campaign", cycle=29)

    def test_integrity_and_model(self):
        h = self.run_loop
        for key in ("BASE", "LEDGER_SHA"):
            with patch.object(campaign, key, "0" * 64), self.assertRaises(campaign.Problem):
                h.act("campaign", cycle=28)
        h.settings(effort="high")
        with self.assertRaisesRegex(campaign.Problem, "invalid_settings"):
            h.act("campaign", cycle=28)

    def test_retry_pinned_and_archived_resume_refused(self):
        h = self.run_loop
        h.setflag("fail-28-qa")
        h.act("campaign", cycle=28)
        state = h.wait("failed")
        with self.assertRaisesRegex(campaign.Problem, "campaign_paused"):
            h.settings(effort="high")
        h.setflag("fail-28-qa", False)
        h.act("resume")
        after = h.wait("paused")
        self.assertEqual(state["session"]["started_at"], after["session"]["started_at"])
        self.assertEqual(45, after["session"]["tokens"])
        with self.assertRaisesRegex(campaign.Problem, "campaign_paused"):
            h.act("resume")

    def test_limits_and_pinned_question(self):
        h = self.run_loop
        with patch.object(campaign, "ROOT", h.root):
            for name in ("28.sha256", "scope.md", "28.md"):
                (h.root / name).write_bytes((test_loop.ROOT / "campaign" / name).read_bytes())
            (h.root / "28.md").write_text("another study")
            with self.assertRaisesRegex(campaign.Problem, "integrity"):
                h.act("campaign", cycle=28)
        h.settings(max_cycles=1, max_tokens=10)
        h.act("campaign", cycle=28)
        self.assertEqual(h.wait("paused")["reason"], "token_limit")
        with self.assertRaisesRegex(campaign.Problem, "campaign_paused"):
            h.act("campaign", cycle=29)
