"""Run standalone with python3 -B test_peers.py in the peers folder."""
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from evidence import resolve, draw, checked_inputs, HERE
from review import read, base_records, FIELDS, ratio


def fact(value, **attrs):
    x = ET.Element("n", attrs)
    x.text = value
    return x


class PeerChecks(unittest.TestCase):
    def test_sample(self):
        members, _ = checked_inputs()
        self.assertEqual(Counter(m["cohort"] for m in members.values()), {"new": 129, "foreign": 63})
        rows = read("sample.csv")
        self.assertEqual([list(r.values()) for r in rows], [[str(x) for x in g] for g in draw()])
        self.assertEqual(len({i for g in draw() for i in g[4:7]}), 36)

    def test_ledger(self):
        screen = read("screen.csv")
        self.assertEqual(len(screen), 192)
        hits = {(x["cik"], y) for x in screen for y in x["other_names"].split("|") if y}
        self.assertEqual(len(hits), 12)
        self.assertEqual(hits, {(x["cik"], x["mentions"]) for x in read("links.csv")})
        anchors = {(x["cik"], x["offset"]) for x in read("anchors.csv")}
        for x in read("links.csv"):
            self.assertIn((x["cik"], x["offset"]), anchors)
        for x in screen:
            if x["reviewed"] == "1":
                self.assertIn(x["cik"], {k for k, _ in anchors})
            for col in ("cfo", "capex", "financing", "current_ltd", "noncurrent_ltd"):
                self.assertEqual(bool(x[col]), x[col+"_status"] == "reported")

    def test_pairs(self):
        rows = read("pairs.csv")
        self.assertEqual(Counter(r["grade"] for r in rows), {"A": 1, "B": 8, "X": 15})
        for base, row in zip(base_records(), rows, strict=True):
            self.assertTrue(all(row[k] == v for k, v in base.items()))
            for name in FIELDS:
                if name.endswith("_he"):
                    self.assertRegex(row[name], "[א-ת]")
                else:
                    self.assertNotRegex(row[name], "[א-ת]")
        members, _ = checked_inputs()
        x = members[rows[0]["target"]]
        with self.assertRaises(ValueError):
            ratio(x, dict(x, annual_sales="0"))
        with self.assertRaises(ValueError):
            ratio(x, dict(x, currency="CNY"))

    def test_blind_challenge(self):
        second = read(HERE.parent / "finance" / "second.csv")
        first = {(r["target"],r["peer"]): r["grade"] for r in read("pairs.csv")}
        expected = {(g[4], p) for i,g in enumerate(draw()) if i in (0,3,6) for p in g[5:7]}
        other = {(r["target"],r["peer"]): r["grade"] for r in second}
        self.assertEqual(set(other), expected)
        differences = [(a,b,first[a,b],other[a,b]) for a,b in expected if first[a,b] != other[a,b]]
        self.assertEqual(differences, [("0001341170","0001318885","B","X")])

    def test_facts(self):
        self.assertEqual(resolve([]), ("","absent"))
        self.assertEqual(resolve([(False,fact("7"))]), ("","wrong_scope_date_or_unit"))
        self.assertEqual(resolve([(True,fact("0"))]), ("0","reported"))
        self.assertEqual(resolve([(True,fact("nan"))]), ("","unreadable"))
        self.assertEqual(resolve([(True,fact("85",scale="3")), (True,fact("0.1",scale="6"))]), ("","conflict"))
        self.assertEqual(resolve([(True,fact("1,234",sign="-",scale="3"))]), ("-1234000","reported"))
        self.assertEqual(resolve([(True,fact("—",format="ixt:fixed-zero"))]), ("0","reported"))


if __name__ == "__main__":
    unittest.main()
