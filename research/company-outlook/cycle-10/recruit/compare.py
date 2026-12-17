"""Post-lock diagnostic of comparative sales and earnings. No eligibility changes."""

from concurrent.futures import ProcessPoolExecutor

# isort: off
from recruit import HERE, amounts, archive_url, fact_rows, read_index, rows, store
from periods import TAGS
from predictions import SALES
# isort: on


def compare(job):
    panel, k, target, source, q2, q3 = job
    _, obj, files = read_index(k)
    complete = not any(
        p["filingTo"] >= "2025-07-01"
        and p["filingFrom"] <= "2025-12-12"
        and p["name"] not in {r["archive"] for r in files}
        for p in obj["filings"]["files"]
    )
    data = []
    for mode, part, claim in [("seasonal", "second", q2), ("interim", "third", q3)]:
        prior = (
            fact_rows((k, [2025], [r["archive"] for r in files], source, mode))[0] if complete else {}
        )
        start, end = ("2025-04-01", "2025-06-30") if part == "second" else ("2025-07-01", "2025-09-30")

        def unique(r, concepts, start=start, end=end):
            facts = [
                (t, v) for t, s, e, v in r.get("facts", []) if (s, e) == (start, end) and t in concepts
            ]
            vals = {v for t, v in facts}
            if concepts == TAGS and not any(t in SALES and v > 0 for t, v in facts):
                return None
            return vals.pop() if len(vals) == 1 else None

        def delta(a, b):
            if a is None or b is None:
                return "unresolved"
            return "equal" if a == b else "changed"

        old_sales, new_sales = unique(prior, TAGS), amounts(claim, part)["prior"]
        old_profit, new_profit = (unique(item, ("NetIncomeLoss",)) for item in (prior, claim))
        data.append(
            {
                "panel": panel,
                "target": target,
                "cik": k,
                "part": part,
                "period_end": end,
                "history_complete": int(complete),
                "original": prior.get("accession", ""),
                "comparison": claim["accession"],
                "original_sales": old_sales,
                "comparative_sales": new_sales,
                "sales_check": delta(old_sales, new_sales),
                "original_income": old_profit,
                "comparative_income": new_profit,
                "income_check": delta(old_profit, new_profit),
                "original_link": archive_url(k, prior),
                "comparison_link": archive_url(k, claim),
            }
        )
    return data


if __name__ == "__main__":
    store.recorded("members", "members.sha256")
    jobs = []
    for panel in ("core", "international", "extension"):
        folder = HERE if panel == "core" else HERE / panel
        filing = {r["cik"]: r for r in rows(folder / "filings.csv")}
        files = {r["cik_or_quarter"]: r for r in rows(folder / "sources.csv")}
        q2, q3 = (
            {r["cik"]: r for r in store.read(folder / (name + ".jsonl.gz"))}
            for name in ["second", "inputs"]
        )
        jobs.extend((panel, k, r["target"], files[k], q2[k], q3[k]) for k, r in filing.items())
    with ProcessPoolExecutor(6) as pool:
        results = [r for part in pool.map(compare, jobs, chunksize=4) for r in part]
    assert len(results) == 462
    store.write("comparatives.csv", results)
