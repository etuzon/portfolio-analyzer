"""Assemble a self-contained bilingual file from the local Cycle 20 study."""
from pathlib import Path
import csv
import json

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
TABLES = ('ledger', 'summary', 'pairs', 'sectors', 'quality', 'growth', 'returns', 'year', 'mechanisms', 'slices', 'common', 'secondary')
STORIES = ('finance', 'investors', 'research')


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))
    if not rows or len(set(rows[0])) != len(rows[0]) or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError(f'Invalid header / record in {path.name}')
    return rows


def snapshot():
    data = {'tables': {name: read(BASE / (name + '.csv')) for name in TABLES}}
    data['cards'] = {}
    for name in STORIES:
        sub = BASE if name == 'research' else BASE / name
        data['cards'][name] = json.loads((sub / 'cards.json').read_text(encoding='utf-8'))
    data['findings'] = json.loads((BASE / 'findings.json').read_text(encoding='utf-8'))
    return data


def render(data):
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    shell = """<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Company Outlook · Cycle 20</title>
<style>__CSS__</style>
</head>
<body>
<a id="skip" class="skip" href="#main">Skip to research</a>
<header></header>
<main id="main" tabindex="-1"><noscript>Enable JavaScript to read this report. <span lang="he" dir="rtl">יש להפעיל JavaScript כדי לקרוא את הדוח.</span></noscript></main>
<footer></footer>
<script type="application/json" id="data">__DATA__</script>
<script>__JS__</script>
</body>
</html>
"""
    return (shell.replace('__CSS__', (HERE / 'style.css').read_text(encoding='utf-8'))
            .replace('__JS__', (HERE / 'report.js').read_text(encoding='utf-8'))
            .replace('__DATA__', payload))


def build():
    data = snapshot()
    tmp = HERE / '.index.tmp'
    tmp.write_text(render(data), encoding='utf-8')
    tmp.replace(HERE / 'index.html')
    print('Report built', {k: len(v) - 1 for k, v in data['tables'].items()},
          {k: len(v) for k, v in data['cards'].items()})


if __name__ == '__main__':
    build()
