"""Read-only SEC follow-up of the eight original panels on 13 December, after cycle 9."""

import csv, json, os, gzip, time, sys
from datetime import datetime, UTC
from pathlib import Path
from hashlib import sha256
import httpx

BASE = Path(__file__).resolve().parent
ARCH = BASE.parents[2] / ".runtime/f011-cycle10/check"
sys.path.insert(0, str(BASE.parent / "cycle-9"))
from submissions9 import issuer_list, rows, address


def check(refresh):
    ARCH.mkdir(parents=True, exist_ok=True)
    registry = {r["cik"]: r for r in rows(BASE.parent / "cycle-9/sec.csv")}
    calls = rows(BASE.parent / "cycle-9/status.csv")
    assert (
        len(calls) == 271
        and set(registry) == set(issuer_list())
        and len(registry) == 149
    )
    output = []
    with httpx.Client(
        timeout=40,
        headers={
            "User-Agent": os.getenv(
                "SEC_USER_AGENT", "Accounts Manager public financial research"
            )
        },
    ) as client:
        for k, ref in sorted(registry.items()):
            path = ARCH / (k + ".gz")
            stamp = path.with_suffix(".utc")
            url = address(k)
            if refresh and not path.exists():
                assert datetime.now(UTC).date().isoformat() == "2026-12-13"
                for delay in (0.36, 3, 12):
                    time.sleep(delay)
                    try:
                        res = client.get(url)
                        res.raise_for_status()
                        assert str(res.json()["cik"]).zfill(10) == k
                        break
                    except httpx.HTTPError:
                        if delay == 12:
                            raise
                with path.open("xb") as f:
                    f.write(gzip.compress(res.content, mtime=0))
                stamp.write_text(datetime.now(UTC).isoformat())
            raw = gzip.decompress(path.read_bytes())
            data = json.loads(raw)
            assert str(data["cik"]).zfill(10) == k
            filings = data["filings"]["recent"]
            last = max(
                zip(
                    filings["filingDate"],
                    filings["acceptanceDateTime"],
                    filings["accessionNumber"],
                    strict=True,
                )
            )
            digest = sha256(raw).hexdigest()
            assert last[0] < "2026-12-12" and last[1] < "2026-12-12T18:29:09", (k, last)
            assert last[2] == ref["latest_accession"]
            output.append(
                dict(
                    cik=k,
                    url=url,
                    retrieved_utc=stamp.read_text(),
                    sha256=digest,
                    same_digest=int(digest == ref["sha256"]),
                    latest_filed=last[0],
                    latest_accepted=last[1],
                    accession=last[2],
                )
            )
    out = BASE / "checkpoint.csv"
    if out.exists():
        assert rows(out) == [{k: str(v) for k, v in r.items()} for r in output]
    else:
        with out.open("x") as f:
            w = csv.DictWriter(f, list(output[0]))
            w.writeheader()
            w.writerows(output)
    print(
        len(output),
        "issuer histories",
        sum(x["same_digest"] for x in output),
        "identical",
        len(calls),
        "calls pending",
    )


if __name__ == "__main__":
    check(sys.argv[1:] == ["--refresh"])
