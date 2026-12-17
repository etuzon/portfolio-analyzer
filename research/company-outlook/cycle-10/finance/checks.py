"""Independent offline financial audit. Refuse to overwrite recorded results."""

import csv
import gzip
import hashlib
import io
import json
from decimal import Decimal as D
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BASE = STUDY.parent
RUNTIME = BASE.parents[1] / ".runtime"


def records(path):
    with path.open() as fp:
        return list(csv.DictReader(fp))


def raw(path):
    with gzip.open(path, "rt") as fp:
        yield from map(json.loads, fp)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(name, rows):
    rows = list(rows)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path = HERE / name
    if path.exists():
        assert path.read_bytes() == buf.getvalue().encode(), name
    else:
        with path.open("x") as fp:
            fp.write(buf.getvalue())


def close(a, b, epsilon="1e-8"):
    assert abs(D(str(a)) - D(str(b))) < D(epsilon), (a, b)


if not __debug__:
    raise RuntimeError("Use Python with assertions enabled.")
