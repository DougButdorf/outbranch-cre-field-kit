"""Offline unit tests for connectors/us_ny/* using purely synthetic fixtures."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import validate  # noqa: E402
from connectors import _common  # noqa: E402
from connectors.us_ny import (  # noqa: E402
    CONNECTORS,
    dec_air_permits_state,
    dec_air_permits_title_v,
    dec_bulk_storage,
    doh_cooling_towers,
    dol_elevator_contractors,
    nyserda_solar,
)

FIXED_TS = "2026-12-18T17:30:00+00:00"


def receipts_md_sha256(record: dict) -> str:
    """Exact formula documented in RECEIPTS.md."""
    raw = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class UsNyConnectorsTest(unittest.TestCase):
    def setUp(self):
        self.sources = validate.load(ROOT / "connectors/sources.json")
        self.markets = validate.load(ROOT / "coverage/markets.json")
        self.schema = validate.load(ROOT / "schema/trade_signal.v0.schema.json")
        self.errors, self.source_ids = validate.check_catalog(self.sources, self.markets)
        self.assertEqual(self.errors, [])

    def _assert_strict_signal(self, sig: dict, raw_row: dict) -> None:
        self.assertEqual(validate.check_signal(sig, self.source_ids), [])

        allowed_root = set(self.schema["properties"].keys())
        self.assertTrue(set(sig.keys()) <= allowed_root, f"extra root keys: {set(sig.keys()) - allowed_root}")
        self.assertTrue(set(self.schema["required"]) <= set(sig.keys()))

        allowed_inferred = set(self.schema["properties"]["inferred"]["properties"].keys())
        self.assertEqual(set(sig["inferred"].keys()), allowed_inferred)

        allowed_receipt = set(self.schema["properties"]["receipt"]["properties"].keys())
        self.assertTrue(set(sig["receipt"].keys()) <= allowed_receipt)
        self.assertEqual(sig["receipt"]["content_sha256"], receipts_md_sha256(raw_row))
        self.assertEqual(sig["receipt"]["redistribution"], "to_verify")

        if sig.get("geo") is not None:
            self.assertEqual(set(sig["geo"].keys()), {"lat", "lon"})

    def test_every_us_ny_catalog_entry_has_matching_connector(self):
        catalog_ny = {
            s["id"]: s for s in self.sources["sources"] if s["id"].startswith("us_ny.")
        }
        self.assertEqual(set(CONNECTORS.keys()), set(catalog_ny.keys()))
        for sid, mod in CONNECTORS.items():
            entry = catalog_ny[sid]
            self.assertEqual(mod.SOURCE_ID, sid)
            self.assertEqual(mod.SOURCE_URL, entry["url"])
            self.assertEqual(mod.TRADES, entry["trades"])
            self.assertEqual(entry["status"], "available")
            self.assertEqual(entry["redistribution"], "to_verify")

    def test_county_normalization_and_st_lawrence_where_variants(self):
        self.assertEqual(_common.normalize_county("ST LAWRENCE COUNTY"), "St. Lawrence")
        self.assertEqual(_common.normalize_county("StLawrence"), "St. Lawrence")
        self.assertEqual(_common.normalize_county("onondaga"), "Onondaga")
        where = _common.ny_county_where("St. Lawrence")
        self.assertIn("'ST. LAWRENCE'", where)
        self.assertIn("'ST LAWRENCE'", where)
        self.assertIn("'SAINT LAWRENCE'", where)

    def test_doh_cooling_towers_triple_l_and_pagination_dedup(self):
        syn_non_comp = {
            "equipment_id": "SYN-CT-0001",
            "county": "Onondaga",
            "reg_comp": "Non-compliant",
            "ct_status": "Sample_Required",
            "last_sampled_days": "180",
            "equipment_street_address": "100 Example Plaza",
            "equipment_location_city": "Example City",
            "equipment_location_zip": "13202-0001",
            "equipment_last_legionellla_sample_collection_date": "2026-06-01",
            "equipment_last_legionella_test_result": "lt20",
            "equipment_tower_operation_duration": "Year-round",
        }
        syn_nyc = {
            "equipment_id": "SYN-CT-NYC",
            "county": "Kings",
            "reg_comp": "Compliant",
            "equipment_street_address": "200 Example Ave",
            "equipment_location_city": "Example Borough",
        }
        syn_comp = {
            "equipment_id": "SYN-CT-0002",
            "county": "Onondaga",
            "reg_comp": "Compliant",
            "equipment_street_address": "300 Example Way",
            "equipment_location_city": "Example City",
            "equipment_last_legionella_sample_collection_date": "2026-11-15",
        }
        pages = [
            [syn_non_comp, syn_nyc],
            [syn_non_comp, syn_comp],
        ]

        def fake_fetcher(url, params=None):
            self.assertEqual(url, doh_cooling_towers.SOURCE_URL)
            offset = int((params or {}).get("$offset", 0))
            idx = offset // 2
            return pages[idx] if idx < len(pages) else []

        results = list(
            doh_cooling_towers.fetch(
                county="Onondaga",
                limit=10,
                page_size=2,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual([s["signal_id"] for s in results], [
            "us_ny.doh_cooling_towers:SYN-CT-0001",
            "us_ny.doh_cooling_towers:SYN-CT-0002",
        ])
        self._assert_strict_signal(results[0], syn_non_comp)
        self._assert_strict_signal(results[1], syn_comp)
        self.assertEqual(results[0]["event_date"], "2026-06-01")
        self.assertEqual(results[0]["inferred"]["confidence"], "medium")
        self.assertEqual(results[1]["event_date"], "2026-11-15")
        self.assertEqual(results[1]["inferred"]["confidence"], "low")
        self.assertEqual(
            results[0]["receipt"]["record_url"],
            "https://health.data.ny.gov/resource/24a4-muw7.json?equipment_id=SYN-CT-0001",
        )

        # Since filter keeps only the newer synthetic record.
        recent = list(
            doh_cooling_towers.fetch(
                county="Onondaga",
                since="2026-10-01",
                limit=10,
                page_size=2,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual([s["signal_id"] for s in recent], ["us_ny.doh_cooling_towers:SYN-CT-0002"])

        # Requesting an excluded NYC county without include_nyc yields [].
        nyc_only = list(
            doh_cooling_towers.fetch(
                county="Kings",
                limit=10,
                fetcher=lambda *a, **k: self.fail("should not call network for excluded NYC county"),
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(nyc_only, [])

    def test_dec_bulk_storage_connector_and_since_honesty(self):
        syn_row = {
            "program_number": "7-000001",
            "program_type": "PBS",
            "site_type_name": "Commercial/Retail",
            "program_facility_name": "EXAMPLE PLAZA LLC",
            "address_1": "100 EXAMPLE BLVD",
            "locality": "EXAMPLE CITY",
            "zip_code": "13204",
            "county": "ONONDAGA",
            "site_status_name": "Active",
            "capacity_in_gallons": "12000",
            "georeference": {"type": "Point", "coordinates": [-76.15, 43.05]},
        }
        seen_params = []

        def fake_fetcher(url, params=None):
            seen_params.append(params)
            return [syn_row] if (params or {}).get("$offset", 0) == 0 else []

        results = list(
            dec_bulk_storage.fetch(
                county="Onondaga",
                limit=5,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(results), 1)
        sig = results[0]
        self._assert_strict_signal(sig, syn_row)
        self.assertEqual(sig["signal_id"], "us_ny.dec_bulk_storage:PBS:7-000001")
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["geo"], {"lat": 43.05, "lon": -76.15})
        self.assertIsNone(sig["event_date"])
        self.assertIn("site_status_name='Active'", seen_params[0]["$where"])
        self.assertIn("program_type=PBS", sig["receipt"]["record_url"])
        self.assertIn("program_number=7-000001", sig["receipt"]["record_url"])

        # Undated dataset must return [] rather than fabricate dates when since is given.
        since_results = list(
            dec_bulk_storage.fetch(
                since="2026-01-01",
                fetcher=lambda *a, **k: self.fail("should not fetch undated table when since is set"),
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(since_results, [])

    def test_dec_air_permits_state_and_title_v(self):
        syn_state = {
            "permit_id": "7-0000-00001/00001",
            "facility_name": "EXAMPLE STATE FACILITY",
            "facility_location": "10 EXAMPLE RD",
            "facility_city": "EXAMPLE TOWN",
            "facility_zip": "13000",
            "issue_date": "2026-05-10T00:00:00.000",
            "expiration_date": "2036-05-09T00:00:00.000",
            "url_to_permit_text": {"url": "https://example.invalid/permit-state.pdf"},
        }
        syn_title_v = {
            "permit_id": "7-0000-00002/00002",
            "facility_name": "EXAMPLE MAJOR PLANT",
            "facility_location": "20 EXAMPLE PKWY",
            "facility_city": "EXAMPLE CITY",
            "facility_zip": "13001",
            "issue_date": "2025-07-25T00:00:00.000",
            "expiration_date": "2030-07-24T00:00:00.000",
            "url_to_permit_text": {"url": "https://example.invalid/permit-tv.pdf"},
            "georeference": {"type": "Point", "coordinates": [-76.10, 43.10]},
        }

        state_res = list(
            dec_air_permits_state.fetch(
                limit=5,
                fetcher=lambda url, params=None: [syn_state] if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(state_res), 1)
        self._assert_strict_signal(state_res[0], syn_state)
        self.assertEqual(state_res[0]["event_date"], "2026-05-10")
        self.assertIsNone(state_res[0]["county"])

        # Passing county to a table with no county column returns [] rather than silently broadening.
        county_filtered = list(
            dec_air_permits_state.fetch(
                county="Onondaga",
                limit=5,
                fetcher=lambda url, params=None: [syn_state] if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(county_filtered, [])

        tv_res = list(
            dec_air_permits_title_v.fetch(
                since="2025-01-01",
                limit=5,
                fetcher=lambda url, params=None: [syn_title_v] if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(tv_res), 1)
        self._assert_strict_signal(tv_res[0], syn_title_v)
        self.assertEqual(tv_res[0]["geo"], {"lat": 43.10, "lon": -76.10})
        self.assertIn("permit_id=7-0000-00002%2F00002", tv_res[0]["receipt"]["record_url"])

    def test_nyserda_solar_connector(self):
        syn_solar = {
            "project_number": "SYN-SOLAR-001",
            "city": "Example City",
            "county": "St Lawrence",
            "zip_code": "13676",
            "sector": "Non-Residential",
            "date_install": "2018-06-15T00:00:00.000",
            "project_status": "Complete",
            "contractor": "Example Solar LLC",
            "inverter_manufacturer": "ExampleInv",
            "primary_inverter_model_number": "Model-100",
            "inverter_quantity": "2",
            "pv_module_manufacturer": "ExamplePV",
            "pv_module_model_number": "Panel-400",
            "totalnameplatekwdc": "250.0",
            "latitude": "44.67",
            "longitude": "-74.98",
        }
        captured = []

        def fake_fetcher(url, params=None):
            captured.append(params)
            return [syn_solar] if (params or {}).get("$offset", 0) == 0 else []

        results = list(
            nyserda_solar.fetch(
                county="St. Lawrence",
                limit=5,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(results), 1)
        sig = results[0]
        self._assert_strict_signal(sig, syn_solar)
        self.assertEqual(sig["county"], "St. Lawrence")
        self.assertEqual(sig["event_date"], "2018-06-15")
        self.assertEqual(sig["geo"], {"lat": 44.67, "lon": -74.98})
        self.assertIn("sector='Non-Residential'", captured[0]["$where"])
        self.assertIn("ST LAWRENCE", captured[0]["$where"])

    def test_dol_elevator_contractors_connector_marks_market_map(self):
        syn_contr = {
            "license_number": "SYN-ELEV-001",
            "license_type": "Elevator Contractor License",
            "business_name": "EXAMPLE VERTICAL TRANSIT LLC",
            "dba_name": "EXAMPLE ELEVATOR",
            "address": "50 EXAMPLE AVE",
            "city": "EXAMPLE CITY",
            "state": "NY",
            "zip_code": "13202",
            "issued_date": "2026-02-10T00:00:00.000",
            "expiration_date": "2028-02-10T00:00:00.000",
            "license_status": "Active",
        }
        results = list(
            dol_elevator_contractors.fetch(
                limit=5,
                fetcher=lambda url, params=None: [syn_contr] if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(results), 1)
        sig = results[0]
        self._assert_strict_signal(sig, syn_contr)
        self.assertEqual(sig["event_date"], "2026-02-10")
        self.assertIn("not a building buyer", sig["inferred"]["demand"].lower())

    def test_cli_dry_run_and_bad_since_error(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = doh_cooling_towers.main(["--limit", "0"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue()), [])

        with self.assertRaises(ValueError):
            list(doh_cooling_towers.fetch(since="not-a-date", limit=1))


if __name__ == "__main__":
    unittest.main()
