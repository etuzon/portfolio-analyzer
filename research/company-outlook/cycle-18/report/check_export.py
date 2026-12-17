"""Read-only checks of the portable bundle and escaping, using only Python's standard library."""

import base64
import hashlib
import json
import re
import unittest

from export import HERE, build, bundle, study_json


class ExportChecks(unittest.TestCase):
    def test_snapshot(self):
        actual = (HERE / "complete.html").read_text(encoding="utf-8")
        self.assertTrue(actual == build(), "Run export.py again after changing report inputs")
        self.assertNotRegex(actual, r'<script\s+src=|<link\s+rel="stylesheet"')
        self.assertEqual(len(re.findall(r"</script\s*>", actual, re.I)), 2)
        code = re.search(r"<script>(.*?)</script>", actual, re.S)[1]
        digest = base64.b64encode(hashlib.sha256(code.encode("utf-8")).digest()).decode("ascii")
        self.assertIn(f"script-src 'sha256-{digest}'", actual)
        self.assertNotIn("script-src 'unsafe-inline'", actual)

    def test_text_round_trip(self):
        raw_text = '</ScRiPt><script id="injected">alert(1)</script><!-- & \u2028\u2029 עברית'
        study = {"groups": [raw_text], "cases": [], "label": raw_text}
        assignment = "window.STUDY=" + json.dumps(study, ensure_ascii=False) + ";"
        result = bundle((HERE / "index.html").read_text(encoding="utf-8"),
                        assignment, "const tag='</script><script><!--';", "a::after{content:'</style>'}")
        self.assertEqual(len(re.findall(r"</script\s*>", result, re.I)), 2)
        self.assertEqual(len(re.findall(r"</style\s*>", result, re.I)), 1)
        self.assertNotIn('id="injected"', result)
        self.assertNotIn('<!--', result)
        stored = re.search(r'<script id="study-data" type="application/json">(.*?)</script>', result, re.S)[1]
        self.assertEqual(json.loads(stored), study)

    def test_no_executable_data(self):
        for raw in ['window.STUDY={"cases":[],"groups":[1]}; alert(1);',
                    'window.STUDY={"cases":[],"groups":[NaN]};',
                    'window.STUDY={"cases":[],"groups":[1]}; window.STUDY={};',
                    'window.STUDY={"cases":[]};']:
            with self.assertRaises(ValueError):
                study_json(raw)


if __name__ == "__main__":
    unittest.main()
