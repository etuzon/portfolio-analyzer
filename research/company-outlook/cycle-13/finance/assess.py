"""Attach manual decisions. No historical outcomes or predictive methods are used here."""

from collections import Counter
import csv
from archive import HERE, O, CONT, DISC, records, save, check
from controls import amount, dollars

CASH_SUMS = {
    37785: -285500000, 884219: 82734000, 1584549: 1595000,
    1666700: 832000000, 1800227: 94807000, 2042694: 625300000,
}
INTEREST_SUMS = {
    10456: 191000000 + 38000000,
    798354: 1050000000 + 31000000,
    843006: 111000 + 13000,
    1001614: 17486000 - 1324000 + 1796000 + 1764000 + 777000,
    1056358: 339000 + 52000,
    1395937: 35777000 + 1719000 + 4000,
    1590895: 1722000000 - 2000000,
    1637880: 138045000 - 5227000,
}


def keyed(name):
    with (HERE / name).open(newline="") as f:
        rs = list(csv.DictReader(f, delimiter="|"))
    out = {r["cik"].zfill(10): r for r in rs}
    check(len(rs) == len(out), name)
    return out


def schedule(s, dates):
    k = s["cik"]
    t, c = amount(s["maturity"]), amount(s["cash_balance"])
    q4, fy = amount(dates["balance_2026"]), amount(dates["year_2027"])
    basis = dates["window"]
    qual = dates["qualification"]
    check(t is not None and t >= 0 and (c is None or c >= 0), k)
    date_match = basis == "rolling"
    if date_match:
        check(q4 is None and fy is None, k)
        lo = hi = t
    else:
        check(q4 is not None and fy is not None and min(q4, fy) >= 0, k)
        check(t == {"2027": fy, "2026": q4}[basis], k)
        lo, hi = q4, q4 + fy
    if qual == "conflicting_years":
        lo = hi = None
    # The two annual buckets alone generally cannot identify a rolling amount.
    exact = lo if lo == hi else None
    if int(k) == 1758021:
        # Karat discloses 01/07/2027 final maturity and all remaining principal current.
        check(hi == 23103000, k)
        exact = hi
    flag = "" if c is None else int(t > c)
    relation = ("unknown" if None in (lo, hi, c) else "above" if lo > c else
                "within" if hi <= c else "indeterminate")
    change = ("unresolved" if lo is None else
              ("different" if exact != t else "same") if exact is not None else
              "different" if not lo <= t <= hi else "unknown")
    item = dict(cik=k, window=basis, qualification=qual, amount=dollars(t),
                remainder_2026=dollars(q4), year_2027=dollars(fy),
                lower=dollars(lo), upper=dollars(hi), exact_schedule=dollars(exact),
                amount_check=change, cash=dollars(c), tag_exceeds=flag, bound_check=relation,
                url=s["url"])
    # Preserve all schedule figures, including short-term items, only on that disclosed basis.
    alt = exact if exact != t and qual != "includes_short_term" else None
    return item, ("supported" if date_match else "mismatch"), "schedule_" + basis, alt


def cash(b):
    if b[O]:
        if int(b["cik"]) == 1556739:
            check(amount(b["residual"]) - 303000 == 0 and amount(b["split"]) == 0, "Thryv")
            return "supported", "discontinued_fx", None
        check(b["issue"] == "False", "unreviewed cash exception")
        return "supported", "statement", None
    x, y = amount(b[CONT]), amount(b[DISC])
    check(x is not None and y is not None, "missing cash component")
    check(x + y == CASH_SUMS[int(b["cik"])], "cash bridge")
    return "supported", "split", x + y


def make():
    raw = records(HERE / "screen.csv")
    src = {s["cik"]: s for s in records(HERE / "sources.csv")}
    flow = {s["cik"]: s for s in records(HERE / "cash.csv")}
    dates, costs = keyed("schedule.psv"), keyed("interest.psv")
    check(set(dates) == {r["cik"] for r in raw if r["control"] == "maturity" and r["amount"]}, "dates")
    check(set(costs) == {r["cik"] for r in raw if r["control"] == "interest" and r["selection"] == "alert"} | {"0001590895"}, "expenses")
    reviews, schedules = [], []
    for row in raw:
        if row["selected"] != "1":
            continue
        k, control = row["cik"], row["control"]
        s = src[k]
        if control == "maturity":
            entry, decision, reason, alt = schedule(s, dates[k])
            schedules.append(entry)
        elif control == "interest":
            case = costs.get(k)
            if case:
                decision, reason, alt = case["decision"], case["reason"], amount(case["alternative"])
            else:
                check(row["selection"] == "clear", k)
                decision, reason, alt = "supported", "expense", None
            check(alt == INTEREST_SUMS.get(int(k)), k)
        else:
            decision, reason, alt = cash(flow[k])
        check(decision in ("supported", "mismatch", "unresolved"), k)
        reviews.append(dict(cik=k, name=s["name"], accession=s["accession"], filed=s["filed"],
                            url=s["url"], control=control, amount=row["amount"], alternative=dollars(alt),
                            decision=decision, selection=row["selection"], reason=reason))
    totals = []
    for c in ("maturity", "interest", "cash"):
        for p in ("alert", "clear", "absent"):
            pop = sum(a["control"] == c and a["selection"] == p for a in raw)
            ctr = Counter(r["decision"] for r in reviews if (r["control"], r["selection"]) == (c, p))
            totals.append(dict(control=c, selection=p, population=pop, reviewed=sum(ctr.values()),
                               mismatch=ctr["mismatch"], supported=ctr["supported"], unresolved=ctr["unresolved"]))
    return reviews, schedules, totals


if __name__ == "__main__":
    reviews, schedules, totals = make()
    save("decisions.csv", reviews)
    save("schedules.csv", schedules)
    save("yield.csv", totals)
    for key in ("window", "amount_check", "bound_check", "tag_exceeds"):
        print(key, Counter(r[key] for r in schedules))
    print(Counter((r["tag_exceeds"], r["bound_check"]) for r in schedules))
    print([(int(r["cik"]), r["exact_schedule"]) for r in schedules if r["amount_check"] == "different"])
