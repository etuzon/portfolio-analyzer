"""Reconcile previous peer membership and deadlines directly to original forecast files."""

from hashlib import sha256

from checkpoint11 import HERE, PRIOR, read, save
from follow11 import ids, verify

ORIGINS = {
    "annual-original": "cycle-2/forward-predictions.csv",
    "annual-screened": "cycle-3/prospective-predictions.csv",
    "guidance-software": "cycle-4/events/forward/forecasts.csv",
    "guidance-holiday": "cycle-6/events/forward/forecasts.csv",
    **{
        q + "-" + p: f"cycle-{n}/{q}-{p}.csv"
        for q, n in (("q1", 8), ("q2", 7))
        for p in ("original", "screened")
    },
    **{m: f"cycle-10/{m}.csv" for m in ("forward", "forwardMix", "forwardExt")},
}


def reconcile():
    old = read(HERE / "pending.csv")
    pending = {(r["panel"], r["cik"]): r for r in old}
    assert len(old) == len(pending) == 348
    register = []
    for label, relative in ORIGINS.items():
        path = PRIOR / relative
        calls = read(path)
        parties = set()
        for r in calls:
            item = pending.pop((label, r["cik"]))
            assert item["peers"] == r.get("peers", "")
            assert item["status"] == r.get("status", "pending") == "pending"
            due = r.get("deadline", r.get("by", "30/04/2027"))
            assert item["deadline"] == due
            assert item["announce_by"] == ("31/03/2027" if label.startswith("guidance") else "")
            parties.update(ids(item))
        register.append(
            {
                "panel": label,
                "calls": len(calls),
                "distinct_ciks": len(parties),
                "deadline": due,
                "source": relative,
                "sha256": sha256(path.read_bytes()).hexdigest(),
            }
        )
    assert not pending
    seen = {r["cik"] for r in read(HERE / "checkpoint.csv")}
    new = {r["cik"] for r in read(HERE / "members.csv")}
    all_candidates = {r["cik"] for r in read(HERE / "attempts.csv")}
    assert len(seen) == 380 and len(new) == 212 and seen.isdisjoint(new) and new <= all_candidates
    assert seen | all_candidates <= set((HERE.parent / "excluded.txt").read_text().split())
    assert {m for r in verify() for m in (ids(r) + r["alternate"].split())} == new
    save(HERE / "ledger.csv", register)
    print(
        "Matched",
        len(old),
        "forecasts in",
        len(register),
        "panels. All prior and proposed CIKs on exclusion list.",
    )


if __name__ == "__main__":
    reconcile()
