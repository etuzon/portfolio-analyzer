"""Publish matched US comparisons as diagnostic references. Add ungraded agent proposals."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile

here=Path(__file__).resolve().parent
with (here/'../../../summary.csv').open(newline='',encoding='utf-8-sig') as fil:
    legacy=[r for r in csv.DictReader(fil) if r['sample']=='US' and r['ref']=='pressure']
assert len(legacy)==len({r['method'] for r in legacy})==51
rows=[]
for row in legacy:
    for key in ('method_en','method_he'):
        row[key]=row[key].removesuffix('*')
    n=int(row['n'])
    if n:
        assert int(row['tp']) + int(row['tn']) == int(row['correct'])
        assert sum(int(row[k]) for k in ('tp','tn','fp','fn')) == n
        assert int(row['hit_severe']) + int(row['miss_severe']) == int(row['severe'])
    else:
        for key in ('correct','tp','fp','fn','tn','severe','hit_severe','miss_severe','gained','lost',
                    'added','removed','severe_gained','severe_lost','ref_correct','ref_tp','ref_fp',
                    'ref_hit_severe','n_events','n_neg','reviews','first_n','timed_complete'):
            row[key]=''
    rows.append({'status':'exposed history' if n else 'unavailable','objective':'A',**row})
path=here/'research.zip'
if path.exists():
    with ZipFile(path) as z:
        for proposal in json.loads(z.read('models.json')):
            if proposal['objective']!='A':
                continue
            name=proposal['name'].rstrip(' *')+'* '+proposal['version']
            for key in ('base','pressure'):
                ref=next(r for r in legacy if r['method']==key)
                rows.append({'status':'proposal only, no paired grades','objective':'A',
                             'method':'23','method_en':name,'method_he':name,'ref':key,
                             'ref_en':ref['method_en'],'ref_he':ref['method_he'],'n':'0'})
with (here/'matched.csv').open('w',newline='',encoding='utf-8-sig') as file:
    w=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
