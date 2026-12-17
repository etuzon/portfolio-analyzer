"""Planning only. No data imports, forecast generation, settlement or endpoints."""
import csv
from io import StringIO
from itertools import product
from math import ceil, sqrt
from pathlib import Path
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
Z = NormalDist().inv_cdf(1 - .025 / 2)
B = NormalDist().inv_cdf(.8)


def keep(name, rows):
    text = StringIO(newline="")
    writer = csv.DictWriter(text, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    body = text.getvalue().encode()
    path = HERE / name
    if path.exists():
        if body != path.read_bytes():
            raise ValueError(f"Replay differs from {name}")
    else:
        with path.open('xb') as file:
            file.write(body)


def count(method, effect, spread):
    if method == 'eps':
        n = ceil(((Z + B) * spread / effect) ** 2)
    elif method in ('q1', 'declines'):
        p, delta = spread / 100, effect / 100
        if not 0 < delta <= p <= 1:
            raise ValueError("Check percent units or discordance")
        n = ceil(((Z * sqrt(p) + B * sqrt(p - delta**2)) / delta) ** 2)
    else:
        raise ValueError(method)
    attempts = (5 * n + 3) // 4
    return dict(method=method, effect=effect, spread=spread, pairs=n, attempts80=attempts, both80=2 * attempts)


if __name__ == "__main__":
    sizes = [count('eps', a, b) for a, b in product((1, 2, 5), (10, 20, 40))]
    sizes += [count('q1', a, b) for a, b in product((2, 3, 5), (10, 25, 100 * 81 / 201, 60))]
    keep("power.csv", sizes)
    rows = []
    for diff, spread, prevalence in product((3, 5, 10), (10, 25, 40), (20, 40)):
        x = count('declines', diff, spread)
        n = ceil(125 * x["pairs"] / prevalence)
        rows.append(dict(gain_pp=diff, discordance_pct=spread, decline_pct=prevalence,
                         independent_declines=x["pairs"], attempted80=n, both80=2 * n))
    keep("declines.csv", rows)
