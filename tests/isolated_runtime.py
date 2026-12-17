"""Process-local import gate for tests whose helpers initialize application stores."""
import os
from pathlib import Path
import re

EXAMPLE = Path(__file__).resolve().parents[1] / "config.example.yaml"
ERROR = "Run through pytest with tests/conftest.py"
_session = None


def clean_environment():
    if EXAMPLE.is_symlink() or not EXAMPLE.is_file():
        raise RuntimeError(ERROR)
    # Include future provider keys added to the example's environment expansion.
    keys = set(re.findall(r"\$\{([A-Z0-9_]+)\}", EXAMPLE.read_text()))
    keys.update(("OUTLOOK_RELEASE_DIR", "OUTLOOK_TRUST_SHA256", "OUTLOOK_SEC_USER_AGENT",
                 "ACCOUNTS_OUTLOOK_HANDOFF", "ACCOUNTS_OUTLOOK_CONTACT", "ACCOUNTS_OUTLOOK_PIN",
                 "PORTFOLIO_ASSISTANT_PROVIDER", "PORTFOLIO_CODEX_SOCKET", "PORTFOLIO_CODEX_DIR"))
    return keys


def identity(root):
    info = root.stat()
    return (root, info.st_dev, info.st_ino)


def register(root):
    global _session
    _session = os.getpid(), identity(root)


def verify(expected):
    root = expected[0]
    if (os.environ.get("DATA_DIR") != str(root)
            or os.environ.get("CONFIG_PATH") != str(EXAMPLE)
            or root.is_symlink() or not root.is_dir() or identity(root) != expected
            or any(key in os.environ for key in clean_environment())):
        raise RuntimeError(ERROR)
    return root


def require_pytest_runtime():
    if _session is None or _session[0] != os.getpid():
        raise RuntimeError(ERROR)
    return verify(_session[1])
