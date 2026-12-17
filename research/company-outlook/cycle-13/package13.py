"""Create or verify a local research-only archive from the two existing allowlists."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BUNDLE = REPO / ".runtime/f011-cycle13-package/company-outlook-cycles-01-13.zip"


def inventory(base, path):
    result = {}
    for line in path.read_text().splitlines():
        digest, name = line.split("  ", 1)
        file = base / name
        if file.is_symlink() or not file.resolve().is_relative_to(HERE.parent):
            raise ValueError("Outside research allowlist")
        if file.resolve() != file or sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(name)
        key = file.relative_to(REPO).as_posix()
        if key in result:
            raise ValueError("Repeated path")
        result[key] = digest
    return result


def build():
    prior = inventory(REPO, HERE / "prior.sha256")
    checks = HERE / "checksums.sha256"
    current = inventory(HERE, checks)
    current[checks.relative_to(REPO).as_posix()] = sha256(checks.read_bytes()).hexdigest()
    if set(current) & set(prior) or len(prior) != 1733:
        raise ValueError("Changed starting population")
    items = prior | current
    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    if not BUNDLE.exists():
        with ZipFile(BUNDLE, "x", compression=ZIP_DEFLATED, compresslevel=6) as z:
            for name in sorted(items):
                z.write(REPO / name, name)
    with ZipFile(BUNDLE) as z:
        if z.namelist() != sorted(items):
            raise ValueError("Unexpected members")
        for name, expected in items.items():
            if sha256(z.read(name)).hexdigest() != expected:
                raise ValueError(name)
    result = sha256(BUNDLE.read_bytes()).hexdigest() + "  " + BUNDLE.name + "\n"
    file = BUNDLE.with_suffix(".sha256")
    if not file.exists():
        with file.open("x") as out:
            out.write(result)
    if file.read_text() != result:
        raise ValueError("Bundle changed")
    print(len(items), "verified research files,", BUNDLE.stat().st_size, "bytes", result.strip())


if __name__ == "__main__":
    build()
