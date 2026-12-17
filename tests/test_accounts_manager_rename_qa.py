"""Independent rename acceptance; all application state and browsers are synthetic."""
import io
import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from pypdf import PdfReader

from isolated_runtime import require_pytest_runtime
require_pytest_runtime()

from app import main
from app.auth import SESSION_COOKIE_NAME
from app.local_portfolio import LocalPortfolioStore
from app.mcp_server import create_portfolio_mcp_server
from app.report_pdf import build_portfolio_report_pdf
from test_auth import _auth_environment, _change_password, _client, _login
from test_banner_combo_independent_qa import ready
from test_native_account_history_qa import chromium


ROOT = Path(__file__).resolve().parents[1]


def test_authenticated_application_and_protocol_identity(tmp_path, monkeypatch):
    _auth_environment(tmp_path, monkeypatch)
    client = _client()
    assert client.get('/api/about').status_code == 401
    login = _login(client)
    _change_password(client, login, 'admin', 'Rename-QA-Password-2026!')
    assert client.get('/api/about').json() == {'name': 'Accounts Manager', 'version': main.__version__}
    assert main.app.openapi()['info']['title'] == 'Accounts Manager'
    server = create_portfolio_mcp_server(lambda: None, lambda: None, lambda: None)
    assert server.name == 'accounts-manager'
    assert server.title == 'Accounts Manager'
    # A product rename must not sign out existing installations.
    assert SESSION_COOKIE_NAME == '__Host-portfolio_session'
    assert client.cookies.get(SESSION_COOKIE_NAME)


@pytest.mark.parametrize('language', ['en', 'he'])
def test_exported_pdf_identifies_application_and_retains_financial_report_name(language):
    content = build_portfolio_report_pdf({}, {}, date_from='2026-01-01', date_to='2026-11-20', language=language)
    document = PdfReader(io.BytesIO(content))
    assert document.metadata.author == 'Accounts Manager'
    assert document.metadata.title == ('Portfolio report' if language == 'en' else 'דוח תיק השקעות')


def test_administrative_help_and_backup_compatibility(tmp_path):
    result = subprocess.run([str(ROOT / '.venv/bin/python'), '-m', 'app.admin_cli', '--help'],
                            cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0
    assert 'Accounts Manager' in result.stdout
    assert 'Portfolio Analyzer' not in result.stdout
    assert main.FULL_BACKUP_KIND == 'portfolio-analyzer-full-backup'
    assert LocalPortfolioStore(tmp_path / 'qa.sqlite').export_data()['kind'] == 'portfolio-analyzer-local-data'
    assert main._full_backup_restore_instructions().startswith('# Accounts Manager full-backup restore')


def test_runtime_service_identity_preserves_storage_and_operational_contracts():
    compose = yaml.safe_load((ROOT / 'docker-compose.yml').read_text())
    assert compose['name'] == 'accounts-manager'
    assert set(compose['services']) == {'accounts-manager'}
    service = compose['services']['accounts-manager']
    assert service['container_name'] == 'accounts-manager'
    assert service['ports'] == ['6443:6443']
    assert service['restart'] == 'unless-stopped'
    assert service['volumes'] == [
        './config.yaml:/app/config.yaml', './data:/app/data', './certs:/app/certs',
        '${PORTFOLIO_CODEX_DIR:-./.runtime/portfolio-codex}:/run/portfolio-codex:ro',
    ]
    assert service['environment']['PORTFOLIO_CODEX_SOCKET'] == '/run/portfolio-codex/bridge.sock'
    assert compose['networks']['external_import']['name'] == 'external_import_default'
    script = (ROOT / 'web/app.js').read_text()
    for key in ['portfolioAnalyzer.dashboard', 'portfolioAnalyzer.language',
                'portfolioAnalyzer.bannerItems', 'portfolioAnalyzer.rememberedUsername']:
        assert json.dumps(key) in script


@pytest.mark.parametrize('language,width', [('en', 1440), ('he', 1440), ('en', 390), ('he', 390)])
def test_language_title_about_and_recovery_help_in_real_browser(tmp_path, chromium, language, width):
    _, evaluate = ready(tmp_path, chromium, language, width)
    evaluate("closeModal($('bannerModal'));applyLanguage();")
    expected = 'מנהל חשבונות' if language == 'he' else 'Accounts Manager'
    assert evaluate('document.title') == expected
    assert evaluate("$('dashboardTitle').textContent") == expected
    evaluate("api=async()=>({name:'Accounts Manager',version:'1.1.0'});loadAbout()")
    evaluate('window.PortfolioI18n.applyToDocument(state.language)')
    assert evaluate("$('aboutProductName').textContent") == expected
    assert evaluate("$('aboutContent').textContent.includes('1.1.0')")
    assert evaluate("$('helpModal').textContent.includes('docker compose exec accounts-manager python -m app.admin_cli reset-password --username admin')")
    assert evaluate("$('helpModal').textContent.includes('docker compose exec portfolio-analyzer')") is False
    assert evaluate('innerWidth') == width
    assert evaluate('document.documentElement.scrollWidth <= innerWidth') is True
    assert evaluate('qa.errors') == []


def _deployment_module():
    spec = importlib.util.spec_from_file_location('independent_accounts_deployment', ROOT / 'scripts/deploy-accounts-manager.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Fake Docker alone cannot isolate discovery of the host installer's state.
    module.WIZARD_STATE = Path(os.environ["QA_DOCKER_STATE"]).parent / "synthetic-wizard"
    return module


def _container(identity, running=True):
    return {'id': identity+'-id', 'running': running, 'project': identity, 'service': identity,
            'working_dir': str(ROOT), 'env': ['QA_SECRET=synthetic-secret=with-equals', 'PORTFOLIO_ASSISTANT_PROVIDER=local_codex'],
            'ports': {'6443/tcp': [{'HostIp': '0.0.0.0', 'HostPort': '6443'}]},
            'mounts': [{'Destination': target, 'Source': '/synthetic existing path/'+name, 'RW': writable, 'Type': 'bind'}
                       for name, target, writable in [('data', '/app/data', True), ('config', '/app/config.yaml', True),
                                                       ('certs', '/app/certs', True), ('socket', '/run/portfolio-codex', False)]]}


@pytest.fixture
def fake_docker(tmp_path, monkeypatch):
    """Run real child processes against a strictly bounded synthetic Docker CLI."""
    state_path = tmp_path/'docker-state.json'
    state_path.write_text(json.dumps({'containers': {}, 'calls': [], 'overrides': [], 'fail': ''}))
    executable = tmp_path/'docker'
    executable.write_text('''#!/usr/bin/env python3
import json,os,stat,sys
from pathlib import Path
p=Path(os.environ['QA_DOCKER_STATE']);state=json.loads(p.read_text());args=sys.argv[1:]
state['calls'].append(args)
def finish(code=0,output='',error=''):
 p.write_text(json.dumps(state));print(output,end='');print(error,end='',file=sys.stderr);sys.exit(code)
if args[0]=='inspect':
 name=args[-1]
 if name not in state['containers']:finish(1,error='Error: No such container')
 finish(output=json.dumps(state['containers'][name]))
if args[0]=='compose':
 operation=next((x for x in args if x in ['build','up','stop','exec']),None)
 if '-f' in args:
  files=[args[i+1] for i,x in enumerate(args) if x=='-f']
  override=Path(files[-1]);payload=json.loads(override.read_text())
  state['overrides'].append({'path':str(override),'mode':stat.S_IMODE(override.stat().st_mode),'payload':payload})
  if args[args.index('--project-name')+1]!='accounts-manager':finish(90)
 if state['fail']==operation:finish(3,error='Synthetic operation failed')
 if operation=='up':
  state['containers']['accounts-manager']={'id':'accounts-manager-id','running':True}
 if operation=='stop' and 'accounts-manager' in state['containers']:state['containers']['accounts-manager']['running']=False
 if operation not in ['build','up','stop','exec']:finish(91,error='Unexpected compose command')
 finish()
if args[0] in ['start','stop','rm']:
 name=next((n for n,v in state['containers'].items() if v['id']==args[1]),None)
 if name is None:finish(92,error='Unknown container id')
 if args[0]=='rm':del state['containers'][name]
 else:state['containers'][name]['running']=args[0]=='start'
 finish()
finish(93,error='Unexpected Docker command')
''')
    executable.chmod(0o700)
    monkeypatch.setenv('PATH', str(tmp_path)+os.pathsep+os.environ['PATH'])
    monkeypatch.setenv('QA_DOCKER_STATE', str(state_path))
    def load():
        return json.loads(state_path.read_text())
    def seed(containers, failure=''):
        state=load();state['containers']=containers;state['fail']=failure;state_path.write_text(json.dumps(state))
    return seed, load


def test_legacy_handover_preserves_bindings_and_private_settings_then_removes_old_container(fake_docker, monkeypatch, capsys):
    seed, state = fake_docker
    old = _container('portfolio-analyzer')
    seed({'portfolio-analyzer': old})
    module = _deployment_module()
    def health(version):
        current=state()
        assert not current['containers']['portfolio-analyzer']['running']
        assert current['containers']['accounts-manager']['running']
        assert not any(call[0]=='rm' for call in current['calls'])
        return {'status':'ok', 'version':version}
    monkeypatch.setattr(module, 'wait_for_health', health)
    assert module.deploy(['README.md']) == {'status':'ok', 'version':main.__version__}
    result=state()
    assert 'portfolio-analyzer' not in result['containers']
    operations=[next((x for x in call if x in ['build','up','stop','rm','exec']),None) for call in result['calls']]
    assert operations.index('build') < operations.index('stop') < operations.index('up') < operations.index('exec') < operations.index('rm')
    for snapshot in result['overrides']:
        assert snapshot['mode'] == 0o600
        assert not Path(snapshot['path']).exists()
        settings=snapshot['payload']['services']['accounts-manager']
        assert settings['environment']['QA_SECRET'] == 'synthetic-secret=with-equals'
        assert settings['environment']['PORTFOLIO_ASSISTANT_PROVIDER'] == 'local_codex'
        assert {item['target']:item['source'] for item in settings['volumes']} == {item['Destination']:item['Source'] for item in old['mounts']}
        assert next(item for item in settings['volumes'] if item['target']=='/run/portfolio-codex')['read_only'] is True
    assert 'synthetic-secret' not in ''.join(capsys.readouterr())


@pytest.mark.parametrize('failure', ['build', 'up', 'health', 'exec'])
def test_failed_migration_keeps_or_restarts_existing_container(fake_docker, monkeypatch, failure):
    seed, state = fake_docker
    seed({'portfolio-analyzer':_container('portfolio-analyzer')}, failure)
    module = _deployment_module()
    def health(version):
        if failure=='health':raise RuntimeError('Synthetic health failed')
        return {'status':'ok','version':version}
    monkeypatch.setattr(module, 'wait_for_health', health)
    with pytest.raises((RuntimeError, subprocess.CalledProcessError)):
        module.deploy(['README.md'])
    result=state()
    assert result['containers']['portfolio-analyzer']['running'] is True
    assert not any(call[0]=='rm' for call in result['calls'])
    assert all(not Path(snapshot['path']).exists() for snapshot in result['overrides'])
    if failure=='build':
        assert not any(call[0]=='stop' for call in result['calls'])
    else:
        assert ['start','portfolio-analyzer-id'] in result['calls']
        assert not result['containers'].get('accounts-manager',{}).get('running')


@pytest.mark.parametrize('defect', ['foreign_project', 'foreign_checkout', 'wrong_port', 'named_volume', 'both_running', 'different_mounts'])
def test_unsafe_ownership_or_runtime_layout_refuses_before_mutation(fake_docker, monkeypatch, defect):
    seed, state = fake_docker
    old=_container('portfolio-analyzer')
    containers={'portfolio-analyzer':old}
    if defect=='foreign_project':old['project']='other-project'
    if defect=='foreign_checkout':
        old['working_dir']='/synthetic/other-checkout'
    if defect=='wrong_port':old['ports']['6443/tcp'][0]['HostPort']='7443'
    if defect=='named_volume':old['mounts'][0]['Type']='volume'
    if defect=='both_running':containers['accounts-manager']=_container('accounts-manager')
    if defect=='different_mounts':
        containers['accounts-manager']=_container('accounts-manager',running=False)
        containers['accounts-manager']['mounts'][0]['Source']='/synthetic/different-data'
    seed(containers)
    with pytest.raises(RuntimeError):_deployment_module().deploy([])
    assert all(call[0]=='inspect' for call in state()['calls'])
    assert state()['containers']==containers


def test_canonical_release_preserves_actual_mounts_and_uses_current_environment(fake_docker, monkeypatch):
    seed, state = fake_docker
    current=_container('accounts-manager')
    seed({'accounts-manager':current})
    module=_deployment_module()
    monkeypatch.setattr(module,'wait_for_health',lambda version:{'status':'ok','version':version})
    module.deploy([])
    assert not any(call[0] in ['stop','start','rm'] for call in state()['calls'])
    assert all('environment' not in snap['payload']['services']['accounts-manager'] for snap in state()['overrides'])


def test_completed_migration_retry_keeps_current_settings_with_stopped_legacy_remnant(fake_docker, monkeypatch):
    seed, state = fake_docker
    seed({'portfolio-analyzer':_container('portfolio-analyzer',running=False),
          'accounts-manager':_container('accounts-manager')})
    module=_deployment_module()
    monkeypatch.setattr(module,'wait_for_health',lambda version:{'status':'ok','version':version})
    module.deploy([])
    assert all('environment' not in snap['payload']['services']['accounts-manager'] for snap in state()['overrides'])
    assert not any(call[0] in ['start','stop'] for call in state()['calls'])
    assert ['rm','portfolio-analyzer-id'] in state()['calls']


def test_migration_literal_dollars_survive_actual_compose_interpolation(fake_docker, monkeypatch, tmp_path, capsys):
    real_docker=shutil.which('docker',path=os.defpath)
    if not real_docker:pytest.skip('Docker Compose CLI required for offline configuration acceptance')
    seed,state=fake_docker
    old=_container('portfolio-analyzer')
    literal='cash$QA_SUBSTITUTE/${QA_SUBSTITUTE}/${QA_MISSING:-fallback}/$$/end$'
    old['env']=['QA_LITERAL='+literal]
    old['mounts'][0]['Source']='/synthetic/$QA_SUBSTITUTE/${QA_SUBSTITUTE}/data'
    seed({'portfolio-analyzer':old})
    module=_deployment_module()
    monkeypatch.setattr(module,'wait_for_health',lambda version:{'status':'ok','version':version})
    module.deploy([])
    private_settings=state()['overrides'][0]['payload']['services']['accounts-manager']
    document=tmp_path/'synthetic-compose.json'
    document.write_text(json.dumps({'services':{'accounts-manager':{'image':'busybox',**private_settings}}}))
    result=subprocess.run([real_docker,'compose','--project-name','qa-literal-dollars','-f',str(document),
                           'config','--format','json'],cwd=tmp_path,capture_output=True,text=True,
                          env={'PATH':os.defpath,'QA_SUBSTITUTE':'MUST_NOT_SUBSTITUTE'})
    assert result.returncode==0, 'Offline synthetic Compose configuration failed'
    settings=json.loads(result.stdout)['services']['accounts-manager']
    # Compose's reusable canonical configuration serializes each literal $ as $$.
    assert settings['environment']['QA_LITERAL'].replace('$$','$')==literal
    actual={row['target']:row['source'].replace('$$','$') for row in settings['volumes']}
    assert actual=={row['Destination']:row['Source'] for row in old['mounts']}
    assert 'MUST_NOT_SUBSTITUTE' not in settings['environment']['QA_LITERAL']
    assert not result.stderr
    assert literal not in ''.join(capsys.readouterr())


@pytest.mark.parametrize('language,width', [('en', 1440), ('he', 1440), ('en', 390), ('he', 390)])
def test_larger_icon_actual_version_and_full_width_market_titles(tmp_path, chromium, language, width):
    _, evaluate = ready(tmp_path, chromium, language, width)
    evaluate("closeModal($('bannerModal'));applyLanguage();")
    assert evaluate("$('appVersion').hidden") is True
    # Initialization must finish while the independent version request is pending.
    evaluate("""localStorage.setItem(LANGUAGE_STORAGE_KEY,state.language);
window.qa.versionResolve=null;
api=path=>path==='/api/health'?new Promise(resolve=>qa.versionResolve=resolve):Promise.resolve({});
restoreAuthSession=async()=>false;
window.qa.initFinished=false;
initializeApp().then(()=>qa.initFinished=true);""")
    assert evaluate('qa.initFinished') is True
    assert evaluate("document.documentElement.classList.contains('i18n-pending')") is False
    evaluate('qa.versionResolve('+json.dumps(main.health())+');Promise.resolve()')
    assert evaluate("$('appVersion').textContent") == main.__version__
    assert evaluate("$('appVersion').hidden") is False
    # A different server release must change the same header without a rebuild.
    evaluate("api=async()=>({version:'23.4.5'});loadAppVersion()")
    assert evaluate("$('appVersion').textContent") == '23.4.5'
    # Failed health refresh cannot prevent use of the current dashboard.
    evaluate("api=async()=>{throw Error('Synthetic offline')};loadAppVersion().catch(()=>{});")
    assert evaluate("$('appVersion').textContent") == '23.4.5'
    assert evaluate("$('appShell').inert") is False
    geometry = evaluate("""(()=>{const box=e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width,height:r.height};};
return {icon:box($('dashboardHome').querySelector('.brand-mark')),version:box($('appVersion')),
font:parseFloat(getComputedStyle($('appVersion')).fontSize),title:$('appVersion').title,
aria:$('appVersion').getAttribute('aria-label')};})()""")
    assert geometry['icon']['width'] == (56 if width == 390 else 64)
    assert geometry['version']['top'] >= geometry['icon']['bottom']
    assert 9 <= geometry['font'] <= 12
    assert geometry['version']['left'] >= 0 and geometry['version']['right'] <= width
    assert evaluate("$('dashboardHome').getAttribute('aria-describedby')") == 'appVersion'
    assert geometry['title'] == ('גרסת היישום' if language == 'he' else 'Application version')
    assert ('Version' not in geometry['aria']) if language == 'he' else 'Version' in geometry['aria']
    label = 'מדד שוק לדוגמה עם כותרת ארוכה' if language == 'he' else 'Synthetic market with a long headline'
    evaluate("state.bannerItems=[{type:'index',symbol:'^QA',label:"+json.dumps(label)+"},{type:'fx',symbol:'USD/ILS',label:'USD / ILS'}];renderBanner(state.bannerItems.map((item,i)=>({...item,value:i?3.7654:123456.78,changes_percentage:i?-12.34:1.25,time:'2026-11-20T12:00:00Z'})));prepareMarketStrip();")
    cards = evaluate("""[...$('bannerItems').querySelectorAll('.ticker-card')].map(c=>{
const box=e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width};};
const label=c.querySelector('.ticker-label'),value=c.querySelector('strong'),change=c.querySelector('.ticker-change');
return {card:box(c),label:box(label),icon:box(c.querySelector('.instrument-icon')),value:box(value),change:box(change),
valueText:value.textContent,valueClipped:value.scrollWidth>value.clientWidth+1,changeClipped:change.scrollWidth>change.clientWidth+1,
font:parseFloat(getComputedStyle(value).fontSize),title:c.title};})""")
    for card in cards:
        assert abs(card['label']['left'] - card['card']['left'] - 7) <= 1
        assert abs(card['card']['right'] - card['label']['right'] - 7) <= 1
        assert card['label']['width'] > 124
        assert card['icon']['top'] >= card['label']['bottom']
        assert card['value']['left'] >= card['icon']['right']
        assert card['change']['left'] >= card['value']['right']
        assert card['font'] >= 18
        assert not card['valueClipped'] and not card['changeClipped']
        assert '20/11/2026' in card['title']
    assert '123,456.78' in cards[0]['valueText']
    assert '3.7654' in cards[1]['valueText']
    assert evaluate('document.documentElement.scrollWidth <= innerWidth') is True
    assert evaluate('qa.errors') == []
