import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_trade_pages as g  # noqa: E402

DATE, SHA = "2026-12-18", "abc1234"
RECORD = {"id": "REC-1", "status": "Active"}


def entry(status, redistribution):
    return {"id": "x", "publisher": "Publisher", "url": "https://example.test/s.json", "signal": "a signal",
            "status": status, "redistribution": redistribution, "id_field": "id", "county_resolution": "source_county_field"}


def signal(source_id, county="Onondaga"):
    return {
        "schema_version": "outbranch.trade_signal.v0", "signal_id": source_id + ":REC-1", "synthetic": False,
        "jurisdiction": "US-NY", "county": county, "locality": "Example Town", "address": "1 Main Street", "geo": None,
        "trades": ["hvac_mep"], "signal_type": "permit_issued", "event_date": "2026-01-02",
        "why_now": "A permit REC-1 was issued 2026-01-02.",
        "observed": ["Facility name: ACME WORKS", "Permit issue date: 2026-01-02", "Site line: call (315) 555-0100"],
        "inferred": {"demand": "Service", "basis": "Permits imply equipment", "confidence": "low"},
        "next_step": "Read the permit.", "caveat": "demand signal, not a confirmed buyer", "media": [],
        "phone": "(315) 555-0100", "contact_email": "info@example.com",
        "receipt": {"source_id": source_id, "source_url": "https://example.test/s.json",
                    "record_url": "https://example.test/s.json?id=REC-1", "record_id": "REC-1",
                    "retrieved_at": "2026-12-18T00:00:00+00:00", "content_sha256": g.canonical_sha256(RECORD),
                    "redistribution": "verified"},
    }


VERIFIED, UNCHECKED, RESTRICTED = "us_ny.verified", "us_ny.unchecked", "us_ny.restricted"
CATALOG = {VERIFIED: entry("active", "verified"), UNCHECKED: entry("active", "to_verify"),
           RESTRICTED: entry("restricted", "to_verify")}
FIXTURE = {"signals": {}, "records": {"https://example.test/s.json?id=REC-1": [RECORD]}}
for _sid in CATALOG:
    FIXTURE["signals"][_sid + "|Onondaga"] = [signal(_sid)]
    FIXTURE["signals"][_sid] = [signal(_sid), signal(_sid, "Albany")]
MARKETS = [{"jurisdiction": "US-NY", "counties": ["Onondaga", "Albany", "Hamilton"],
            "priority_regions": [{"name": "Central", "counties": ["Onondaga"]}]}]


def example(sid, runner=None):
    return "\n".join(g.render_example(sid, "Onondaga", "Get me leads.", CATALOG, runner or g.Offline(FIXTURE), DATE, SHA))


class ScrubTest(unittest.TestCase):
    def test_removes_contact_keys_and_patterns_from_anything(self):
        out = g.scrub({"phone": "x", "keep": "call (315) 555-0100 or write info@example.com",
                       "nested": [{"contact_email": "y", "note": "Nothing here."}], "contract_number": "7"})
        self.assertEqual(sorted(out), ["contract_number", "keep", "nested"])
        self.assertNotIn("555-0100", out["keep"])
        self.assertNotIn("example.com", out["keep"])
        self.assertEqual(out["nested"], [{"note": "Nothing here."}])


class ExampleTest(unittest.TestCase):
    def test_restricted_source_gets_no_example(self):
        text = example(RESTRICTED)
        self.assertIn("restricted", text)
        self.assertNotIn(g.TICK * 3, text)
        for needle in ("1 Main Street", "ACME WORKS", "REC-1", "2026-01-02"):
            self.assertNotIn(needle, text)

    def test_to_verify_source_prints_command_and_receipt_only(self):
        text = example(UNCHECKED)
        self.assertIn("python3 -m connectors." + UNCHECKED + " --county Onondaga --limit 1", text)
        self.assertIn('"record_id": "REC-1"', text)
        self.assertIn("to_verify", text)
        self.assertIn("matched", text)
        for needle in ("1 Main Street", "ACME WORKS", "Example Town", "2026-01-02", "Service", "Read the permit"):
            self.assertNotIn(needle, text)

    def test_verified_source_prints_output_without_contact_details(self):
        text = example(VERIFIED)
        self.assertIn("1 Main Street", text)
        self.assertIn("ACME WORKS", text)
        for needle in ("555-0100", "example.com", "phone", "contact_email"):
            self.assertNotIn(needle, text)
        body = text.split(g.TICK * 3 + "json")[1].split(g.TICK * 3)[0]
        printed = json.loads(body)[0]
        self.assertNotIn("phone", printed)
        self.assertNotIn("contact_email", printed)

    def test_receipt_check_reports_a_mismatch(self):
        fixture = {"signals": FIXTURE["signals"], "records": {"https://example.test/s.json?id=REC-1": [{"id": "REC-1", "status": "Changed"}]}}
        text = example(VERIFIED, g.Offline(fixture))
        self.assertIn("did NOT match", text)

    def test_unknown_source_is_refused(self):
        with self.assertRaises(SystemExit):
            example("us_ny.made_up")


class BlocksTest(unittest.TestCase):
    def test_sources_table_comes_from_the_catalog(self):
        table = "\n".join(g.render_sources([RESTRICTED, VERIFIED], CATALOG))
        self.assertIn(g.code("restricted"), table)
        self.assertIn(g.code("to_verify"), table)
        self.assertIn(g.code("verified"), table)

    def test_status_line_comes_from_the_catalog(self):
        status = "\n".join(g.render_status([VERIFIED, RESTRICTED], CATALOG, DATE, SHA))
        self.assertIn("is " + g.code("active") + " with reuse terms " + g.code("verified"), status)
        self.assertIn("A restricted source gets no worked example", status)

    def test_coverage_skips_restricted_and_counts_the_rest(self):
        text = "\n".join(g.render_coverage([VERIFIED, RESTRICTED], CATALOG, g.Offline(FIXTURE), MARKETS, DATE, SHA))
        self.assertNotIn(RESTRICTED, text)
        self.assertIn(g.code(VERIFIED) + ": 2 signals in 2 of the 3 counties", text)
        self.assertIn("Onondaga 1", text)
        self.assertIn("Hamilton", text)  # thin: no signals

    def test_update_page_fills_blocks_and_leaves_prose(self):
        page = ("# Title\n\nProse stays.\n\n"
                "<!-- outbranch:status " + VERIFIED + " -->\nstale status\n<!-- /outbranch:status -->\n\n"
                "## Work\n\n<!-- outbranch:example source=" + UNCHECKED + " county=Onondaga prompt=\"Get me leads.\" -->old\n"
                "<!-- /outbranch:example -->\n\nAfter.\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trade.md"
            path.write_text(page, encoding="utf-8")
            runner = g.Offline(FIXTURE)
            self.assertTrue(g.update_page(path, CATALOG, runner, MARKETS, DATE, SHA))
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("# Title\n\nProse stays.\n\n"))
            self.assertTrue(text.endswith("After.\n"))
            self.assertNotIn("stale status", text)
            self.assertNotIn(">old\n", text)
            self.assertIn("to_verify", text)
            self.assertNotIn("ACME WORKS", text)
            self.assertFalse(g.update_page(path, CATALOG, runner, MARKETS, DATE, SHA))

    def test_page_without_blocks_is_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plain.md"
            path.write_text("# Nothing generated\n", encoding="utf-8")
            self.assertFalse(g.update_page(path, CATALOG, g.Offline(FIXTURE), MARKETS, DATE, SHA))
            self.assertEqual(path.read_text(encoding="utf-8"), "# Nothing generated\n")


if __name__ == "__main__":
    unittest.main()
