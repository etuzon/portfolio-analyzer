"""Synthetic calibration of paired errors and conditional omission ranges."""
import unittest
from unittest.mock import patch
import numpy as np
import extension
from check_sensitivity import example
from sensitivity import collect


class Paired(unittest.TestCase):
    @patch.object(extension,"DRAWS",100)
    def test_no_error(self):
        rows=[example(y) | dict(c_profit_q1="3",c_profit_q2="0") for y in range(2020,2025)]
        pairs,_=collect(rows)
        out=extension.extend(pairs)
        self.assertAlmostEqual(out["history_mean"]["mae"],1.4)
        self.assertEqual(out["history_mean"]["correct_sign"],5)
        np.testing.assert_allclose(out["omit"]["id"]["flat"],[-2.4,-2.4])
        np.testing.assert_allclose(out["intervals"]["flat"]["direction_pp"],[100,100])
        np.testing.assert_allclose(out["intervals"]["flat"]["bias"],[2.4,2.4])
        np.testing.assert_allclose(out["intervals"]["flat"]["median"],[-2.4,-2.4])


if __name__=="__main__":
    unittest.main()
