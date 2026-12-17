"""Bundle only the checked research files. Runtime data and application files stay out."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DEST = REPO / ".runtime/f011-cycle14-package/company-outlook-cycles-01-14.zip"


def permitted(manifest, current):
    entries = {}
    for line in manifest.read_text().splitlines():
        digest, name = line.split("  ", 1)
        if current and Path(name).is_absolute():
            raise ValueError(name)
        file = (manifest.parent / name).absolute()
        path = file.resolve(strict=True)
        if file.is_symlink() or path != Path(file).parent.resolve() / file.name:
            raise ValueError(name)
        if not path.is_relative_to(HERE.parent) or path.is_relative_to(HERE) != current:
            raise ValueError("Outside the research area")
        if current and path != file:
            raise ValueError(name)
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(name)
        if ".ruff_cache" in path.parts:
            continue
        key = path.relative_to(REPO).as_posix()
        if key in entries:
            raise ValueError(name)
        entries[key] = digest
    return entries


def run():
    earlier = permitted(HERE / "qa/prior.sha256", False)
    if len(earlier) != 1896:
        raise ValueError("Different earlier evidence inventory")
    manifest = HERE / "checksums.sha256"
    current = permitted(manifest, True)
    current[manifest.relative_to(REPO).as_posix()] = sha256(
        manifest.read_bytes()
    ).hexdigest()
    members = earlier | current
    DEST.parent.mkdir(exist_ok=True, parents=True)
    if not DEST.exists():
        with ZipFile(DEST, "x", compression=ZIP_DEFLATED) as archive:
            for name in sorted(members):
                info = ZipInfo(name, (2026, 12, 14, 0, 0, 0))
                info.create_system = 3
                runfile = name.endswith((".sh", "/runner/google-chrome"))
                info.external_attr = (0o100755 if runfile else 0o100644) << 16
                archive.writestr(
                    info,
                    (REPO / name).read_bytes(),
                    compress_type=ZIP_DEFLATED,
                    compresslevel=6,
                )
    with ZipFile(DEST) as archive:
        if sorted(members) != archive.namelist():
            raise ValueError("Unexpected package inventory")
        for name, expected in members.items():
            if sha256(archive.read(name)).hexdigest() != expected:
                raise ValueError(name)
    checksum = sha256(DEST.read_bytes()).hexdigest() + "  " + DEST.name + "\n"
    received = DEST.with_suffix(".sha256")
    if not received.exists():
        with received.open("x") as out:
            out.write(checksum)
    if received.read_text() != checksum:
        raise ValueError("Archive checksum mismatch")
    print(
        len(members), "verified members", DEST.stat().st_size, "bytes", checksum.strip()
    )


if __name__ == "__main__":
    run()
