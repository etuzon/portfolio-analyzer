"""Build the self-contained bilingual report with the standard library."""
import csv
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HORIZONS = ('future', 'q1', 'current', 'long')


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def read_json(name):
    return json.loads((ROOT / f'{name}.json').read_text(encoding='utf-8'))


def check_url(url):
    parsed = urlsplit(url)
    assert parsed.scheme == 'https' and parsed.hostname and not parsed.username, url
    return url


def pair(value):
    assert isinstance(value, list) and len(value) == 2 and all(
        isinstance(v, str) and v.strip() for v in value), value


def binary(value):
    if value == '':
        return None
    assert value in ('0', '1'), value
    return int(value)


def numeric(value):
    if value == '':
        return None
    return float(value) if not value.isdigit() else int(value)


def read_israel():
    refs = {}
    for item in read_csv(ROOT / 'finance/sources.csv'):
        refs[item['id']] = dict(issuer=item['issuer'], url=check_url(item['original']),
                                 date=date.fromisoformat(item['public'][:10]).strftime('%d/%m/%Y'))
    values = {}
    for item in read_csv(ROOT / 'finance/statements.csv'):
        key = item.pop('id')
        values[key] = {f: numeric(v) for f, v in item.items()}
    stats = {}
    for item in read_csv(ROOT / 'finance/metrics.csv'):
        key = item.pop('method')
        stats[key] = {f: numeric(v) for f, v in item.items()}
    notes = []
    for item in read_csv(ROOT / 'finance/notes.csv'):
        note = {k: item[k] for k in ('issuer', 'origin', 'notes_id', 'q3_id', 'result_id')}
        note['delta_pp'] = numeric(item['delta_pp'])
        for key in ('notes_id', 'q3_id', 'result_id'):
            assert refs[note[key]]['issuer'] == note['issuer'] and note[key] in values
        for key in ('event', 'severe', *stats):
            note[key] = binary(item[key])
        notes.append(note)
    for key, m in stats.items():
        pairs = Counter((r[key], r['event']) for r in notes if r[key] is not None)
        assert [m[t] for t in ('tp', 'fn', 'fp', 'tn')] == [
            pairs[i] for i in ((1, 1), (0, 1), (1, 0), (0, 0))]
    return dict(refs=refs, values=values, stats=stats, notes=notes)


def read_held_review():
    """Display the retired Finnish challenge. No hidden sample or recalibration."""
    grades = {}
    for r in read_csv(ROOT / 'qa/grades.csv'):
        grades[r['id']] = dict(issuer=r['issuer'], sources=[], **{
            k: numeric(v) for k, v in r.items() if k not in ('id', 'scope', 'issuer')})
    for doc in ('input_sources', 'result_sources'):
        for r in read_csv(ROOT / f'qa/{doc}.csv'):
            g = grades[r['id']]
            assert g['issuer'] == r['issuer'].removesuffix(' Corporation')
            g['sources'].append(dict(period=r['period'], published=r['published'],
                                     pages=r['pages'], url=check_url(r['url'])))
    rates = {}
    for r in read_csv(ROOT / 'qa/rates.csv'):
        if r['group'] != 'common':
            continue
        rates[r['method']] = {k: numeric(v) for k, v in r.items() if k not in ('group', 'method')}
    common = [r for r in grades.values() if all(r[k] is not None for k in ('actual', *rates))]
    assert len(common) == 7 and len(rates) == 7 and len(grades) == 12
    for key, m in rates.items():
        pairs = Counter((r[key], r['actual']) for r in common)
        assert [m[t] for t in ('tp', 'fn', 'fp', 'tn')] == [
            pairs[i] for i in ((1, 1), (0, 1), (1, 0), (0, 0))]
    return dict(rates=rates, grades=list(grades.values()))


def read_outlooks():
    # Each target has its own common support. No cross-target weights or pooling.
    tables = {'growth': {}, 'other_common': {}}
    for name, sections in tables.items():
        for row in read_csv(ROOT / f'{name}.csv'):
            key = row['horizon'] + '-' + row['target']
            group = sections.setdefault(key, {})
            m = {f: numeric(row[f]) for f in ('attempts', 'n', 'tp', 'tn', 'fp', 'fn',
                 'accuracy', 'balanced', 'precision', 'recall', 'f1',
                 'delta', 'lo', 'hi', 'dlo', 'dhi', 'groups', 'years')}
            assert row['method'] not in group and m['n'] == m['tp'] + m['tn'] + m['fp'] + m['fn']
            if name == 'growth':
                for k in ('mae', 'bias', 'total'):
                    m[k] = numeric(row[k])
            group[row['method']] = m
        for key, methods in sections.items():
            assert len({(m['n'], m['tp'] + m['fn']) for m in methods.values()}) == 1
            assert len(methods) == (4 if name == 'growth' else 8 if key.endswith('_failure') else 10)
    assert len(tables['growth']) == 24 and len(tables['other_common']) == 9
    for x in read_csv(ROOT / 'outliers.csv'):
        m = tables['growth'][x['horizon'] + '-' + x['target']][x['method']]
        assert m['n'] == int(x['n']) and abs(m['mae'] - float(x['mae'])) < 1e-7
        m.update(biggest=x['biggest'], year=int(x['year']), source=check_url(x['source']),
                 result=check_url(x['result']))
        for k in ('median', 'peak', 'share_pct', 'predicted', 'actual'):
            m[k] = numeric(x[k])
    return tables


def annotate(ledger):
    index = {(r['cik'], str(r['year'])): r for r in ledger if r['horizon'] == 'future'}
    for group, count in [('backlog', 25), ('guided_cases', 9), ('transfer_cases', 12)]:
        rows = read_csv(ROOT / f'{group}.csv')
        assert len(rows) == count
        for row in rows:
            r = index[row['cik'], row['year']]
            assert r['actual'] == binary(row['actual']) and r['url'] == row['url'] and 'note' not in r
            z = r['note'] = {'group': group, 'basis': row.get('basis', row.get('status'))}
            for k in ('prior', 'total', 'prior12', 'near12', 'quarter', 'low', 'high', 'mid', 'result'):
                if k in row:
                    z[k] = numeric(row[k])
            for k in ('total_down', 'near_down', 'guide_down', 'guide'):
                if k in row:
                    z[k] = binary(row[k])
            for k in ('origin', 'release', 'exhibit'):
                if k in row:
                    z[k] = check_url(row[k])
            for k in ('filed', 'prior_filed', 'guided', 'released'):
                if k in row:
                    z[k] = date.fromisoformat(row[k]).strftime('%d/%m/%Y')


def read_data():
    methods = read_json('factors')
    keys = [m['id'] for m in methods]
    assert len(set(keys)) == len(keys)
    assert {'q3own', 'v6', 'v7', 'early', 'frequency'} <= set(keys)
    for item in methods:
        assert re.fullmatch(r'[a-zA-Z]\w*', item['id'])
        assert item['group'] in ('control', 'model', 'factor')
        for text in ('name', 'formula', 'caution'):
            pair(item[text])

    ledger, seen = [], set()
    for row in read_csv(ROOT / 'ledger.csv'):
        key = row['horizon'], row['year'], row['cik']
        assert key[0] in HORIZONS and key not in seen
        seen.add(key)
        r = {k: row[k] for k in ('horizon', 'cik', 'name', 'sector', 'reason')}
        assert r['reason'] in ('', 'sales_basis', 'op_missing', 'sales_conflict')
        r['year'] = int(row['year'])
        for k in ('url', 'outcome', 'base_url', 'prev_url', 'prior_url'):
            r[k] = check_url(row[k]) if row[k] else None
        for k in ('delta', 'prior_margin', 'margin', 'forecast_delta'):
            r[k] = numeric(row[k])
        for k in ('actual', 'severe', 'disjoint', 'fallback', 'strict', 'fresh', *keys):
            assert k not in r
            r[k] = binary(row[k])
        ledger.append(r)
    annotate(ledger)
    metrics = {}
    for row in read_csv(ROOT / 'metrics.csv'):
        h, k = row['horizon'], row['method']
        m = {f: numeric(row[f]) for f in (
            'attempts', 'issued', 'n', 'tp', 'fp', 'fn', 'tn', 'severe',
            'accuracy', 'balanced', 'precision', 'recall', 'lo', 'hi',
            'base_hits', 'base_fn', 'base_fp', 'base_severe', 'delta', 'dlo', 'dhi', 'won', 'lost',
            'miss_lo', 'miss_hi', 'fp_lo', 'fp_hi', 'f1', 'bound_lo', 'bound_hi', 'groups', 'years')}
        assert h in HORIZONS and k in keys and k not in metrics.setdefault(h, {})
        metrics[h][k] = m
        cases = [c for c in ledger if c['horizon'] == h]
        usable = [c for c in cases if None not in (c[k], c['q3own'], c['actual'])]
        assert m['attempts'] == len(cases)
        assert m['issued'] == sum(c[k] is not None for c in cases)
        assert m['n'] == len(usable)
        pairs = Counter((c[k], c['actual']) for c in usable)
        assert [m[t] for t in ('tp', 'fn', 'fp', 'tn')] == [
            pairs[i] for i in ((1, 1), (0, 1), (1, 0), (0, 0))], (h, k)
        assert m['severe'] == sum(c[k] == 0 and c['severe'] == 1 for c in usable)
        if usable:
            assert m['base_hits'] == sum(c['q3own'] == c['actual'] for c in usable)
            assert m['tp'] + m['tn'] - m['base_hits'] == m['won'] - m['lost']
            assert abs(m['delta'] - 100 * (m['won'] - m['lost']) / m['n']) < .006
    assert all(set(metrics[h]) == set(keys) for h in HORIZONS)
    common = {}
    core = [m['id'] for m in methods if m['group'] != 'factor']
    for row in read_csv(ROOT / 'common.csv'):
        h, k = row['horizon'], row['method']
        m = {f: numeric(row[f]) for f in metrics[h][k]}
        common.setdefault(h, {})[k] = m
        usable = [r for r in ledger if r['horizon'] == h and r['actual'] is not None
                  and all(r[x] is not None for x in core)]
        assert len(usable) == m['n']
        pairs = Counter((c[k], c['actual']) for c in usable)
        assert [m[t] for t in ('tp', 'fn', 'fp', 'tn')] == [
            pairs[i] for i in ((1, 1), (0, 1), (1, 0), (0, 0))]
    assert all(set(common[h]) == set(core) for h in HORIZONS)
    training = [{f: v if f == 'horizon' else numeric(v) for f, v in r.items()}
                for r in read_csv(ROOT / 'training.csv')]
    assert len(training) == 8
    peer = {}
    for row in read_csv(ROOT.parent / 'cycle-16/metrics.csv'):
        if row['h'] in HORIZONS and row['method'] in {'v6', 'v7', 'q3', 'nine', 'persistence'}:
            peer.setdefault(row['h'], {})[row['method']] = [int(row['hits']), int(row['n'])]
    assert all(len(peer[h]) == 5 for h in HORIZONS)
    cases, extra = read_json('finance/cases'), read_json('supplement')
    for c in cases:
        for k in ('title', 'before', 'after', 'action'):
            pair(c[k])
        if c.get('context'):
            pair(c['context'])
    for item in extra:
        assert item['page'] in ('results', 'factors', 'studies', 'outlooks', 'validation')
        pair(item['title'])
        pair(item['text'])
        if item.get('note'):
            pair(item['note'])
        if item.get('columns'):
            for c in item['columns']:
                pair(c)
            for row in item['rows']:
                assert len(row) == len(item['columns'])
                for cell in row:
                    if isinstance(cell, list):
                        pair(cell)
    for item in cases + extra:
        for src in item.get('sources', []):
            check_url(src['url'])
            pair(src['label'])
    return dict(methods=methods, ledger=ledger, metrics=metrics, common=common,
                israel=read_israel(), training=training, helsinki=read_held_review(), **read_outlooks(),
                peer=peer, cases=cases, extra=extra)


def generate(d):
    base = (HERE / 'base.html').read_text(encoding='utf-8')
    style = (HERE / 'style.css').read_text(encoding='utf-8')
    code = '\n'.join((HERE / f'{module}.js').read_text(encoding='utf-8')
                     for module in ('common', 'results', 'factors', 'companies', 'research', 'israel',
                                    'helsinki', 'outlooks', 'navigation'))
    payload = json.dumps(d, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    assert '</script' not in code.lower()
    return base.replace('/*STYLE*/', style).replace('/*CODE*/', code).replace('/*DATA*/', payload.replace('<', r'\u003c'))


if __name__ == '__main__':
    document = generate(read_data()).encode('utf-8')
    (HERE / 'index.html').write_bytes(document)
    print(f'{len(document):,} bytes')
