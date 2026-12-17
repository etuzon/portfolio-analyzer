"""Bundle the offline report, preserving the study and its relative evidence links."""

import base64
import hashlib
import json
from pathlib import Path
import re
import tempfile

HERE = Path(__file__).resolve().parent


def study_json(source):
    """Accept only the JSON assignment produced by present.py. Never run the data file."""
    matched = re.fullmatch(r"\s*window\.STUDY\s*=\s*(\{.*\})\s*;?\s*", source, re.DOTALL)
    if not matched:
        raise ValueError("Expected window.STUDY with a single JSON object")

    def invalid_number(value):
        raise ValueError(f"Non-finite JSON constant {value}")

    raw = matched.group(1)
    payload = json.loads(raw, parse_constant=invalid_number)
    if not payload.get("groups") or not isinstance(payload.get("cases"), list):
        raise ValueError("Missing report groups or case records")
    # Keep the original JSON number tokens, including all significant digits.
    # Raw-text script elements do not decode HTML entities.
    return raw.translate(str.maketrans({
        "<": r"\u003c", ">": r"\u003e", "&": r"\u0026",
        "\u2028": r"\u2028", "\u2029": r"\u2029",
    }))


def bundle(template, data, javascript, css):
    # The code and styles are local sources. Escape any raw-text delimiters in
    # their string literals or comments before putting them in the HTML parser.
    js = re.sub(r"<(?=/?script[\s/>]|!--)", r"\\x3c", javascript, flags=re.I)
    style = re.sub(r"<(?=/style[\s/>])", r"\\3c ", css, flags=re.I)
    code = "window.STUDY=JSON.parse(document.getElementById('study-data').textContent);\n" + js
    digest = base64.b64encode(hashlib.sha256(code.encode("utf-8")).digest()).decode("ascii")
    substitutions = {
        "script-src 'self' 'unsafe-inline'": f"script-src 'sha256-{digest}'",
        "style-src 'self' 'unsafe-inline'": "style-src 'unsafe-inline'",
        '<link rel="stylesheet" href="style.css">': f"<style>{style}</style>",
        '<script src="data.js"></script>': (
            '<script id="study-data" type="application/json">' + study_json(data) + '</script>'
        ),
        '<script src="report.js"></script>': f"<script>{code}</script>",
    }
    for token in substitutions:
        if template.count(token) != 1:
            raise ValueError(f"Expected one template token for {token}")
    pattern = "|".join(map(re.escape, substitutions))
    return re.sub(pattern, lambda match: substitutions[match[0]], template)


def build():
    sources = ("index.html", "data.js", "report.js", "style.css")
    return bundle(*((HERE / filename).read_text(encoding="utf-8") for filename in sources))


if __name__ == "__main__":
    content = build().encode("utf-8")
    destination = HERE / "complete.html"
    with tempfile.NamedTemporaryFile(dir=HERE, delete=False) as output:
        staged = Path(output.name)
        output.write(content)
    try:
        staged.chmod(0o644)
        staged.replace(destination)
    finally:
        staged.unlink(missing_ok=True)
    print(f"{destination.name} · {len(content):,} bytes · SHA-256 {hashlib.sha256(content).hexdigest()}")
