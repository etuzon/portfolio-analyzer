"""Independent local QA helpers. No production or archive writer."""

import csv, gzip, json, math
from datetime import datetime, UTC
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from statistics import median

QA = Path(__file__).resolve().parent
C = QA.parent
ROOT = C.parents[2]
CACHE = ROOT / ".runtime"
CUT = datetime(2026, 12, 14, tzinfo=UTC)
LABELS = ("positive", "neutral", "negative")
if not __debug__:
    raise RuntimeError("Assertions must be enabled")


def read(name):
    p = C / name
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="|" if p.suffix == ".psv" else ","))


def digest(x):
    return sha256(x).hexdigest()


def raw(path, checksum):
    p = CACHE / path
    body = gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    assert digest(body) == checksum, p
    return body


def iso(t):
    x = datetime.fromisoformat(t.strip())
    assert x.tzinfo is not None
    return x.astimezone(UTC)


def close(actual, expected, tol=1e-10):
    if expected is None:
        assert actual == "", actual
    else:
        assert math.isclose(
            float(actual), float(expected), rel_tol=1e-12, abs_tol=tol
        ), (actual, expected)


def num(x):
    return Decimal(x) if x != "" else None


def label(g, m):
    if g > 1 + 1e-10 and m > 0.5 + 1e-10:
        return "positive"
    if g < -1 - 1e-10 and m < -0.5 - 1e-10:
        return "negative"
    return "neutral"


def gap(xs):
    return xs[0] - median(xs[1:])


def group_label(rows):
    if any(i is None for r in rows for i in r):
        return ""
    assert all(s > 0 and p > 0 for s, p, _ in rows)
    return label(
        gap([100 * s / p for s, p, _ in rows]), gap([100 * n / s for s, _, n in rows])
    )
