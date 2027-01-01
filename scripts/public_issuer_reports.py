"""Collect a fixed set of historical issuer releases. No dashboard or forecast inputs."""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date, datetime, timezone
from hashlib import sha256
import html
from pathlib import Path
import re
import subprocess
import tempfile
import time

import httpx


# Calendar quarters March 2025 through September 2026. Only these dated releases.
DATES = {
    "AAPL": ("20250501", "20250731", "20251030", "20260129", "20260430", "20260730", "20261102"),
    "MSFT": ("20250430", "20250730", "20251029", "20260128", "20260429", "20260729", "20261028"),
    "META": ("20250430", "20250730", "20251029", "20260128", "20260429", "20260729", "20261021"),
}
APPLE_ENDS = ("20240330", "20240629", "20240928", "20241228",
              "20250329", "20250628", "20250927", "20251227",
              "20260328", "20260627", "20260926")
ORDINAL = ("First", "Second", "Third", "Fourth")
MONTHS = ("", "March", "June", "September", "December")
ROOT = Path(__file__).resolve().parents[1] / ".runtime" / "public-issuer-reports"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def period(issuer, i):
    year, quarter = 2025 + i // 4, i % 4 + 1
    if issuer == "AAPL":
        return date.fromisoformat(APPLE_ENDS[i + 4])
    return date(year, quarter * 3, (31, 30, 30, 31)[quarter - 1])


def release(issuer, i):
    published = date.fromisoformat(DATES[issuer][i])
    end = period(issuer, i)
    offset = {"MSFT": 2, "AAPL": 1, "META": 0}[issuer]
    rollover, q = divmod(end.month // 3 - 1 + offset, 4)
    fy = end.year + rollover
    if issuer == "AAPL":
        url = f"https://www.apple.com/newsroom/{published:%Y/%m}/apple-reports-{ORDINAL[q].lower()}-quarter-results/"
    elif issuer == "MSFT":
        url = f"https://www.microsoft.com/en-us/Investor/earnings/FY-{fy}-Q{q+1}/press-release-webcast"
    else:
        full = "-and-Full-Year" if q == 3 else ""
        url = (f"https://investor.atmeta.com/investor-news/press-release-details/{published.year}/"
               f"Meta-Reports-{ORDINAL[q]}-Quarter{full}-{fy}-Results/")
    return published, fy, q + 1, url


def clean(text):
    return " ".join(text.replace("\u200b", "").split())


def plain(text):
    return clean(html.unescape(re.sub(r"<[^>]*>", " ", text)))


def extract(issuer, i, document):
    """Read the current and preceding three-month columns only. Reject layout drift."""
    published, _, q, _ = release(issuer, i)
    end, prior = period(issuer, i), period(issuer, i - 4)
    span = ("", "Six", "Nine", "Twelve")[q-1]
    count = 4 if span else 2
    years = " ".join([str(end.year), str(prior.year)] * (count // 2))
    day = f"{MONTHS[end.month // 3]} {end.day},"
    heading = f"Three Months Ended {day}"
    if issuer == "AAPL":
        text = subprocess.run(["pdftotext", "-layout", "-l", "1", "-", "-"], input=document,
                              capture_output=True, timeout=15, check=True).stdout.decode()
        heading = "Three Months Ended" + (f" {span} Months Ended" if span else "")
        heading += (f" {day} {MONTHS[prior.month // 3]} {prior.day}," * (count // 2))
        title = ("Apple Inc. CONDENSED CONSOLIDATED STATEMENTS OF OPERATIONS (Unaudited) "
                 "(In millions, except number of shares, which are reflected in thousands, and per-share amounts)")
        require(clean(text).startswith(f"{title} {heading} {years} Net sales:"), "unexpected Apple header")
        lines = re.sub(r"\(1\)\s*\n", "(1) ", text).splitlines()
        rows = [clean(line).replace("$ ", "").split() for line in lines]
        labels = ("Total net sales (1)", "Operating income", "Net income")
    else:
        text = document.decode()
        meta = issuer == "META"
        title = ("META PLATFORMS, INC. CONDENSED CONSOLIDATED STATEMENTS OF INCOME"
                 if meta else "MICROSOFT CORPORATION INCOME STATEMENTS")
        title += " (In millions, except per share amounts) (Unaudited)"
        if span:
            heading += f" {span} Months Ended {day}"
        month = {1: "January", 4: "April", 7: "July", 10: "October"}[published.month]
        stamp = f"{month} {published.day}, {published.year}"
        if meta:
            require(f'news-date-text">{stamp}</span>' in text, "unexpected Meta publication date")
        else:
            require(f"REDMOND, Wash. — {stamp} —" in plain(text), "unexpected Microsoft publication date")
        candidates = []
        for table in re.finditer(r"<table\b.*?</table>", text, re.I | re.S):
            context = plain(text[max(0, table.start()-1500):table.end()])
            if f"{title} {heading} {years} Revenue" in context:
                candidates.append(table[0])
        require(len(candidates) == 1, "missing or ambiguous income statement")
        rows = []
        for tr in re.findall(r"<tr\b.*?</tr>", candidates[0], re.I | re.S):
            cells = [plain(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", tr, re.I | re.S)]
            if cells:
                rows.append([cells[0]] + [v.removeprefix("$").strip() for v in cells[1:] if v])
        labels = ("Revenue", "Income from operations", "Net income") if meta else (
            "Total revenue", "Operating income", "Net income")
    pairs = []
    for label in labels:
        prefix = label.split() if issuer == "AAPL" else [label]
        matches = [row[len(prefix):] for row in rows if row[:len(prefix)] == prefix]
        require(len(matches) == 1 and len(matches[0]) == count, f"ambiguous or incomplete {label}")
        values = matches[0]
        require(all(re.fullmatch(r"[1-9]\d{0,2}(?:,\d{3})+", v) for v in values),
                f"unexpected amount format for {label}")
        pairs.append([int(v.replace(",", "")) for v in values[:2]])
    return tuple(zip(*pairs))


def download(client, url, path):
    time.sleep(0.5)
    with client.stream("GET", url) as response:
        require(response.status_code == 200, f"issuer HTTP status {response.status_code}")
        with path.open("xb") as out:
            for part in response.iter_bytes(65536):
                require(out.tell() + len(part) <= 10_000_000, "issuer document too large")
                out.write(part)
    return path.read_bytes()


def collect(issuer, folder):
    rows = []
    originals = {}
    with httpx.Client(headers={"User-Agent": "Accounts Manager public financial research"},
                      timeout=30, follow_redirects=False) as client:
        for i in range(len(DATES[issuer])):
            published, fy, q, url = release(issuer, i)
            end = period(issuer, i)
            stem = folder / f"{issuer}-{end.isoformat()}"
            page = download(client, url, stem.with_suffix(".html"))
            source, document = url, page
            if issuer == "AAPL":
                require(f'"datePublished": "{published.isoformat()}Z"' in page.decode(), "Apple release date")
                dash = "-" if published < date(2026, 4, 1) else ""
                link = f"/newsroom/pdfs/fy{fy}{dash}q{q}/FY{fy%100}_Q{q}_Consolidated_Financial_Statements.pdf"
                require(f'href="{link}"' in page.decode(), "Apple statement link")
                source = "https://www.apple.com" + link
                document = download(client, source, stem.with_suffix(".pdf"))
            retrieved = datetime.now(timezone.utc)
            current, comparative = extract(issuer, i, document)
            if i >= 4:
                require(originals[i-4] == comparative, "prior quarter differs from earlier release")
            originals[i] = current
            rows.append(dict(issuer=issuer, fiscal_period=f"FY{fy} Q{q}", quarter_end=end.strftime("%d/%m/%Y"),
                             released=published.strftime("%d/%m/%Y"), revenue_usd_m=current[0],
                             operating_income_usd_m=current[1], net_income_usd_m=current[2],
                             release_url=url, statement_url=source,
                             retrieved_utc=retrieved.strftime("%d/%m/%Y %H:%M:%S"),
                             statement_sha256=sha256(document).hexdigest(), release_sha256=sha256(page).hexdigest()))
    return rows


def run():
    ROOT.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=ROOT, prefix="snapshot-"))
    print(folder, flush=True)
    # One serial, paced stream per issuer, with no shared file names or mutable state.
    with ThreadPoolExecutor(max_workers=len(DATES)) as pool:
        jobs = [pool.submit(collect, issuer, folder) for issuer in DATES]
        rows = [row for job in jobs for row in job.result()]
    path = folder / "quarterly.csv"
    with path.with_suffix(".tmp").open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    path.with_suffix(".tmp").rename(path)
    print(f"{len(rows)} public historical quarters. No validation credit.")


if __name__ == "__main__":
    run()
