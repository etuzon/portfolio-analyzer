"""Save the 10-Q/10-K sources and Regulation FD updates identified by the filing index."""

import re
import sys
from pathlib import Path

from sources import ROOT, raw, read, save


def inventory(cache):
    files = []
    for r in read(ROOT / "inputs/periodic.csv") + read(ROOT / "inputs/updates.csv"):
        accession, url = r["accession"], r["cover"]
        source, receipt = raw(cache, accession, url)
        common = dict(symbol=r["symbol"], filed=r["filed"], accession=accession)
        print(accession, r["form"], len(source), flush=True)
        files.append(dict(**common, doc=r["form"], **receipt))
        if r["form"] == "8-K":
            links = re.findall(r'''href=["'](?:[^"']*/)?([\w.-]+\.html?)["']''', source.decode(), re.I)
            for link in dict.fromkeys(links):
                if link == url.rsplit("/", 1)[-1]:
                    continue
                _, receipt = raw(cache, accession + "-" + link, url.rsplit("/", 1)[0] + "/" + link)
                files.append(dict(**common, doc="exhibit", **receipt))
    return files


if __name__ == "__main__":
    files = inventory(Path(sys.argv[1]))
    output = ROOT / "inputs/originals.csv"
    if sys.argv[2:] == ["--collect"] and not output.exists() and not (ROOT / "predictions.sha256").exists():
        save(output, files)
    assert files == read(output)
    print(len(files), "original documents verified")
