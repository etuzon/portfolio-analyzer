"""Independent stress, sample selection, accounting reconciliations, and peer coverage."""

from statements import *
from measure import F as ratio, direction
from functools import lru_cache


def stress():
    groups = defaultdict(list)
    flip = {
        "other": "adverse",
        "adverse": "other",
        "flat": "flat",
        "down": "up",
        "up": "down",
    }
    for r in rows("history.csv"):
        if r["actual"] and r["season"] and r["call"]:
            r["reverse"] = flip[r["season"]]
            for y in ("all", r["year"]):
                groups[r["horizon"], r["indicator"], y].append(r)
    costs = rows("costs.csv")
    holds = rows("abstentions.csv")
    assert len(holds) == 3 * len(groups)
    for t in costs + holds:
        k = t["indicator"]
        binary = k == "deterioration"
        ss = groups[t["horizon"], k, t["origin"]]
        n = len(ss)
        same(t, n=n)

        def severe(r, m):
            return {r["actual"], r[m]} == {"down", "up"}

        if "method" in t:
            m = t["method"]
            errors = [r for r in ss if r[m] != r["actual"]]
            penalty = sum(severe(r, m) for r in errors)
            base = Counter(r["actual"] for r in ss)
            same(
                t,
                hits=n - len(errors),
                errors=len(errors),
                expected_shuffled_hits=sum(base[r[m]] for r in ss) / n,
                opposite=None if binary else penalty,
                error_cost_2=None if binary else len(errors) + penalty,
                error_cost_3=None if binary else len(errors) + penalty * 2,
            )
        else:
            m = t["agree_with"]
            drop = [r for r in ss if r[m] != r["call"]]
            got = sum(r[m] == r["call"] == r["actual"] for r in ss)
            missed = Counter(r["actual"] for r in drop if r["call"] == r["actual"])
            kept = n - len(drop)
            saved = len(drop) - missed.total()
            same(
                t,
                retained=kept,
                hits=got,
                coverage_among_pairs=kept / n,
                conditional_hit_rate=got / kept if kept else None,
                correct_withheld=missed.total(),
                errors_avoided=saved,
                opposites_avoided=None
                if binary
                else sum(severe(r, "call") for r in drop),
                up_missed=None if binary else missed["up"],
                down_missed=None if binary else missed["down"],
                adverse_missed=missed["adverse"] if binary else None,
                break_even=missed.total() / saved if saved else None,
            )
    print("Post-result error costs and abstention scenarios", len(costs), len(holds))


@lru_cache(None)
def body(c):
    return text(decode(c))


def reviews():
    sample = rows("finance/screen.csv")
    rev = index("finance/review.csv", "cik", "control")
    yields = index("finance/yield.csv", "control", "selection")
    for (k, v), t in yields.items():
        universe = [r for r in sample if (r["control"], r["selection"]) == (k, v)]
        key = lambda x: digest((k + "|" + x["cik"]).encode())
        for j, r in enumerate(sorted(universe, key=key)):
            selected = (
                v == "alert"
                or (v == "absent" and k == "cash")
                or (v == "clear" and j < dict(cash=32, interest=40, maturity=572)[k])
            )
            same(
                r, rank_key=key(r), selected=int(selected), amount=sources[r["cik"]][k]
            )
            assert ((r["cik"], k) in rev) == selected
        count = Counter(
            r["decision"]
            for r in rev.values()
            if (r["control"], r["selection"]) == (k, v)
        )
        same(
            t,
            population=len(universe),
            reviewed=count.total(),
            mismatch=count["mismatch"],
            supported=count["supported"],
            unresolved=count["unresolved"],
        )
    # Exact SHA of the reviewed taxonomy definition. A next fiscal year excludes rolling.
    basis = "Amount of long-term debt payable, sinking fund requirement, and other securities issued that are redeemable by holder at fixed or determinable price and date, maturing in next fiscal year following current fiscal year. Excludes interim and annual periods when interim periods are reported from current statement of financial position date (rolling approach)."
    definitions = [r for r in rows("finance/definitions.csv") if r["concept"] == MAT]
    assert len(definitions) == 2 and all(
        digest(basis.encode()) == r["definition_sha256"] for r in definitions
    )
    for t in rows("finance/schedules.csv"):
        c = t["cik"]
        a = int(t["amount"])
        w = t["window"]
        if w == "rolling":
            lo = hi = a
        else:
            lo, y = int(t["remainder_2026"]), int(t["year_2027"])
            hi = lo + y
            assert a == (lo if w == "2026" else y)
        cash = int(t["cash"]) if t["cash"] else None
        if t["qualification"] == "conflicting_years":
            lo = hi = None
        exact = hi if lo == hi or c == "0001758021" else None
        amount_check = (
            "unresolved"
            if lo is None
            else "same"
            if exact == a
            else "different"
            if exact is not None or a < lo or a > hi
            else "unknown"
        )
        same(
            t,
            amount_check=amount_check,
            lower=lo,
            upper=hi,
            exact_schedule=exact,
            bound_check="unknown"
            if cash is None or lo is None
            else "above"
            if lo > cash
            else "within"
            if hi <= cash
            else "indeterminate",
        )
        same(
            rev[c, "maturity"],
            decision="supported" if w == "rolling" else "mismatch",
            amount=a,
        )
    assert "September 30, 2027 $ 749,368" in body("0001030192")
    assert "Within 1 year $ 216 $ 420 $ 636" in body("0001361658")
    assert "Remainder of 2026 $ 32,138 2027 —" in body("0001460329")
    assert "2026 (remainder) $ 178 2027 22,925 Total $ 23,103" in body("0001758021")
    cashrows = {r["cik"]: r for r in rows("finance/cash.csv")}
    for c, r in cashrows.items():
        values = defaultdict(list)
        for f in ledger[c]:
            values[f["tag"]].append(f)
        for k in financial - {MAT, INT}:
            pool = values[k]
            if not pool or any(not f["usd"] for f in pool):
                assert not r[k]
            elif r[k]:
                high = max(pool, key=lambda f: int(f["precision"]))
                assert Decimal(r[k]) == Decimal(high["usd"])
                for f in pool:
                    assert abs(Decimal(f["usd"]) - Decimal(high["usd"])) <= Decimal(
                        ".5"
                    ).scaleb(-int(f["precision"]))
        n = lambda k: Decimal(r[k])
        if all(r[k] for k in (O, I, F, FX, WITH)):
            same(r, basis="including_fx", residual=n(O) + n(I) + n(F) + n(FX) - n(WITH))
        elif all(r[k] for k in (O, I, F, WITHOUT)):
            same(r, basis="excluding_fx", residual=n(O) + n(I) + n(F) - n(WITHOUT))
        else:
            same(r, basis="insufficient", residual=None)
        if r[CONT] and r[DISC]:
            if r[O]:
                same(r, split=n(CONT) + n(DISC) - n(O))
            else:
                same(rev[c, "cash"], alternative=n(CONT) + n(DISC), selection="absent")
    add = rows("finance/additional_cash.csv")
    unexpected = []
    for t in add:
        r = cashrows[t["cik"]]
        residual = sum(Decimal(r[k]) for k in (O, I, F, MORE)) - Decimal(r[WITH])
        same(t, residual=residual)
        if abs(residual) > Decimal(t["tolerance"]):
            assert Decimal(t["extra"]) == -residual
            unexpected.append(t["cik"])
    assert len(add) == 98 and set(unexpected) == {"0000087802", "0001856485"}
    assert re.search(
        "operating activities from discontinued operations.{0,100}232,200",
        body("0000087802"),
        re.I,
    )
    assert not any(r["cik"] == "0000087802" for r in rows("forward.csv"))
    assert -2475000 + 232200 == -2242800
    assert (
        "change in cash included in assets held for sale ( 6 ) ( 44 ) change in cash and temporary investments 7"
        in body("0001856485").lower()
    )
    for c, v in [
        ("0001590895", "1,722 $ 1,751 Capitalized interest — ( 1 ) ( 2 ) ( 4 )"),
        (
            "0001637880",
            "138,045 144,278 Interest charged during construction ( 1,762 ) ( 6,499 ) ( 5,227 ) ( 16,951 )",
        ),
        ("0001001614", "19,858 $ 23,438"),
    ]:
        assert v in body(c), c
    fwd = {
        (r["cik"], r["horizon"]): r
        for r in rows("forward.csv")
        if r["indicator"] == "interest"
    }
    for t in rows("finance/interest_sensitivity.csv"):
        c = t["cik"]

        def dollars(k, y):
            return ratio(t[k + "_" + y])

        def change(k):
            return 100 * (
                dollars(k, "2025") / dollars("revenue", "2025")
                - dollars(k, "2026") / dollars("revenue", "2026")
            )

        x, y = change("charge"), change("other")
        for year in ("2025", "2026"):
            assert dollars("other", year) == dollars("charge", year) + dollars(
                "adjustment", year
            )
        same(
            t,
            original_change_pp=float(x),
            adjusted_change_pp=float(y),
            frozen=direction(x, ratio(1, 4)),
            alternative=direction(y, ratio(1, 4)),
        )
        for h in ("q1", "fy"):
            same(fwd[c, h], call=t["frozen"], change=float(x))
    print(
        "Finance review records, cash bridges, supplementary FX checks",
        len(rev),
        sum(bool(r["residual"]) for r in cashrows.values()),
        len(add),
    )


def peer_check():
    members = {
        r["cik"]: r
        for r in rows("../cycle-12/forward/members.csv")
        if r["cohort"] in ("new", "foreign")
    }
    assert set(members) == set(peer)
    used = Counter()
    pairs = index("peers/pairs.csv", "target", "peer")
    capacity = Counter()
    for r in rows("peers/sample.csv"):
        k = (r["cohort"], r["sic"], r["currency"])
        order = sorted(
            (digest(f"P2|{k[0]}|{c}".encode()), c)
            for c, a in members.items()
            if a["role"] == "target" and (a["cohort"], a["sic"], a["currency"]) == k
        )
        token, t = order[used[k]]
        used[k] += 1
        same(r, key=token, target=t, eligible=len(order))
        allowed = 0
        for c in [r["peer1"], r["peer2"]]:
            a, b = [members[q] for q in (c, t)]
            assert a["target"] == t and a["currency"] == b["currency"]
            x, y = map(int, [a["annual_sales"], b["annual_sales"]])
            v = pairs[t, c]
            same(
                v,
                sales_multiple=f"{max(x, y) / min(x, y):.6f}",
                target_url=b["source"],
                peer_url=a["source"],
                peer_sales=x,
                target_sales=y,
            )
            allowed += v["grade"] in ("A", "B")
        capacity[allowed] += 1
    other = rows("finance/second.csv")
    assert (
        len(other) == 6
        and sum(pairs[v["target"], v["peer"]]["grade"] == v["grade"] for v in other)
        == 5
    )
    assert "6,256,181" in body("0001369241") and "6,130,613" in body("0001386716")
    assert "dry bulk" in body("0001318885") and "containerships" in body("0001341170")
    assert capacity == {0: 6, 1: 3, 2: 3}
    print(
        "Peer screens, first and second opinions, usable peer counts",
        len(members),
        len(pairs),
        len(other),
        dict(capacity),
    )


if __name__ == "__main__":
    stress()
    reviews()
    peer_check()
