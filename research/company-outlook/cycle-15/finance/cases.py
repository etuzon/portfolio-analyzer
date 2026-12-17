"""Match manual source observations to the input archive, without grades."""
from decimal import Decimal as D
from statistics import mean
from audit import HERE, OLD, read, save, inputs


def notes():
    _, files = inputs()
    rows = read(HERE / "stock.csv")
    hits = {(r["cik"], int(r["year"])): r for r in rows if r["stock"] == r["rpo_pair"] == "1"}
    rpos = {(r["cik"], int(r["year"])): r for r in read(HERE / "rpo.csv")}
    notes = read(HERE / "notes.csv")
    seen = set()
    out = []
    for r in notes:
        c, y = k = r["cik"], int(r["year"])
        assert k not in seen and k in hits
        seen.add(k)
        f, s = files[k], hits[k]
        assert D(r["rpo_usd_m"]) * 1000000 == D(rpos[k]["rpo_usd"])
        assert s["op_pair_given_stock"] == "1"
        assert r["q1_stock_allocated"] == r["annual_stock_allocated"] == "unknown"
        fk = "finished_net" if s["basis_or_gap"] == "net" else "finished"
        out.append(dict(**r, sic=s["sic"], basis=s["basis_or_gap"],
            finished_usd_m=D(f[fk])/1000000, period=f["end"], filed=f["filed"],
            accepted=f["accepted"], url=f["url"], accession=f["acc"],
            prior_url=files[c, y-1]["url"], prior_rpo_usd_m=D(rpos[c, y-1]["rpo_usd"])/1000000))
    assert seen == set(hits) and len(seen) == 32
    assert len({c for c, y in seen}) == 16
    save("contracts.csv", out)


def tax():
    releases = {(r["id"], int(r["year"])): r for r in read(OLD / "earnings/annual.csv")
                if r["year"] in {"2022", "2023"}}
    family = {(r["id"], int(r["fy"])): r for r in read(HERE / "bridges.csv")}
    out = []
    for r in read(HERE / "tax.csv"):
        k = r["id"], int(r["fy"])
        f, m = releases[k], family[k]
        d = {a: D(b) for a, b in r.items() if a not in ("id", "fy")}
        g, a, z = D(f["reported"]), D(f["adjusted"]), d["issuer_family_cents"]
        assert D(m["now_family"]) == z and D(m["prior_family"]) > 0
        n = d["diluted_shares_m"]
        assert n > 0 and d["pretax_family_m"] - d["tax_m"] - d["nci_m"] == d["owner_family_m"]
        raw = {}
        for field, cents in [("reported_net_m", g), ("adjusted_net_m", a), ("owner_family_m", z)]:
            x = 100*d[field]/n
            assert abs(x - cents) <= D(".5"), (k, field, x, cents)
            raw[field.removesuffix("_m") + "_implied_cents"] = x.quantize(D(".001"))
        out.append(dict(**r, **raw, G=g, A=a, gap_after_reinstatement=a-z-g,
            fiscal_end=f["end"], sec_filed=f["filed"], accepted=f["accepted"], retrieved=f["received"],
            original=f["url"], sha256=f["sha256"]))
    assert len(out) == len(releases) == 6
    save("shares.csv", out)


def scenarios():
    src = [r for r in read(HERE / "bridges.csv") if r["group"] == "main"]
    rows = []
    for name in ("all", "KO", "PEP", "KDP"):
        records = [r for r in src if name == "all" or r["id"] == name]
        caps = [D(r["max_abs_cents"]) for r in records]
        for target in [1, 2, 5]:
            rows.append(dict(id=name, target_cents=target, attempts=len(records), total_cap=sum(caps),
                mean_cap=mean(caps), possible=int(mean(caps) >= target),
                fraction_of_cap_pct=(100*target/mean(caps)).quantize(D(".01"))))
    save("scale.csv", rows)


if __name__ == "__main__":
    notes()
    tax()
    scenarios()
    print("Contract-note, tax, share and materiality checks complete")
