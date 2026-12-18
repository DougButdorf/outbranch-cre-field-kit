import json
import unittest
from datetime import date
from pathlib import Path
from qualify import qualify

rows = json.loads(Path(__file__).with_name("example.json").read_text())
base = rows[0]


def check(data):
    return qualify(data, "Demo", "office", date(2026, 12, 16))


class Coverage(unittest.TestCase):
    def test_example(self):
        self.assertEqual(check(rows), dict(count=1, ids=["demo-1"], status="thin"))

    def test_duplicate_with_withdrawal(self):
        self.assertEqual(check([base, dict(base, active=False)])["count"], 0)

    def test_padded_withdrawal(self):
        self.assertEqual(check([base, dict(base, id=" demo-1 ", active=False)])["count"], 0)

    def test_exclusions(self):
        for key, val in [("authorized", "true"), ("identity_verified", 1),
                         ("active", False), ("checked", "2026-12-17"),
                         ("checked", None), ("use", "land"), ("territory", "Other")]:
            self.assertEqual(check([{**base, key: val}])["count"], 0)

    def test_threshold(self):
        self.assertEqual(check([dict(base, id=i, checked="2026-12-02") for i in "cab"]),
                         dict(count=3, ids=list("abc"), status="sufficient"))

    def test_invalid_document(self):
        with self.assertRaises(ValueError):
            check({})
