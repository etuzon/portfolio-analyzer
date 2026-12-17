"""Exploratory follow-up after the primary lock. Never replace a primary judgment."""

from collections import Counter, defaultdict
from decimal import Decimal as D

from archive import HERE, IX, O, I, F, WITH, FX_MORE, check, decode, population, records, root, save, scope, txt, verify
from controls import amount, combine, dollars

# Scope and signs were decided on the face of the cash statement and in Note 11.
DETAILS = {
    "0000087802": ("fid_3919", "us-gaap:NetCashProvidedByUsedInDiscontinuedOperations", 232200,
                   "discontinued_operating", "Note 11 identifies the entire separate inflow as operating cash.",
                   "ביאור 11 מייחס את מלוא התקבול הנפרד לתזרים מפעילות שוטפת שהופסקה."),
    "0001856485": ("f-266", "syl:CashIncludedInHeldForSaleIncreaseDecrease", 6000000,
                   "held_for_sale", "Cash held for sale fell by $6 million. Total operating cash already includes discontinued activity.",
                   "יתרת המזומנים בנכסים המוחזקים למכירה ירדה ב־6 מיליון דולר. התזרים מפעילות שוטפת כבר כולל את הפעילות שהופסקה."),
}


def verify_two():
    for job in population():
        k = job[0]["cik"]
        if k not in DETAILS:
            continue
        ref, tag, extra, *_ = DETAILS[k]
        _, raw = verify(job)
        doc = root(raw)
        money, dates = scope(doc, k)
        fact, = [f for f in doc.iter(IX + "nonFraction") if f.get("id") == ref]
        check(fact.get("name") == tag and decode(fact)[0] == extra and fact.get("unitRef") in money
              and dates.get(fact.get("contextRef")) == "nine", k)
        text = txt(doc.find("{*}body")).lower()
        if k == "0000087802":
            check("cash provided by operating activities from discontinued operations for the nine months ended "
                  "september 30, 2026 and 2025 was $ 232,200 and $ 529,700" in text, k)
        else:
            check("change in cash included in assets held for sale ( 6 ) ( 44 ) change in cash and temporary investments 7" in text, k)


def extra():
    led = defaultdict(lambda: defaultdict(list))
    for r in records(HERE / "ledger.csv"):
        led[r["cik"]][r["tag"]].append(r)
    src = {r["cik"]: r for r in records(HERE / "sources.csv")}
    out = []
    keys = O, I, F, FX_MORE, WITH
    for r in records(HERE / "cash.csv"):
        if r["basis"] != "insufficient" or not all(r[t] for t in keys):
            continue
        k = r["cik"]
        values = [combine(led[k][t]) for t in keys]
        check([v for v, _ in values] == [amount(r[t]) for t in keys], k)
        res = sum(v for v, _ in values[:-1]) - values[-1][0]
        tol = sum(t for _, t in values)
        ref, tag, add, reason, en, he = DETAILS.get(k, ("", "", None, "identity_only", "", ""))
        check((abs(res) > tol) == (k in DETAILS), k)
        if add:
            check(res + add == 0, k)
        other = D(r[O]) + add if reason == "discontinued_operating" else None
        out.append(dict(cik=k, name=src[k]["name"], filed=src[k]["filed"], operating=r[O], investing=r[I],
                        financing=r[F], fx=r[FX_MORE], change=r[WITH], residual=dollars(res),
                        tolerance=dollars(tol), fact=ref, tag=tag, extra=dollars(add),
                        alternative_operating=dollars(other), reason=reason, note_en=en, note_he=he, url=src[k]["url"]))
    check(Counter(r["reason"] for r in out) ==
          {"identity_only": 96, "discontinued_operating": 1, "held_for_sale": 1}, "scope")
    return out


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--originals"]:
        verify_two()
    save("additional_cash.csv", extra())
