"""Diagnostic evidence on repeat business and markets for the 231 open members only."""

import html
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal as D

from audit import gap, sign
from extracts import HERE, jobs, rows, save, verify

# Binary phrase categories, without sentiment, dollar magnitude or forecast labels.
# This supplemental screen follows review of the roster. It never tunes a live model.
TERMS = {
    "product": [
        "pharmaceutical|medicines?",
        "oncolog\\w+|cancer",
        "diabetes|insulin",
        "vaccine\\w*",
        "biologics?",
        "immunolog\\w+",
        "therapeutic\\w*",
        "surgery|surgical",
        "diagnostic\\w*",
        "semiconductors?|integrated circuits?",
        "solar|photovoltaic",
        "electricity|electric power",
        "natural gas",
        "wireless|telecommunications",
        "aviation|airlines?|flights?",
        "freight",
        "payment processing|payments platform",
        "mobile app\\w*",
        "cloud|saas",
        "data analytics|data platforms?",
        "cybersecurity",
        "gaming|video games?",
        "digital advertising",
        "professional services|consulting",
        "engineering|construction",
        "packaging",
        "logistics",
        "restaurants?",
        "refining|exploration",
        "electric vehicles?",
    ],
    "market": [
        "patient\\w*",
        "hospital\\w*",
        "pharmac(?:y|ies)",
        "physician\\w*",
        "animal health|veterinar\\w*",
        "consumers?",
        "enterprise customers?|large enterprises?",
        "small businesses|small and mid\\w*",
        "government\\w*",
        "insurance|insurers",
        "wholesalers?",
        "distributors?",
        "auto(?:motive|mobile)",
        "manufacturers?",
        "merchants?",
        "retailers?",
        "industrial customers?",
        "commercial customers?",
        "passenger\\w*",
        "residential customers?",
        "utilities|utility companies",
        "education|schools?|universit\\w*",
    ],
    "geo": [
        "north america\\w*",
        "canad\\w+",
        "mexic\\w+",
        "latin america\\w*|south america\\w*",
        "europ\\w+|emea",
        "africa\\w*",
        "middle east\\w*",
        "asia\\w*|apac",
        "china|chinese",
        "japan\\w*",
        "india\\w*",
        "australia\\w*",
        "united kingdom|uk",
        "brazil\\w*",
        "german\\w*",
        "france|french",
        "domestic markets?|domestic revenues?|domestic operations",
        "international markets?|international revenues?|international operations",
    ],
    "source": [
        "product sales|sales of products",
        "service revenue\\w*|sales of services",
        "royalt\\w+",
        "license revenues?|licensing fees?",
        "subscriptions?",
        "transaction fees?|processing fees?",
        "advertising revenues?",
        "lease income|rental revenues?",
        "distribution agreements?",
        "franchise royalties|franchise fees?",
        "passenger revenues?|ticket sales",
        "milestone payments?",
        "construction contracts?",
        "wholesale sales|wholesale revenues?",
        "maintenance revenues?|support revenues?",
        "marketplace revenues?|platform fees?",
    ],
    "recurrence": [
        "subscriptions?",
        "recurring revenues?|annualized recurring",
        "renewals?|retention rates?",
        "multi year|multiyear",
        "long term contracts?|long term agreements?",
        "fixed term",
        "point in time",
        "recognized over time|recognize revenue over time",
        "spot market\\w*",
        "usage based|consumption based",
        "transaction based|per transaction",
        "one time fees?",
        "non cancellable agreements?|noncancelable contracts?",
        "purchase orders?",
    ],
    "cost": [
        "fixed costs?",
        "variable costs?",
        "facility leases?|leased facilities",
        "minimum commitments?|purchase commitments?",
        "take or pay",
        "capacity payments?|capacity commitments?",
        "compensation and benefits|personnel costs?",
        "fuel expenses?|fuel costs?",
        "raw materials?",
        "freight costs?",
        "royalty expenses?",
        "maintenance expenses?",
    ],
}
PATS = {
    k: re.compile(
        r"\b(?:" + "|".join(f"(?P<t{i}>{p})" for i, p in enumerate(v)) + r")\b"
    )
    for k, v in TERMS.items()
}
METRICS = ["size", "capital", "debt", *TERMS]


def phrases(job):
    path, r = job
    raw, _, digest = verify(path, r["url"])
    assert digest == r["sha256"]
    s = re.sub(
        r"(?is)<(?:ix:header|script|style)\b[^>]*>.*?</(?:ix:header|script|style)>",
        " ",
        raw.decode("utf8", "replace").lower(),
    )
    s = re.sub("[^a-z]+", " ", html.unescape(re.sub("<[^>]*>", " ", s)))
    d = {"cik": r["cik"], "accession": r["accession"]}
    for k, p in PATS.items():
        d[k] = " ".join(sorted({m.lastgroup for m in p.finditer(s)}))
    return d


def alternative(a, b, metric, profiles):
    if metric == "size":
        return max(a["annual_sales"], b["annual_sales"]) / min(
            a["annual_sales"], b["annual_sales"]
        )
    if metric in ["capital", "debt"]:
        key = "ppe" if metric == "capital" else "debt"
        if not all(
            m[key] != None and m[key] >= 0 and (m["assets"] or 0) > 0 for m in (a, b)
        ):
            return
        return abs(a[key] / a["assets"] - b[key] / b["assets"])
    t, u = (set(profiles[z["cik"]][metric].split()) for z in (a, b))
    if t & u:
        return 1 - D(len(t & u)) / len(t | u)


def inspect(profiles):
    groups = {r["target"]: r for r in rows(HERE / "groups.csv")}
    members = rows(HERE / "members.csv")
    by = {r["cik"]: r for r in members}
    sectors = defaultdict(list)
    for r in members:
        for key in ("growth", "margin", "assets", "ppe", "debt", "annual_sales"):
            r[key] = D(r[key]) if r[key] else None
        sectors[groups[r["target"]]["sic"]].append(r)
    for k, g in groups.items():
        a = by[k]
        pool = sectors[g["sic"]]
        counts = Counter(z["annual_sales"] for z in pool)
        eligible = [
            z
            for z in pool
            if z != a and counts[z["annual_sales"]] == counts[a["annual_sales"]] == 1
        ]
        for metric in METRICS:
            order = sorted(
                (d, alternative(a, x, "size", profiles), x["cik"])
                for x in eligible
                if (d := alternative(a, x, metric, profiles)) is not None
            )
            for n in [2, 3, 5] if metric == "size" else [2]:
                ids = [i for _, _, i in order[:n]] if len(order) >= n else []
                group = [a, *[by[i] for i in ids]]
                direction = (
                    sign(gap(group, "growth"), gap(group, "margin")) if ids else None
                )
                if set(ids) == set(g["peers"].split()):
                    assert g["third"] == direction
                yield {
                    "target": k,
                    "sic": g["sic"],
                    "name": g["name"],
                    "eligible_members": len(eligible),
                    "measure": metric,
                    "desired": n,
                    "supported": len(order),
                    "original": g["peers"],
                    "proposal": " ".join(ids),
                    "base": g["third"],
                    "sensitivity": direction,
                    "new_group": int(set(ids) != set(g["peers"].split()))
                    if ids
                    else None,
                    "changed": int(direction != g["third"]) if ids else None,
                }


if __name__ == "__main__":
    work = [j for j in jobs("current") if j[1]["end"] == "2026-09-30"]
    with ProcessPoolExecutor(4) as pool:
        profiles = {z["cik"]: z for z in pool.map(phrases, work, chunksize=4)}
    assert len(profiles) == 231
    save("exposure.csv", profiles.values())
    proposals = list(inspect(profiles))
    save("alternatives.csv", proposals)
    for key, n in sorted({(r["measure"], r["desired"]) for r in proposals}):
        part = [
            r
            for r in proposals
            if (r["measure"], r["desired"]) == (key, n) and r["proposal"]
        ]
        print(
            key,
            n,
            len(part),
            sum(r["new_group"] for r in part),
            sum(r["changed"] for r in part),
        )
