"""Trace all pending ledgers and independently redo group construction and forecasts."""

from evidence import *


def old():
    pending = table("forward/pending.csv")
    checkpoint = table("forward/checkpoint.csv")
    assert len(pending) == 348 and len(checkpoint) == 380
    keys = set()
    for meta in table("forward/ledger.csv"):
        ledger = P.parent / meta["source"]
        assert digest(ledger.read_bytes()) == meta["sha256"]
        records = table(ledger)
        assert int(meta["calls"]) == len(records)
        for a in records:
            [r] = [
                x
                for x in pending
                if x["panel"] == meta["panel"] and x["cik"] == a["cik"]
            ]
            assert r["peers"] == a.get("peers", "") and r["status"] == "pending"
            assert (
                r["deadline"]
                == meta["deadline"]
                == a.get("by", a.get("deadline", meta["deadline"]))
            )
            if meta["panel"].startswith("guidance"):
                assert r["announce_by"] == "31/03/2027" and a["status"] == "pending"
            keys.update([r["cik"], *r["peers"].split()])
    assert keys == {x["cik"] for x in checkpoint}
    for f in checkpoint:
        body = gzip.decompress((F / "histories" / (f["cik"] + ".gz")).read_bytes())
        obj = json.loads(body)
        assert digest(body) == f["sha256"] and int(obj["cik"]) == int(f["cik"])
        recent = obj["filings"]["recent"]
        assert max(recent["filingDate"]) == f["latest_filed"] < "2026-12-12"
        assert (
            max(recent["acceptanceDateTime"])
            == f["latest_accepted"]
            < "2026-12-12T18:29:09"
        )
        assert all(x["filingTo"] < "2026-12-12" for x in obj["filings"]["files"])
    print(
        "pending",
        len(pending),
        len(keys),
        "distinct IDs",
        max(x["latest_accepted"] for x in checkpoint),
    )
    return keys


def new(old):
    forecasts = {r["cik"]: r for r in table("forward/forecasts.csv")}
    members = {r["cik"]: r for r in table("forward/members.csv")}
    requests = table("forward/attempts.csv")
    assert (
        len(forecasts) == 61
        and len(members) == 212
        and len(requests) == 692
        and old.isdisjoint(r["cik"] for r in requests)
    )
    pools = collections.defaultdict(dict)
    for r in requests:
        if r["reason"] in ["unpaired_or_cap", "target", "peer", "alternate"]:
            pools[r["sic"]][r["cik"]] = float(r["annual_sales"])
    seen = set()
    for sic, amount in pools.items():
        pool = sorted(amount, key=lambda i: (amount[i], i))
        triples = []
        while len(pool) >= 3 and len(triples) < 6:
            ratio, (a, k, b) = min(
                (amount[pool[i + 2]] / amount[pool[i]], pool[i : i + 3])
                for i in range(len(pool) - 2)
            )
            if ratio > 10:
                break
            triples.append((k, a, b))
            for j in [a, b, k]:
                pool.remove(j)
        for i, (k, a, b) in enumerate(triples):
            options = [
                (abs(math.log(amount[k] / amount[t])), t)
                for t in pool
                if max(amount[t], amount[b]) <= 10 * min(amount[t], amount[a])
            ]
            alt = min(options)[1] if options else ""
            if alt:
                pool.remove(alt)
            ids = [k, a, b] + ([alt] if alt else [])
            assert seen.isdisjoint(ids)
            seen.update(ids)
            rows = [members[j] for j in ids]
            r = forecasts[k]
            assert (
                r["peers"].split() == [a, b]
                and r["alternate"] == alt
                and r["status"] == "pending"
            )
            quarter = "Q2" if (int(digest(sic.encode())[-1], 16) + i) % 2 else "Q1"
            country = "US" if all(v["country"] == "US" for v in rows[:3]) else "mixed"
            assert r["panel"] == quarter + "_" + country and r["deadline"] == (
                "30/09/2027" if quarter == "Q2" else "30/06/2027"
            )

            def adapt(v, pfx=""):
                def val(key):
                    return float(v[pfx + key]) if v[pfx + key] else None

                return dict(
                    sales=val("sales"),
                    prior=val("prior_sales"),
                    ni=val("net_income"),
                    group=val("profit_loss"),
                )

            for v in rows:
                assert v["target"] == k and v["sic"] == sic and v["gaps"]
                assert (
                    "2026-10-01" <= v["q3_filed"] <= "2026-12-13"
                    and "2026-07-01" <= v["q2_filed"] <= "2026-09-30"
                )
                assert min(float(v["sales"]), float(v["prior_sales"])) >= 1000000
                if v["intensity"]:
                    assert (
                        0
                        <= float(v["intensity"])
                        == float(v["ppe"]) / float(v["assets"])
                        <= 1
                    )
            group = [adapt(v) for v in rows[:3]]
            g, m = gaps(group)
            g2, _ = gaps([adapt(v, "second_") for v in rows[:3]])
            base = call(group)
            nine = call([adapt(v, "nine_") for v in rows[:3]])
            expected = dict(
                neutral="neutral",
                third=base,
                nine=nine,
                persistence=call([adapt(v, "fy_") for v in rows[:3]]),
                accel=direction(1.5 * g - g2 / 2, m),
                normalized=call(group, "partial"),
                normalized_strict=call(group, "strict"),
                abstain=base if base == nine else None,
                peer_count=call([adapt(v) for v in rows]) if alt else None,
                capital=None,
                combined=None,
            )
            if alt and all(v["intensity"] for v in rows):
                proposed = sorted(
                    ids[1:],
                    key=lambda i: (
                        abs(
                            float(members[i]["intensity"])
                            - float(members[k]["intensity"])
                        ),
                        i,
                    ),
                )[:2]
                assert proposed == r["capital_peers"].split()
                new = [adapt(members[j]) for j in [k] + proposed]
                expected.update(capital=call(new), combined=call(new, "partial"))
            for key, value in expected.items():
                assert (r[key] or None) == value, (k, key)
    assert seen == set(members)
    assert seen.isdisjoint(
        x["k"] for root in ("quarter", "blind") for x in table(root + "/sources.csv")
    )
    print(
        "added",
        collections.Counter(r["panel"] for r in forecasts.values()),
        "members",
        len(members),
    )


def extra():
    for topic in ["blind", "quarter"]:
        src = table(topic + "/sources.csv")
        stamp = lambda n: (
            (P / topic / (n + ".utc")).read_text().strip().replace(",", ".")
        )
        assert all(stamp("design") < x["time"] < stamp("forecasts") for x in src)
    for k in packed("quarter/outcome-2026.json.gz")["data"]:
        raw = gzip.decompress((W / "second-vault" / (k + ".history.gz")).read_bytes())
        receipt = json.loads(
            (W / "second-vault" / (k + ".history.receipt")).read_text()
        )
        assert digest(raw) == receipt[2] and stamp("forecasts") < receipt[1] < stamp(
            "2026"
        )
        assert int(json.loads(raw)["cik"]) == int(k)
    actual = {
        r["k"] for root in ("quarter", "blind") for r in table(root + "/sources.csv")
    }
    old = set(
        r["cik"]
        for r in table("inputs.csv")
        + table("forward/attempts.csv")
        + table("forward/checkpoint.csv")
    )
    assert old.isdisjoint(actual)
    print("source timing and disjointness", len(actual), "vs", len(old))


if __name__ == "__main__":
    new(old())
    extra()
