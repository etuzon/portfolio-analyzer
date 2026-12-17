"""Read-only bridge to the four original annual comparison readers, after both refreshes."""
from contextlib import ExitStack
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cycle-8"))

import follow8
from rule import MAIN as SIX_METHODS

seven = follow8.previous
shadow = seven.shadow
ROOT = HERE.parents[2] / ".runtime"
HISTORIES = {
    "original": ROOT / "f011-cycle2/followups",
    "screened": ROOT / "f011-cycle3/prospective/followups",
}


def compare():
    # cycle-3/sources.py changes collect.CACHE before cycle-2/evidence.py is
    # imported by later studies. Resolve the actual refresh directories explicitly.
    with ExitStack() as stack:
        for panel, directory in HISTORIES.items():
            module, prefix, _ = shadow.PANELS[panel]
            assert module.HERE == HERE.parent / ("cycle-2" if panel == "original" else "cycle-3")
            receipts = sorted(directory.glob("*/complete.json"))
            if not receipts:
                raise FileNotFoundError(f"No completed {panel} refresh in {directory}")
            print(panel, "using", directory.relative_to(ROOT), len(receipts), "receipt(s)")
            stack.enter_context(patch.object(module, "HISTORY", directory))
            for receipt in receipts:
                assert (receipt.parent / (prefix + ".sha256")).read_bytes() == (
                    module.HERE / (prefix + ".sha256")
                ).read_bytes()
        for panel in HISTORIES:
            print("Cycle 5")
            shadow.compare(panel)
            print("Cycle 6")
            with patch.multiple(shadow, HERE=HERE.parent / "cycle-6", MAIN=SIX_METHODS):
                shadow.compare(panel)
            print("Cycle 7")
            seven.annual(panel)
        for panel in HISTORIES:
            print("Cycle 8")
            follow8.inspect(panel, "annual")


if __name__ == "__main__":
    compare()
