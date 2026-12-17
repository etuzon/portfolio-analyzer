"""Independent spot checks of underlying line items and exploratory peer tests."""

from evidence import *
import html


def rawtext(f, sha):
    raw = gzip.decompress(f.read_bytes())
    assert digest(raw) == sha
    s = html.unescape(re.sub("<[^>]*>", " ", raw.decode("utf8", "replace")))
    return raw, " ".join(s.split()).lower()


def check():
    cases = table("case-sources.csv")
    for r in cases:
        raw, s = rawtext(W / "errors" / (r["acc"] + ".gz"), r["digest"])
        if r["cik"] in ("0000917520", "0000837465") and r["cik"] == r["target"]:
            if "4.5%" in s and "acclarent" in s:
                examples = re.findall(".{0,110}acclarent.{0,150}", s)
                print(
                    next(
                        (
                            item
                            for item in examples
                            if "foreign currency impact" in item
                        ),
                        examples[0],
                    )
                )
            if "topgolf" in s and "74.9" in s and "18.2" in s:
                print("Topgolf", r["acc"])
    print("error documents", len(cases))
    for r in table("finance/quarter-sources.csv") + table(
        "finance/foreign-sources.csv"
    ):
        raw, s = rawtext(
            R / "f011-cycle11-finance" / (r["accession"] + ".gz"), r["sha256"]
        )
        if r["cik"] == "0001393044":
            v = next(
                x for x in table("finance/kodiak-amounts.csv") if x["url"] == r["url"]
            )
            start = s.index(f"{int(v['face']):,}")
            print(r["accession"], s[start - 95 : start + 345])
            assert all(
                f"{int(v[t]):,}" in s
                for t in ["face", "face_prior", "tagged", "tagged_prior"]
            )
        if r["accession"] == "0001104659-22-052200":
            tag = re.search(
                rb"<ix:nonFraction[^>]*Tc_AwihENIw1UCoJnQUA5ZRzA_4_6[^>]*>", raw, re.I
            )[0]
            assert (
                b"ProfitLoss" in tag and b'sign="-' not in tag and b'scale="3"' in tag
            )
            assert s.count("175,424") >= 5
            print("Tuya unsigned group profit tag", r["accession"])
        if r["accession"] == "0000911971-25-000007":
            assert all(z in s for z in ["401,619", "267,849", "133,770"])
    for t in table("finance/kodiak-sensitivity.csv"):
        group = []
        for k in ["0001109553", "0000098720", "0001393044"]:
            row = next(
                x
                for x in table("finance/kodiak-amounts.csv")
                if x["quarter"] == t["quarter"] and x["cik"] == k
            )
            field = (
                "face"
                if (k == "0000098720" and t["toreador_operating"] == "1")
                or (k == "0001393044" and t["petro_face"] == "1")
                else "tagged"
            )
            group.append(
                dict(
                    sales=int(row[field]),
                    prior=int(row[field + "_prior"]),
                    ni=int(row["owner"]),
                    group=int(row["group"]) if row["group"] else None,
                )
            )
        assert call(group) == t["owner_direction"]
        if t["quarter"] == "2":
            assert call(group, "partial") == t["partial_direction"]
    changes = [
        x
        for x in table("blind/grades-2024.csv")
        if x["actual"] and x["normalized"] != x["persistence"]
    ]
    assert len(changes) == 3 and all(
        set(r["peers"].split() + [r["cik"]])
        == {"0000911971", "0001386716", "0001415921"}
        for r in changes
    )
    groups = {r["target"]: r for r in table("finance/groups.csv")}
    members = {r["cik"]: r for r in table("finance/members.csv")}
    profiles = {r["cik"]: r for r in table("finance/exposure.csv")}
    for t in table("finance/alternatives.csv"):
        k = t["target"]
        metric = t["measure"]
        n = int(t["desired"])
        pool = [j for j, p in members.items() if groups[p["target"]]["sic"] == t["sic"]]

        def val(k, f):
            return Decimal(members[k][f]) if members[k][f] else None

        dup = collections.Counter(val(j, "annual_sales") for j in pool)
        scores = []
        for j in pool:
            if j == k or max(dup[val(i, "annual_sales")] for i in (k, j)) > 1:
                continue
            size = val(k, "annual_sales") / val(j, "annual_sales")
            size = max(size, val(j, "annual_sales") / val(k, "annual_sales"))
            if metric == "size":
                gap = size
            elif metric in ("debt", "capital"):
                f = "ppe" if metric == "capital" else "debt"
                if any(
                    val(i, f) is None or val(i, f) < 0 or (val(i, "assets") or 0) <= 0
                    for i in [k, j]
                ):
                    continue
                gap = abs(val(k, f) / val(k, "assets") - val(j, f) / val(j, "assets"))
            else:
                u, v = (set(profiles[i][metric].split()) for i in (k, j))
                if not u & v:
                    continue
                gap = 1 - Decimal(len(u & v)) / len(u | v)
            scores.append((gap, size, j))
        peers = [j for d, s, j in sorted(scores)[:n]] if len(scores) >= n else []
        assert peers == t["proposal"].split() and t["base"] == groups[k]["third"]
        values = [
            dict(
                sales=val(i, "sales"),
                prior=val(i, "prior_sales"),
                ni=val(i, "income"),
                group=None,
            )
            for i in [k, *peers]
        ]
        assert call(values) == (t["sensitivity"] or None)
    print("peer alternatives", len(table("finance/alternatives.csv")))


if __name__ == "__main__":
    check()
