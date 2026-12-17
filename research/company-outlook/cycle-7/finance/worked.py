"""Link a worked group to the original filings and check its dates and full amounts."""

import sys

from oversight import HERE, doc, read, save
from review import BASE, records


def main():
    selection = read(HERE / "example.csv")
    examples = []
    for label, source in (
        ("nine", "inputs"),
        ("annual", "final-annual"),
        ("next", "final-next"),
    ):
        files = {
            r.get("accession"): r
            for r in records(BASE / (source + ".jsonl.gz"))
            if r["year"] == 2025
        }
        for case in selection:
            if case["period"] != label:
                continue
            k = case["cik"]
            acc = case["interim"] or case["report"]
            entry = files[acc]
            assert entry["cik"] == k
            url = f"{doc.SEC}{int(k)}/{acc.replace('-', '')}/{entry['document']}"
            data = doc.content(url, "--collect" in sys.argv)
            assert len(data) > 100
            path = doc.CACHE / (acc.replace("-", "") + "_" + entry["document"] + ".txt")
            text = path.read_text().replace(",", "")
            for field in ("prior_sales", "sales", "income"):
                assert (
                    int(case[field]) % 1000 == 0
                    and str(abs(int(case[field])) // 1000) in text
                ), (field, case)
            examples.append(
                {
                    "period": label,
                    "cik": k,
                    "name": case["name"],
                    "accession": acc,
                    "filed": entry["filed"],
                    "url": url,
                }
            )
            print(label, k, flush=True)
    save("worked.csv", examples)
    # One selected acquisition flag from the submissions archive.
    (event,) = [
        r for r in read(BASE / "events.csv") if r["accession"] == "0001193125-25-277876"
    ]
    assert event["cik"] == "0000029002" and "2.01" in event["items"].split(",")
    path = "000119312525277876/diod-20251106.htm"
    doc.content(doc.SEC + "29002/" + path, "--collect" in sys.argv)
    text = (doc.CACHE / (path.replace("/", "_") + ".txt")).read_text()
    assert "Item 2.02" in text and "Item 2.01" not in text


if __name__ == "__main__":
    main()
