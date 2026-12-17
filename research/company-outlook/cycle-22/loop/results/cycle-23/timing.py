"""Reproduce the separate historical timing diagnostic from two exposed US exports."""
import csv
from datetime import date
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
for line in (HERE / 'inputs.sha256').read_text().splitlines():
    digest, path = line.split('  ')
    assert sha256((HERE / path).read_bytes()).hexdigest() == digest


def read(path, n):
    with (HERE / '../../../' / path).open(newline='', encoding='utf-8-sig') as f:
        data = {(r['id'], r['year']): r for r in csv.DictReader(f)}
    assert len(data) == n
    return data


def save(name, data):
    with (HERE / name).open('w', newline='') as out:
        writer = csv.DictWriter(out, list(data[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(data)


def rounded(x):
    return round(float(x), 6) if x is not None else ''


def summarize(rows, field, func=mean):
    values = [F(str(r[field])) for r in rows if r[field] != '']
    return rounded(func(values)) if values else ''


def bridge(r):
    y, old, cur = ([F(r[p + k]) for k in ('sales','op')]
                   for p in ('fy_', 'nine_prior_', 'nine_'))
    R, O = F(r['base_sales']), F(r['base_op'])
    assert R == F(r['prev_sales']) and O == F(r['prev_op'])
    a, b = y[0]-old[0], y[1]-old[1]
    c, d = R-cur[0], O-cur[1]
    assert min(a, c, cur[0], R) > 0
    trail, base, final = (b+cur[1])/(a+cur[0]), O/R, F(r['op'])/F(r['sales'])
    scale = (c-a)*(b/a-trail)/R
    margin = c*(d/c-b/a)/R
    assert scale + margin == base-trail
    assert int(r['base_fall']) == (200*(base-trail) < -1)
    assert int(r['deeper_than_trailing']) == (200*(final-trail) < -1)
    delta = (date.fromisoformat(r['base_date']) - date.fromisoformat(r['decision'])).days
    assert delta > 0
    values = dict(trailing=trail, comparison=base, target=final, q4_old=b/a,
                  q4_new=d/c, scale_pp=scale, margin_pp=margin,
                  shift_pp=base-trail, graded_pp=final-base)
    return {k: rounded(v*100) for k,v in values.items()} | dict(
        first_annual_lag_days=delta, negative_margin_component=int(margin < 0),
        negative_scale_component=int(scale < 0))


money = read('money/positions.csv', 781)
observed = read('finance/comparison_year.csv', 665)
out = []
for key, r in sorted(observed.items(), key=lambda x:(x[0][1],x[0][0])):
    p = money[key]
    for field in ('group','pressure','base','decision','actual','severe','outcome','q3_url'):
        assert r[field] == p[field], (key,field)
    actual = 200*(F(r['op'])/F(r['sales'])-F(r['prev_op'])/F(r['prev_sales'])) < -1
    assert int(r['actual']) == actual
    assert int(r['severe']) == (actual and F(r['prev_op'])>0>F(r['op']))
    credit = ('TP' if actual else 'FP') if r['pressure']=='1' else ('FN' if actual else 'TN')
    row = {k:r[k] for k in ('id','name','year','sector','group','decision','pressure','base',
           'actual','severe','unavailable','base_fall','deeper_than_trailing','q3_url','annual_url',
           'old_q3_url','base_url','base_date','published','outcome')}
    row.update({k:p[k] for k in ('ticker','entry','exit','coverage','hold','spy','hold_50','spy_50')})
    row.update(cell=credit, timing='missing' if r['unavailable'] else 'fell' if r['base_fall']=='1' else 'other')
    if not r['unavailable']:
        row.update(bridge(r))
    out.append(row)
fields = dict.fromkeys(dict.fromkeys(k for r in out for k in r),'')
out = [fields | row for row in out]
save('timing.csv',out)
assert sum(r['timing']!='missing' for r in out)==495
# First graded case is selected before inspecting whether its bridge is available.
first, first_id, first_usable = {}, {}, {}
for row in out:
    first.setdefault(row['group'],row)
    first_id.setdefault(row['id'],row)
    if row['timing']!='missing':
        first_usable.setdefault(row['id'],row)
samples = {'all':out,'first_group':list(first.values()),
           'first_issuer':list(first_id.values()), 'first_usable_issuer':list(first_usable.values())}
samples.update({year:[r for r in out if r['year']==year] for year in sorted({r['year'] for r in out})})
stats = []
for panel, rows in samples.items():
    for alert in ('1','0'):
        for key in ('fell','other','missing','all'):
            group = [r for r in rows if r['pressure']==alert and (key=='all' or key==r['timing'])]
            for label in ('1','0','both'):
                sample=[r for r in group if label=='both' or r['actual']==label]
                original=[r for r in sample if r['coverage']=='original' and r['hold'] and r['spy']]
                priced=[r for r in sample if r['hold'] and r['spy']]
                assert len(priced)==sum(bool(r['hold']) for r in sample)
                summary=dict(panel=panel, pressure=alert, shift=key, event=label,
                    n=len(sample), groups=len({r['group'] for r in sample}), issuers=len({r['id'] for r in sample}),
                    severe=sum(int(r['severe']) for r in sample),
                    below_trailing=(sum(r['deeper_than_trailing']=='1' for r in sample)
                                    if any(r['deeper_than_trailing'] for r in sample) else ''),
                    known=sum(r['timing']!='missing' for r in sample),
                    margin_negative=sum(r['negative_margin_component']==1 for r in sample),
                    scale_negative=sum(r['negative_scale_component']==1 for r in sample),
                    median_days=summarize(sample,'first_annual_lag_days',median),
                    priced=len(original), restored=len(priced)-len(original), missing=len(sample)-len(priced),
                    loss=sum(F(r['hold'])<0 for r in original),
                    beat_spy=sum(F(r['hold'])>F(r['spy']) for r in original))
                for k in ('hold','spy','hold_50','spy_50'):
                    summary[k]=summarize(original,k)
                    summary['extended_'+k]=summarize(priced,k)
                summary['median_hold']=summarize(original,'hold',median)
                stats.append(summary)
save('panels.csv',stats)
for s in stats[:12]:
    print(*[s[k] for k in ('shift','event','n','severe','below_trailing','margin_negative','scale_negative','median_days','priced','restored','missing','loss','beat_spy','hold','spy')])

save("serious.csv",[r for r in out if r["severe"]=="1"])
save("reminder.csv",[r for r in out if r["pressure"]=="1" and r["base"]=="0"])
