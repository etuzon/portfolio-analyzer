"""Exercise all four readers together against temporary, artificial statements only."""
from contextlib import ExitStack, redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import annual9 as bridge
from check_follow import AnnualClock, fake, invalid, main
from model8 import ids


def check():
    with TemporaryDirectory() as temp, ExitStack() as stack:
        root = Path(temp)
        histories = {p: root / d.relative_to(bridge.ROOT) for p, d in bridge.HISTORIES.items()}
        stack.enter_context(patch.multiple(bridge, ROOT=root, HISTORIES=histories))
        for obj in (main, bridge.seven, bridge.shadow, bridge.follow8):
            stack.enter_context(patch.object(obj, "datetime", AnnualClock))
        expected = {}
        for panel, directory in histories.items():
            module, _, _ = bridge.shadow.PANELS[panel]
            stack.enter_context(patch.object(module, "datetime", AnnualClock))
            subset = bridge.follow8.ledger(panel, "annual")
            missing, conflict = subset[0]["peers"].split()[0], subset[-1]["cik"]
            exclude = {missing} if panel == "original" else {missing, conflict}
            expected[panel] = [
                sum(exclude.isdisjoint(ids(c)) for c in data)
                for data in (module.frozen(), subset)
            ]
            with patch.object(module, "HISTORY", directory), redirect_stdout(io.StringIO()):
                if panel == "original":
                    with (patch.object(module, "retrieve", lambda keys, folder: dict.fromkeys(keys)),
                          patch.object(module, "observation", lambda k, *a: fake(k, missing, conflict))):
                        module.run(refresh=True)
                else:
                    with patch.object(module, "observe", lambda client, folder, k, *a: fake(k, missing, conflict)):
                        module.check(True)
        with redirect_stdout(io.StringIO()) as output:
            bridge.compare()
        lines = output.getvalue().splitlines()
        for panel, (full, count) in expected.items():
            assert sum(line.startswith(panel + " ") and f" {full} graded," in line for line in lines) == 2
            assert any(line.startswith(panel + " ") and f" {full} grades of " in line
                       and f" {count} with comparable signals" in line for line in lines)
            payload, = [line.split(" ", 3)[-1] for line in lines if line.startswith(panel + " annual ")]
            stats = json.loads(payload)
            assert stats["mechanical"] == count and not stats["verified"]
        grades, = histories["original"].glob("*/grades.csv")
        grades.write_text("corrupt synthetic snapshot")
        with redirect_stdout(io.StringIO()):
            invalid(bridge.compare)
        print("Synthetic full and paired annual checks", expected, "corrupt snapshot rejected")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    check()
