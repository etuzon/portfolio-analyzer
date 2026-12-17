"""Post-grading basis stress. Preserve the mechanical ledger and member sets."""

import html
import re
from decimal import Decimal as D
from itertools import product

from audit import normalize
from extracts import HERE, rows, save, source, verify
from foreign import compare

# Numbers are printed amounts on the first page of the statements of operations.
# Product sales, comparative sales, (other income or cost), comparative, tagged sales, comparative.
FACE = {
    "0001193125-11-216489": (8833, 5946, 1520, 15000, 10353, 20946),
    "0001193125-11-304583": (8363, 6003, 60, 560, 8423, 6563),
    "0001331186-11-000020": (19866, 30859, 25434, 35238, 25434, 35238),
    "0001331186-11-000025": (24632, 25527, 58582, 77868, 58582, 77868),
    "0001096906-11-001662": (559619, 939872, 137, 3536, 559756, 943408),
    "0001096906-11-002727": (704390, 770674, 1727, 501, 706117, 771175),
}


def read():
    out = []
    for r in rows(HERE / "quarter-sources.csv"):
        k, acc = r["cik"], r["accession"]
        raw, _, digest = verify(source(acc), r["url"])
        assert digest == r["sha256"]
        text = " ".join(
            html.unescape(re.sub("<[^>]*>", " ", raw.decode("utf8", "replace"))).split()
        )
        scale = 1000 if k == "0000098720" else 1
        petro = k == "0001393044"
        s, p, other, old, ts, tp = FACE[acc]
        if petro:
            page = text[text.index("Revenues earned during the exploration stage $") :]
            assert f"$ {s:,} $ {p:,}" in page[:100]
            assert f"{other:,} {old:,}" in page[:650] and page.index(
                "Cost of revenues"
            ) < page.index(f"{other:,} {old:,}") < page.index("Gross profit")
            assert f"({other - s:,}) ({old - p:,})" in page[:800]
        else:
            anchor = (
                "Sales and other operating revenue" if scale == 1000 else "Oil sales"
            )
            page = text[text.index(f"{anchor} $ {s:,} $ {p:,}") :]
            assert f"{other:,} {old:,}" in page[:170] and f"{ts:,} {tp:,}" in page[:200]
            assert s + other == ts and p + old == tp
        assert D(r["sales"]) == ts * scale and D(r["prior"]) == tp * scale
        assert f"{abs(int(r['owner'])) // scale:,}" in page[:4500]
        group = D(r["group"]) if r["group"] else None
        if group is not None:
            loss = D(r["owner"]) - group
            assert f"Non controlling interest {loss:,}" in page[:2000]
        use = (s, p) if petro or scale == 1000 else (ts, tp)
        out.append(
            {
                "quarter": 2 if r["filed"][5:7] == "08" else 3,
                "cik": k,
                "tagged": ts * scale,
                "tagged_prior": tp * scale,
                "face": use[0] * scale,
                "face_prior": use[1] * scale,
                "owner": int(r["owner"]),
                "group": group,
                "url": r["url"],
            }
        )
    return out


def alternatives(data):
    for petro, toreador in product([False, True], repeat=2):
        for q in (2, 3):
            group = []
            for k, adjust in [
                ("0001109553", False),
                ("0000098720", toreador),
                ("0001393044", petro),
            ]:
                r = next(r for r in data if r["quarter"] == q and r["cik"] == k)
                basis = "face" if adjust else "tagged"
                group.append(
                    {
                        "sales": D(r[basis]),
                        "prior": D(r[basis + "_prior"]),
                        "parent": D(r["owner"]),
                        "group": r["group"],
                    }
                )
            base, g, m = compare(group)
            alt, _, ma = compare(group, "partial")
            yield {
                "petro_face": int(petro),
                "toreador_operating": int(toreador),
                "quarter": q,
                "growth_gap": g,
                "owner_margin_gap": m,
                "partial_margin_gap": ma if q == 2 else None,
                "owner_direction": base,
                "partial_direction": alt if q == 2 else None,
            }


if __name__ == "__main__":
    data = read()
    save("kodiak-amounts.csv", data)
    save("kodiak-sensitivity.csv", map(normalize, alternatives(data)))
