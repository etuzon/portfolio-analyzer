"""Collect public SEC roster metadata and company facts, separate from any app state."""
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import time
import zlib

import httpx

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[2] / '.runtime/f011-cycle2'
CACHE.mkdir(parents=True, exist_ok=True)
ARCHIVE = 'https://www.sec.gov/files/dera/data/financial-statement-data-sets/{}q1.zip'
FACTS = 'https://data.sec.gov/api/xbrl/companyfacts/CIK{}.json'


def sub_file(chunks):
    """The first ZIP member is sub.txt. Stream only that member (including CRC check)."""
    header = b''
    stream = zlib.decompressobj(-15)
    data = bytearray()
    for block in chunks:
        if not header:
            header = block
            magic, _, flag, method, _, _, crc, _, _, n, m = struct.unpack_from('<4s5H3I2H', block)
            assert magic == b'PK\x03\x04' and block[30:30+n] == b'sub.txt' and method == 8
            block = block[30+n+m:]
        data.extend(stream.decompress(block))
        if stream.eof:
            if flag & 8:
                tail = stream.unused_data + (next(chunks, b'') if len(stream.unused_data) < 8 else b'')
                crc = struct.unpack_from('<I', tail, 4 if tail[:4] == b'PK\x07\x08' else 0)[0]
            assert crc == zlib.crc32(data)
            return bytes(data)
    raise ValueError('short archive')


def fetch(client, key, url, roster=False):
    path = CACHE / (key + '.gz')
    if path.exists():
        return gzip.decompress(path.read_bytes())
    time.sleep(.37)
    with client.stream('GET', url) as response:
        response.raise_for_status()
        raw = sub_file(response.iter_bytes(65536)) if roster else response.read()
    if not roster and int(json.loads(raw)['cik']) != int(key):
        raise ValueError('identity mismatch')
    path.write_bytes(gzip.compress(raw, compresslevel=2, mtime=0))
    with (CACHE / 'observations.csv').open('a') as file:
        csv.writer(file).writerow([key, datetime.now(timezone.utc).isoformat(), url, hashlib.sha256(raw).hexdigest()])
    return raw


def index(year):
    raw = gzip.decompress((CACHE / f'{year}q1.gz').read_bytes())
    return csv.DictReader(io.StringIO(raw.decode('utf-8')), delimiter='\t', quoting=csv.QUOTE_NONE)


if __name__ == '__main__':
    with httpx.Client(headers={'User-Agent':os.environ.get('SEC_USER_AGENT','Accounts Manager public financial research')}, timeout=45) as client:
        for year in range(2012, 2027):
            try:
                raw = fetch(client, f'{year}q1', ARCHIVE.format(year), roster=True)
                print(year, len(raw), flush=True)
            except (httpx.HTTPError, ValueError, AssertionError) as exc:
                print(year, type(exc).__name__, str(exc)[:100], flush=True)
                time.sleep(2)
