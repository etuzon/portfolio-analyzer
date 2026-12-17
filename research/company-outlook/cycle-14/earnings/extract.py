import gzip, re, html
from acquire import CACHE


def clean(row):
    return " ".join(
        html.unescape(re.sub(r"<[^>]+>", "", row))
        .replace("\u200b", "")
        .replace("\u00ad", "")
        .replace("\ufeff", "")
        .split()
    )


def tables(f):
    src = gzip.decompress(f.read_bytes()).decode("utf-8", "replace")
    for tb in re.findall(r"<table\b.*?</table>", src, re.S | re.I):
        rows = []
        for tr in re.findall(r"<tr\b.*?</tr>", tb, re.S | re.I):
            cells = [
                clean(td) for td in re.findall(r"<t[dh]\b.*?</t[dh]>", tr, re.S | re.I)
            ]
            nonempty = [x for x in cells if x and x != "$"]
            if nonempty:
                row = (
                    " | ".join(nonempty)
                    .replace(" | )", ")")
                    .replace(" | %", "%")
                    .replace("( | ", "(")
                )
                rows.append(row)
        if rows:
            yield rows


def display(f):
    lines = []
    for i, rows in enumerate(tables(f)):
        lines.append(f"*** {f.stem} {i}")
        lines += rows
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    for f in sorted(CACHE.glob("*-ex?.gz")):
        dst = f.with_suffix(".txt")
        if not dst.exists():
            dst.write_text(display(f))
