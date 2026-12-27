from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import merge  # noqa: E402
import validate  # noqa: E402
from connectors.us_federal import sam_opportunities, usaspending_awards  # noqa: E402

NOW = "2026-12-27T00:00:00Z"
OPEN = {"extent_competed": "A", "extent_competed_description": "FULL AND OPEN COMPETITION", "type_set_aside": "NONE", "type_set_aside_description": "NO SET ASIDE USED."}
LAW = {
    "extent_competed": "B", "extent_competed_description": "NOT AVAILABLE FOR COMPETITION",
    "other_than_full_and_open": "OTH", "other_than_full_and_open_description": "AUTHORIZED BY STATUTE (FAR 6.302-5(A)(2)(I))",
}


def award(tx=OPEN, potential="2027-04-30 00:00:00", **over):
    record = {
        "generated_unique_award_id": "SYN_1", "piid": "SYN-PIID-1", "date_signed": "2023-01-01",
        "period_of_performance": {"start_date": "2023-01-01", "end_date": "2027-04-30", "potential_end_date": potential},
        "place_of_performance": {"state_code": "NY", "county_name": "Onondaga", "city_name": "SYRACUSE", "address_line1": "100 Example Street"},
        "latest_transaction_contract_data": {"naics": "561720", "product_or_service_code": "S201", **tx},
    }
    record.update(over)
    search = lambda url, body: {"results": [{"generated_internal_id": "SYN_1", "End Date": "2027-04-30"}], "page_metadata": {"hasNext": False}}
    found = list(usaspending_awards.fetch(
        state="NY", ends_by="2027-12-27", search_fetcher=search, detail_fetcher=lambda url: record, retrieved_at=NOW, synthetic=True
    ))
    assert len(found) == 1, "the record is always kept"
    return found[0]


def codes(sig):
    return sig["inferred"]["basis"].split("Rebid check: ", 1)[1].split(".", 1)[0].split(", ")


class RebidCheckTest(unittest.TestCase):
    def test_each_case_keeps_the_record_and_gives_its_own_reason(self):
        cases = {
            "really open competition": (award(), ["competed_before"], "it may be competed again", "FULL AND OPEN COMPETITION"),
            "restricted by law": (award(LAW), ["restricted_by_law"], "a law let the agency", "AUTHORIZED BY STATUTE"),
            "not competed, other reason": (
                award({"extent_competed": "C", "extent_competed_description": "NOT COMPETED", "other_than_full_and_open": "URG", "other_than_full_and_open_description": "URGENCY (FAR 6.302-2)"}),
                ["not_competed"], "without competition last time", "URGENCY",
            ),
            "unused option": (award(potential="2030-04-30 00:00:00"), ["option_time_left", "competed_before"], "can extend it without a new competition", "Could be extended to: 2030-04-30"),
            "one-time work": (award({**OPEN, "product_or_service_code": "Z2AA"}), ["one_time_work", "competed_before"], "one-time work", "FULL AND OPEN"),
            "nothing recorded": (award({}, potential=None), ["unknown"], "does not make clear how it was awarded", "not stated in this record"),
            "a code we don't know": (award({"extent_competed": "X9"}), ["unknown"], "does not make clear how it was awarded", "X9"),
        }
        for name, (sig, expected, demand, fact) in cases.items():
            with self.subTest(name):
                self.assertEqual(codes(sig), expected)
                self.assertIn(demand, sig["inferred"]["demand"])
                self.assertTrue(any(fact in line for line in sig["observed"]), sig["observed"])
                self.assertEqual(sig["inferred"]["confidence"], "low")
                self.assertEqual(validate.check_signal(sig, {"us_federal.usaspending_awards"}, name), [])

    def test_an_unfamiliar_code_is_shown_and_proves_nothing(self):
        for name in ("fair_opportunity_limited", "other_than_full_and_open", "extent_competed", "type_set_aside"):
            for base in ({}, OPEN):
                with self.subTest(name, base=bool(base)):
                    sig = award({**base, name: "ZZZ", f"{name}_description": "SOMETHING NEW"})
                    self.assertEqual(codes(sig), ["unknown"])
                    self.assertIn("SOMETHING NEW", sig["inferred"]["basis"])
                    self.assertTrue(any("SOMETHING NEW" in line for line in sig["observed"]))
                    self.assertNotIn("not competed", json.dumps(sig["inferred"]))
        # The word "statute" in a code we don't know is not a finding either.
        self.assertEqual(codes(award({"other_than_full_and_open": "ZZZ", "other_than_full_and_open_description": "SOME STATUTE"})), ["unknown"])
        # What is known still counts beside what isn't.
        self.assertEqual(codes(award({**LAW, "type_set_aside": "ZZZ"})), ["restricted_by_law", "unknown"])

    def test_known_codes_keep_their_meaning_and_contradictions_are_unknown(self):
        self.assertEqual(codes(award({"other_than_full_and_open": "ONE"})), ["not_competed"])
        self.assertEqual(codes(award({**OPEN, "fair_opportunity_limited": "FOO"})), ["not_competed"])
        self.assertEqual(codes(award({**OPEN, "fair_opportunity_limited": "CSA"})), ["competed_before"])
        self.assertEqual(codes(award({**OPEN, "other_than_full_and_open": "URG"})), ["unknown"])
        self.assertEqual(codes(award({**OPEN, "other_than_full_and_open": "OTH"})), ["unknown"])

    def test_reasons_add_up_and_the_strictest_leads(self):
        sig = award({**LAW, "type_set_aside": "8AN", "type_set_aside_description": "8(A) SOLE SOURCE"}, potential="2030-01-12 00:00:00")
        self.assertEqual(codes(sig), ["restricted_by_law", "option_time_left", "set_aside"])
        self.assertIn("a law let the agency", sig["inferred"]["demand"])
        self.assertTrue(any("8(A) SOLE SOURCE" in line for line in sig["observed"]))

    def test_an_order_says_what_its_record_cannot_show(self):
        parent = {"parent_award": {"piid": "SYN-IDV-1", "multiple_or_single_aw_desc": "MULTIPLE AWARD"}}
        fair = {**OPEN, "fair_opportunity_limited": "FAIR", "fair_opportunity_limited_description": "FAIR OPPORTUNITY GIVEN"}
        self.assertEqual(codes(award(fair, **parent)), ["order_under_contract", "competed_before"])
        # The larger contract was competed, but this order was not offered around.
        urgent = {**OPEN, "fair_opportunity_limited": "URG", "fair_opportunity_limited_description": "URGENCY"}
        self.assertEqual(codes(award(urgent, **parent)), ["not_competed", "order_under_contract"])
        law = {**OPEN, "fair_opportunity_limited": "OSA", "fair_opportunity_limited_description": "OTHER STATUTORY AUTHORITY"}
        self.assertEqual(codes(award(law, **parent)), ["restricted_by_law", "order_under_contract"])
        self.assertIn("any option time there is not shown here", award(fair, **parent)["inferred"]["basis"])

    def test_no_award_is_ever_called_an_open_bid(self):
        for sig in (award(), award(LAW), award({}), award(potential="2030-01-01")):
            self.assertEqual(sig["signal_type"], "federal_contract_award")
            self.assertTrue(sig["inferred"]["demand"].endswith("This is not an open bid."))
            self.assertIn("Without one, there is nothing to bid on.", sig["next_step"])
            self.assertIn("not the next one", sig["inferred"]["basis"])
            self.assertNotRegex(sig["why_now"].lower(), r"bid|open|active")

    def notice(self, **over):
        columns = {
            "NoticeId": "syn-n1", "Title": "Synthetic custodial services", "Sol#": "SYN-PIID-1", "Department/Ind.Agency": "DEPARTMENT OF EXAMPLE AFFAIRS",
            "PostedDate": "2026-12-17 12:00:00", "Type": "Solicitation", "BaseType": "Solicitation", "ResponseDeadLine": "2027-01-15T17:00:00-05:00",
            "NaicsCode": "561720", "PopCity": "Syracuse", "PopState": "NY", "PopZip": "13202", "Active": "Yes", **over,
        }
        sig = sam_opportunities.normalize_row(columns, retrieved_at=NOW, synthetic=True)
        self.assertEqual(validate.check_signal(sig, {"us_federal.sam_opportunities"}, "notice"), [])
        return sig

    def test_only_a_request_for_bids_with_time_left_is_an_open_bid(self):
        for kind in ("Solicitation", "Combined Synopsis/Solicitation"):
            sig = self.notice(Type=kind)
            self.assertEqual(sig["signal_type"], "federal_open_bid")
            self.assertIn("asking for bids on this work now", sig["inferred"]["demand"])
        for kind, says in (
            ("Sources Sought", "It is not asking for bids."), ("Presolicitation", "It is not asking for them yet."),
            ("Special Notice", "It is not a request for bids."), ("Something New", "can't say whether bids are wanted"), ("", "can't say whether bids are wanted"),
        ):
            with self.subTest(kind):
                # The first type a notice had does not make it a request for bids now.
                sig = self.notice(Type=kind, BaseType="Solicitation" if kind else "")
                self.assertEqual(sig["signal_type"], "federal_advance_notice")
                self.assertIn(says, sig["inferred"]["demand"])
                self.assertNotRegex(sig["next_step"], "preparing a bid")

    def test_a_request_for_bids_without_a_confirmed_deadline_is_not_called_open(self):
        for deadline, says in (("", "gives no response deadline"), ("soon", "can't be read as a real date"), (NOW[:10], "too close to confirm"), (f"{NOW[:10]}T09:00:00", "too close to confirm")):
            with self.subTest(deadline):
                sig = self.notice(ResponseDeadLine=deadline)
                self.assertEqual(sig["signal_type"], "federal_bid_notice_unconfirmed")
                self.assertIn(says, sig["inferred"]["basis"])
                self.assertIn("doesn't confirm that bids are still being taken", sig["inferred"]["demand"])
        self.assertEqual(self.notice(ResponseDeadLine="2026-12-28")["signal_type"], "federal_open_bid")

    def test_merging_keeps_every_old_reason_as_the_old_awards_own(self):
        old = award({**LAW, "type_set_aside": "8AN", "type_set_aside_description": "8(A) SOLE SOURCE"}, potential="2030-04-30", parent_award={"piid": "SYN-IDV-1"})
        mark = f"[{old['signal_id']}]"
        for kind in ("Solicitation", "Sources Sought"):
            new = self.notice(Type=kind)
            for order in ([old, new], [new, old]):
                merged = json.loads(json.dumps(merge.merge(order)))
                self.assertEqual([s["signal_id"] for s in merged], [new["signal_id"]])
                lead = merged[0]
                self.assertEqual(validate.check_signal(lead, {"us_federal.sam_opportunities"}, "merged"), [])
                own, theirs = lead["inferred"]["basis"].split(f" {mark} About that record only: ")
                for reason in ("restricted_by_law", "option_time_left", "order_under_contract", "set_aside"):
                    self.assertIn(reason, theirs)
                    self.assertNotIn(reason, own)
                self.assertIn("This is not an open bid.", theirs)
                for fact in ("8(A) SOLE SOURCE", "Could be extended to: 2030-04-30", "SYN-IDV-1", "AUTHORIZED BY STATUTE"):
                    lines = [line for line in lead["observed"] if fact in line]
                    self.assertTrue(lines and all(line.startswith(mark) for line in lines), (fact, lines))
                # The new notice's own wording is untouched.
                self.assertEqual(lead["inferred"]["demand"], new["inferred"]["demand"])
                self.assertEqual(lead["next_step"], new["next_step"])

    def test_an_open_bid_leads_even_when_it_was_posted_long_ago(self):
        old_notice = self.notice(PostedDate="2025-01-05 12:00:00")
        self.assertEqual(old_notice["inferred"]["confidence"], "low")
        self.assertEqual([s["signal_type"] for s in merge.merge([award(), old_notice])], ["federal_open_bid"])


if __name__ == "__main__":
    unittest.main()
