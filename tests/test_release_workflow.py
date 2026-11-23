from pathlib import Path
from email.message import Message
import importlib.util
import subprocess

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_commit_and_deploy_script_has_safe_release_gates() -> None:
    script_path = ROOT / "scripts" / "commit-and-deploy.sh"
    script = script_path.read_text(encoding="utf-8")

    assert "git diff --cached --quiet" in script
    assert 'git diff --check -- "${files[@]}"' in script
    assert "./.venv/bin/python -m pytest" in script
    assert 'git add -- "${files[@]}"' in script
    assert 'git commit -m "$message" -- "${files[@]}"' in script
    deployment = (ROOT / "scripts/deploy-accounts-manager.py").read_text()
    assert 'scripts/deploy-accounts-manager.py "${files[@]}"' in script
    assert '["up", "--build", "-d", NAME]' in deployment
    assert "https://localhost:6443/api/health" in deployment
    assert "scripts/verify-deployment.py" in deployment
    verifier = (ROOT / 'scripts/verify-deployment.py').read_text()
    assert 'https://localhost:6443/version.txt' in verifier
    assert script.index("./scripts/start-codex-bridge.sh --restart") < script.index('git commit -m "$message"')


@pytest.mark.parametrize("selected,allowed", [("skill-link", True), ("skill-folder", False), ("../outside", False)])
def test_release_file_gate_accepts_git_symlinks_but_not_directories_or_parent_paths(tmp_path, selected, allowed):
    repo = tmp_path / "repo"
    scripts = repo / "scripts"
    scripts.mkdir(parents=True)
    subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
    (repo / "skill-folder").mkdir()
    (repo / "skill-folder" / "SKILL.md").write_text("Test skill")
    (repo / "skill-link").symlink_to("skill-folder", target_is_directory=True)
    script = (ROOT / "scripts/commit-and-deploy.sh").read_text()
    marker = 'echo "Checking selected files..."'
    assert marker in script
    # Exercise the real input gate, stopping before tests, commits or deployment.
    preflight = scripts / "preflight.sh"
    preflight.write_text(script.split(marker, 1)[0] + "exit 0\n")
    result = subprocess.run(["bash", str(preflight), "test release", selected], capture_output=True, text=True)
    assert (result.returncode == 0) is allowed, result.stderr


def test_compose_passes_optional_security_research_credentials_to_application():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
    environment = compose["services"]["accounts-manager"]["environment"]
    for key in ("BRAVE_SEARCH_API_KEY", "FINNHUB_API_KEY", "EODHD_API_KEY"):
        assert environment[key] == "${" + key + ":-}"


@pytest.mark.parametrize('body,content_type,cache_control,valid', [
    (b'1.7.0\n', 'text/plain; charset=utf-8', 'no-store', True),
    (b'1.6.1\n', 'text/plain', 'no-store', False),
    (b'1.7.0\n', 'text/html', 'no-store', False),
    (b'1.7.0\n', 'text/plain', 'public, max-age=86400', False),
    (b'1.7.0\nadditional runtime metadata', 'text/plain', 'no-store', False),
])
def test_deployed_plain_version_gate_rejects_stale_cached_or_non_text_responses(body, content_type, cache_control, valid):
    spec = importlib.util.spec_from_file_location('release_source_verifier', ROOT / 'scripts/verify-deployment.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    calls = []

    class Response:
        def __init__(self):
            self.headers = Message()
            self.headers['Content-Type'] = content_type
            self.headers['Cache-Control'] = cache_control

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def read(self, size):
            return body[:size]

    class Opener:
        def open(self, url, timeout):
            calls.append((url, timeout))
            return Response()

    if valid:
        module.verify_public_version(Opener(), '1.7.0')
    else:
        with pytest.raises(ValueError, match='version.txt'):
            module.verify_public_version(Opener(), '1.7.0')
    assert calls == [('https://localhost:6443/version.txt', 15)]
