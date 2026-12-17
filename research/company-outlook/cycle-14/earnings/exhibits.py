import re, acquire
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
from html import unescape


def links(raw):
    return list(
        dict.fromkeys(
            unescape(x).split("/")[-1]
            for x in re.findall(
                r'href\s*=\s*["\x27]([^"\x27]+\.html?)', raw.decode("latin-1"), re.I
            )
            if not x.startswith("#")
        )
    )


def fetch(row):
    sym, y, d, t, e, url = row
    name = sym + str(y)
    acc = url.split("/")[-2]
    try:
        src = acquire.get(name + "-8k", url)
        alt = links(src)
        if len(alt) != 1:
            dash = acc[:10] + "-" + acc[10:12] + "-" + acc[12:]
            ref = acquire.get(name + "-index", urljoin(url, dash + "-index.html"))
            rows = re.findall(r"<tr.*?</tr>", ref.decode("latin-1"), re.S | re.I)
            alt = [
                links(tr.encode("latin-1"))[0]
                for tr in rows
                if re.search(r"EX-99|EXHIBIT 99", tr, re.I)
                and links(tr.encode("latin-1"))
            ]
        if not alt:
            return print(name, "NO EXHIBITS", flush=True)
        for i, h in enumerate(alt[:2]):
            display = urljoin(url, h)
            assert display.startswith(url.rsplit("/", 1)[0] + "/")
            raw = acquire.get(name + "-ex" + str(i), display)
            print(name, h, len(raw), flush=True)
    except Exception as exc:
        print(name, type(exc), str(exc)[:350], flush=True)


if __name__ == "__main__":
    jobs = list(acquire.releases())
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(fetch, sorted(jobs, key=lambda r: -r[1])))
