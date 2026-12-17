"""Reproduce the fixed P2 draw from an existing roster, offline."""
import csv
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
INPUT = HERE.parents[1] / "cycle-12" / "forward"
STRATA = ([(sen, code, cur, n) for sen in ["new"]
           for code, cur, n in [("7372","USD",1), ("2834","USD",1), ("3841","USD",1),
                                ("4011","USD",1), ("4941","USD",1), ("5810","USD",1)]]
          + [("foreign","4412","USD",2), ("foreign","7370","CNY",1),
             ("foreign","8200","CNY",1), ("foreign","1040","USD",1),
             ("foreign","7372","USD",1)])


def roster():
    with (INPUT / "members.csv").open(encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["cohort"] in {"new", "foreign"}]


def draw():
    rows = roster()
    for panel, sic, currency, n in STRATA:
        eligible = {r["target"] for r in rows if r["cohort"] == panel and
                    r["sic"] == sic and r["currency"] == currency and r["role"] == "target"}
        if len(eligible) < n:
            raise ValueError("incomplete stratum")
        order = sorted((hashlib.sha256(f"P2|{panel}|{cik}".encode("ascii")).hexdigest(), cik)
                       for cik in eligible)
        for key, target in order[:n]:
            peers = sorted(r["cik"] for r in rows if r["target"] == target and r["role"] == "peer")
            if len(peers) != 2:
                raise ValueError("incomplete group")
            yield [panel, sic, currency, len(eligible), target, *peers, key]


if __name__ == "__main__":
    import sys
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["cohort", "sic", "currency", "eligible", "target", "peer1", "peer2", "key"])
    out.writerows(draw())
