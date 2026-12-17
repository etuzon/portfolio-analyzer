"""Local research only. All output files are append-once, then compared byte for byte."""

import csv
import hashlib
import io
from datetime import UTC, datetime
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parents[2]
RT = ROOT / ".runtime"
PREV = D.parent / "cycle-13"
if not __debug__:
    raise RuntimeError("Enable assertions")


def read(path):
    with (D / path).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def keep(path, data):
    out = D / path
    if isinstance(data, str):
        data = data.encode()
    if out.exists():
        if out.read_bytes() != data:
            raise ValueError(f"Changed record {out.name}")
    else:
        with out.open("xb") as f:
            f.write(data)


def save(path, data):
    items = list(data)
    s = io.StringIO(newline="")
    w = csv.DictWriter(s, fieldnames=list(items[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(items)
    keep(path, s.getvalue())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(label):
    with (D / (label + ".sha256")).open() as f:
        for line in f:
            h, p = line.rstrip().split("  ", 1)
            if h != sha((D / p).read_bytes()):
                raise ValueError(f"Invalid digest {p}")


def lock(label, paths):
    stamp = label + ".utc"
    if not (D / stamp).exists():
        keep(stamp, datetime.now(UTC).isoformat() + "\n")
    keep(
        label + ".sha256",
        "".join(sha((D / p).read_bytes()) + "  " + p + "\n" for p in paths + [stamp]),
    )
    verify(label)
