"""Inspect first-party 10-K customer statements and full 10-Q income statements."""

import re, html, gzip
from archive import CACHE


def plain(s):
    return " ".join(
        html.unescape(re.sub(r"<[^>]*>", "", s)).replace("\u200b", "").split()
    )


def rows(doc):
    for tr in re.findall(r"<tr\b.*?</tr>", doc, re.S | re.I):
        cells = [plain(c) for c in re.findall(r"<t[dh]\b.*?</t[dh]>", tr, re.S | re.I)]
        vals = [x for x in cells if x and x != "$"]
        if vals:
            yield " | ".join(vals)


def paragraphs(doc):
    return [
        plain(z) for z in re.findall(r"<(?:div|p)\b.*?</(?:div|p)>", doc, re.S | re.I)
    ]


if __name__ == "__main__":
    import sys

    for f in sorted(CACHE.glob("*.gz")):
        if f.stem.startswith("CIK") or (
            len(sys.argv) > 1 and not any(a in f.stem for a in sys.argv[1:])
        ):
            continue
        raw = gzip.decompress(f.read_bytes()).decode("utf-8", "replace")
        if f.stem.endswith("FY"):
            candidates = [
                z[:350]
                for z in paragraphs(raw)
                if re.search(r"\bGM\b", z)
                and "%" in z
                and ("sales" in z.lower() or "revenues" in z.lower())
            ]
            print(f.stem, candidates[:2])
        else:
            data = list(rows(raw))
            matches = [
                (i, z[:132])
                for i, z in enumerate(data)
                if re.match(
                    r"^(?:net sales|automotive|total net sales|GM Financial)\b", z, re.I
                )
            ]
            print(f.stem, matches[:5])
