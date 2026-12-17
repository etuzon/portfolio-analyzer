"""Check public taxonomy definitions only when explicitly requested. No issuer data."""

import re
import sys
from datetime import UTC, datetime
from hashlib import sha256
from urllib.request import urlopen
from archive import MAT, INTEREST, O, HERE, save, records, check


def review():
    path = HERE / "definitions.csv"
    prior = {a["url"]: a for a in records(path)} if path.exists() else {}
    out = []
    for year in (2025, 2026):
        url = f"https://xbrl.fasb.org/us-gaap/{year}/elts/us-gaap-doc-{year}.xml"
        with urlopen(url, timeout=30) as r:
            raw = r.read()
        utc = prior[url]["utc"] if url in prior else datetime.now(UTC).isoformat()
        for tag in (MAT, INTEREST, O):
            match = re.search(r"<link:label [^>]*xlink:label='lab_" + tag + r"'[^>]*>([^<]+)</link:label>", raw.decode())
            check(match, (tag, year))
            text = match.group(1)
            print(year, tag, text)
            if tag == MAT:
                check("rolling" in text.lower(), year)
            out.append(dict(year=year, concept=tag, doc_sha256=sha256(raw).hexdigest(),
                            definition_sha256=sha256(text.encode()).hexdigest(), url=url, utc=utc))
    save("definitions.csv", out)


if __name__ == "__main__" and sys.argv[1:] == ["--public-taxonomy"]:
    review()
