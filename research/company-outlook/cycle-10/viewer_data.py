"""Make a portable offline report input. SEC filing indexes keep original accession links."""

import json, re
from sources10 import HERE, SEVEN, ids, rows, store, save, SAMPLE
from model10 import BASE, CAND
from statistics10 import DIMS


def number(x):
    return float(x) if x else None


def url(k, acc):
    if not acc or acc == "-":
        return None
    assert re.fullmatch(r"\d{10}-\d{2}-\d{6}", acc)
    return (
        "https://www.sec.gov/Archives/edgar/data/"
        + str(int(k))
        + "/"
        + acc.replace("-", "")
        + "/"
        + acc
        + "-index.htm"
    )


def source_data():
    names = {(r["year"], r["cik"]): r["name"] for r in rows(SEVEN / "attempts.csv")}
    direct = {}
    for folder in SAMPLE.values():
        for r in rows(HERE / "recruit" / folder / "filings.csv"):
            names["2026", r["cik"]] = r["name"]
            for q in ("annual", "q2", "q3"):
                direct[r["cik"], r[q]] = r[q + "_url"]
    for file in ("cycle-7/inputs", "cycle-8/early-first", "cycle-8/final-first"):
        for r in store.read(HERE.parent / (file + ".jsonl.gz")):
            if r.get("document"):
                k, acc = r["cik"], r["accession"]
                direct[k, acc] = url(k, acc).rsplit("/", 1)[0] + "/" + r["document"]
    for r in rows(HERE / "recruit/comparatives.csv"):
        if r["original_link"]:
            direct[r["cik"], r["original"]] = r["original_link"]
    return names, direct


def items():
    from leakage10 import indirect

    separate = {(r["year"], r["cik"]) for r in indirect() if r["isolated"]}
    names, direct = source_data()
    flags = {
        r["target"]
        for r in rows(HERE / "recruit/comparatives.csv")
        if r["sales_check"] != "equal" or r["income_check"] != "equal"
    }
    assert len(flags) == 22
    exposure = {
        (r["panel"], r["year"], r["cik"]): r
        for r in rows(HERE / "finance/exposure.csv")
    }
    for path in ["final-grades", "early-grades", "known-grades", *SAMPLE]:
        for c in store.entries(path + ".csv"):
            keys = ids(c)
            group = []
            for i, k in enumerate(keys):
                links = {}
                for name, key in [
                    ("annual", "annual"),
                    ("q2", "second"),
                    ("q3", "interim"),
                    ("outcome", "outcome"),
                ]:
                    a = c.get(key + "_accessions", "").split()
                    if not a:
                        continue
                    assert len(a) == len(keys)
                    acc = a[i]
                    if acc != "-":
                        links[name] = direct.get((k, acc), url(k, acc))
                group.append(links)
            y = c["year"]
            mark = c["risks"].split()
            if mark:
                mark.append("event")
            if c.get("missing"):
                mark.append("missing")
            if c["sample"] in SAMPLE and c["cik"] in flags:
                mark.append("comparative")
            previous = exposure.get((c["sample"], y, c["cik"]), c)
            if previous.get("prior_explicit") == "1":
                mark.append("exposed")
            z = {
                s: number(c["input_" + s])
                for s in (
                    "g3",
                    "m3",
                    "g2",
                    "m2",
                    "o3",
                    "o2",
                    "gn",
                    "mn",
                    "cash",
                    "industry",
                    "debt",
                    "stability",
                )
            }
            z.update(
                v6=number(c.get("v6_score")),
                actual_g=number(c.get("actual_g")),
                actual_m=number(c.get("actual_m")),
            )
            yield dict(
                sample=c["sample"],
                year=int(y),
                as_of=c["as_of"],
                cik=c["cik"],
                name=c["name"],
                sic=c["sic"],
                peers=keys[1:],
                peerNames=[names[y, k] for k in keys[1:]],
                links=group[0],
                peerLinks=group[1:],
                flags=mark,
                strict=previous.get("strict") == "1",
                isolated=c["sample"] == "final" and (y, c["cik"]) in separate,
                calls={k: c.get(k) or None for k in BASE + CAND},
                actual=c.get("actual") or None,
                inputs=z,
            )


def build():
    store.recorded("final", "final-results.sha256")
    data = dict(rows=list(items()), contrasts=[], power=[])
    for r in store.entries("contrasts.csv"):
        if r["scope"] != "all":
            continue
        rec = {k: r[k] for k in ("sample", "model", "reference")}
        rec.update(n=int(r["n"]), gain=float(r["gain"]))
        for dim in DIMS:
            rec.update(
                {dim + "_" + k: number(r[dim + "_" + k]) for k in ("low", "high")}
            )
        data["contrasts"].append(rec)
    for r in store.entries("power.csv"):
        data["power"].append(
            dict(
                gain=float(r["gain"]),
                discordance=float(r["discordance"]),
                n=int(r["n"]),
            )
        )
    print(len(data["rows"]), len(data["contrasts"]))
    save(
        HERE / "data.json",
        json.dumps(
            data, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode(),
    )


if __name__ == "__main__":
    build()
