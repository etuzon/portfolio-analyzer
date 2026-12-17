"""Run from this directory with python3 -B -m unittest test_chart_study."""
from datetime import date, timedelta
import unittest

from chart_study import Bar, episode, indicators, rate, setup, study, walk_forward


def bar(i, low, high, close, opening=None):
    return Bar(date(2020, 1, 1) + timedelta(days=i),
               close if opening is None else opening, high, low, close, None)


class ChartStudyTests(unittest.TestCase):
    def test_exact_atr_boundaries(self):
        bars = [bar(i, 10.1, 10.2, 10.2) for i in range(29)]
        bars.append(bar(29, 10.2, 10.3, 10.2))
        result = study(bars)
        self.assertEqual(result["setup"]["group"], "0-1")
        self.assertEqual(result["same_gap"]["alert"]["n"], 1)
        bars.append(bar(30, 10.1, 10.2, 10.1))
        self.assertEqual(study(bars)["setup"]["group"], "(1,2]")

    def test_first_close_and_next_open(self):
        bars = [bar(0, 90, 100, 96), bar(1, 96, 103, 100),
                bar(2, 97, 102, 101), bar(3, 98, 106, 104, opening=105),
                bar(4, 101, 110, 109)]
        state = setup(bars, [None], 0, 1, "above")
        one = episode(bars, 0, 1, 1, "above", state)
        self.assertTrue(one["intraday_breach"])
        self.assertFalse(one["alert"])
        self.assertIsNone(one["post_up"])
        three = episode(bars, 0, 3, 1, "above", state)
        self.assertEqual(three["first_alert"], bars[2].day)
        self.assertTrue(three["up"])
        self.assertAlmostEqual(three["post"], 104 / 105 - 1)
        self.assertFalse(three["joint"])

    def test_downside_then_rebound(self):
        bars = [bar(0, 90, 100, 96), bar(1, 85, 95, 88), bar(2, 88, 93, 92, 89)]
        result = episode(bars, 0, 1, 1, "below", {"level": 90})
        self.assertFalse(result["up"])
        self.assertTrue(result["post_up"])
        self.assertTrue(result["joint"])

    def test_warmup_flat_and_pending(self):
        bars = [bar(i, 100, 100, 100) for i in range(29)]
        self.assertIsNone(indicators(bars[:14])[1]["atr14"])
        result = study(bars)
        self.assertIsNone(result["snapshot"]["rsi14"])
        self.assertIsNone(result["setup"]["group"])
        self.assertEqual(result["grid_pending"], [bars[19].day])
        self.assertIsNone(result["all_origins"]["alert"]["historical_pct"])
        self.assertGreater(rate([False]*10)["wilson95_iid_pct"][1], 0)

    def test_no_future_label_in_replay(self):
        rows = [{"group": "A", "up": True}] * 10 + [{"group": "B", "up": False}] * 10
        self.assertEqual(walk_forward(rows, "A", "up"), {"n": 0})
        rows.append({"group": "A", "up": False})
        scores = walk_forward(rows, "A", "up")
        self.assertEqual(scores["n"], 1)
        self.assertEqual(scores["matched_brier"], 1)
        self.assertEqual(scores["base_brier"], .25)


if __name__ == "__main__":
    unittest.main()
