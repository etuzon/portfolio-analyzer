"""Exercise release monitoring without running tests/builds/deployment."""
from pathlib import Path
import importlib.util
import json
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('code', [0, 7])
def test_quiet_monitor_waits_preserves_status_and_bounds_output(tmp_path, code):
    scripts = tmp_path / 'scripts'
    scripts.mkdir()
    (scripts / 'release-progress.py').write_text((ROOT / 'scripts/release-progress.py').read_text())
    original = (ROOT / 'scripts/commit-and-deploy.sh').read_text()
    prefix = original.split('if (( $# < 2 )); then', 1)[0]
    script = scripts / 'commit-and-deploy.sh'
    script.write_text(prefix + f'for number in {{1..150}}; do echo "line $number"; done\nexit {code}\n')
    result = subprocess.run(['bash', str(script), '--quiet', 'message', 'file'], capture_output=True, text=True)
    assert result.returncode == code
    logs = list((tmp_path / '.runtime/releases').glob('*.log'))
    assert len(logs) == 1 and len(logs[0].read_text().splitlines()) == 150
    assert logs[0].stat().st_mode & 0o077 == 0
    output = result.stdout + result.stderr
    assert 'line 150' in output and 'line 1\n' not in output
    assert len(output.splitlines()) <= (8 if code == 0 else 44)
    if code:
        assert 'exit 7' in output


def load_verifier():
    spec = importlib.util.spec_from_file_location('release_verifier', ROOT / 'scripts/verify-deployment.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_verifier_reads_committed_sources_and_deletions_not_dirty_worktree(tmp_path, monkeypatch):
    subprocess.run(['git', 'init', '--quiet', str(tmp_path)], check=True)
    (tmp_path / 'web').mkdir()
    (tmp_path / 'web/app.js').write_text('committed')
    subprocess.run(['git', '-C', str(tmp_path), 'add', 'web/app.js'], check=True)
    subprocess.run(['git', '-C', str(tmp_path), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '--quiet', '-m', 'fixture'], check=True)
    (tmp_path / 'web/app.js').write_text('dirty')
    monkeypatch.chdir(tmp_path)
    module = load_verifier()
    expected = module.expected_files(['web/app.js', 'app/deleted.py', 'config.yaml', 'data/cache.py', 'scripts/test.py'])
    assert expected == {'web/app.js': module.hashlib.sha256(b'committed').hexdigest(), 'app/deleted.py': None}
    with pytest.raises(ValueError):
        module.expected_files(['web/../../config.yaml'])


@pytest.mark.parametrize('matches', [True, False])
def test_served_asset_mismatch_fails_release_check(monkeypatch, matches):
    module = load_verifier()
    body = b'committed asset'
    monkeypatch.setattr(module, 'expected_files', lambda paths: {'web/app.js': module.hashlib.sha256(body).hexdigest()})
    commands = []
    def run(command, **kwargs):
        commands.append(command)
        assert json.loads(kwargs['input'])['web/app.js'] == module.hashlib.sha256(body).hexdigest()
    monkeypatch.setattr(module.subprocess, 'run', run)
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self): return body if matches else b'old asset'
    class Opener:
        def open(self, url, timeout):
            assert url == 'https://localhost:6443/app.js' and timeout == 15
            return Response()
    monkeypatch.setattr(module.urllib.request, 'build_opener', lambda *args: Opener())
    if matches:
        module.verify(['web/app.js'])
    else:
        with pytest.raises(ValueError, match='Served asset differs'):
            module.verify(['web/app.js'])
    assert commands[0][:5] == ['docker', 'compose', 'exec', '-T', 'accounts-manager']


def load_monitor():
    spec = importlib.util.spec_from_file_location('release_progress', ROOT / 'scripts/release-progress.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_progress_reports_real_test_percentage_then_clears_for_next_stage(tmp_path, capsys):
    import sys
    program = """import time
print('Running tests...', flush=True)
print('tests/test_example.py ........ [ 62%]', flush=True)
time.sleep(.13)
print('Building and deploying Docker Compose services...', flush=True)
time.sleep(.13)
print('Committed abc123 and deployed successfully.', flush=True)
"""
    assert load_monitor().monitor([sys.executable, '-u', '-c', program], tmp_path / 'release.log', interval=.1) == 0
    output = capsys.readouterr().out
    assert 'Tests 62%' in output
    assert 'Building, deploying and verifying ·' in output
    assert 'verifying 62%' not in output
    assert 'Committed abc123' in output
    assert '[ 62%]' in (tmp_path / 'release.log').read_text()


def test_failure_stops_following_stages_and_preserves_exit_code(tmp_path, capsys):
    status = load_monitor().monitor(['bash', '-c', "echo 'Running tests...'; echo 'test failed'; exit 9; echo 'Committing selected files...'"], tmp_path / 'failed.log')
    captured = capsys.readouterr()
    assert status == 9
    assert 'exit 9' in captured.err and 'test failed' in captured.err
    assert 'Committing' not in (tmp_path / 'failed.log').read_text()


def test_interrupt_stops_release_child_and_returns_signal_status(tmp_path):
    import os
    import signal
    import sys
    import time
    pid_file = tmp_path / 'child.pid'
    child = "import os,time;from pathlib import Path;Path(" + repr(str(pid_file)) + ").write_text(str(os.getpid()));time.sleep(30)"
    process = subprocess.Popen([sys.executable, str(ROOT / 'scripts/release-progress.py'),
                                '--log', str(tmp_path / 'interrupted.log'), '--',
                                sys.executable, '-c', child], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 5
        while not pid_file.exists() and time.monotonic() < deadline:
            time.sleep(.02)
        assert pid_file.exists()
        process.send_signal(signal.SIGTERM)
        _, error = process.communicate(timeout=8)
        assert process.returncode == 143
        assert b'Release interrupted' in error
        with pytest.raises(ProcessLookupError):
            os.kill(int(pid_file.read_text()), 0)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
