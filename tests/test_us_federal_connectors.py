"""Offline unit tests for connectors/us_federal/* using purely synthetic fixtures."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from email.message import Message
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import merge  # noqa: E402
import validate  # noqa: E402
from connectors.us_federal import (  # noqa: E402
    CONNECTORS,
    _naics,
    sam_opportunities,
    usac_erate_470,
    usaspending_awards,
)

FIXED_TS = "2026-12-18T17:45:00+00:00"
# Column names of the public SAM.gov Contract Opportunities extract, read 2026-12-23.
SAM_HEADER = [
    "NoticeId", "Title", "Sol#", "Department/Ind.Agency", "CGAC", "Sub-Tier", "FPDS Code",
    "Office", "AAC Code", "PostedDate", "Type", "BaseType", "ArchiveType", "ArchiveDate",
    "SetASideCode", "SetASide", "ResponseDeadLine", "NaicsCode", "ClassificationCode",
    "PopStreetAddress", "PopCity", "PopState", "PopZip", "PopCountry", "Active", "AwardNumber",
    "AwardDate", "Award$", "Awardee", "PrimaryContactTitle", "PrimaryContactFullname",
    "PrimaryContactEmail", "PrimaryContactPhone", "PrimaryContactFax", "SecondaryContactTitle",
    "SecondaryContactFullname", "SecondaryContactEmail", "SecondaryContactPhone",
    "SecondaryContactFax", "OrganizationType", "State", "City", "ZipCode", "CountryCode",
    "AdditionalInfoLink", "Link", "Description",
]
# Fake contact details that must never reach a signal.
PII = (
    "PRIVATE PERSON DO NOT EMIT",
    "private.person@example.invalid",
    "555-010-9999",
    "SYNTHETIC NICKNAME DO NOT EMIT",
    "call PRIVATE PERSON at 555-010-9999",
)


def receipts_md_sha256(record: dict) -> str:
    raw = json.dumps(
        record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def sam_csv(rows, extra_header=()):
    header = SAM_HEADER + list(extra_header)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=header, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buf.getvalue()


def sam_row(notice_id, **overrides):
    row = {name: "" for name in SAM_HEADER}
    row.update(
        {
            "NoticeId": notice_id,
            "Title": "Synthetic Chiller Maintenance; questions to " + PII[1] + " or " + PII[2],
            "Sol#": f"SOL-{notice_id}",
            "Department/Ind.Agency": "DEPARTMENT OF EXAMPLE AFFAIRS",
            "PostedDate": "2026-12-10 12:00:00",
            "Type": "Solicitation",
            "BaseType": "Solicitation",
            "ResponseDeadLine": "2027-01-15 17:00:00+00:00",
            "NaicsCode": "238220",
            "ClassificationCode": "J041",
            "PopStreetAddress": "100 Example Federal Way",
            "PopCity": "Example City",
            "PopState": "NY",
            "PopZip": "13202",
            "Active": "Yes",
            "Link": f"https://sam.gov/workspace/contract/opp/{notice_id}/view",
            # Contact columns are filled on purpose: none of this may be emitted.
            "PrimaryContactFullname": PII[0],
            "PrimaryContactEmail": PII[1],
            "PrimaryContactPhone": PII[2],
            "SecondaryContactEmail": PII[1],
            "Description": PII[4],
        }
    )
    row.update(overrides)
    return row


def csv_opener(text, calls=None):
    def opener(req, timeout=None):
        if calls is not None:
            calls.append(req.full_url)
        return io.BytesIO(text.encode("utf-8"))

    return opener


class UsFederalConnectorsTest(unittest.TestCase):
    def setUp(self):
        self.sources = validate.load(ROOT / "connectors/sources.json")
        self.markets = validate.load(ROOT / "coverage/markets.json")
        self.schema = validate.load(ROOT / "schema/trade_signal.v0.schema.json")
        self.errors, self.source_ids = validate.check_catalog(self.sources, self.markets)
        self.by_id = {s["id"]: s for s in self.sources["sources"]}
        self.assertEqual(self.errors, [])

    def _assert_strict_signal(self, sig: dict, raw_record: dict) -> None:
        self.assertEqual(validate.check_signal(sig, self.source_ids), [])
        allowed_root = set(self.schema["properties"].keys())
        self.assertTrue(set(sig.keys()) <= allowed_root)
        self.assertTrue(set(self.schema["required"]) <= set(sig.keys()))
        self.assertEqual(
            set(sig["inferred"].keys()),
            set(self.schema["properties"]["inferred"]["properties"].keys()),
        )
        self.assertEqual(sig["receipt"]["content_sha256"], receipts_md_sha256(raw_record))
        self.assertTrue(
            set(sig["receipt"].keys()) <= set(self.schema["properties"]["receipt"]["properties"].keys())
        )
        # Redistribution comes from the catalog and cannot be chosen by the connector.
        self.assertEqual(
            sig["receipt"]["redistribution"], self.by_id[sig["receipt"]["source_id"]]["redistribution"]
        )

    def test_catalog_alignment_and_tiger_boundary_caveat(self):
        active_fed = {
            sid: s
            for sid, s in self.by_id.items()
            if sid.startswith("us_federal.") and s["status"] == "active"
        }
        # Every federal connector is active since SAM.gov moved to the public extract (2026-12-23).
        self.assertEqual(set(CONNECTORS.keys()), set(active_fed.keys()))
        for sid, mod in CONNECTORS.items():
            entry = self.by_id[sid]
            self.assertEqual(mod.SOURCE_ID, sid)
            self.assertEqual(mod.SOURCE_URL, entry["url"])
            self.assertEqual(mod.ID_FIELD, entry["id_field"])
            self.assertEqual(mod.TRADES, entry["trades"])
            self.assertEqual(mod.COUNTY_RESOLUTION, entry["county_resolution"])
            # Terms were read on 2026-12-23 and allow republishing; each summary names what it read.
            self.assertEqual(entry["redistribution"], "verified")
            self.assertIn("read 2026-12-23", entry["terms_summary"])
            self.assertTrue(entry["terms_url"].startswith("https://"))

        # The SAM.gov entry points at the public extract named in SAM.gov's terms, not the website.
        sam = self.by_id["us_federal.sam_opportunities"]
        self.assertNotIn("HELD", sam["notes"])
        self.assertIn("sam.gov/data-services", sam["notes"])
        self.assertEqual(sam["terms_url"], "https://sam.gov/about/terms-of-use")
        self.assertEqual(sam["id_field"], "NoticeId")
        self.assertIn("D&B", sam["terms_summary"])

        # USAspending.gov's terms allow any use except D&B-owned data; the catalog says how that is honoured.
        usa = self.by_id["us_federal.usaspending_awards"]
        self.assertIn("Dun & Bradstreet", usa["terms_summary"])
        self.assertIn("usaspending.gov/db_info", usa["terms_summary"])

        # The E-Rate entry records that allowable_contract_date is not a bid due date.
        erate = self.by_id["us_federal.usac_erate_470"]
        self.assertIn("never a bid due date", erate["notes"])
        self.assertEqual(erate["trades"], ["general"])

        # OSHA remains honestly planned under no-key rules.
        self.assertEqual(self.by_id["us_federal.osha_inspections"]["status"], "planned")
        self.assertIn("403", self.by_id["us_federal.osha_inspections"]["notes"])

        # TIGER simplified-boundary caveat recorded in both reference file and sources.json.
        tiger = validate.load(ROOT / "connectors/us_ny/reference/ny_counties_tiger.json")
        self.assertIn("simplified", tiger.get("caveat", "").lower())
        self.assertIn("simplified", self.by_id["us_ny.dec_air_permits_title_v"]["notes"].lower())

    def test_naics_mapping_and_state_validation(self):
        self.assertEqual(_naics.trades_for_naics(["238220"]), ["hvac_mep", "water_treatment"])
        self.assertEqual(_naics.trades_for_naics(["238160", "238210"]), ["roofing", "solar_electrical"])
        self.assertEqual(_naics.trades_for_naics(["561720"]), ["commercial_cleaning"])
        self.assertEqual(_naics.trades_for_naics(["561730"]), ["landscaping", "snow_paving"])
        self.assertEqual(_naics.naics_for_trade("roofing"), ["238160"])
        with self.assertRaises(ValueError):
            _naics.naics_for_trade("plumbing")
        self.assertEqual(_naics.trades_for_naics(["999999"]), ["general"])
        self.assertEqual(_naics.normalize_state("ny"), "NY")
        with self.assertRaises(ValueError):
            _naics.normalize_state("New York")
        # A cell may hold several codes; any trade code in it makes the notice eligible.
        self.assertEqual(sam_opportunities.extract_codes("238220|541330"), ["238220", "541330"])
        self.assertEqual(sam_opportunities.extract_codes(""), [])

    def test_sam_extract_streams_rows_without_pii_and_honours_ny_filters(self):
        rows = [
            sam_row("syn-0001"),
            sam_row("syn-nyc", PopZip="10001", PopCity="Example Borough"),
            sam_row("syn-ambig", PopZip="13027-1234"),
            sam_row("syn-ohio", PopState="OH", PopZip="45433"),
            sam_row("syn-award", Type="Award Notice", BaseType="Award Notice"),
            sam_row("syn-inactive", Active="No"),
            sam_row("syn-othernaics", NaicsCode="541330"),
            sam_row("syn-expired", PostedDate="2026-04-01 08:00:00", ResponseDeadLine="2026-05-01 17:00:00+00:00"),
        ]
        text = sam_csv(rows)
        calls = []

        ny = list(
            sam_opportunities.fetch(
                state="NY",
                limit=10,
                opener=csv_opener(text, calls),
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        # Award notices, inactive and expired notices, other NAICS, New York City and unresolved ZIPs are left out.
        self.assertEqual(
            [s["signal_id"] for s in ny],
            ["us_federal.sam_opportunities:syn-0001"],
        )
        sig = ny[0]
        self._assert_strict_signal(sig, rows[0])
        self.assertEqual(sig["jurisdiction"], "US-NY")
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["trades"], ["hvac_mep", "water_treatment"])
        self.assertEqual(sig["event_date"], "2026-12-10")
        self.assertEqual(sig["inferred"]["confidence"], "medium")
        self.assertIsNone(sig["receipt"]["record_url"])  # a bulk file has no per-record URL
        self.assertEqual(
            sig["receipt"]["source_url"],
            "https://sam.gov/api/prod/fileextractservices/v1/api/download/"
            "Contract%20Opportunities/datagov/ContractOpportunitiesFullCSV.csv?privacy=Public",
        )
        self.assertTrue(any("zcta_single_county" in o for o in sig["observed"]))
        # The street-address column is free text that can hold a name, so it is not printed.
        self.assertIsNone(sig["address"])
        # No contact detail or free text from the extract is ever emitted.
        serialized = json.dumps(ny)
        for sentinel in PII:
            self.assertNotIn(sentinel, serialized)
        self.assertNotIn("PrimaryContact", serialized)
        self.assertNotIn("SecondaryContact", serialized)
        self.assertNotIn("Example Federal Way", serialized)
        # Email addresses and phone numbers are removed from the title.
        self.assertIn(
            "Title: Synthetic Chiller Maintenance; questions to [contact detail removed] or [contact detail removed]",
            sig["observed"],
        )
        # Exactly one request, to the public extract.
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0].startswith(sam_opportunities.SOURCE_URL))

        # Without --state the run is nationwide: other states stay in, with county null where
        # no NY ZCTA resolves, and the New York-only City exclusion is not applied.
        nationwide = list(
            sam_opportunities.fetch(
                limit=10,
                opener=csv_opener(text),
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(
            [(s["jurisdiction"], s["county"]) for s in nationwide],
            [("US-NY", "Onondaga"), ("US-NY", "New York"), ("US-NY", None), ("US-OH", None)],
        )
        county_only = list(
            sam_opportunities.fetch(
                state="NY",
                county="Onondaga",
                limit=10,
                opener=csv_opener(text),
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual([s["receipt"]["record_id"] for s in county_only], ["syn-0001"])
        # Asking for a New York City county returns nothing and makes no request.
        self.assertEqual(
            list(
                sam_opportunities.fetch(
                    state="NY", county="Kings", limit=10,
                    opener=lambda req, timeout=None: self.fail("no request for an excluded NYC county"),
                    retrieved_at=FIXED_TS, synthetic=True,
                )
            ),
            [],
        )

    def test_sam_extract_drops_dnb_columns_and_stops_at_limit(self):
        rows = [
            sam_row("syn-0001", DUNS="SYNTHETIC-DUNS-DO-NOT-EMIT"),
            sam_row("syn-0002", DUNS="SYNTHETIC-DUNS-DO-NOT-EMIT"),
        ]
        text = sam_csv(rows, extra_header=("DUNS",))
        out = list(
            sam_opportunities.fetch(
                state="NY", limit=1, opener=csv_opener(text), retrieved_at=FIXED_TS, synthetic=True
            )
        )
        self.assertEqual([s["receipt"]["record_id"] for s in out], ["syn-0001"])
        # The hash covers the row without the D&B-owned column, and nothing of it is printed.
        expected = {k: v for k, v in rows[0].items() if k != "DUNS"}
        self.assertEqual(out[0]["receipt"]["content_sha256"], receipts_md_sha256(expected))
        self.assertNotIn("DUNS", json.dumps(out))
        # The stream is closed once the limit is reached.
        closer = io.BytesIO(text.encode("utf-8"))
        list(
            sam_opportunities.fetch(
                state="NY", limit=1, opener=lambda req, timeout=None: closer,
                retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        self.assertTrue(closer.closed)

    def test_sam_extract_rejects_changed_columns_and_skips_a_malformed_line(self):
        header_without_naics = ",".join(c for c in SAM_HEADER if c != "NaicsCode") + "\n"
        with self.assertRaises(ValueError) as ctx:
            list(sam_opportunities.fetch(limit=1, opener=csv_opener(header_without_naics)))
        self.assertIn("NaicsCode", str(ctx.exception))
        with self.assertRaises(ValueError):
            list(sam_opportunities.fetch(limit=1, opener=csv_opener("")))
        # A line with the wrong number of fields is skipped, not guessed at.
        text = sam_csv([sam_row("syn-0001")]) + '"syn-broken","only","three"\n'
        out = list(
            sam_opportunities.fetch(
                state="NY", limit=5, opener=csv_opener(text), retrieved_at=FIXED_TS, synthetic=True
            )
        )
        self.assertEqual([s["receipt"]["record_id"] for s in out], ["syn-0001"])

    def test_sam_extract_429_is_reported_and_not_retried(self):
        calls = []

        def opener(req, timeout=None):
            calls.append(req.full_url)
            headers = Message()
            headers["Retry-After"] = "3600"
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", headers, None)

        with self.assertRaises(ValueError) as ctx:
            list(
                sam_opportunities.fetch(
                    state="NY", limit=5, opener=opener, retrieved_at=FIXED_TS, synthetic=True
                )
            )
        self.assertIn("429", str(ctx.exception))
        self.assertIn("3600", str(ctx.exception))
        self.assertEqual(len(calls), 1)

    def _sam_ids(self, *rows, **kwargs):
        opener = csv_opener(sam_csv(list(rows)))
        found = sam_opportunities.fetch(state="NY", opener=opener, retrieved_at=FIXED_TS, synthetic=True, **kwargs)
        return [s["receipt"]["record_id"] for s in found]

    def test_sam_never_lists_a_bid_whose_deadline_has_passed(self):
        # Seen live on 2026-12-27: a 2018 roofing bid still marked Active, listed ten times.
        old = {"PostedDate": "2018-09-10 08:00:00", "ResponseDeadLine": "2018-09-11 14:00:00+00:00", "ArchiveDate": "2018-09-26"}
        self.assertEqual(self._sam_ids(*[sam_row(f"syn-old-{n}", **{"Sol#": "W1-OLD"}, **old) for n in range(10)]), [])
        self.assertEqual(self._sam_ids(sam_row("syn-late", ArchiveDate="2032-12-31", ResponseDeadLine="2026-03-04")), [])
        self.assertEqual(self._sam_ids(sam_row("syn-gone", ResponseDeadLine="", ArchiveDate="2026-02-20")), [])
        self.assertEqual(self._sam_ids(sam_row("syn-today", ResponseDeadLine=FIXED_TS[:10])), ["syn-today"])
        self.assertEqual(self._sam_ids(sam_row("syn-open-ended", ResponseDeadLine="", ArchiveDate="")), ["syn-open-ended"])

    def test_sam_compares_a_same_day_deadline_to_the_minute(self):
        def is_open(deadline, now="2026-12-27T19:00:00Z"):
            rows = sam_csv([sam_row("syn-1", ResponseDeadLine=deadline)])
            return bool(list(sam_opportunities.fetch(state="NY", opener=csv_opener(rows), retrieved_at=now, synthetic=True)))

        for deadline, expected in (
            ("2026-12-27 09:00:00+00:00", False),
            ("2026-12-27T18:59:00Z", False),
            ("2026-12-27 20:00:00+00:00", True),
            ("2026-12-27T13:59:00-05:00", False),
            ("2026-12-27T14:01:00-05:00", True),
            # No usable time: open until the day is over.
            ("2026-12-27", True),
            ("2026-12-27T09:00:00", True),
            ("2026-12-26", False),
            ("2026-12-26T23:00:00", False),
        ):
            self.assertEqual(is_open(deadline), expected, deadline)
        # Across midnight: 22:00 on the 27th in New York is 03:00 on the 28th in UTC, and the reverse in Tokyo.
        self.assertTrue(is_open("2026-12-27T22:00:00-05:00", now="2026-12-28T02:59:00Z"))
        self.assertFalse(is_open("2026-12-27T22:00:00-05:00", now="2026-12-28T03:01:00Z"))
        self.assertFalse(is_open("2026-12-28T01:00:00+09:00"))

    def test_sam_calls_only_a_current_request_with_a_real_future_deadline_an_open_bid(self):
        """Every current type against every kind of deadline, from the CSV through to the merged JSON."""
        future = "2027-01-15T17:00:00-05:00"
        deadlines = {
            future: "open", "2027-01-15 22:00:00+00:00": "open", "2027-01-15T17:00:00Z": "open", "2027-01-15T17:00:00-0500": "open",
            "2027-01-15T17:00:00.123-05:00": "open", "2027-01-15": "open", "2027-01-15T17:00:00": "open",
            # Real offsets, in both forms and at both ends of the world.
            "2027-01-15T17:00:00+05:30": "open", "2027-01-15T17:00:00+0530": "open", "2027-01-15T17:00:00-03:30": "open",
            "2027-01-15T17:00:00+14:00": "open", "2027-01-15T17:00:00-12:00": "open", "2027-01-15T17:00-05:00": "open",
            # Offsets that don't exist, which Python would quietly turn into other ones.
            "2027-01-15T17:00:00-05:99": "unconfirmed", "2027-01-15T17:00:00+0060": "unconfirmed", "2027-01-15T17:00:00+05:60": "unconfirmed",
            "2027-01-15T17:00:00+14:01": "unconfirmed", "2027-01-15T17:00:00-12:30": "unconfirmed", "2027-01-15T17:00:00+24:00": "unconfirmed",
            "2027-01-15T17:00:00-5:00": "unconfirmed", "2027-01-15T24:00:00-05:00": "unconfirmed", "2027-01-15T17:00:60-05:00": "unconfirmed",
            "9999-12-31": "unconfirmed",
            # Checked at 12:45:00 in New York. Equal has passed, and a fraction of a second counts.
            "2026-12-18T12:45:00-05:00": None, "2026-12-18T17:45:00Z": None, "2026-12-18T12:45:00.000-05:00": None, "2026-12-18T12:44:59.999999-05:00": None,
            "2026-12-18T12:45:00.000001-05:00": "open", "2026-12-18T12:45:00.5-05:00": "open", "2026-12-18T12:45:01-05:00": "open",
            # No offset: open or passed only when that is true on every clock.
            "2026-12-19T12:00:00": "open", "2026-12-19T01:00:00": "unconfirmed", "2026-12-18T05:00:00": None, "2026-12-20": "open", "2026-12-17": None,
            FIXED_TS[:10]: "unconfirmed", f"{FIXED_TS[:10]}T23:00:00": "unconfirmed", "": "unconfirmed",
            "2027-01-15T27:99:00-05:00": "unconfirmed", "2027-01-15T17:00:00-99:00": "unconfirmed", "2027-01-15T": "unconfirmed",
            "2027-01-15 5 PM": "unconfirmed", "2027-01-15 or later": "unconfirmed", "2027-02-30T17:00:00-05:00": "unconfirmed",
            "2027-02-30": "unconfirmed", "01/15/2027": "unconfirmed", "TBD": "unconfirmed",
            "2026-12-18T12:44:00-05:00": None, "2026-12-01": None, "2018-09-11T27:99:00-05:00": None,
        }
        types = {
            "Solicitation": True, "Combined Synopsis/Solicitation": True, " solicitation ": True,
            "Sources Sought": False, "Presolicitation": False, "Special Notice": False, "": False, "   ": False, "Something New": False,
        }
        for kind, asks in types.items():
            for deadline, state in deadlines.items():
                with self.subTest(kind=kind, deadline=deadline):
                    rows = sam_csv([sam_row("syn-1", Type=kind, BaseType="Solicitation", ResponseDeadLine=deadline, PostedDate="2026-12-17")])
                    found = list(sam_opportunities.fetch(state="NY", opener=csv_opener(rows), retrieved_at=FIXED_TS, synthetic=True))
                    if state is None:
                        self.assertEqual(found, [])
                        continue
                    lead = json.loads(json.dumps(merge.merge(found)))[0]
                    self.assertEqual(validate.check_signal(lead, {"us_federal.sam_opportunities"}, "lead"), [])
                    expected = "federal_advance_notice" if not asks else "federal_open_bid" if state == "open" else "federal_bid_notice_unconfirmed"
                    self.assertEqual(lead["signal_type"], expected)
                    self.assertEqual("asking for bids on this work now" in lead["inferred"]["demand"], expected == "federal_open_bid")

    def test_sam_shows_a_missing_type_and_a_bad_deadline_as_what_they_are(self):
        def lead(**over):
            rows = sam_csv([sam_row("syn-1", PostedDate="2026-12-17", **over)])
            return next(sam_opportunities.fetch(state="NY", opener=csv_opener(rows), retrieved_at=FIXED_TS, synthetic=True))

        blank = lead(Type="", BaseType="Solicitation")
        self.assertIn("First posted as: Solicitation. No current notice type is given", blank["observed"])
        self.assertFalse(any(line.startswith("Notice type:") for line in blank["observed"]))
        self.assertIn("no current notice type", blank["inferred"]["basis"])
        self.assertNotIn("Solicitation", blank["why_now"].split("(")[0])
        bad = lead(ResponseDeadLine="2027-01-15T27:99:00-05:00")
        self.assertIn("Response deadline, as published, is not a real date and time: 2027-01-15T27:99:00-05:00", bad["observed"])
        self.assertNotIn("2027-01-15", bad["why_now"])
        self.assertIn("can't be read", bad["inferred"]["basis"])
        # A notice first posted as an award stays out, and so does an unreadable deadline once the notice is archived.
        self.assertEqual(self._sam_ids(sam_row("syn-1", Type="", BaseType="Award Notice")), [])
        self.assertEqual(self._sam_ids(sam_row("syn-1", ResponseDeadLine="TBD", ArchiveDate="2026-12-01")), [])

    def test_sam_lists_a_solicitation_once_and_trusts_its_newest_notice(self):
        same = {"Sol#": "W1-SAME"}
        self.assertEqual(self._sam_ids(sam_row("syn-new", **same), sam_row("syn-older", **{"Sol#": "w1-same"})), ["syn-new"])
        self.assertEqual(self._sam_ids(sam_row("syn-awarded", Type="Award Notice", **same), sam_row("syn-older", **same)), [])
        self.assertEqual(self._sam_ids(sam_row("syn-closed", ResponseDeadLine="2026-05-01", **same), sam_row("syn-older", **same)), [])
        other = dict(same, **{"Department/Ind.Agency": "DEPARTMENT OF OTHER AFFAIRS"})
        self.assertEqual(self._sam_ids(sam_row("syn-a", **same), sam_row("syn-b", **other)), ["syn-a", "syn-b"])

    def test_trade_filter_returns_only_that_trade(self):
        rows = [sam_row("syn-hvac"), sam_row("syn-clean", NaicsCode="561720"), sam_row("syn-snow", NaicsCode="561730")]
        self.assertEqual(self._sam_ids(*rows, naics=_naics.naics_for_trade("commercial_cleaning")), ["syn-clean"])
        self.assertEqual(self._sam_ids(*rows, naics=_naics.naics_for_trade("snow_paving")), ["syn-snow"])

    def test_awards_leave_out_ended_contracts_and_list_the_soonest_to_end_first(self):
        ends = ["2032-01-01", "2027-09-30", "2027-02-01", "2026-01-31", "2019-01-31"]
        pages = [ends[:2], ends[2:]]
        asked, details = [], []

        def search(url, body):
            asked.append(body["page"])
            rows = [{"generated_internal_id": f"SYN_{e}", "End Date": e} for e in pages[body["page"] - 1]]
            return {"results": rows, "page_metadata": {"hasNext": True}}

        def detail(url):
            end = url.rstrip("/").rsplit("SYN_", 1)[1]
            details.append(end)
            return {
                "generated_unique_award_id": f"SYN_{end}", "piid": f"SYN-{end}", "date_signed": "2023-01-01",
                "period_of_performance": {"start_date": "2023-01-01", "end_date": end},
                "place_of_performance": {"state_code": "NY", "county_name": "Onondaga"},
                "latest_transaction_contract_data": {"naics": "561720"},
            }

        def run(**kwargs):
            asked.clear(), details.clear()
            found = usaspending_awards.fetch(
                state="NY", search_fetcher=search, detail_fetcher=detail, retrieved_at="2026-12-27T00:00:00Z", synthetic=True, **kwargs
            )
            return [s["event_date"] for s in found]

        self.assertEqual(run(ends_by="2027-12-27"), ["2027-02-01", "2027-09-30"])
        self.assertEqual(asked, [1, 2], "stops once contracts have ended")
        self.assertEqual(details, ["2027-02-01", "2027-09-30"], "looks up only what it shows")
        pages[:] = [ends]
        self.assertEqual(run(), ends[:3])

    def test_awards_trust_the_record_over_the_search_list(self):
        def found(start, end, ends_by="2027-12-27", **period):
            search = lambda url, body: {"results": [{"generated_internal_id": "SYN_1", "End Date": "2027-04-30"}], "page_metadata": {"hasNext": False}}
            detail = lambda url: {
                "generated_unique_award_id": "SYN_1", "piid": "SYN-1", "date_signed": "2023-01-01",
                "period_of_performance": {"start_date": start, "end_date": end, **period},
                "place_of_performance": {"state_code": "NY", "county_name": "Onondaga"},
                "latest_transaction_contract_data": {"naics": "561720"},
            }
            out = usaspending_awards.fetch(
                state="NY", ends_by=ends_by, search_fetcher=search, detail_fetcher=detail, retrieved_at="2026-12-27T00:00:00Z", synthetic=True
            )
            return [s["event_date"] for s in out]

        self.assertEqual(found("2023-01-01", "2027-04-30"), ["2027-04-30"])
        self.assertEqual(found("2026-12-27", "2027-12-27"), ["2027-12-27"], "both edges count")
        self.assertEqual(found("2023-01-01", "2027-05-31"), ["2027-05-31"], "the record's date is shown")
        self.assertEqual(found(None, "2027-04-30"), ["2027-04-30"])
        for start, end in (("2015-01-01", "2018-03-01"), ("2023-01-01", "2028-03-01"), ("2023-01-01", None), ("2027-04-01", "2027-04-30")):
            self.assertEqual(found(start, end), [], (start, end))
        self.assertEqual(found("2023-01-01", None, potential_end_date="2027-04-30"), [], "an option year is not the end date")
        # Without --ends-by the window is open, but ended, undated and future contracts still stay out.
        self.assertEqual(found("2023-01-01", "2028-03-01", ends_by=None), ["2028-03-01"])
        for start, end in (("2015-01-01", "2018-03-01"), ("2023-01-01", None), ("2027-04-01", "2027-04-30")):
            self.assertEqual(found(start, end, ends_by=None), [], (start, end))

    def test_sam_extract_cache_file_and_cli(self):
        rows = [sam_row("syn-0001"), sam_row("syn-0002")]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "extract.csv"
            path.write_text(sam_csv(rows), encoding="utf-8")
            out = list(
                sam_opportunities.fetch(
                    state="NY", limit=5, cache_file=str(path), retrieved_at=FIXED_TS, synthetic=True
                )
            )
            self.assertEqual([s["receipt"]["record_id"] for s in out], ["syn-0001", "syn-0002"])
            # A missing copy is an error, never a silent fall back to the network.
            with self.assertRaises(ValueError):
                list(
                    sam_opportunities.fetch(
                        state="NY", limit=1, cache_file=str(Path(tmp) / "nope.csv")
                    )
                )

            out1, err1 = io.StringIO(), io.StringIO()
            with redirect_stdout(out1), redirect_stderr(err1):
                code1 = sam_opportunities.main(["--state", "NY", "--county", "Onondaga", "--limit", "0"])
            # SAM.gov is active now; limit 0 makes no request.
            self.assertEqual(code1, 0)
            self.assertEqual(json.loads(out1.getvalue()), [])
            self.assertIn("zcta_single_county", err1.getvalue())

            out2, err2 = io.StringIO(), io.StringIO()
            with redirect_stdout(out2), redirect_stderr(err2):
                code2 = sam_opportunities.main(
                    ["--state", "NY", "--cache-file", str(path), "--limit", "1"]
                )
            self.assertEqual(code2, 0)
            self.assertEqual(json.loads(out2.getvalue())[0]["receipt"]["record_id"], "syn-0001")
            self.assertIn("cut off at --limit 1", err2.getvalue())

            out3, err3 = io.StringIO(), io.StringIO()
            with redirect_stdout(out3), redirect_stderr(err3):
                code3 = sam_opportunities.main(
                    ["--state", "NY", "--cache-file", str(Path(tmp) / "nope.csv"), "--limit", "1"]
                )
            self.assertEqual(code3, 2)
            self.assertEqual(out3.getvalue().strip(), "")
            self.assertIn("does not exist", err3.getvalue())

    def test_usaspending_awards_ny_fips_pushdown_and_receipts(self):
        award_onondaga = {
            "generated_unique_award_id": "CONT_AWD_SYN_0001",
            "piid": "SYN-PIID-001",
            "description": "SYNTHETIC BOILER MAINTENANCE SERVICES",
            "total_obligation": 125000.0,
            "date_signed": "2025-09-01",
            "period_of_performance": {"start_date": "2025-10-01", "end_date": "2027-09-30"},
            "place_of_performance": {
                "state_code": "NY",
                "county_code": "067",
                "county_name": "ONONDAGA",
                "city_name": "EXAMPLE CITY",
                "zip5": "13210",
                "address_line1": "800 EXAMPLE AVE",
            },
            "latest_transaction_contract_data": {
                "naics": "238220",
                "naics_description": "PLUMBING, HEATING, AND AIR-CONDITIONING CONTRACTORS",
                "product_or_service_code": "J041",
                "product_or_service_description": "MAINT/REPAIR/REBUILD OF EQUIPMENT",
            },
            "awarding_agency": {"toptier_agency": {"name": "Department of Example Affairs"}},
            "recipient": {"recipient_name": "EXAMPLE MECHANICAL CORP"},
        }
        award_nyc = {
            "generated_unique_award_id": "CONT_AWD_SYN_NYC",
            "piid": "SYN-PIID-NYC",
            "period_of_performance": {"start_date": "2025-01-01", "end_date": "2027-01-01"},
            "place_of_performance": {"state_code": "NY", "county_name": "NEW YORK"},
            "latest_transaction_contract_data": {"naics": "238290"},
        }
        captured_payloads = []

        def fake_search(url, payload):
            captured_payloads.append(payload)
            return {
                "results": [
                    {"generated_internal_id": "CONT_AWD_SYN_0001"},
                    {"generated_internal_id": "CONT_AWD_SYN_NYC"},
                ],
                "page_metadata": {"hasNext": False},
            }

        def fake_detail(url):
            if "CONT_AWD_SYN_0001" in url:
                return award_onondaga
            return award_nyc

        res = list(
            usaspending_awards.fetch(
                state="NY",
                county="Onondaga",
                since="2026-01-01",
                limit=5,
                search_fetcher=fake_search,
                detail_fetcher=fake_detail,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(res), 1)
        sig = res[0]
        self._assert_strict_signal(sig, award_onondaga)
        self.assertEqual(sig["jurisdiction"], "US-NY")
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["event_date"], "2027-09-30")
        self.assertEqual(sig["trades"], ["hvac_mep", "water_treatment"])
        self.assertEqual(
            sig["receipt"]["record_url"],
            "https://api.usaspending.gov/api/v2/awards/CONT_AWD_SYN_0001/",
        )
        self.assertEqual(sig["receipt"]["redistribution"], "verified")
        # Signed after the D&B cutoff: no D&B attribution is needed.
        self.assertFalse(any("D&B" in o for o in sig["observed"]))
        # Verify server-side NY Onondaga FIPS 067 pushdown.
        locs = captured_payloads[0]["filters"]["place_of_performance_locations"]
        self.assertEqual(locs, [{"country": "USA", "state": "NY", "county": "067"}])

    def test_usaspending_awards_attribute_pre_2022_d_and_b_data_and_hide_person_names(self):
        old = {
            "generated_unique_award_id": "CONT_AWD_SYN_OLD",
            "piid": "SYN-PIID-OLD",
            "date_signed": "2021-03-01",
            "period_of_performance": {"start_date": "2021-03-01", "end_date": "2027-12-31"},
            "place_of_performance": {"state_code": "NY", "county_name": "Onondaga"},
            "latest_transaction_contract_data": {"naics": "238160"},
            "recipient": {"recipient_name": "EXAMPLE ROOFING LLC"},
        }
        sig = usaspending_awards.normalize_row(old, retrieved_at=FIXED_TS, synthetic=True)
        self._assert_strict_signal(sig, old)
        self.assertIn("Incumbent award recipient: EXAMPLE ROOFING LLC", sig["observed"])
        self.assertTrue(
            any(o.startswith("D&B attribution") and "Dun & Bradstreet" in o for o in sig["observed"])
        )

        # No award date at all: the attribution is added, because the record cannot rule D&B out.
        undated = dict(
            old,
            generated_unique_award_id="CONT_AWD_SYN_UNDATED",
            date_signed=None,
            period_of_performance={},
        )
        undated_sig = usaspending_awards.normalize_row(undated, retrieved_at=FIXED_TS, synthetic=True)
        self.assertTrue(any("D&B attribution" in o for o in undated_sig["observed"]))

        # A recipient that could be one person is not printed, and then there is nothing to attribute.
        person = dict(
            old,
            generated_unique_award_id="CONT_AWD_SYN_PERSON",
            recipient={"recipient_name": "Exampleperson, Jane"},
        )
        person_sig = usaspending_awards.normalize_row(person, retrieved_at=FIXED_TS, synthetic=True)
        self.assertNotIn("Exampleperson", json.dumps(person_sig))
        self.assertFalse(any(o.startswith("D&B attribution") for o in person_sig["observed"]))

    def test_federal_cli_dry_run_and_stderr_notes(self):
        out2, err2 = io.StringIO(), io.StringIO()
        with redirect_stdout(out2), redirect_stderr(err2):
            code2 = usaspending_awards.main(["--county", "Jefferson", "--limit", "0"])
        self.assertEqual(code2, 0)
        self.assertEqual(json.loads(out2.getvalue()), [])
        self.assertIn("--state", err2.getvalue())

        out3, err3 = io.StringIO(), io.StringIO()
        with redirect_stdout(out3), redirect_stderr(err3):
            code3 = usaspending_awards.main(["--state", "INVALID", "--limit", "1"])
        self.assertEqual(code3, 2)

        # A nationwide source with a county note still gets the --state hint.
        out4, err4 = io.StringIO(), io.StringIO()
        with redirect_stdout(out4), redirect_stderr(err4):
            code4 = usac_erate_470.main(["--county", "Onondaga", "--limit", "0"])
        self.assertEqual(code4, 0)
        self.assertEqual(json.loads(out4.getvalue()), [])
        self.assertIn("billed entity ZIP", err4.getvalue())
        self.assertIn("--state", err4.getvalue())

    # ----- USAC E-Rate Form 470 -------------------------------------------------

    @staticmethod
    def erate_row(app, **overrides):
        row = {
            "application_number": app,
            "form_nickname": PII[3],
            "form_version": "Original",
            "funding_year": "2027",
            "fcc_form_470_status": "Certified",
            "allowable_contract_date": "2026-10-26T00:00:00.000",
            "certified_date_time": "2026-09-28T16:19:25.000",
            "last_modified_date_time": "2026-09-28T16:19:25.000",
            "billed_entity_number": "155496",
            "billed_entity_name": "EXAMPLE BOCES",
            "applicant_type": "School District",
            "ben_address_1": "P.O. Box 455",
            "billed_entity_city": "Example City",
            "billed_entity_state": "NY",
            "billed_entity_zip": "12901",
            "billed_entity_email": PII[1],
            "billed_entity_phone": PII[2],
            "contact_name": PII[0],
            "contact_phone": PII[2],
            "contact_email": PII[1],
            "technical_contact_name": PII[0],
            "authorized_person_name": PII[0],
            "authorized_person_email": PII[1],
            "consulting_firm_data": "{Example Consulting|1|" + PII[2] + "|" + PII[1] + "}",
            "category_two_description": PII[4],
            "service_request_id": "1",
            "service_category": "Category 2",
            "service_type": "Internal Connections",
            "function": "Cabling",
            "installation_initial": True,
            "maintenance_technical_support": False,
            "rfp_documents": {"url": "https://example.invalid/rfp.pdf"},
            "form_pdf": {"url": "https://example.invalid/form.pdf"},
        }
        row.update(overrides)
        return row

    def test_erate_funding_years_follow_the_july_to_june_cycle(self):
        self.assertEqual(usac_erate_470.default_funding_years(date(2026, 12, 23)), ("2026", "2027"))
        self.assertEqual(usac_erate_470.default_funding_years(date(2026, 6, 30)), ("2025", "2026"))
        self.assertEqual(usac_erate_470.default_funding_years(date(2026, 7, 1)), ("2026", "2027"))

    def test_erate_groups_rows_per_application_and_prefers_the_current_view(self):
        app = "270000294"
        current_a = self.erate_row(app, form_version="Current", function="Cabling")
        current_b = self.erate_row(
            app,
            form_version="Current",
            service_type="Basic Maintenance of Internal Connections",
            function="Switches and Necessary Software and Licenses",
            installation_initial=False,
            maintenance_technical_support=True,
            rfp_documents={"url": "https://example.invalid/addendum.pdf"},
        )
        original = self.erate_row(app, form_version="Original", function="Existing Equipment")
        other = self.erate_row("270002650", function="Racks", installation_initial=True)
        nyc = self.erate_row("270009999", billed_entity_zip="10001", billed_entity_city="Example Borough")
        ambig = self.erate_row("270008888", billed_entity_zip="13027")
        ohio = self.erate_row("260007777", billed_entity_state="OH", billed_entity_zip="45433")
        canceled = self.erate_row("270006666", fcc_form_470_status="Canceled")
        rows = [current_a, current_b, original, other, nyc, ambig, ohio, canceled]
        captured = []

        def fake_fetcher(url, params=None):
            captured.append(params)
            return rows if (params or {}).get("$offset", 0) == 0 else []

        res = list(
            usac_erate_470.fetch(
                state="NY",
                funding_years=("2027", "2026"),
                limit=10,
                page_size=1000,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual([s["receipt"]["record_id"] for s in res], [app, "270002650"])
        sig = res[0]
        # Three rows, one application: the first Current row is the hashed record.
        self._assert_strict_signal(sig, current_a)
        self.assertEqual(sig["county"], "Clinton")
        self.assertEqual(sig["jurisdiction"], "US-NY")
        self.assertEqual(sig["trades"], ["general"])
        self.assertEqual(sig["event_date"], "2026-09-28")
        self.assertEqual(sig["inferred"]["confidence"], "medium")
        self.assertEqual(sig["address"], "P.O. Box 455")
        self.assertTrue(
            any("Internal Connections; Basic Maintenance of Internal Connections" in o for o in sig["observed"])
        )
        # Only the hashed record's own version describes it, and the licence phrase is trimmed.
        products = next(o for o in sig["observed"] if o.startswith("Products or functions requested"))
        self.assertEqual(products, "Products or functions requested: Cabling; Switches")
        self.assertIn("Installation and initial configuration requested", sig["observed"])
        self.assertIn("Maintenance and technical support requested", sig["observed"])
        self.assertTrue(any(o.startswith("RFP attachments on the form: 2") for o in sig["observed"]))

        # allowable_contract_date is the 28-day minimum wait, never a bid due date.
        line = next(o for o in sig["observed"] if o.startswith("Allowable contract date"))
        self.assertIn("2026-10-26", line)
        self.assertIn("28 days or more after certification", line)
        self.assertIn("not a bid due date", line)
        self.assertIn("may sign with a service provider from 2026-10-26", sig["why_now"])

        # No contact field, applicant free text or nickname is emitted.
        serialized = json.dumps(res).lower()
        for sentinel in PII:
            self.assertNotIn(sentinel.lower(), serialized)
        for column in (
            "contact_name", "contact_phone", "contact_email", "technical_contact",
            "authorized_person", "consulting_firm_data", "category_two_description",
            "category_one_description", "form_nickname", "billed_entity_email",
            "billed_entity_phone", "website_url",
        ):
            self.assertNotIn(column, serialized)

        # record_url returns the same rows in the same order, without $select.
        self.assertIn("application_number=270000294", sig["receipt"]["record_url"])
        self.assertIn("service_category=Category+2", sig["receipt"]["record_url"])
        self.assertIn("%24order=form_version+DESC%2C+%3Aid", sig["receipt"]["record_url"])
        where = captured[0]["$where"]
        for clause in (
            "fcc_form_470_status='Certified'",
            "service_category='Category 2'",
            "funding_year IN ('2027','2026')",
            "billed_entity_state='NY'",
        ):
            self.assertIn(clause, where)
        self.assertNotIn("$select", captured[0])
        self.assertIn("application_number DESC, form_version DESC, :id", captured[0]["$order"])

        # One row alone is a valid one-row application.
        alone = usac_erate_470.normalize_row(original, retrieved_at=FIXED_TS, synthetic=True)
        self._assert_strict_signal(alone, original)
        self.assertEqual(alone["receipt"]["record_id"], app)
        # A cancelled form is never emitted.
        self.assertIsNone(
            usac_erate_470.normalize_row(canceled, retrieved_at=FIXED_TS, synthetic=True)
        )

    def test_erate_groups_across_a_split_and_excludes_nyc_and_unresolved(self):
        a1 = self.erate_row("270000001")
        a2 = self.erate_row("270000001", function="Racks")
        b1 = self.erate_row("270000002")
        a3 = self.erate_row("270000001", function="Switches")
        self.assertEqual(
            [[r["function"] for r in g] for g in usac_erate_470.iter_application_groups(iter([a1, a2, b1, a3]))],
            [["Cabling", "Racks"], ["Cabling"], ["Switches"]],
        )
        rows = [
            self.erate_row("270009999", billed_entity_zip="10001"),
            self.erate_row("270008888", billed_entity_zip="13027"),
        ]
        self.assertEqual(
            list(
                usac_erate_470.fetch(
                    state="NY", funding_years=("2027",), limit=10,
                    fetcher=lambda url, params=None: rows, retrieved_at=FIXED_TS, synthetic=True,
                )
            ),
            [],
        )
        # On purpose, and as in every connector: include_nyc also keeps rows with no county.
        kept = list(
            usac_erate_470.fetch(
                state="NY", funding_years=("2027",), limit=10, include_nyc=True,
                fetcher=lambda url, params=None: rows, retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        self.assertEqual(
            [(s["county"], s["receipt"]["record_id"]) for s in kept],
            [("New York", "270009999"), (None, "270008888")],
        )
        # An NYC county request returns nothing and makes no request.
        self.assertEqual(
            list(
                usac_erate_470.fetch(
                    state="NY", county="Kings", funding_years=("2027",), limit=10,
                    fetcher=lambda *a, **k: self.fail("no request for an excluded NYC county"),
                    retrieved_at=FIXED_TS, synthetic=True,
                )
            ),
            [],
        )

    def test_erate_confidence_and_since(self):
        stale = self.erate_row(
            "270000555",
            certified_date_time="2025-01-05T10:00:00.000",
            allowable_contract_date="2025-02-02T00:00:00.000",
        )
        fresh = self.erate_row(
            "270000556",
            certified_date_time="2026-12-01T10:00:00.000",
            allowable_contract_date="2026-12-29T00:00:00.000",
        )
        rows = [stale, fresh]
        out = list(
            usac_erate_470.fetch(
                state="NY", funding_years=("2027",), limit=10,
                fetcher=lambda url, params=None: rows, retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        self.assertEqual([s["inferred"]["confidence"] for s in out], ["low", "medium"])
        recent = list(
            usac_erate_470.fetch(
                state="NY", funding_years=("2027",), since="2026-11-01", limit=10,
                fetcher=lambda url, params=None: rows, retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        self.assertEqual([s["receipt"]["record_id"] for s in recent], ["270000556"])


if __name__ == "__main__":
    unittest.main()
