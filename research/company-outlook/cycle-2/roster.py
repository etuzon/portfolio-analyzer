"""Annual filing rosters use historical accession metadata, never a current ticker list."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import hashlib
import os
import time

import httpx
from collect import CACHE, FACTS, HERE, fetch, index

YEARS = [*range(2012, 2022), *range(2023, 2027)]
EXCLUDED = set((HERE / 'excluded-ciks.txt').read_text().splitlines())


def filers(year):
    for row in index(year):
        cik = row['cik'].zfill(10)
        if (row['form'] == '10-K' and row['fp'] == 'FY' and row['countryba'] == 'US'
                and row['period'] == f'{year-1}1231' and row['nciks'] == '1'
                and row['afs'] in {'1-LAF','2-ACC'} and len(row['sic']) == 4
                and row['sic'].isdigit() and row['sic'][0] not in '69'
                and row['filed'] <= f'{year}0331' and cik not in EXCLUDED):
            yield dict(cik=cik, sic=row['sic'], name=row['name'], filed=row['filed'],
                       accession=row['adsh'], end=row['period'])


def panel():
    counts = Counter(r['sic'] for r in filers(2012))
    industries = sorted(counts, key=lambda k: (-counts[k], k))[:50]
    for year in YEARS:
        groups = defaultdict(dict)
        for row in sorted(filers(year), key=lambda r: (r['filed'], r['accession'])):
            if row['sic'] in industries:
                groups[row['sic']].setdefault(row['cik'], row)
        for sic, members in sorted(groups.items()):
            order = sorted(members, key=lambda k: hashlib.sha256(k.encode()).digest())
            for cik in order[:24]:
                yield dict(year=year, **members[cik])


def download(ciks):
    # One global clock. Fewer than five new requests/second, including retries.
    lock = Lock()
    last = 0.
    def load(cik):
        nonlocal last
        if (CACHE / (cik + '.gz')).exists():
            return True
        for delay in (0, 6, 20):
            time.sleep(delay)
            with lock:
                time.sleep(max(0., last + .23 - time.monotonic()))
                last = time.monotonic()
            try:
                fetch(client, cik, FACTS.format(cik))
                return True
            except httpx.HTTPStatusError as exc:
                code = exc.response.status_code
                if code == 404:
                    break
                if code in (403, 429):
                    with lock:
                        last = time.monotonic() + 12.
            except (httpx.HTTPError, ValueError) as exc:
                code = type(exc).__name__
        print('unavailable', cik, code, flush=True)
        return False
    with httpx.Client(headers={'User-Agent':os.environ.get('SEC_USER_AGENT','Accounts Manager public financial research')}, timeout=40) as client:
        with ThreadPoolExecutor(max_workers=5) as pool:
            done = 0
            for i, ok in enumerate(pool.map(load, ciks), 1):
                done += ok
                if i % 50 == 0 or i == len(ciks):
                    print(i, done, len(ciks), flush=True)


if __name__ == '__main__':
    members = list(panel())
    keys = list(dict.fromkeys(r['cik'] for r in members))
    print(len(members), len(keys), flush=True)
    download(keys)
