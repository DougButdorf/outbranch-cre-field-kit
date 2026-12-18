"""Offline unit tests for connectors/us_federal/* using purely synthetic fixtures."""

from __future__ import annotations

import hashlib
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
from connectors.us_federal import (  # noqa: E402
    CONNECTORS,
    _naics,
    sam_opportunities,
    usaspending_awards,
)

FIXED_TS = "2026-12-18T17:45:00+00:00"


def receipts_md_sha256(record: dict) -> str:
    raw = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class UsFederalConnectorsTest(unittest.TestCase):
    def setUp(self):
        self.sources = validate.load(ROOT / "connectors/sources.json")
        self.markets = validate.load(ROOT / "coverage/markets.json")
        self.schema = validate.load(ROOT / "schema/trade_signal.v0.schema.json")
        self.errors, self.source_ids = validate.check_catalog(self.sources, self.markets)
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
        self.assertEqual(sig["receipt"]["redistribution"], "to_verify")

    def test_catalog_alignment_and_tiger_boundary_caveat(self):
        by_id = {s["id"]: s for s in self.sources["sources"]}
        active_fed = {
            sid: s
            for sid, s in by_id.items()
            if sid.startswith("us_federal.") and s["status"] == "active"
        }
        held = {"us_federal.sam_opportunities"}  # code present, held as planned (website endpoints)
        self.assertEqual(set(CONNECTORS.keys()) - held, set(active_fed.keys()))
        for sid in held:
            self.assertEqual(by_id[sid]["status"], "planned")
            self.assertIn("HELD", by_id[sid]["notes"])
        for sid, mod in CONNECTORS.items():
            entry = by_id[sid]
            self.assertEqual(mod.SOURCE_ID, sid)
            self.assertEqual(mod.SOURCE_URL, entry["url"])
            self.assertEqual(mod.ID_FIELD, entry["id_field"])
            self.assertEqual(mod.TRADES, entry["trades"])
            self.assertEqual(mod.COUNTY_RESOLUTION, entry["county_resolution"])
            self.assertEqual(entry["redistribution"], "to_verify")

        # OSHA remains honestly planned under no-key rules.
        self.assertEqual(by_id["us_federal.osha_inspections"]["status"], "planned")
        self.assertIn("403", by_id["us_federal.osha_inspections"]["notes"])

        # TIGER simplified-boundary caveat recorded in both reference file and sources.json.
        tiger = validate.load(ROOT / "connectors/us_ny/reference/ny_counties_tiger.json")
        self.assertIn("simplified", tiger.get("caveat", "").lower())
        self.assertIn("simplified", by_id["us_ny.dec_air_permits_title_v"]["notes"].lower())

    def test_naics_mapping_and_state_validation(self):
        self.assertEqual(_naics.trades_for_naics(["238220"]), ["hvac_mep", "water_treatment"])
        self.assertEqual(_naics.trades_for_naics(["238160", "238210"]), ["roofing", "solar_electrical"])
        self.assertEqual(_naics.trades_for_naics(["561720"]), ["general"])
        self.assertEqual(_naics.trades_for_naics(["999999"]), ["general"])
        self.assertEqual(_naics.normalize_state("ny"), "NY")
        with self.assertRaises(ValueError):
            _naics.normalize_state("New York")

    def test_sam_opportunities_receipts_no_pii_and_ny_filtering(self):
        detail_onondaga = {
            "opportunityId": "SYN-SAM-0001",
            "createdDate": "2026-12-10T12:00:00Z",
            "modifiedDate": "2026-12-12T15:00:00Z",
            "data2": {
                "title": "Synthetic Federal Chiller Maintenance",
                "solicitationNumber": "SYN-SOL-26-001",
                "type": "k",
                "naics": [{"code": ["238220"], "type": "primary"}],
                "solicitation": {
                    "setAside": "SBA",
                    "deadlines": {"response": "2027-01-15T17:00:00-05:00"},
                },
                "placeOfPerformance": {
                    "streetAddress": "100 Example Federal Way",
                    "city": {"name": "Example City"},
                    "state": {"code": "NY"},
                    "zip": "13202",
                },
                "pointOfContact": [
                    {
                        "fullName": "PRIVATE PERSON DO NOT EMIT",
                        "email": "private.person@example.invalid",
                        "phone": "555-010-9999",
                    }
                ],
            },
        }
        detail_nyc = {
            "opportunityId": "SYN-SAM-NYC",
            "modifiedDate": "2026-12-12T10:00:00Z",
            "data2": {
                "title": "Synthetic NYC Roof Repair",
                "naics": [{"code": ["238160"], "type": "primary"}],
                "placeOfPerformance": {
                    "city": {"name": "New York"},
                    "state": {"code": "NY"},
                    "zip": "10001",
                },
            },
        }
        detail_ambig = {
            "opportunityId": "SYN-SAM-AMBIG",
            "modifiedDate": "2026-12-12T09:00:00Z",
            "data2": {
                "title": "Synthetic Cross-County Solar",
                "naics": [{"code": ["238210"], "type": "primary"}],
                "placeOfPerformance": {
                    "city": {"name": "Example Town"},
                    "state": {"code": "NY"},
                    "zip": "13027",
                },
            },
        }
        detail_ohio = {
            "opportunityId": "SYN-SAM-OH",
            "modifiedDate": "2026-12-12T08:00:00Z",
            "data2": {
                "title": "Synthetic Ohio HVAC",
                "naics": [{"code": ["238220"], "type": "primary"}],
                "placeOfPerformance": {
                    "city": {"name": "Example OH City"},
                    "state": {"code": "OH"},
                    "zip": "45433",
                },
            },
        }
        details = {
            "SYN-SAM-0001": detail_onondaga,
            "SYN-SAM-NYC": detail_nyc,
            "SYN-SAM-AMBIG": detail_ambig,
            "SYN-SAM-OH": detail_ohio,
        }

        def fake_fetcher(url, params=None):
            if url == sam_opportunities.SEARCH_URL:
                if (params or {}).get("page", 0) > 0:
                    return {"_embedded": {"results": []}, "page": {"totalPages": 1}}
                pop_st = (params or {}).get("pop_state")
                ids = (
                    ["SYN-SAM-0001", "SYN-SAM-NYC", "SYN-SAM-AMBIG"]
                    if pop_st == "NY"
                    else ["SYN-SAM-0001", "SYN-SAM-OH"]
                )
                return {
                    "_embedded": {
                        "results": [
                            {"_id": oid, "modifiedDate": details[oid]["modifiedDate"]}
                            for oid in ids
                        ]
                    },
                    "page": {"totalPages": 1},
                }
            oid = url.rsplit("/", 1)[-1]
            return details[oid]

        ny_res = list(
            sam_opportunities.fetch(
                state="NY",
                limit=10,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual([s["signal_id"] for s in ny_res], ["us_federal.sam_opportunities:SYN-SAM-0001"])
        sig = ny_res[0]
        self._assert_strict_signal(sig, detail_onondaga)
        self.assertEqual(sig["jurisdiction"], "US-NY")
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["trades"], ["hvac_mep", "water_treatment"])
        self.assertEqual(sig["event_date"], "2026-12-12")
        self.assertEqual(
            sig["receipt"]["record_url"],
            "https://sam.gov/api/prod/opps/v2/opportunities/SYN-SAM-0001",
        )
        # Ensure pointOfContact PII is never emitted.
        serialized = json.dumps(sig)
        for pii in ("PRIVATE PERSON", "private.person@example.invalid", "555-010-9999"):
            self.assertNotIn(pii, serialized)
        self.assertTrue(any("zcta_single_county" in o for o in sig["observed"]))

        # Nationwide fetch keeps non-NY states even when county is null.
        nat_res = list(
            sam_opportunities.fetch(
                limit=10,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(
            [(s["jurisdiction"], s["county"]) for s in nat_res],
            [("US-NY", "Onondaga"), ("US-OH", None)],
        )

    def test_usaspending_awards_ny_fips_pushdown_and_receipts(self):
        award_onondaga = {
            "generated_unique_award_id": "CONT_AWD_SYN_0001",
            "piid": "SYN-PIID-001",
            "description": "SYNTHETIC BOILER MAINTENANCE SERVICES",
            "total_obligation": 125000.0,
            "date_signed": "2025-09-01",
            "period_of_performance": {
                "start_date": "2025-10-01",
                "end_date": "2027-09-30",
            },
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
        # Verify server-side NY Onondaga FIPS 067 pushdown.
        locs = captured_payloads[0]["filters"]["place_of_performance_locations"]
        self.assertEqual(locs, [{"country": "USA", "state": "NY", "county": "067"}])

    def test_federal_cli_dry_run_and_stderr_notes(self):
        out1, err1 = io.StringIO(), io.StringIO()
        with redirect_stdout(out1), redirect_stderr(err1):
            code1 = sam_opportunities.main(["--state", "NY", "--county", "Onondaga", "--limit", "0"])
        # SAM.gov is held as planned, so its CLI fails closed (only active sources run).
        self.assertEqual(code1, 3)
        self.assertEqual(out1.getvalue().strip(), "")
        self.assertIn("not marked active", err1.getvalue())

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


if __name__ == "__main__":
    unittest.main()
