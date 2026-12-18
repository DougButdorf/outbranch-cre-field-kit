import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import validate  # noqa: E402


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.sources = validate.load(ROOT / "connectors/sources.json")
        self.markets = validate.load(ROOT / "coverage/markets.json")
        self.examples = validate.load(ROOT / "examples/signals.example.json")
        self.errors, self.ids = validate.check_catalog(self.sources, self.markets)

    def test_catalog_is_consistent(self):
        self.assertEqual(self.errors, [])

    def test_examples_pass_and_are_synthetic(self):
        for sig in self.examples:
            self.assertEqual(validate.check_signal(sig, self.ids), [])
            self.assertTrue(sig["synthetic"])

    def test_ny_focus_is_57_counties_without_nyc(self):
        ny = next(m for m in self.markets["markets"] if m["jurisdiction"] == "US-NY")
        self.assertEqual(ny["coverage_tier"], "focus")
        self.assertEqual(len(set(ny["counties"])), 57)
        self.assertFalse(set(ny["counties"]) & set(ny["excluded"]))
        for region in ny["priority_regions"]:
            self.assertTrue(set(region["counties"]) <= set(ny["counties"]))

    def test_rejects_missing_caveat_probability_and_unknown_source(self):
        sig = copy.deepcopy(self.examples[0])
        sig["caveat"] = "hot lead"
        sig["inferred"]["confidence"] = 0.9
        sig["receipt"]["source_id"] = "made_up"
        errs = " ".join(validate.check_signal(sig, self.ids))
        for needle in ("caveat", "confidence", "made_up"):
            self.assertIn(needle, errs)

    def test_rejects_empty_observed_and_bad_hash(self):
        sig = copy.deepcopy(self.examples[0])
        sig["observed"] = []
        sig["receipt"]["content_sha256"] = "abc"
        errs = " ".join(validate.check_signal(sig, self.ids))
        self.assertIn("observed", errs)
        self.assertIn("content_sha256", errs)

    def test_rejects_unknown_trade_and_status(self):
        bad = copy.deepcopy(self.sources)
        bad["sources"][0]["trades"] = ["made_up_trade"]
        bad["sources"][0]["status"] = "live"
        errs = " ".join(validate.check_catalog(bad, self.markets)[0])
        self.assertIn("made_up_trade", errs)
        self.assertIn("status", errs)

    def test_nothing_is_active_until_a_connector_ships(self):
        for s in self.sources["sources"]:
            if s["status"] == "active":
                mod = ROOT / "connectors" / s["id"].split(".")[0] / (s["id"].split(".", 1)[1] + ".py")
                self.assertTrue(mod.exists(), f"{s['id']} is active but {mod} is missing")

    def test_rejects_real_signal_from_restricted_source(self):
        """Cached or exported cooling-tower signals must not pass any boundary (Lando, 2026-12-18)."""
        sig = copy.deepcopy(self.examples[0])
        sig["synthetic"] = False
        sig["signal_id"] = "us_ny.doh_cooling_towers:30"
        sig["receipt"]["source_id"] = "us_ny.doh_cooling_towers"
        sig["receipt"]["redistribution"] = "to_verify"
        errs = " ".join(validate.check_signal(sig, self.ids))
        self.assertIn("restricted", errs)
        sig["synthetic"] = True
        self.assertNotIn("restricted", " ".join(validate.check_signal(sig, self.ids)))

    def test_schema_file_is_valid_json_and_lists_required_fields(self):
        schema = json.loads((ROOT / "schema/trade_signal.v0.schema.json").read_text())
        for k in ("why_now", "observed", "inferred", "next_step", "receipt"):
            self.assertIn(k, schema["required"])


if __name__ == "__main__":
    unittest.main()
