"""Validate the eight research references in the report using original URL receipts."""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import httpx

from checkpoint12 import D, read, sha


def obtain():
    refs = json.loads((D / "content.json").read_text())["sources"]
    if sys.argv[1:] != ["--recheck"]:
        rows = read(D / "link_checks.csv")
        assert [r["url"] for r in rows] == [r["url"] for r in refs]
        assert all(
            r["status"] == "200" and len(r["sha256"]) == 64 and int(r["bytes"]) > 0 for r in rows
        )
        print(len(rows), "research reference receipts, offline")
        return

    def check(item):
        url = item["url"]
        assert url.startswith("https://")
        try:
            with httpx.Client(
                timeout=25,
                follow_redirects=True,
                headers={
                    "User-Agent": os.getenv(
                        "SEC_USER_AGENT", "Accounts Manager public financial research"
                    )
                },
            ) as cli:
                r = cli.get(url)
                import html
                import re

                m = (
                    re.search(r"<title[^>]*>(.*?)</title>", r.text, flags=re.I | re.S)
                    if "html" in r.headers.get("content-type", "")
                    else None
                )
                title = " ".join(html.unescape(m[1]).split()) if m else ""
                return dict(
                    url=url,
                    received=str(r.url),
                    status=r.status_code,
                    bytes=len(r.content),
                    sha256=sha(r.content),
                    title=title,
                    utc=datetime.now(UTC).isoformat(),
                )
        except httpx.HTTPError as e:
            return dict(
                url=url,
                received="",
                status=type(e).__name__,
                bytes="",
                sha256="",
                title="",
                utc=datetime.now(UTC).isoformat(),
            )

    with ThreadPoolExecutor(2) as pool:
        info = list(pool.map(check, refs))
    for r in info:
        print(r["status"], r["url"], r["title"][:130])
    assert all(r["status"] == 200 for r in info)


if __name__ == "__main__":
    obtain()
