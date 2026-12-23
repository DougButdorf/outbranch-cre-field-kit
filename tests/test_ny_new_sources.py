"""Offline unit tests for the NY sources added on 2026-12-23 (ABO IDA projects, SLA licences)
and for the helpers they rely on. Purely synthetic fixtures."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import validate  # noqa: E402
from connectors import _common  # noqa: E402
from connectors.us_ny import (  # noqa: E402
    _sla,
    abo_ida_projects,
    sla_liquor_active,
    sla_liquor_pending,
)

FIXED_TS = "2026-12-23T17:30:00+00:00"


def ida_row(code, **overrides):
    row = {
        "authority_name": "Example County Industrial Development Agency",
        "fiscal_year_end_date": "2023-12-31T00:00:00.000",
        "project_code": code,
        "project_type": "Straight Lease",
        "project_name": "Example Manufacturing LLC",
        "project_address_line_1": "10 Example Park Dr",
        "project_city": "EXAMPLE CITY",
        "project_state": "NY",
        "project_postal_code": "13202",
        "project_country": "USA",
        "project_purpose": "Manufacturing",
        "total_project_amount": "12500000.00",
        "benefited_project_amount": "9000000.00",
        "date_project_approved": "2023-05-16T00:00:00.000",
        "planned_end_year": "2035",
        "applicant_name": "Example Manufacturing LLC",
        "applicant_city": "EXAMPLE CITY",
        "current_year_is_last_year_of_project": None,
    }
    row.update(overrides)
    return row


def sla_pending_row(app_id, **overrides):
    row = {
        "application_id": app_id,
        "premises_county": "Onondaga",
        "type": "1",
        "class": "1",
        "description": "Restaurant",
        "legalname": "Example Eatery LLC",
        "dba": "EXAMPLE GRILL",
        "actual_address_of_premises": "12 Example St",
        "additional_address_information": "Suite 2",
        "city": "Example City",
        "state_name": "New York",
        "zip_code": "13202",
        "received_date": "2026-12-10T11:28:00.000",
        "status": "IntakeComplete",
        "georeference": {"type": "Point", "coordinates": [-76.15, 43.04]},
    }
    row.update(overrides)
    return row


def sla_active_row(license_id, **overrides):
    row = {
        "licensepermitid": license_id,
        "premisescounty": "Onondaga",
        "type": "1",
        "class": "0400",
        "description": "Restaurant",
        "legalname": "Example Eatery LLC",
        "actualaddressofpremises": "12 Example St",
        "city": "Example City",
        "statename": "New York",
        "zipcode": "13202",
        "originalissuedate": "2026-12-01T00:00:00.000",
        "lastissuedate": "2026-12-01T00:00:00.000",
        "effectivedate": "2026-12-01T00:00:00.000",
        "expirationdate": "2028-11-30T00:00:00.000",
    }
    row.update(overrides)
    return row


def first_page(rows):
    """A fake Socrata fetcher that returns every row on the first page and nothing after."""
    calls = []

    def fetcher(url, params=None):
        calls.append((url, params))
        return rows if (params or {}).get("$offset", 0) == 0 else []

    fetcher.calls = calls
    return fetcher


class NameGuardTest(unittest.TestCase):
    def test_person_like_names_are_held_back_and_organisations_pass(self):
        for person in (
            "All, Ellen", "Jane Smith", "Smith John", "Mary Ann O Brien", "Jo-Ann Lopez", "J. R. Smith",
            # 2026-12-23 review: an apostrophe passed these as organisation names. 46 pending-licence
            # applicant names of one to three words had slipped through the earlier rule.
            "Mary Ann O'Brien", "John D\u2019Angelo", "Kathy O'Connor",
        ):
            self.assertTrue(_common.looks_like_person_name(person), person)
            self.assertIsNone(_common.organization_name(person), person)
        for organisation in (
            "T. J. Sheehan Distributing, Inc.",
            "NYWS NORTH LLC",
            "All Star Organic and Beer Inc",
            "Bonadio & Co",
            "Camoin Associates",
            "Albany Law School",
            "City of Albany",
            "Joe's Bar & Grill",
            "CLINTON-ESSEX BOCES",
            "Smith Family Farms",
            "PLATTSBURGH PUBLIC LIBRARY",
            "BROOKHAVEN-COMSEWOGUE SCH DIST",
            "EAST MEADOW UFSD",
            "LONG BEACH PUBLIC SCHOOLS",
            "Chatham Central Consortium",
            "Daughters of Sarah 1",
            # Full forms and a final full stop must match (2026-12-23: these were held by mistake).
            "Example Corporation",
            "H-TOWN EXPRESS INCORPORATED",
            "Schluter Systems, L.P.",
            "Example Partnership",
            "Empire State Pipeline",
            "Brunner International",
            "WILDWOOD PROGRAMS",
            # An apostrophe with an organisation word is still an organisation.
            "O'Neill's Tavern",
        ):
            self.assertFalse(_common.looks_like_person_name(organisation), organisation)
            self.assertEqual(_common.organization_name(organisation), organisation)
        # The owner part before a trade name decides for the whole string.
        self.assertTrue(_common.looks_like_person_name("John Smith d/b/a Smith Consulting"))
        self.assertFalse(_common.looks_like_person_name("Example Holdings LLC d/b/a Example Cafe"))
        self.assertFalse(_common.looks_like_person_name("Acme Farms"))
        # Known limit, on purpose: a plain-word company name is held back (safe, not a leak).
        self.assertTrue(_common.looks_like_person_name("Acme"))
        self.assertIsNone(_common.organization_name(None))
        self.assertIsNone(_common.organization_name("   "))

    def test_contact_details_are_stripped_from_free_text(self):
        out = _common.strip_contact_details("Chiller work; write to jane@example.invalid or call (315) 555-0100 today")
        self.assertEqual(out, "Chiller work; write to [contact detail removed] or call [contact detail removed] today")
        self.assertIsNone(_common.strip_contact_details("  "))
        self.assertEqual(_common.strip_contact_details("Solicitation 36C24224P0284, ZIP 13202-1234"),
                         "Solicitation 36C24224P0284, ZIP 13202-1234")


class AboIdaProjectsTest(unittest.TestCase):
    def setUp(self):
        self.sources = validate.load(ROOT / "connectors/sources.json")
        self.markets = validate.load(ROOT / "coverage/markets.json")
        self.schema = validate.load(ROOT / "schema/trade_signal.v0.schema.json")
        self.errors, self.source_ids = validate.check_catalog(self.sources, self.markets)
        self.catalog = {s["id"]: s for s in self.sources["sources"]}
        self.assertEqual(self.errors, [])

    def _assert_strict_signal(self, sig, raw_row):
        self.assertEqual(validate.check_signal(sig, self.source_ids), [])
        self.assertTrue(set(sig.keys()) <= set(self.schema["properties"].keys()))
        self.assertTrue(set(self.schema["required"]) <= set(sig.keys()))
        self.assertEqual(sig["receipt"]["content_sha256"], _common.sha256_json(raw_row))
        self.assertEqual(sig["receipt"]["redistribution"], self.catalog[sig["receipt"]["source_id"]]["redistribution"])

    def test_catalog_entries_for_the_new_sources(self):
        entry = self.catalog["us_ny.abo_ida_projects"]
        self.assertEqual(entry["status"], "active")
        self.assertEqual(entry["redistribution"], "verified")
        self.assertEqual(entry["terms_url"], "https://data.ny.gov/download/77gx-ii52/application/pdf")
        self.assertIn("read 2026-12-23", entry["terms_summary"])
        self.assertEqual(abo_ida_projects.SOURCE_URL, entry["url"])
        self.assertEqual(abo_ida_projects.TRADES, entry["trades"])
        for sid, mod in (("us_ny.sla_liquor_pending", sla_liquor_pending), ("us_ny.sla_liquor_active", sla_liquor_active)):
            self.assertEqual(self.catalog[sid]["status"], "active")
            self.assertEqual(self.catalog[sid]["redistribution"], "verified")
            self.assertIn("read 2026-12-23", self.catalog[sid]["terms_summary"])
            self.assertEqual(mod.SOURCE_URL, self.catalog[sid]["url"])
            self.assertEqual(mod.ID_FIELD, self.catalog[sid]["id_field"])
            self.assertEqual(mod.TRADES, self.catalog[sid]["trades"])
            self.assertEqual(mod.COUNTY_RESOLUTION, self.catalog[sid]["county_resolution"])

    def test_one_signal_per_project_keeping_the_latest_report(self):
        latest = ida_row("3102-2401", fiscal_year_end_date="2024-12-31T00:00:00.000",
                         date_project_approved="2024-09-17T00:00:00.000", total_project_amount="46246598.00")
        older = ida_row("3102-2401", fiscal_year_end_date="2023-12-31T00:00:00.000")
        other_ida_same_code = ida_row("3102-2401", authority_name="Another County Industrial Development Agency",
                                      project_postal_code="12866")
        nyc = ida_row("0101-00-01A", project_postal_code="10001", project_city="NEW YORK")
        ambig = ida_row("0101-00-02A", project_postal_code="13027")
        out_of_state = ida_row("0101-00-03A", project_state="CT", project_postal_code="06457")
        rows = [latest, older, other_ida_same_code, nyc, ambig, out_of_state]
        fetcher = first_page(rows)
        results = list(
            abo_ida_projects.fetch(limit=10, fetcher=fetcher, retrieved_at=FIXED_TS, synthetic=True)
        )
        self.assertEqual(
            [s["signal_id"] for s in results],
            [
                "us_ny.abo_ida_projects:Example County Industrial Development Agency|3102-2401",
                "us_ny.abo_ida_projects:Another County Industrial Development Agency|3102-2401",
            ],
        )
        sig = results[0]
        # The hashed record is the latest report row, not the older one.
        self._assert_strict_signal(sig, latest)
        self.assertNotEqual(sig["receipt"]["content_sha256"], _common.sha256_json(older))
        self.assertEqual(sig["receipt"]["record_id"], "3102-2401")
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["event_date"], "2024-09-17")
        self.assertIn("Reported for fiscal year ending: 2024-12-31", sig["observed"])
        self.assertIn("Total project amount: $46,246,598", sig["observed"])
        self.assertEqual(sig["address"], "10 Example Park Dr")
        self.assertEqual(sig["inferred"]["confidence"], "low")  # approved more than 730 days before FIXED_TS
        self.assertTrue(any("zcta_single_county" in o for o in sig["observed"]))
        self.assertTrue(any(o.startswith("Not stated by this record") for o in sig["observed"]))
        self.assertEqual(
            sig["receipt"]["record_url"],
            "https://data.ny.gov/resource/9rtk-3fkw.json?authority_name=Example+County+Industrial"
            "+Development+Agency&project_code=3102-2401&$order=fiscal_year_end_date%20DESC",
        )
        # Saratoga Springs resolves through its single-county ZCTA; NYC, cross-county and non-NY rows are dropped.
        self.assertEqual(results[1]["county"], "Saratoga")
        self.assertEqual(len(fetcher.calls), 1)  # a short page ends the scan

    def test_fresh_approval_is_medium_and_missing_address_stays_null(self):
        fresh = ida_row("3102-9999", date_project_approved="2026-06-01T00:00:00.000",
                        project_address_line_1=None, project_address_line2="Building 5")
        sig = abo_ida_projects.normalize_row(fresh, retrieved_at=FIXED_TS, synthetic=True)
        self._assert_strict_signal(sig, fresh)
        self.assertEqual(sig["inferred"]["confidence"], "medium")
        self.assertEqual(sig["address"], "Building 5")
        self.assertIn("approved by Example County Industrial Development Agency on 2026-06-01", sig["why_now"])
        nothing = ida_row("3102-0000", project_address_line_1=" ", project_address_line2=None,
                          date_project_approved=None)
        bare = abo_ida_projects.normalize_row(nothing, retrieved_at=FIXED_TS, synthetic=True)
        self.assertIsNone(bare["address"])
        self.assertIsNone(bare["event_date"])
        self.assertEqual(bare["inferred"]["confidence"], "low")
        self.assertIn("no approval date is recorded", bare["why_now"])
        self.assertIsNone(abo_ida_projects.normalize_row({"project_code": " "}, retrieved_at=FIXED_TS, synthetic=True))

    def test_person_like_project_names_are_not_printed(self):
        row = ida_row("3102-0001", project_name="Jane Smith", applicant_name="Jane Smith")
        sig = abo_ida_projects.normalize_row(row, retrieved_at=FIXED_TS, synthetic=True)
        serialized = json.dumps(sig)
        self.assertNotIn("Jane", serialized)
        self.assertNotIn("Smith", serialized)
        self.assertIn("NYS ABO IDA project_code: 3102-0001", sig["observed"])
        self.assertIn("3102-0001", sig["why_now"])
        # The street address goes with the names: the project may be an individual's home.
        self.assertIsNone(sig["address"])
        self.assertNotIn("Example Park Dr", serialized)
        self.assertIn("Project street address is left out", " ".join(sig["observed"]))
        self.assertIn("Project city: EXAMPLE CITY", sig["observed"])
        # One organisation name is enough to keep the address.
        mixed = ida_row("3102-0002", project_name="Jane Smith", applicant_name="Example Manufacturing LLC")
        self.assertEqual(abo_ida_projects.normalize_row(mixed, retrieved_at=FIXED_TS, synthetic=True)["address"],
                         "10 Example Park Dr")

    def test_county_and_since_filters_are_pushed_to_the_source(self):
        rows = [ida_row("3102-2401", date_project_approved="2026-12-01T00:00:00.000")]
        fetcher = first_page(rows)
        out = list(
            abo_ida_projects.fetch(
                county="Onondaga", since="2026-11-01", limit=5, fetcher=fetcher,
                retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        where = fetcher.calls[0][1]["$where"]
        self.assertIn("project_state='NY'", where)
        self.assertIn("date_project_approved >= '2026-11-01'", where)
        self.assertIn("substring(project_postal_code,1,5) IN ('13020'", where)
        self.assertIn("'13202'", where)
        self.assertNotIn("$select", fetcher.calls[0][1])
        self.assertEqual(fetcher.calls[0][1]["$order"], abo_ida_projects.ORDER)
        self.assertEqual(len(out), 1)
        # A record approved before the date is left out, and an NYC county request makes no request.
        self.assertEqual(
            list(
                abo_ida_projects.fetch(
                    county="Onondaga", since="2026-12-31", limit=5, fetcher=first_page(rows),
                    retrieved_at=FIXED_TS, synthetic=True,
                )
            ),
            [],
        )
        self.assertEqual(
            list(
                abo_ida_projects.fetch(
                    county="Kings", limit=5, fetcher=lambda *a, **k: self.fail("no request for an NYC county"),
                    retrieved_at=FIXED_TS, synthetic=True,
                )
            ),
            [],
        )

    def test_cli_dry_run_and_notes(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = abo_ida_projects.main(["--county", "Onondaga", "--limit", "0"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue()), [])
        self.assertIn("zcta_single_county", err.getvalue())


class SlaLiquorTest(unittest.TestCase):
    def setUp(self):
        self.sources = validate.load(ROOT / "connectors/sources.json")
        self.markets = validate.load(ROOT / "coverage/markets.json")
        self.errors, self.source_ids = validate.check_catalog(self.sources, self.markets)

    def _check(self, sig, raw):
        self.assertEqual(validate.check_signal(sig, self.source_ids), [])
        self.assertEqual(sig["receipt"]["content_sha256"], _common.sha256_json(raw))
        self.assertEqual(sig["receipt"]["redistribution"], "verified")

    def test_pending_application_facts_and_name_guard(self):
        row = sla_pending_row("NA-0370-26-236178")
        sig = sla_liquor_pending.normalize_row(row, retrieved_at=FIXED_TS, synthetic=True)
        self._check(sig, row)
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["event_date"], "2026-12-10")
        self.assertEqual(sig["signal_type"], "liquor_license_pending")
        self.assertEqual(sig["inferred"]["confidence"], "low")
        self.assertEqual(sig["address"], "12 Example St, Suite 2")
        self.assertEqual(sig["geo"], {"lat": 43.04, "lon": -76.15})
        self.assertIn("Licence type: Restaurant (type 1, class 1)", sig["observed"])
        self.assertIn("Licensee: Example Eatery LLC", sig["observed"])
        self.assertIn("Doing business as: EXAMPLE GRILL", sig["observed"])
        self.assertIn("Application status: IntakeComplete", sig["observed"])
        self.assertIn("received 2026-12-10", sig["why_now"])
        self.assertEqual(
            sig["receipt"]["record_url"],
            "https://data.ny.gov/resource/f8i8-k2gm.json?application_id=NA-0370-26-236178",
        )

        # A sole proprietor's name is never printed; the signal still carries the other facts.
        person = sla_pending_row("NA-0001-26-000001", legalname="Smith, Jane", dba="Jane Smith")
        person_sig = sla_liquor_pending.normalize_row(person, retrieved_at=FIXED_TS, synthetic=True)
        serialized = json.dumps(person_sig)
        self.assertNotIn("Smith", serialized)
        self.assertNotIn("Jane", serialized)
        self.assertIn(_sla.NAME_NOTE, person_sig["observed"])
        self.assertIn("Premises address: 12 Example St, Suite 2", person_sig["observed"])
        # A trade name that is an establishment is printed even when the licensee is a person.
        trade = sla_pending_row("NA-0001-26-000002", legalname="Smith, Jane", dba="Jane's Diner")
        trade_sig = sla_liquor_pending.normalize_row(trade, retrieved_at=FIXED_TS, synthetic=True)
        self.assertNotIn("Smith", json.dumps(trade_sig))
        self.assertIn("Doing business as: Jane's Diner", trade_sig["observed"])
        self.assertNotIn(_sla.NAME_NOTE, trade_sig["observed"])

    def test_pending_filters_nyc_temporary_and_pushes_county_to_the_source(self):
        rows = [
            sla_pending_row("NA-0001-26-000001"),
            sla_pending_row("NA-0001-26-000002", premises_county="Kings", city="Example Borough", zip_code="11201"),
            sla_pending_row("NA-0001-26-000003", premises_county=None),
            sla_pending_row("NA-0001-26-000004", description="Temporary retail"),
            sla_pending_row("NA-0001-26-000005", received_date="2025-01-05T09:00:00.000"),
        ]
        fetcher = first_page(rows)
        recent = list(
            sla_liquor_pending.fetch(
                county="Onondaga", since="2026-01-01", limit=10, fetcher=fetcher,
                retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        self.assertEqual([s["receipt"]["record_id"] for s in recent], ["NA-0001-26-000001"])
        params = fetcher.calls[0][1]
        self.assertIn("upper(premises_county)='ONONDAGA'", params["$where"])
        self.assertIn("received_date >= '2026-01-01'", params["$where"])
        self.assertNotIn("$select", params)
        self.assertEqual(params["$order"], sla_liquor_pending.ORDER)
        # Temporary permits come back only on request.
        with_temporary = list(
            sla_liquor_pending.fetch(
                county="Onondaga", include_temporary=True, limit=10, fetcher=first_page(rows),
                retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        self.assertEqual(
            [s["receipt"]["record_id"] for s in with_temporary],
            ["NA-0001-26-000001", "NA-0001-26-000004", "NA-0001-26-000005"],
        )
        # A statewide run drops New York City and rows without a county.
        statewide = list(
            sla_liquor_pending.fetch(limit=10, fetcher=first_page(rows), retrieved_at=FIXED_TS, synthetic=True)
        )
        self.assertEqual(
            [s["receipt"]["record_id"] for s in statewide],
            ["NA-0001-26-000001", "NA-0001-26-000005"],
        )

    def test_active_licence_facts_use_the_datasets_own_column_names(self):
        row = sla_active_row("0081-26-263012", dba="Circle K (#7620)")
        sig = sla_liquor_active.normalize_row(row, retrieved_at=FIXED_TS, synthetic=True)
        self._check(sig, row)
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["event_date"], "2026-12-01")
        self.assertEqual(sig["signal_type"], "liquor_license_issued")
        self.assertIn("Licence type: Restaurant (type 1, class 0400)", sig["observed"])
        self.assertIn("Expiration date: 2028-11-30", sig["observed"])
        self.assertIn("first issued 2026-12-01, effective 2026-12-01, expiring 2028-11-30", sig["why_now"])
        self.assertEqual(
            sig["receipt"]["record_url"],
            "https://data.ny.gov/resource/9s3h-dpkz.json?licensepermitid=0081-26-263012",
        )
        rows = [row, sla_active_row("0524-26-000001", description="Temporary retail")]
        fetcher = first_page(rows)
        out = list(
            sla_liquor_active.fetch(
                county="Onondaga", since="2026-11-01", limit=10, fetcher=fetcher,
                retrieved_at=FIXED_TS, synthetic=True,
            )
        )
        self.assertEqual([s["receipt"]["record_id"] for s in out], ["0081-26-263012"])
        params = fetcher.calls[0][1]
        self.assertIn("upper(premisescounty)='ONONDAGA'", params["$where"])
        self.assertIn("originalissuedate >= '2026-11-01'", params["$where"])

    def test_cli_dry_run_and_notes(self):
        for module in (sla_liquor_pending, sla_liquor_active):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = module.main(["--county", "Kings", "--limit", "1"])
            # An excluded New York City county returns [] without a request.
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out.getvalue()), [])
            self.assertEqual(err.getvalue(), "")
            with self.assertRaises(ValueError):
                list(module.fetch(since="not-a-date", limit=1))


if __name__ == "__main__":
    unittest.main()
