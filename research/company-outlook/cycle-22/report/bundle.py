"""Create an offline single-file edition after generating data.js."""
import re
from pathlib import Path

here = Path(__file__).resolve().parent
html = (here / "index.html").read_text(encoding="utf-8")
style = (here / "style.css").read_text(encoding="utf-8")
html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>{style}</style>")
for filename in ("data.js", "app.js"):
    source = (here / filename).read_text(encoding="utf-8")
    source = re.sub(r"</script", r"<\\/script", source, flags=re.IGNORECASE)
    html = html.replace(f'<script src="{filename}"></script>', f"<script>{source}</script>")
(here / "standalone.html").write_text(html, encoding="utf-8")
