"""Known annual and quarterly comparisons. No fitted direction or outcome peer changes."""

import math
import sys
from statistics import median

from checkpoint12 import OLD, D, read, write

sys.path.insert(0, str(OLD.parent))
from blind.method import sign
from known11 import annual, third


def key(r):
    return r["year"], r["cik"]


def index(p):
    return {key(r): r for r in read(p)}


def val(x):
    return float(x) if x is not None and x != "" else None


def gap(x):
    if None not in x:
        return x[0] - median(x[1:])


def confirm(b, x):
    if x is not None:
        return "neutral" if (b == "positive" and x < 0) or (b == "negative" and x > 0) else b


def mean(a, b):
    return (a + b) / 2 if None not in (a, b) else None


def metrics(group, yearly, verified, expert):
    def calculate(g, partial=False):
        if not g:
            return ""
        mode = "partial" if partial else "base"
        return (annual(g, mode)[0] if yearly else third(g, mode)) or ""

    def check(g, partial):
        if g and all(
            verified.get(key(x), {}).get("normalized_ok" if partial else "matched") == "1"
            for x in g
        ):
            return calculate(g, partial)
        return ""

    return dict(
        verified=check(group, False),
        verified_group=check(group, True),
        expert=calculate(expert),
        expert_checked=check(expert, False),
        expert_both=check(expert, True),
    )


def other_controls(g, k, members, qmatches, z):
    b = k["third"]
    G, M, H, N = [val(k["input_" + x]) for x in ("g3", "m3", "g2", "m2")]
    assert sign(G, M) == b
    cur = [r["qs"] for r in members]
    old = [
        val(row["sales"]) if row.get("acc") == a else None
        for row, a in zip(z, k["second_accessions"].split(), strict=True)
    ]
    seq = gap([100 * (n / o - 1) if o and o > 0 else None for n, o in zip(cur, old)])
    gross = []
    orders = []
    for p in members:
        r = qmatches.get(key(p), {})
        ok = r.get("matched") == "1"
        gross.append(
            100 * (val(r["gross"]) / p["qs"] - val(r["gross_prior"]) / p["qp"])
            if ok and r["gross"] and r["gross_prior"]
            else None
        )
        orders.append(
            100 * val(r["rpo"]) / p["sales"] if ok and r["rpo"] and val(r["rpo"]) >= 0 else None
        )
    return dict(
        previous=sign(H, N),
        two_avg=sign(mean(G, H), mean(M, N)),
        smooth_growth=sign(mean(G, H), M),
        smooth_margin=sign(G, mean(M, N)),
        sequential=sign(seq, M),
        operating_only=sign(G, val(k["input_o3"])),
        gross=confirm(b, gap(gross)),
        orders=confirm(b, gap(orders)),
        seq_gap=seq,
        gross_gap=gap(gross),
        orders_gap=gap(orders),
    )


def confidence(r, k, b, delete, matched):
    flags = set(k["risks"].split())
    event = bool(int(r["event"]))
    accounting = "sales_bridge" in flags or r["attribution"] == "1"
    missing = "missing_half" in flags or r["cfo"] == "0" or not r["floor"]
    peers = r["contact"] == "1" or float(r["size_ratio"]) > 10
    state = (
        "event"
        if event
        else "accounting"
        if accounting
        else "insufficient"
        if missing
        else "peers"
        if peers
        else "limited"
    )
    tier = (k["persistence"] == b) + (k["nine"] == b)
    contradicted = any({b, a} == {"negative", "positive"} for a in (k["persistence"], k["nine"]))
    reduced = contradicted or delete == "unstable" or tier == 0
    return dict(
        evidence=state,
        support="reduced" if reduced else "standard",
        tier=tier,
        delete=delete,
        attribution=r["attribution"],
        event=r["event"],
        bridge=r["bridge"],
        explicit=r["explicit"],
        contact=r["contact"],
        issues=int(accounting),
        missing=int(missing),
        weak_peers=int(peers),
        statement="match" if matched else "unconfirmed",
        no_event="" if event else b,
        no_conflict="" if accounting else b,
        complete="" if missing else b,
        suitable="" if peers else b,
        cautious=b if state == "limited" else "",
        supported="" if reduced else b,
        restricted=b if not reduced and state == "limited" else "",
        unanimous=b if tier == 2 else "",
    )


def generate(expert_file):
    k = index(D.parent / "cycle-10/known-predictions.csv")
    v7 = index(D.parent / "cycle-7/early-grades.csv") | index(D.parent / "cycle-7/final-grades.csv")
    seasonal = index(D.parent / "cycle-7/seasonal.csv")
    profiles = index(OLD.parent / "inputs.csv")
    for r in profiles.values():
        for f in list(r)[10:-2]:
            r[f] = val(r[f])
    checked = {
        m: index(D / (m + "_match.csv")) if (D / (m + "_match.csv")).exists() else {}
        for m in ["annual", "quarter"]
    }
    second = index(D / "q2.csv")
    expert = {r["cik"]: r for r in read(expert_file)} if expert_file else {}
    if expert:
        assert set(expert) == {r["cik"] for r in read(D / "expert_inputs.csv")}
    out = []
    for r in read(OLD.parent / "replay.csv"):
        y, c = key(r)
        a = k[y, c]
        g = v7[y, c]
        assert r["peers"] == a["peers"] == g["peers"] and r["third"] == a["third"] == g["third"]
        ids = [c, *r["peers"].split()]
        members = [profiles[y, i] for i in ids]
        pred = members[0]
        yearly = r["mode"] == "annual"

        def rule(u):
            return annual(u)[0] if yearly else third(u)

        b = r["v6" if yearly else "third"]
        assert rule(members) == b
        ex = expert.get(c) if y == "2024" else None
        allowed = [
            i
            for i, f in expert.items()
            if ex
            and ex["grade"] in ("A", "B")
            and ex["cluster"]
            and ex["cluster"] == f["cluster"]
            and f["grade"] in ("A", "B")
            and i != c
            and profiles[y, i]["sic"] == r["sic"]
        ]
        proposed = sorted(
            allowed, key=lambda i: (abs(math.log(profiles[y, i]["sales"] / pred["sales"])), i)
        )
        pool = [pred] + [profiles[y, i] for i in proposed] if len(proposed) >= 2 else []

        def selected(allowed):
            pp = sorted(
                [i for i in allowed if i != c],
                key=lambda i: (abs(math.log(profiles[y, i]["sales"] / pred["sales"])), i),
            )
            return [pred] + [profiles[y, i] for i in pp[:2]] if len(pp) >= 2 else []

        auto = selected(i for i in expert if ex and profiles[y, i]["sic"] == r["sic"])
        test = metrics(members, yearly, checked["annual" if yearly else "quarter"], pool[:3])
        delete = (
            "unavailable"
            if len(ids) < 4
            else "stable"
            if all(rule([p for p in members if p != v]) == b for v in members[1:])
            else "unstable"
        )
        more = other_controls(
            g, a, members, checked["quarter"], [second.get((y, i), {}) for i in ids]
        )
        for t in ["annual"] if yearly else ["fourth", "q1", "q2"]:
            actual = r["actual"] if t in ("annual", "q1") else g["next" if t == "q2" else "fourth"]
            obs = (
                r["disposition"]
                if t in ("annual", "q1")
                else g[("next" if t == "q2" else "fourth") + "_status"]
            )
            growth = float(a["input_g3"])
            out.append(
                dict(
                    horizon=t,
                    year=y,
                    cik=c,
                    name=r["name"],
                    sic=r["sic"],
                    peers=r["peers"],
                    actual=actual,
                    disposition=obs,
                    reference=b,
                    size="small"
                    if pred["sales"] < 1e9
                    else "medium"
                    if pred["sales"] < 1e10
                    else "large",
                    condition="loss"
                    if pred["qn"] < 0
                    else "cash_gap"
                    if pred["cfo"] < pred["ni"]
                    else "cash_backed",
                    labor=g["labor"],
                    financing=g["financing"],
                    size_ratio=r["size_ratio"],
                    growth_gap=growth,
                    reviewed=int(bool(ex)),
                    proposed=" ".join(proposed[:2]) if pool else "",
                    eligible=" ".join(proposed),
                    text_peers=r["proposed"],
                    expert_all=rule(pool) if pool else "",
                    auto_two=rule(auto) if auto else "",
                    seasonal=seasonal[y, c]["seasonal"] if t == "q2" else "",
                    **{
                        x: r[x]
                        for x in (
                            "v6",
                            "third",
                            "nine",
                            "growth",
                            "margin",
                            "both",
                            "persistence",
                            "neutral",
                            "accel",
                            "net",
                            "operating",
                            "cash",
                            "debt",
                            "stability",
                            "industry",
                            "normalized",
                            "strict",
                            "continuing",
                            "debtBasis",
                            "peer",
                            "two",
                            "three",
                            "five",
                            "combined",
                        )
                    },
                    **test,
                    **more,
                    **confidence(r, a, b, delete, test["verified"]),
                )
            )
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    if "--preview" in sys.argv:
        rows = generate(None)
        print("preview", len(rows))
    else:
        assert all((D / (m + "_match.csv")).exists() for m in ("annual", "quarter"))
        rows = generate(D / "peers/historical.csv")
        write(D / "experiments.csv", rows)
