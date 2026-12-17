"""Post-registration overlap and information limits. No grade, selection or refit."""

from itertools import combinations
from statistics import median

from checkpoint11 import HERE, PRIOR, read, save
from follow11 import PANELS, ids, verify
from predict11 import METHODS


def overlap(calls):
    earlier = {
        q: {
            r["sic"]
            for p in ("original", "screened")
            for r in read(PRIOR / f"cycle-{8 if q == 'Q1' else 7}/{q.lower()}-{p}.csv")
        }
        for q in ("Q1", "Q2")
    }
    earlier["Q1"].update(
        r["sic"]
        for name in ("forward", "forwardMix", "forwardExt")
        for r in read(PRIOR / f"cycle-10/{name}.csv")
    )
    for scope in [*PANELS, "Q1", "Q2", "all"]:
        selected = [r for r in calls if scope == "all" or r["panel"].startswith(scope)]
        sic = {r["sic"] for r in selected}
        previously = earlier["Q1"] | earlier["Q2"] if scope == "all" else earlier[scope[:2]]
        pairs = list(combinations(selected, 2))

        def parties(r):
            return set(ids(r) + r["alternate"].split())

        same_issuer = sum(bool(parties(a) & parties(b)) for a, b in pairs)
        assert not same_issuer
        yield {
            "selection": scope,
            "groups": len(selected),
            "industries": len(sic),
            "new_vs_same_horizon": " ".join(sorted(sic - previously)),
            "median_size_ratio": median(float(r["size_ratio"]) for r in selected),
            "pairs": len(pairs),
            "same_cik_including_alternate": same_issuer,
            "same_sic": sum(a["sic"] == b["sic"] for a, b in pairs),
            "same_quarter": sum(a["panel"][:2] == b["panel"][:2] for a, b in pairs),
            "same_sic_and_quarter": sum(
                a["panel"][:2] == b["panel"][:2] and a["sic"] == b["sic"] for a, b in pairs
            ),
            "shared_origin": len(pairs),
            "merger_review": sum(r["review"] == "merger" for r in selected),
        }


def limits(calls):
    for panel in PANELS:
        rows = [r for r in calls if r["panel"] == panel]
        for model in METHODS[1:]:
            count = sum(bool(r[model]) for r in rows)
            changes = sum(bool(r[model]) and r[model] != r["third"] for r in rows)
            yield {
                "panel": panel,
                "candidate": model,
                "reference": "third",
                "groups": len(rows),
                "available": count,
                "changes": changes,
                "withheld_or_missing": len(rows) - count,
                "best_possible_gain_pp_on_full_paired_coverage": 100 * changes / count if count else None,
                "smallest_two_sided_p_if_all_changes_independent_and_correct": 2.0 ** (1 - changes)
                if changes
                else None,
            }


if __name__ == "__main__":
    calls = verify()
    save(HERE / "dependence.csv", list(overlap(calls)))
    save(HERE / "limits.csv", list(limits(calls)))
