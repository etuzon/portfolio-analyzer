"""Local control exercise with invented entities and dates. No live protocol or data."""
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from planning import keep

DAY = date.fromisoformat
ROLES = ("selector", "developer", "custodian", "reviewer", "second", "grader")
# A first review and independent replication. Fictitious dates used solely to test the boundaries.
BASE = {
    "roles": dict(zip(ROLES, "abcdef")),
    "prior": ["old"],
    "edges": [("old", "prior_peer"), ("parent", "successor"), ("parent", "unit")],
    "selection": "2000-01-01",
    "cohorts": [
        {"review": "A", "members": ["unit"], "as_of": "2000-12-12", "evidence": "2000-10-20",
         "frozen": "2000-12-12", "opens": "2001-04-01", "closes": "2001-06-30"},
        {"review": "B", "members": ["second_group"], "as_of": "2003-12-12", "evidence": "2003-10-20",
         "frozen": "2003-12-12", "opens": "2004-04-01", "closes": "2004-06-30"},
    ],
    "roster": ["A", "B"],
    "benchmark": ["A", "B"],
    "challenger": ["A", "B"],
    "method": "fictional_fixed_pair"
}
RECEIPT = dict(review="A", original="2001-04-01", amended=False, first=True,
               independent_checks=["match", "match"], release="2001-07-01")


def digest(plan):
    return sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def evaluate(plan, stamp, receipt):
    if digest(plan) != stamp:
        return "changed_lock"
    roles = plan["roles"]
    if set(roles) != set(ROLES) or len(set(roles.values())) != len(ROLES) or not all(roles.values()):
        return "roles"
    names = [row["review"] for row in plan["cohorts"]]
    if len(set(names)) != len(names) or sorted(names) != sorted(plan["roster"]):
        return "roster"
    if any(sorted(plan[k]) != sorted(names) for k in ("benchmark", "challenger")):
        return "unequal"
    # Close each set transitively, regardless of edge orientation.
    used = set(plan["prior"])
    for row in plan["cohorts"]:
        members = set(row["members"])
        if not all(members) or not members or len(members) != len(row["members"]):
            return "identity"
        while True:
            links = {v for e in plan["edges"] if members.intersection(e) for v in e}
            if links <= members:
                break
            members.update(links)
        if members & used:
            return "overlap"
        used.update(members)
        if not (DAY(plan["selection"]) <= DAY(row["as_of"]) == DAY(row["frozen"]) <
                DAY(row["opens"]) <= DAY(row["closes"]) and DAY(row["evidence"]) <= DAY(row["as_of"])):
            return "time"
    match = next((c for c in plan["cohorts"] if c["review"] == receipt["review"]), None)
    if not match:
        return "wrong_case"
    if DAY(receipt["release"]) <= DAY(match["closes"]):
        return "early_join"
    if not receipt["original"]:
        return "unknown"
    if receipt["amended"] is not False or receipt["first"] is not True:
        return "unknown"
    if receipt["independent_checks"] != ["match", "match"]:
        return "unknown"
    if not DAY(match["opens"]) <= DAY(receipt["original"]) <= DAY(match["closes"]):
        return "unknown"
    return "eligible_fixture"


def examples():
    results = []

    def check(name, expected, change=None, altered=False, **updates):
        p = deepcopy(BASE)
        if change:
            change(p)
        result = evaluate(p, digest(BASE if altered else p), {**RECEIPT, **updates})
        assert result == expected, (name, expected, result)
        results.append(dict(test=name, expected=expected, returned=result))

    check("first_day", "eligible_fixture")
    check("last_day", "eligible_fixture", original="2001-06-30")
    check("second_study", "eligible_fixture", original="2004-04-21",
          release="2004-07-01", review="B")
    check("two_roles_one_person", "roles", lambda p: p["roles"].update(grader="b"))
    check("method_after_lock", "changed_lock", lambda p: p.update(method="retrofit"), True)
    check("roster_after_lock", "changed_lock", lambda p: p["cohorts"][0].update(members=["new"]), True)
    check("lost_attempt", "roster", lambda p: p["roster"].pop())
    check("withheld_by_one", "unequal", lambda p: p["challenger"].pop())
    check("missing_identity", "identity", lambda p: p["cohorts"][0].update(members=[""]))
    check("chain_to_prior", "overlap", lambda p: p["edges"].append(("prior_peer", "successor")))
    check("chain_between_repeats", "overlap", lambda p: p["edges"].append(("successor", "second_group")))
    check("reused_issuer", "overlap", lambda p: p["cohorts"][1].update(members=["unit"]))
    check("late_input", "time", lambda p: p["cohorts"][0].update(evidence="2000-12-13"))
    check("late_freeze", "time", lambda p: p["cohorts"][0].update(frozen="2001-04-01"))
    check("wrong_case", "wrong_case", review="C")
    check("join_on_close", "early_join", release="2001-06-30")
    check("too_early", "unknown", original="2001-03-31")
    check("too_late", "unknown", original="2001-07-01")
    check("no_document", "unknown", original=None)
    check("restated", "unknown", amended=True)
    check("second_document", "unknown", first=False)
    check("unverified_first", "unknown", first=None)
    check("disagreement", "unknown", independent_checks=["match", "unresolved"])
    check("missing_review", "unknown", independent_checks=["match"])
    return results


if __name__ == "__main__":
    assert __debug__
    keep("custody.csv", examples())
