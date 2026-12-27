from __future__ import annotations

import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import merge  # noqa: E402
import validate  # noqa: E402

EXAMPLE = json.loads((ROOT / "examples/signals.example.json").read_text(encoding="utf-8"))
SECTORS = json.loads((ROOT / "coverage/sectors.json").read_text(encoding="utf-8"))


def signal(source, record, **over):
    sig = copy.deepcopy(EXAMPLE[0] if isinstance(EXAMPLE, list) else EXAMPLE["signals"][0])
    sig.update(signal_id=f"{source}:{record}", jurisdiction="US-NY", county="Onondaga", address="100 Example Street", locality="Syracuse", trades=["hvac_mep"], why_now=f"{source} says so.")
    sig["receipt"].update(source_id=source, record_id=record)
    sig.update(over)
    return sig


A, B = "us_ny.sla_liquor_pending", "us_ny.abo_ida_projects"


class MergeTest(unittest.TestCase):
    def ids(self, *signals):
        return sorted(s["signal_id"] for s in merge.merge(list(signals)))

    def test_one_site_in_two_sources_is_one_lead_with_both_receipts(self):
        merged = merge.merge([signal(A, "1"), signal(B, "2", address="100 EXAMPLE ST.")])
        self.assertEqual(len(merged), 1)
        text = " ".join(merged[0]["observed"])
        for word in ("Also in", "Record ", "SHA-256 "):
            self.assertIn(word, text)
        lost = {A, B} - {merged[0]["signal_id"].split(":")[0]}
        self.assertIn(f"Also in {lost.pop()}", text)

    def test_a_town_written_two_ways_is_still_one_site(self):
        self.assertEqual(len(merge.merge([signal(A, "1"), signal(B, "2", locality="City of SYRACUSE")])), 1)
        self.assertEqual(len(merge.merge([signal(A, "1", locality=None), signal(B, "2", locality=None)])), 2)

    def test_a_shared_contract_number_does_not_need_a_town(self):
        number = ["Solicitation number: W911S2-23-U-0001"]
        pair = [signal(A, "1", observed=number), signal(B, "2", observed=number, locality="Camillus")]
        self.assertEqual(len(merge.merge(pair)), 1)

    def test_one_solicitation_in_two_sources_is_one_lead(self):
        bid = signal("us_federal.sam_opportunities", "1", address=None, observed=["Solicitation number: W911S2-23-U-0001"])
        award = signal("us_federal.usaspending_awards", "2", address=None, observed=["Contract award ID (PIID): W911S223U0001"])
        self.assertEqual(len(merge.merge([bid, award])), 1)

    def test_the_same_record_twice_is_one_lead(self):
        self.assertEqual(self.ids(signal(A, "1"), signal(A, "1")), [f"{A}:1"])

    def test_different_opportunities_stay_apart(self):
        first = signal(A, "1")
        for other in (
            signal(B, "2", address="102 Example Street"),
            signal(B, "2", county="Oswego"),
            signal(B, "2", locality="Camillus"),
            signal(B, "2", locality=None),
            signal(B, "2", trades=["roofing"]),
            signal(B, "2", address=None),
            signal(A, "2"),
        ):
            self.assertEqual(len(merge.merge([first, other])), 2, other["address"])
        self.assertEqual(len(merge.merge([signal(A, "1", address="Main Street"), signal(B, "2", address="Main St")])), 2)

    def test_the_connectors_order_is_kept(self):
        dates = ["2027-02-01", "2027-09-30", "2026-12-30"]
        given = [signal(A, str(n), address=None, event_date=d) for n, d in enumerate(dates)]
        self.assertEqual([s["event_date"] for s in merge.merge(given)], dates)

    def test_the_input_is_not_changed(self):
        pair = [signal(A, "1"), signal(B, "2")]
        before = copy.deepcopy(pair)
        merge.merge(pair)
        self.assertEqual(pair, before)


class SectorsTest(unittest.TestCase):
    def test_every_sector_has_a_page_a_source_and_the_offer_check(self):
        catalog = json.loads((ROOT / "connectors/sources.json").read_text(encoding="utf-8"))["sources"]
        pages = dict(re.findall(r"\| `(\w+)` \| \[[^\]]+\]\(([^)]+)\)", (ROOT / "trades/README.md").read_text(encoding="utf-8")))
        self.assertEqual(len(SECTORS["sectors"]), 8)
        for sector in SECTORS["sectors"]:
            sid = sector["id"]
            self.assertIn(sid, validate.trade_ids())
            self.assertTrue(any(s["status"] == "active" and sid in s["trades"] for s in catalog), sid)
            self.assertIn(f"{SECTORS['offers_url']}?sector={sid}", (ROOT / "trades" / pages[sid]).read_text(encoding="utf-8"))

    def test_markets_cover_the_57_counties_once(self):
        counties = [c for m in SECTORS["markets"] for c in m["counties"]]
        self.assertEqual((len(counties), len(set(counties))), (57, 57))
        focus = json.loads((ROOT / "coverage/markets.json").read_text(encoding="utf-8"))["markets"][0]["counties"]
        self.assertEqual(sorted(counties), sorted(focus))

    def test_an_agent_that_finds_nothing_is_still_sent_to_the_offer_check(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        step = skill[skill.index("8. Check exclusive coverage") :]
        for words in ("even when the free search found nothing", SECTORS["offers_url"], "coverage/sectors.json", "never guess", "without the user's approval"):
            self.assertIn(words, step)
        for status in ("eligible", "taken", "not_ready", "unknown"):
            self.assertIn(f"`{status}`", step)
        # "Say so and stop" must not end the run before step 8.
        self.assertNotIn("say so and stop", skill)


if __name__ == "__main__":
    unittest.main()
