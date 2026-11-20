"""Header version comes from the running application without blocking startup."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def run(body):
    source = (ROOT / 'web/app.js').read_text()
    functions = source[source.index('function renderAppVersion()'):source.index('async function loadAbout()')]
    script = r'''
const assert=require('node:assert/strict');
const state={};const node={textContent:'',hidden:true,title:'',attributes:{},setAttribute(k,v){this.attributes[k]=v;}};
const $=id=>id==='appVersion'?node:null;let language='en';const t=s=>language==='he'?({'Version':'גרסה','Application version':'גרסת היישום'}[s] || s):s;
let api;const calls=[];
''' + functions + '\n(async()=>{' + body + r'''})().catch(error=>{console.error(error);process.exit(1);});'''
    result = subprocess.run(['node'], input=script, text=True, capture_output=True, timeout=10)
    assert result.returncode == 0, result.stderr


def test_header_waits_for_actual_running_version_and_localizes_its_label():
    run(r'''
let finish;api=path=>{calls.push(path);return new Promise(resolve=>finish=resolve);};
const loading=loadAppVersion();
assert.equal(node.hidden,true);assert.equal(node.textContent,'');
assert.deepEqual(calls,['/api/health']);
finish({status:'ok',version:'9.42.7'});await loading;
assert.equal(node.hidden,false);assert.equal(node.textContent,'9.42.7');assert.equal(state.appVersion,'9.42.7');
assert.equal(node.attributes['aria-label'],'Version: 9.42.7');
language='he';renderAppVersion();assert.equal(node.title,'גרסת היישום');assert.equal(node.attributes['aria-label'],'גרסה: 9.42.7');
''')


def test_missing_invalid_and_failed_version_reads_do_not_invent_a_version():
    run(r'''
for(const response of [{},{version:'<script>bad</script>'},{version:'1.0'},{version:null}]) {
 api=async()=>response;await loadAppVersion();assert.equal(node.hidden,true);assert.equal(node.textContent,'');
}
api=async()=>{throw Error('Synthetic offline');};await assert.rejects(loadAppVersion(),/offline/);
assert.equal(node.hidden,true);assert.equal(node.textContent,'');
''')
