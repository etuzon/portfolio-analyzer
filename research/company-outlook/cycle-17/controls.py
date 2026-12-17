"""Post-result challenge raised by the financial reviewer. Never combine factors."""
from challenges import numeric
from study import CORE, FLAGS, NEW, compare, save


def run():
    future = [r for r in numeric() if r['horizon']=='future']
    output = []
    for name, controls in [('simple', ['q3own','annual']),('full', CORE)]:
        panel = [r for r in future if all(r[k]!='' for k in controls)]
        for f in FLAGS+NEW:
            sample = [r for r in panel if r[f]!='']
            for ref in controls:
                # Keep empty rows for unsupported tests. Each flag faces all its controls on one support.
                row=compare(panel,f,ref,ci=ref in ('q3own','annual'))
                graded = [t for t in sample if t['actual']!='']
                assert row['n']==len(graded)
                flips = [r for r in graded if r[f]!=r[ref]]
                changed = [sum(t[f]==new and t['actual']==event for t in flips)
                           for event,new in [(1,1),(1,0),(0,1),(0,0)]]
                assert row['saved']==changed[0]-changed[1]
                assert row['added']==changed[2]-changed[3]
                output.append(dict(sample=name,reference=ref,issuers=len({r['cik'] for r in graded}),
                    newly_caught=changed[0],lost_detections=changed[1],
                    new_alarms=changed[2],removed_alarms=changed[3], **row))
    save('controls.csv', output)


if __name__=='__main__':
    run()
