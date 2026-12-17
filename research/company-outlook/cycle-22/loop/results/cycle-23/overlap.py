"""Describe where each timing tag could have touched an issued review."""
import csv
from itertools import islice
from pathlib import Path

root = Path(__file__).resolve().parent
with (root / 'annotation.csv').open() as f:
    rows = list(csv.DictReader(f))
with (root / '../../../ledger.csv').open(encoding='utf-8-sig') as f:
    ledger = list(islice(csv.DictReader(f),781))
assert all(r['sample']=='US' for r in ledger)
assert len(ledger)==781
assert not any(r['base']=='1' and r['pressure']!='1' for r in ledger)
assert {(r['id'],r['year']) for r in rows}=={(r['id'],r['year']) for r in ledger if r['pressure']=='1'}
output = []
for reference, alerts in [('Cycle 19 Combined', [r for r in rows if r['base']=='1']),
                          ('Cycle 21 Pressure Reminder', rows),
                          ('Incremental Pressure alerts', [r for r in rows if r['base']=='0'])]:
    graded = [r for r in alerts if r['actual']]
    eligible = [r for r in graded if r['boundary']]
    for tag, label in [('boundary','Q4 Replacement Boundary* v1'),('nine','Nine-month margin'),
                       ('repeat_q4','Repeat prior Q4 (never tag)'), ('always','Always tag')]:
        flagged = [r for r in eligible if r[tag]=='1']
        tp = sum(int(r['label_base_drop']) for r in flagged)
        fp = len(flagged)-tp
        fn = sum(int(r['label_base_drop']) for r in eligible)-tp
        tn = len(eligible)-tp-fp-fn
        events = sum(int(r['actual']) for r in flagged)
        output.append(dict(reviews=reference, timing_method=label, issued=len(alerts), graded=len(graded),
            ungraded=len(alerts)-len(graded), graded_missing_bridge=len(graded)-len(eligible),
            eligible=len(eligible), tagged=len(flagged), timing_tp=tp,timing_fp=fp,timing_fn=fn,timing_tn=tn,
            timing_accuracy_pct=100*(tp+tn)/len(eligible), true_A_in_tags=events, false_A_in_tags=len(flagged)-events,
            serious_A_in_tags=sum(int(r['severe']) for r in flagged),
            A_grade_changes=0))
with (root / 'overlap.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(output[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(output)
