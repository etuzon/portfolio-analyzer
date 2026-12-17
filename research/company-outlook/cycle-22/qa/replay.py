"""Offline verification without overwriting the pre-comparison evidence."""
import csv, io, sys, runpy
import source

def unchanged(name,rows):
    records=list(rows)
    fields=list(dict.fromkeys(c for row in records for c in row))
    output=io.StringIO(newline='')
    w=csv.DictWriter(output,fields,lineterminator='\n')
    w.writeheader()
    w.writerows(records)
    assert output.getvalue().encode()==source.Path('qa/'+name+'.csv').read_bytes(),name

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run without -O')
    source.write=unchanged
    source.identities()
    inputs=source.audit('inputs',True)
    refs=(d for y in (2015,2019) for d in source.read('facts'+str(y)+'.csv'))
    assert not source.contrast(inputs,refs)
    source.audit('targets',True)
    for script in ['scope','outcomes','statistics_check','economics','capital','distributions','shanghai']:
        print('Checking',script,flush=True)
        runpy.run_path('qa/'+script+'.py',run_name='__main__')
    print('Independent numeric and source checks passed.')
