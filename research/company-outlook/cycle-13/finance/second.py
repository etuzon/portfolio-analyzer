"""Attach the exact original sources and verify the numerical anchors in the independent decisions."""

import csv
from archive import HERE, EXTRA, FORWARD, load, root, txt, ARCHIVE, records, save, check

ANCHORS = {
    "0001360565": ["5,897", "7,326", "2,777", "calf marketings"],
    "0001040896": ["5,721", "5,739", "3,284", "Multi-Vendor", "27%"],
    "0001362190": ["6,380", "10,963", "1,265", "4,035", "16,230"],
    "0000277948": ["3,790", "4,216", "1,712"],
    "0000100885": ["6,813", "8,302", "2,834", "Norfolk Southern"],
    "0000702165": ["58 % economic", "50 % voting", "42 million", "2,720", "1,407", "Conrail"],
    "0001341170": ["6,565,662", "227,873,562", "234,439,224", "141,133,485", "19,151,932", "197,659,451"],
    "0001318885": ["213,541", "47,507", "522,809", "canal charges and commissions"],
    "0001577437": ["7,744", "114,361", "310,197", "81,649", "121,003"],
}


def run():
    selection = [(g["target"], g[p]) for i, g in enumerate(records(HERE.parent / "peers/sample.csv"))
                 if i in (0, 3, 6) for p in ("peer1", "peer2")]
    src = {r["cik"]: r for r in records(EXTRA / "sources.csv")}
    docs = {r["cik"]: r for r in records(FORWARD / "documents.csv")}
    for k, values in ANCHORS.items():
        s, d = src[k], docs[k]
        check(s["url"] == d["url"] and s["sha256"] == d["sha256"] and s["filed"] <= "2026-12-13", k)
        body = txt(root(load(ARCHIVE / d["path"], s["sha256"])).find("{*}body"))
        for v in values:
            check(v.casefold() in body.casefold(), (k, v))
    with (HERE / "second.psv").open() as f:
        reviewed = list(csv.DictReader(f, delimiter="|"))
    check(selection == [(r["target"], r["peer"]) for r in reviewed], "sampling")
    for r in reviewed:
        for k in ("target", "peer"):
            for field in ("url", "accession", "filed", "sha256"):
                r[k + "_" + field] = src[r[k]][field]
    save("second.csv", reviewed)


if __name__ == "__main__":
    run()
