"""Synthetic arithmetic and coverage checks only. Never open the real ledger here."""
from unittest import TestCase, main
from unittest.mock import patch

import sensitivity


def example(y):
    d = dict(id=str(y % 3), group=str(y % 3), sector=str(y % 2), year=str(y),
             name="Synthetic", c_profit_product="", raw_sales="120", raw_prev_sales="100",
             raw_prev_gross="30", raw_gross="48", c_sales_nine="8", c_sales_q3="20",
             sales="1100", prev_sales="1000", op="124", prev_op="100",
             outcome="example", out_profit="2.4", published=f"{y+2}-02-11")
    for label in ("q3", "nine", "annual"):
        d[label+"_url"] = "example"
        d[label+"_date"] = f"{y}-11-01"
    for k in sensitivity.CORE:
        d["c_profit_"+k] = "0"
    return d


class Synthetic(TestCase):
    def test_formula(self):
        row = example(2020)
        p = sensitivity.inputs(row)
        self.assertEqual((p["candidate"], p["fixed19"], p["prior_q3"], p["current_nine"]),
                         (2.4, 8.0, 6.0, 3.2))
        self.assertEqual(sensitivity.inputs(row | {"raw_prev_gross": "-30"})["candidate"], -2.4)
        self.assertEqual(sensitivity.inputs(row | {"raw_prev_gross": "0"})["candidate"], 0)

    def test_abstentions(self):
        r = example(2020)
        for key, value in (("nine_date", "2020-12-13"), ("raw_prev_sales", "0"),
                           ("raw_gross", ""), ("c_profit_annual", ""), ("nine_url", "other"),
                           ("op", ""), ("published", "2022-07-01")):
            pairs, excluded = sensitivity.collect([r | {key:value}])
            self.assertEqual((pairs, sum(excluded.values())), ([], 1))
        self.assertIn("skip", sensitivity.report([r]))
        with self.assertRaisesRegex(ValueError, "Outcome mismatch"):
            sensitivity.collect([r | {"op":"125"}])

    @patch.object(sensitivity, "DRAWS", 100)
    def test_errors(self):
        rows = [example(y) for y in range(2020, 2025)]
        result = sensitivity.report(rows)
        self.assertEqual(result["core"]["candidate"]["mae"], 0)
        self.assertEqual(result["core"]["flat"]["candidate_wins"], 5)
        self.assertEqual(result["core"]["flat"]["bias"], -2.4)
        self.assertEqual(result["core"]["candidate"]["correct_sign"], 5)
        self.assertIsNone(result["product"])
        self.assertAlmostEqual(result["stability"]["interval"][1], -2.4)


if __name__ == "__main__":
    main()
