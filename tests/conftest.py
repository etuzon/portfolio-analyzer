"""Keep application imports during test collection away from runtime data."""
import atexit
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import isolated_runtime


_test_runtime = TemporaryDirectory(prefix="portfolio-pytest-")
atexit.register(_test_runtime.cleanup)
# Set these before any test module can import app.main and initialize stores.
# Individual tests can still monkeypatch their own isolated config/data paths.
os.environ["DATA_DIR"] = _test_runtime.name
os.environ["CONFIG_PATH"] = str(isolated_runtime.EXAMPLE)
for key in isolated_runtime.clean_environment():
    os.environ.pop(key, None)


def pytest_configure(config):
    # A plausible environment or an import of conftest alone does not grant access.
    isolated_runtime.register(Path(_test_runtime.name))
