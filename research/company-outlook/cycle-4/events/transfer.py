"""Post hoc sensitivity to guidance history length on known outcomes. No new cases."""

import sys
from math import isclose
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from predict import ROOT, check, read, save


def score(cycle):
    folder = ROOT if cycle == 4 else ROOT.parents[1] / "cycle-3/events"
    calls = read(folder / "predictions.csv")
    cases = {(r["symbol"], r["issued"]): r for r in read(folder / "cases.csv")}
    assert len(cases) == len(calls) == (48 if cycle == 4 else 80)
    values = []
    for symbol in sorted({r["symbol"] for r in calls}):
        history = []
        for c in sorted((r for r in calls if r["symbol"] == symbol), key=lambda r: r["issued"]):
            date = c["issued"]
            ratios = [ratio for when, ratio in history if when < date]
            current = cases[symbol, date]
            raw = float(c["raw_m"])
            if date >= "2024-01-01":
                assert len(ratios) >= 4
                rolling = raw / median(ratios[-4:])
                expanding = raw / median(ratios)
                if cycle == 4:
                    assert isclose(rolling, float(c["adjusted_m"]))
                else:
                    assert isclose(expanding, float(c["corrected_m"]))
                actual = float(current["actual_m"])
                values.append(
                    {
                        "symbol": symbol,
                        "raw": abs(raw - actual) * 100 / actual,
                        "growth": abs(float(c["growth_m"]) - actual) * 100 / actual,
                        "rolling": abs(rolling - actual) * 100 / actual,
                        "expanding": abs(expanding - actual) * 100 / actual,
                    }
                )
            history.append((current["announced"], raw / float(current["actual_m"])))
    for symbol in ["all", *sorted({r["symbol"] for r in values})]:
        subset = [r for r in values if symbol == "all" or r["symbol"] == symbol]
        yield dict(
            cycle=cycle,
            issuer=symbol,
            final_calls=len(subset),
            **{
                name + "_mape_pct": mean(r[name] for r in subset)
                for name in ("raw", "growth", "rolling", "expanding")
            },
            rolling_beats_raw=sum(r["rolling"] < r["raw"] for r in subset),
            rolling_beats_growth=sum(r["rolling"] < r["growth"] for r in subset),
            rolling_beats_expanding=sum(r["rolling"] < r["expanding"] for r in subset),
        )


if __name__ == "__main__":
    check("predictions.sha256")
    check("results.sha256")
    with TemporaryDirectory() as directory:
        file = Path(directory) / "transfer.csv"
        save(file, [*score(4), *score(3)])
        if sys.argv[1:] == ["--save"]:
            with (ROOT / file.name).open("xb") as f:
                f.write(file.read_bytes())
        assert (ROOT / file.name).read_bytes() == file.read_bytes()
        print("History-length check reproduced. Added zero new observations.")
