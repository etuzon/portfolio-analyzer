"""Small adversarial tests for Cycle 14's research code. No application imports."""

from decimal import Decimal as D
from tempfile import TemporaryDirectory
import unittest
from pathlib import Path

from files14 import keep
from factors import Absent, amount, direction, level, mix, pos, sign, stage
from forecast import clip, fit
from mixes import gross
from score import following, future
from simulate import HINT, PLANTS, run_one


def annual(net, prior_net, sales="100", prior_sales="100", tag="Revenue"):
    return dict(
        net=net,
        prev_net=prior_net,
        sales=sales,
        prev_sales=prior_sales,
        sales_tags=tag,
        prev_sales_tags=tag,
        problem="",
    )


def shelf(a, b, c, net=True):
    r = {k + suffix: "" for k in ["finished", "raw", "wip"] for suffix in ["", "_net"]}
    r.update(
        {
            k + ("_net" if net else ""): str(v)
            for k, v in zip(["raw", "wip", "finished"], [a, b, c], strict=True)
        }
    )
    r["inventory" if net else "gross_stock"] = str(a + b + c)
    return r


class ResearchRules(unittest.TestCase):
    def test_materiality(self):
        self.assertEqual(sign(D("0.5000000001")), "flat")
        self.assertEqual(sign(D("-0.5000000001")), "flat")
        self.assertEqual(sign(D("0.5000000002")), "up")
        self.assertEqual(sign(D("-0.5000000002")), "down")
        for growth, margin, want in [
            (1, 3, "flat"),
            (2, ".50", "flat"),
            ("1.01", ".51", "up"),
            ("-1.01", "-.51", "down"),
            (5, -5, "flat"),
            (-1, -2, "flat"),
        ]:
            self.assertEqual(direction(D(growth), D(margin)), want)

    def test_unsigned_and_missing(self):
        for value in ["", "conflict", "-1", "NaN", "Infinity"]:
            with self.assertRaises(Absent):
                amount({"finished": value}, "finished")
        with self.assertRaises(Absent):
            pos({"sales": "0"}, "sales")
        self.assertEqual(amount({"net": "-100"}, "net"), -100)

    def test_median_continuity(self):
        a, b = annual("-5", "99"), annual("99", "6")
        self.assertEqual(level(a, b, "net"), (-5, 6))
        for field, v in [
            ("net", "98"),
            ("sales", "99"),
            ("prev_sales_tags", "Different"),
        ]:
            with self.assertRaises(Absent):
                level(a, b | {field: v}, "net")

    def test_stages_cannot_switch_basis(self):
        n, g = shelf(1, 2, 7), shelf(3, 1, 6, False)
        with self.assertRaises(Absent):
            stage(n, g, "finished")
        with self.assertRaises(Absent):
            stage(n | {"finished": "8"}, n, "finished")
        self.assertEqual(stage(n | {"finished": "7"}, n, "finished")[-1], "net")

    def test_bridge_and_sign(self):
        for net, fn, total in [(True, mix, "inventory"), (False, gross, "gross_stock")]:
            now, old = shelf(2, 3, 5, net), shelf(1, 2, 7, net)
            self.assertEqual(fn(now, old), 20)
            with self.assertRaises(Absent):
                fn(now, old | {total: "11"})
            with self.assertRaises(Absent):
                fn(now, shelf(0, 0, 0, net))
            with self.assertRaises(Absent):
                fn(now, shelf(1, 2, 7, not net))

    def test_future_sales_recast_separate(self):
        current, previous = annual("6", "3"), annual("3", "4")
        self.assertEqual(following(current, previous), (0, 6, True))
        self.assertEqual(following(current, previous | {"sales": "110"}), (0, 6, False))
        with self.assertRaises(Absent):
            following(current | {"prev_sales_tags": "Other"}, previous)

    def test_no_substitute_peer(self):
        ids = ["target", "A", "B"]
        book = {(year, name): annual("6", "3") for name in ids for year in [2022, 2023]}
        book[2023, "target"] = annual("12", "6", "120")
        self.assertEqual(future(book, 2022, ids)[0], "up")
        book[2023, "B"]["problem"] = "ambiguous"
        result = future(book, 2022, ids)
        self.assertEqual(result[0], "")
        self.assertIn("B=ambiguous", result[1])

    def test_fit_guard(self):
        line = [(D(i), D(2 * i + 3)) for i in range(30)]
        self.assertEqual(fit(line), (3, 2))
        self.assertEqual(fit(line[:-1]), ("", ""))
        self.assertEqual(fit([line[0]] * 30), ("", ""))
        self.assertEqual((clip(99), clip(-99)), (20, -20))

    def test_counterfactuals(self):
        for firm in PLANTS:
            for driver in HINT:
                baseline = run_one(firm, driver, "carry", 0, 0.05, -0.03, 0.01)
                self.assertEqual(
                    run_one(firm, driver, "break", 0, 0.05, -0.03, 0.01), baseline
                )
                for pulse in [-0.14, 0.14]:
                    self.assertEqual(
                        run_one(firm, driver, "detached", pulse, 0.05, -0.03, 0.01),
                        baseline,
                    )

    def test_refuse_history_replacement(self):
        with TemporaryDirectory() as directory:
            f = Path(directory) / "dummy"
            keep(f, "original")
            keep(f, "original")
            with self.assertRaises(ValueError):
                keep(f, "changed")
            self.assertEqual(f.read_text(), "original")


if __name__ == "__main__":
    unittest.main()
