import concurrent.futures
import csv
import os
import threading

import httpx

import documents11 as docs

if __name__ == "__main__":
    calls = [
        dict(year=2026, cik=d["cik"], acc=d["annual"], url=d["annual_url"])
        for d in docs.read("../cycle-10/recruit/extension/attempts.csv")
        if d["reason"] == "unpaired"
    ]
    assert len(calls) == 478
    docs.lock = threading.Lock()
    with (
        httpx.Client(
            headers={
                "User-Agent": os.environ.get(
                    "SEC_USER_AGENT", "Accounts Manager public financial research"
                )
            },
            timeout=35,
        ) as client,
        concurrent.futures.ThreadPoolExecutor(6) as pool,
    ):
        docs.client = client
        with open("extra.csv", "w") as f:
            w = csv.DictWriter(
                f, ["year", "cik", "acc", "url", "time", "sha256", "status"]
            )
            w.writeheader()
            for i, r in enumerate(pool.map(docs.fetch, calls)):
                w.writerow(r)
                f.flush()
                if i % 100 == 0:
                    print(i, flush=True)
