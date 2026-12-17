"""Challenge the prospective withholding overlay. Use the original field assignments."""

from collections import Counter
from registration import verify
from support import *


def check():
    for p in (C / "support").glob("*.sha256"):
        verify(p, p.parent)
    stamps = [
        iso((C / (x + ".utc")).read_text())
        for x in ("forward/registration", "support/design", "support/screens")
    ]
    assert stamps == sorted(set(stamps)) and max(stamps) < CUT
    members = {r["cik"]: r for r in read("forward/members.csv")}
    key = lambda r: (r["panel"], r["cik"], r["horizon"])
    rules = {key(r): r for r in read("support/screens.csv")}
    flags = {key(r): r["status"] for r in read("group_screen.csv")}
    counts = Counter()
    assert len(rules) == 1702
    for r in read("forward/forecasts.csv"):
        out = rules.pop(key(r))
        ids = [r["cik"], *r["peers"].split()]
        ours = [members[i] for i in ids]
        prefix = {"persistence": "annual_", "third": "q3_", "nine": "nine_"}

        def predict(xs, m, field="net_income"):
            return group_label(
                [
                    tuple(
                        num(x[prefix[m] + t]) for t in ("sales", "prior_sales", field)
                    )
                    for x in xs
                ]
            )

        main = r["primary_method"]
        v = predict(ours, main)
        assert v == r["primary"] == out["primary"]

        def change(test):
            return "stable" if test == {v} else "changed"

        deletions = (
            {predict(ours[:i] + ours[i + 1 :], main) for i in range(1, len(ids))}
            if len(ids) > 3
            else set()
        )
        dele = change(deletions) if deletions else "unknown"
        full = predict(ours, main, "profit_loss")
        earnings = change({full}) if full else "unknown"
        assert out["deletion"] == dele and out["earnings_scope"] == earnings
        alternatives = [predict(ours, m) for m in prefix if m != main]
        if all(alternatives):
            clash = any({v, i} == {"positive", "negative"} for i in alternatives)
            close(out["agreed"], alternatives.count(v))
            close(out["opposition"], int(clash))
            ok = v in alternatives and not clash and "changed" not in {dele, earnings}
            grade = "limited" if ok else "reduced"
        else:
            assert not out["opposition"] and not out["agreed"]
            grade = "unknown"
        assert out["evidence"] == flags[key(r)] and grade == out["support"]
        a = flags[key(r)] == "limited"
        b = grade == "limited"
        for t, want in [("evidence_only", a), ("support_only", b), ("joint", a and b)]:
            assert out[t] == (v if want else "")
            counts[t] += want
        counts["deletable"] += bool(deletions)
        counts["known_scope"] += bool(full)
    assert not rules
    print(
        "Pending-only filters before outcome collection, sensitivity coverage",
        dict(counts),
    )


if __name__ == "__main__":
    check()
