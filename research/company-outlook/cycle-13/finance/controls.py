"""Apply the stated financial checks. This script uses retained CSVs only."""

from collections import Counter, defaultdict
from decimal import Decimal as D
from hashlib import sha256
import re
from archive import HERE, MAT, INTEREST, O, I, F, WITH, WITHOUT, FX, FX_MORE, CONT, DISC, records, check, save


def amount(v):
    if v in ("", None):
        return None
    check(type(v) in (D, int, str), "amount type")
    d = D(v)
    check(d.is_finite(), "amount finite")
    return d


def dollars(v):
    return "" if v is None else format(v, "f")


def combine(rows):
    """Require equality at finest precision and overlap to half a displayed unit elsewhere."""
    if not rows or any(r["issue"] for r in rows):
        return None, None
    vals = [(amount(r["usd"]), int(r["precision"])) for r in rows]
    p = max(d for _, d in vals)
    fine = {v for v, d in vals if d == p}
    if len(fine) != 1:
        return None, None
    best = fine.pop()
    if any(abs(v - best) > tolerance(d) for v, d in vals):
        return None, None
    return best, tolerance(p)


def tolerance(d):
    return D(0) if d == 99 else D(5).scaleb(-d - 1)


def bridge(values):
    """End-to-end cash check. Do not impute an absent contributor."""
    def exists(*keys):
        return all(values.get(k, (None,))[0] is not None for k in keys)
    keys, basis = [], "insufficient"
    if exists(O, I, F, WITH, FX):
        keys, basis = [O, I, F, FX, WITH], "including_fx"
    elif exists(O, I, F, WITHOUT):
        keys, basis = [O, I, F, WITHOUT], "excluding_fx"
    residual = tol = None
    if keys:
        residual = sum(values[k][0] for k in keys[:-1]) - values[keys[-1]][0]
        tol = sum(values[k][1] for k in keys)
    split = split_tol = None
    if exists(O, CONT, DISC):
        split = values[CONT][0] + values[DISC][0] - values[O][0]
        split_tol = sum(values[t][1] for t in (O, CONT, DISC))
    alert = any(v is not None and abs(v) > t for v, t in ((residual, tol), (split, split_tol)))
    return dict(basis=basis, residual=dollars(residual), tolerance=dollars(tol), split=dollars(split),
                split_tolerance=dollars(split_tol), issue=alert)


def caption_trigger(control, raw, labels):
    if raw is None:
        return "absent"
    if control == "maturity":
        return "alert" if re.search(r"\b202[67]\b", labels) else "clear"
    # Gross expense, before offsets from interest income. Unrecognized labels get reviewed.
    safe = r"(?i)(?:total )?interest (?:expense(?: \((?:note )?\d+\))?|\(expense\)|charges|expense on debt)"
    if raw < 0 or any(not re.fullmatch(safe, x) for x in labels.split(" | ")):
        return "alert"
    return "clear"


def make():
    led = defaultdict(lambda: defaultdict(list))
    for r in records(HERE / "ledger.csv"):
        led[r["cik"]][r["tag"]].append(r)
    rows, bridges = [], []
    for s in records(HERE / "sources.csv"):
        k = s["cik"]
        tags = {tag: combine(v) for tag, v in led[k].items()}
        b = bridge(tags)
        bridges.append(dict(cik=k, **{t: dollars(tags.get(t, (None,))[0])
                                      for t in (O, I, F, WITH, FX, WITHOUT, FX_MORE, CONT, DISC)}, **b))
        for control, tag in [("maturity", MAT), ("interest", INTEREST), ("cash", O)]:
            raw = amount(s[control])
            check(tags.get(tag, (None,))[0] == raw, (k, tag))
            labels = " | ".join(dict.fromkeys(r["caption"] for r in led[k][tag]))
            sample = sha256((control + "|" + k).encode()).hexdigest()
            pick = ("absent" if raw is None else "alert" if b["issue"] else "clear") if control == "cash" else caption_trigger(control, raw, labels)
            rows.append(dict(cik=k, control=control, amount=dollars(raw), selection=pick, rank_key=sample))
    for control, n in (("maturity", 572), ("interest", 40), ("cash", 32)):
        cases = [r for r in rows if r["control"] == control]
        sample = sorted(r["rank_key"] for r in cases if r["selection"] == "clear")[:n]
        for r in cases:
            r["selected"] = int(r["selection"] == "alert" or r["rank_key"] in sample
                                or (control == "cash" and r["selection"] == "absent"))
    return rows, bridges


if __name__ == "__main__":
    cases, bridges = make()
    save("screen.csv", cases)
    save("cash.csv", bridges)
    print(Counter((r["control"], r["selection"], r["selected"]) for r in cases))
    print(Counter((r["basis"], r["issue"]) for r in bridges))
