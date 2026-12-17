"""Build the standalone Codex skill from an explicit allowlist and check every byte."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[3]
NAME = "buffett-davidi-analysis"
SKILLS = ROOT / ".agents/skills"
FILES = ("SKILL.md", "agents/openai.yaml", "references/israel.md")


def package():
    data = {}
    for file in FILES:
        path = SKILLS / NAME / file
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(SKILLS / NAME):
            raise ValueError(file)
        data[f"{NAME}/{file}"] = path.read_bytes()
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        for key, content in data.items():
            entry = ZipInfo(key, (2026, 12, 15, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, content, compress_type=ZIP_DEFLATED)
    with ZipFile(buffer, "r") as z:
        if z.namelist() != list(data) or any(z.read(k) != v for k, v in data.items()):
            raise ValueError("Archive differs from the skill")
    return buffer.getvalue()


if __name__ == "__main__":
    out = ROOT / ".runtime/f011-cycle15-package" / (NAME + ".zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    content = package()
    if not out.exists():
        with out.open("xb") as f:
            f.write(content)
    if out.read_bytes() != content:
        raise ValueError("Existing package differs from the local version")
    print(sha256(content).hexdigest(), out.relative_to(ROOT))
