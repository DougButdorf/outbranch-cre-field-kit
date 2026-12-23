"""Offline unit tests for connectors/us_ny/* using purely synthetic fixtures."""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESTRICTED_NY = {"us_ny.doh_cooling_towers"}
# Catalogued, read, and deliberately without a connector: these datasets have no county
# or coordinate for where the work is done, so a connector could honour neither the county
# filters nor the New York City exclusion (Pip, 2026-12-23).
PLANNED_NY = {
    "us_ny.abo_procurement_ida",
    "us_ny.abo_procurement_local_authorities",
    "us_ny.abo_procurement_ldc",
    "us_ny.abo_procurement_state_authorities",
}
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import validate  # noqa: E402
from connectors import _common  # noqa: E402
from connectors.us_ny import (  # noqa: E402
    CONNECTORS,
    _geo,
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
        self.assertTrue(
            set(sig.keys()) <= allowed_root,
            f"extra root keys: {set(sig.keys()) - allowed_root}",
        )
        self.assertTrue(set(self.schema["required"]) <= set(sig.keys()))

        allowed_inferred = set(self.schema["properties"]["inferred"]["properties"].keys())
        self.assertEqual(set(sig["inferred"].keys()), allowed_inferred)

        allowed_receipt = set(self.schema["properties"]["receipt"]["properties"].keys())
        self.assertTrue(set(sig["receipt"].keys()) <= allowed_receipt)
        self.assertEqual(sig["receipt"]["content_sha256"], receipts_md_sha256(raw_row))
        catalog = {e["id"]: e for e in json.loads((ROOT / "connectors/sources.json").read_text())["sources"]}
        self.assertEqual(sig["receipt"]["redistribution"], catalog[sig["receipt"]["source_id"]]["redistribution"])

        if sig.get("geo") is not None:
            self.assertEqual(set(sig["geo"].keys()), {"lat", "lon"})

    def test_every_us_ny_catalog_entry_has_matching_connector(self):
        catalog_ny = {
            s["id"]: s for s in self.sources["sources"] if s["id"].startswith("us_ny.")
        }
        self.assertEqual(set(CONNECTORS.keys()) | PLANNED_NY, set(catalog_ny.keys()))
        for planned in PLANNED_NY:
            entry = catalog_ny[planned]
            self.assertEqual(entry["status"], "planned")
            # Only the state-authority dataset has its own unique id column (transaction_number).
            self.assertEqual(entry["id_field"], "transaction_number" if planned.endswith("state_authorities") else None)
            self.assertIn("No connector", entry["notes"])
            self.assertIn("no county or coordinate", entry["notes"])
            self.assertEqual(entry["redistribution"], "verified")
        for sid, mod in CONNECTORS.items():
            entry = catalog_ny[sid]
            self.assertEqual(mod.SOURCE_ID, sid)
            self.assertEqual(mod.SOURCE_URL, entry["url"])
            self.assertEqual(mod.ID_FIELD, entry["id_field"])
            self.assertEqual(mod.TRADES, entry["trades"])
            self.assertEqual(mod.COUNTY_RESOLUTION, entry["county_resolution"])
            self.assertTrue(isinstance(entry.get("notes"), str) and entry["notes"].strip())
            self.assertIn("77gx-ii52", entry["terms_url"])
            if sid in RESTRICTED_NY:
                self.assertEqual(entry["status"], "restricted")
                self.assertEqual(entry["redistribution"], "to_verify")
            else:
                self.assertEqual(entry["status"], "active")
                self.assertEqual(entry["redistribution"], "verified")

    def test_cooling_towers_stay_restricted_regression(self):
        """Lando, 2026-12-18: NYSDOH limits the cooling tower data to statistical reporting and analysis.
        Changing this needs written clarification from NYSDOH, not a test edit."""
        from connectors import _common
        sid = "us_ny.doh_cooling_towers"
        entry = {s["id"]: s for s in self.sources["sources"]}[sid]
        self.assertEqual(entry["status"], "restricted")
        self.assertEqual(entry["redistribution"], "to_verify")
        self.assertIn("statistical reporting and analysis only", entry["use_restriction"]["text"])
        self.assertIn("24a4-muw7", entry["use_restriction"]["source"])
        # No real signal can be built from it.
        with self.assertRaises(_common.RestrictedSourceError):
            _common.build_signal(
                source_id=sid, record_id="X", jurisdiction="US-NY", trades=["water_treatment"],
                signal_type="cooling_tower_registered", event_date=None, why_now="w", observed=["o"],
                demand="d", basis="b", confidence="low", next_step="n",
                receipt=_common.build_receipt(source_id=sid, source_url=entry["url"], record_id="X",
                                              raw_row={"equipment_id": "X"}, retrieved_at=FIXED_TS),
            )
        # The CLI refuses and prints nothing on stdout.
        import subprocess, sys as _sys
        proc = subprocess.run([_sys.executable, "-B", "-m", "connectors.us_ny.doh_cooling_towers", "--limit", "1"],
                              cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(proc.stdout.strip(), "")
        self.assertIn("restricted", proc.stderr)

    def test_unreadable_catalog_fails_closed(self):
        """Lando, 2026-12-18: an unreadable catalog must not look like an empty one."""
        from connectors import _common
        saved_path, saved_cache = _common._CATALOG_PATH, _common._CATALOG_CACHE
        try:
            _common._CATALOG_PATH = ROOT / "connectors" / "does-not-exist.json"
            _common._CATALOG_CACHE = None
            kwargs = dict(source_id="us_ny.nyserda_solar", record_id="X", jurisdiction="US-NY",
                          trades=["solar_electrical"], signal_type="solar_installed", event_date=None,
                          why_now="w", observed=["o"], demand="d", basis="b", confidence="low",
                          next_step="n", receipt={"source_id": "us_ny.nyserda_solar"})
            with self.assertRaises((_common.CatalogUnavailableError, _common.RestrictedSourceError)):
                _common.build_signal(**kwargs)
            with self.assertRaises(_common.CatalogUnavailableError):
                _common.build_receipt(source_id="us_ny.nyserda_solar", source_url="u", record_id="X",
                                      raw_row={}, retrieved_at=FIXED_TS)
            self.assertTrue(_common.is_restricted("us_ny.nyserda_solar"))
        finally:
            _common._CATALOG_PATH, _common._CATALOG_CACHE = saved_path, saved_cache

    def test_only_active_sources_emit_real_signals(self):
        from connectors import _common
        for sid, status in (("us_il.chicago_building_permits", "reference_only"),
                            ("us_ny.abo_procurement_ida", "planned"),
                            ("us_federal.osha_inspections", "planned")):
            self.assertEqual(_common.catalog_entry(sid)["status"], status)
            with self.assertRaises(_common.RestrictedSourceError):
                _common.require_active(sid)
        _common.require_active("us_ny.nyserda_solar")  # active: no error
        _common.require_active("us_ny.abo_ida_projects")
        _common.require_active("us_federal.sam_opportunities")
    def test_receipt_redistribution_cannot_be_overridden(self):
        from connectors import _common
        import inspect
        self.assertNotIn("redistribution", inspect.signature(_common.build_receipt).parameters)
        with self.assertRaises(TypeError):
            _common.build_receipt(source_id="us_ny.doh_cooling_towers", source_url="u", record_id="X",
                                  raw_row={}, retrieved_at=FIXED_TS, redistribution="verified")
        r = _common.build_receipt(source_id="us_ny.doh_cooling_towers", source_url="u", record_id="X",
                                  raw_row={}, retrieved_at=FIXED_TS)
        self.assertEqual(r["redistribution"], "to_verify")

    def test_tiger_polygons_and_zcta_data_match_62_ny_counties(self):
        ny = next(m for m in self.markets["markets"] if m["jurisdiction"] == "US-NY")
        expected_62 = set(ny["counties"]) | set(ny["excluded"])

        tiger_names = {c["name"] for c in _geo.load_tiger_counties()}
        zcta_names = set(_geo.load_zcta_single_county().values())
        self.assertEqual(tiger_names, expected_62)
        self.assertTrue(zcta_names <= expected_62)

        # Known points inside NY counties (non-NYC and NYC) and outside NY.
        self.assertEqual(_geo.resolve_county_from_point(43.0481, -76.1474), "Onondaga")
        self.assertEqual(_geo.resolve_county_from_point(44.6995, -73.4529), "Clinton")
        self.assertEqual(_geo.resolve_county_from_point(44.6700, -74.9800), "St. Lawrence")
        self.assertEqual(_geo.resolve_county_from_point(40.7580, -73.9855), "New York")
        self.assertIsNone(_geo.resolve_county_from_point(41.8800, -87.6300))

        # Single-county ZCTAs vs. cross-county NY ZCTAs (13027, 13104 span counties).
        self.assertEqual(_geo.resolve_county_from_zcta("13202"), "Onondaga")
        self.assertEqual(_geo.resolve_county_from_zcta("12901"), "Clinton")
        self.assertEqual(_geo.resolve_county_from_zcta("10001"), "New York")
        self.assertIsNone(_geo.resolve_county_from_zcta("13027"))
        self.assertIsNone(_geo.resolve_county_from_zcta("13104"))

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
            self.assertNotIn("$select", params or {})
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
        self.assertEqual(
            [s["signal_id"] for s in results],
            [
                "us_ny.doh_cooling_towers:SYN-CT-0001",
                "us_ny.doh_cooling_towers:SYN-CT-0002",
            ],
        )
        self._assert_strict_signal(results[0], syn_non_comp)
        self._assert_strict_signal(results[1], syn_comp)
        self.assertEqual(results[0]["event_date"], "2026-06-01")
        self.assertEqual(results[0]["inferred"]["confidence"], "medium")
        self.assertNotIn("hvac mechanical", results[0]["inferred"]["demand"].lower())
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
        self.assertEqual(
            [s["signal_id"] for s in recent], ["us_ny.doh_cooling_towers:SYN-CT-0002"]
        )

        # Requesting an excluded NYC county without include_nyc yields [].
        nyc_only = list(
            doh_cooling_towers.fetch(
                county="Kings",
                limit=10,
                fetcher=lambda *a, **k: self.fail(
                    "should not call network for excluded NYC county"
                ),
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(nyc_only, [])

    def test_doh_cooling_towers_excludes_decommissioned_and_out_of_service(self):
        rows = [
            {
                "equipment_id": "SYN-CT-DECOMM",
                "county": "Onondaga",
                "reg_comp": "Non-compliant",
                "ct_status": "Decommissioned",
            },
            {
                "equipment_id": "SYN-CT-OOS",
                "county": "Onondaga",
                "reg_comp": "Non-compliant",
                "ct_status": "Out of Service",
            },
            {
                "equipment_id": "SYN-CT-DISINF",
                "county": "Onondaga",
                "reg_comp": "Compliant",
                "ct_status": "Disinfection Required",
            },
            {
                "equipment_id": "SYN-CT-MISS",
                "county": "Onondaga",
                "reg_comp": "Compliant",
                "ct_status": "Missing Legionella Result",
            },
        ]
        captured_where = []

        def fake_fetcher(url, params=None):
            captured_where.append((params or {}).get("$where", ""))
            return rows if (params or {}).get("$offset", 0) == 0 else []

        active = list(
            doh_cooling_towers.fetch(
                county="Onondaga",
                limit=10,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(
            [s["signal_id"] for s in active],
            [
                "us_ny.doh_cooling_towers:SYN-CT-DISINF",
                "us_ny.doh_cooling_towers:SYN-CT-MISS",
            ],
        )
        self.assertIn("Decommissioned", captured_where[0])
        self.assertIn("Out of Service", captured_where[0])
        for sig in active:
            self.assertEqual(sig["inferred"]["confidence"], "medium")

        with_inactive = list(
            doh_cooling_towers.fetch(
                county="Onondaga",
                limit=10,
                include_inactive=True,
                fetcher=fake_fetcher,
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(with_inactive), 4)
        self.assertEqual(with_inactive[0]["inferred"]["confidence"], "low")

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
        syn_row_second_tank = dict(syn_row, capacity_in_gallons="25000")
        seen_params = []

        def fake_fetcher(url, params=None):
            seen_params.append(params)
            return (
                [syn_row, syn_row_second_tank]
                if (params or {}).get("$offset", 0) == 0
                else []
            )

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
        self.assertEqual(sig["receipt"]["record_id"], "7-000001")
        self.assertEqual(sig["receipt"]["record_id"], "7-000001")
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["geo"], {"lat": 43.05, "lon": -76.15})
        self.assertIsNone(sig["event_date"])
        self.assertFalse(any("capacity" in o.lower() or "gallons" in o.lower() for o in sig["observed"]))
        self.assertNotIn("$select", seen_params[0])
        self.assertIn("site_status_name='Active'", seen_params[0]["$where"])
        self.assertEqual(
            sig["receipt"]["record_url"],
            "https://data.ny.gov/resource/pteg-c78n.json?program_number=7-000001&program_type=PBS",
        )
        self.assertTrue(
            any("first matching active row" in line for line in sig["observed"])
        )

        # Undated dataset must return [] rather than fabricate dates when since is given.
        since_results = list(
            dec_bulk_storage.fetch(
                since="2026-01-01",
                fetcher=lambda *a, **k: self.fail(
                    "should not fetch undated table when since is set"
                ),
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(since_results, [])

    def test_dec_air_permits_state_zcta_resolution_and_nyc_exclusion(self):
        syn_onondaga = {
            "permit_id": "7-0000-00001/00001",
            "facility_name": "EXAMPLE ONONDAGA FACILITY",
            "facility_location": "10 EXAMPLE RD",
            "facility_city": "EXAMPLE CITY",
            "facility_zip": "13202",
            "issue_date": "2026-05-10T00:00:00.000",
            "expiration_date": "2036-05-09T00:00:00.000",
            "url_to_permit_text": {"url": "https://example.invalid/permit-state.pdf"},
        }
        syn_nyc = {
            "permit_id": "2-0000-00002/00001",
            "facility_name": "EXAMPLE NYC FACILITY",
            "facility_location": "20 EXAMPLE AVE",
            "facility_city": "NEW YORK",
            "facility_zip": "10001",
            "issue_date": "2026-05-11T00:00:00.000",
        }
        syn_cross_county = {
            "permit_id": "7-0000-00003/00001",
            "facility_name": "EXAMPLE AMBIGUOUS ZIP FACILITY",
            "facility_location": "30 EXAMPLE LN",
            "facility_city": "EXAMPLE TOWN",
            "facility_zip": "13027",  # Spans Onondaga/Oswego/Cayuga -> must stay None
            "issue_date": "2026-05-12T00:00:00.000",
        }
        all_rows = [syn_onondaga, syn_nyc, syn_cross_county]

        # Default non-NYC run excludes NYC (10001) AND ambiguous cross-county ZIP (13027).
        non_nyc = list(
            dec_air_permits_state.fetch(
                limit=10,
                fetcher=lambda url, params=None: all_rows if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(non_nyc), 1)
        sig = non_nyc[0]
        self._assert_strict_signal(sig, syn_onondaga)
        self.assertEqual(sig["county"], "Onondaga")
        self.assertTrue(
            any("zcta_single_county" in line and "not a verified facility location" in line for line in sig["observed"])
        )

        # County-filtered query finds only Onondaga, excluding ambiguous 13027.
        onondaga_only = list(
            dec_air_permits_state.fetch(
                county="Onondaga",
                limit=10,
                fetcher=lambda url, params=None: all_rows if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual([s["signal_id"] for s in onondaga_only], ["us_ny.dec_air_permits_state:7-0000-00001/00001"])

        # Direct normalize_row confirms cross-county ZCTA stays None (never guesses).
        ambig = dec_air_permits_state.normalize_row(syn_cross_county, retrieved_at=FIXED_TS, synthetic=True)
        self.assertIsNotNone(ambig)
        self.assertIsNone(ambig["county"])

    def test_dec_air_permits_title_v_tiger_polygon_and_nyc_exclusion(self):
        syn_onondaga = {
            "permit_id": "7-0000-00002/00002",
            "facility_name": "EXAMPLE MAJOR PLANT",
            "facility_location": "20 EXAMPLE PKWY",
            "facility_city": "EXAMPLE CITY",
            "facility_zip": "13202",
            "issue_date": "2025-07-25T00:00:00.000",
            "expiration_date": "2030-07-24T00:00:00.000",
            "url_to_permit_text": {"url": "https://example.invalid/permit-tv.pdf"},
            "georeference": {"type": "Point", "coordinates": [-76.1474, 43.0481]},
        }
        syn_nyc = {
            "permit_id": "2-0000-00003/00001",
            "facility_name": "EXAMPLE MANHATTAN PLANT",
            "facility_location": "1 EXAMPLE PLAZA",
            "facility_city": "NEW YORK",
            "facility_zip": "10001",
            "issue_date": "2025-08-01T00:00:00.000",
            "georeference": {"type": "Point", "coordinates": [-73.9855, 40.7580]},
        }
        syn_no_geo = {
            "permit_id": "7-0000-00004/00001",
            "facility_name": "EXAMPLE NO GEO PLANT",
            "facility_location": "40 EXAMPLE WAY",
            "facility_city": "EXAMPLE CITY",
            "facility_zip": "13202",  # Title V must use TIGER polygon only, not ZIP fallback
            "issue_date": "2025-08-02T00:00:00.000",
        }
        rows = [syn_onondaga, syn_nyc, syn_no_geo]

        res = list(
            dec_air_permits_title_v.fetch(
                since="2025-01-01",
                limit=10,
                fetcher=lambda url, params=None: rows if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(res), 1)
        sig = res[0]
        self._assert_strict_signal(sig, syn_onondaga)
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["geo"], {"lat": 43.0481, "lon": -76.1474})
        self.assertIn("permit_id=7-0000-00002%2F00002", sig["receipt"]["record_url"])
        self.assertTrue(any("tiger_county_polygon" in line for line in sig["observed"]))

        # Title V row without georeference keeps county=None (no ZIP guessing).
        no_geo_sig = dec_air_permits_title_v.normalize_row(syn_no_geo, retrieved_at=FIXED_TS, synthetic=True)
        self.assertIsNotNone(no_geo_sig)
        self.assertIsNone(no_geo_sig["county"])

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

    def test_dol_elevator_contractors_zcta_and_market_map(self):
        syn_upstate = {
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
        syn_nyc = {
            "license_number": "SYN-ELEV-NYC",
            "business_name": "EXAMPLE NYC ELEVATOR",
            "city": "BROOKLYN",
            "state": "NY",
            "zip_code": "11201",
            "license_status": "Active",
        }
        syn_out_of_state = {
            "license_number": "SYN-ELEV-NJ",
            "business_name": "EXAMPLE NJ ELEVATOR",
            "city": "NEWARK",
            "state": "NJ",
            "zip_code": "07102",
            "license_status": "Active",
        }
        rows = [syn_upstate, syn_nyc, syn_out_of_state]
        results = list(
            dol_elevator_contractors.fetch(
                limit=10,
                fetcher=lambda url, params=None: rows if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        self.assertEqual(len(results), 1)
        sig = results[0]
        self._assert_strict_signal(sig, syn_upstate)
        self.assertEqual(sig["county"], "Onondaga")
        self.assertEqual(sig["event_date"], "2026-02-10")
        self.assertIn("not a building buyer", sig["inferred"]["demand"].lower())
        self.assertTrue(any("zcta_single_county" in line for line in sig["observed"]))

    def test_cli_dry_run_stderr_notes_and_bad_since_error(self):
        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with redirect_stdout(out_buf), redirect_stderr(err_buf):
            code = dec_air_permits_state.main(["--county", "Onondaga", "--limit", "0"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out_buf.getvalue()), [])
        self.assertIn("zcta_single_county", err_buf.getvalue())

        out_buf2 = io.StringIO()
        err_buf2 = io.StringIO()
        with redirect_stdout(out_buf2), redirect_stderr(err_buf2):
            code2 = dec_air_permits_title_v.main(["--county", "Onondaga", "--limit", "0"])
        self.assertEqual(code2, 0)
        self.assertEqual(json.loads(out_buf2.getvalue()), [])
        self.assertIn("tiger_county_polygon", err_buf2.getvalue())

        out_buf3 = io.StringIO()
        err_buf3 = io.StringIO()
        with redirect_stdout(out_buf3), redirect_stderr(err_buf3):
            code3 = _common.run_connector_cli(
                source_id="us_ny.dec_air_permits_state",
                description="test",
                fetch_fn=lambda **k: iter(()),
                argv=["--county", "Onondaga", "--limit", "0"],
                supports_county=False,
            )
        self.assertEqual(code3, 0)
        self.assertEqual(json.loads(out_buf3.getvalue()), [])
        self.assertIn("cannot filter by county", err_buf3.getvalue())

        with self.assertRaises(ValueError):
            list(doh_cooling_towers.fetch(since="not-a-date", limit=1))

    def test_dec_bulk_storage_keeps_programs_that_share_a_number_distinct(self):
        base = {"program_number": "1-000003", "program_facility_name": "EXAMPLE", "county": "ONONDAGA",
                "site_status_name": "Active", "zip_code": "13204"}
        rows = [dict(base, program_type="PBS"), dict(base, program_type="CBS"), dict(base, program_type="PBS")]
        sigs = list(dec_bulk_storage.fetch(county="Onondaga", limit=10,
                                           fetcher=lambda url, params=None: rows if (params or {}).get("$offset", 0) == 0 else [],
                                           retrieved_at=FIXED_TS, synthetic=True))
        self.assertEqual(sorted(s["signal_id"] for s in sigs),
                         ["us_ny.dec_bulk_storage:CBS:1-000003", "us_ny.dec_bulk_storage:PBS:1-000003"])
        self.assertTrue(all("program_type=" in s["receipt"]["record_url"] for s in sigs))

    def test_module_cli_invocation_emits_no_runpy_runtime_warning(self):
        # Restricted: refuses with exit 3 and a restriction note, but never a runpy warning.
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "connectors.us_ny.doh_cooling_towers", "--limit", "0"],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 3)
        self.assertNotIn("RuntimeWarning", proc.stderr)
        for mod in (
            "connectors.us_ny.dec_bulk_storage",
            "connectors.us_federal.usaspending_awards",
        ):
            proc = subprocess.run(
                [sys.executable, "-B", "-m", mod, "--limit", "0"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc.stdout), [])
            self.assertEqual(proc.stderr, "", f"unexpected stderr for {mod}: {proc.stderr!r}")

    def test_nyserda_solar_emits_street_address_only_for_non_residential(self):
        """Pip, 2026-12-23: 3x8r-34rs now publishes street_address and purchase_type for
        non-residential projects. NYSERDA's dictionary says a blank street address means
        the project is residential (a home) or the address is unavailable. A residential
        row's address is never emitted, even when a caller asks for residential rows."""
        non_res = {
            "project_number": "SYN-SOLAR-ADDR",
            "city": "Example City",
            "county": "Onondaga",
            "zip_code": "13202",
            "sector": "Non-Residential",
            "street_address": "10 Example Pkwy",
            "purchase_type": "Power Purchase Agreement",
            "project_status": "Complete",
            "date_install": "2020-05-01T00:00:00.000",
            "totalnameplatekwdc": "500.0",
        }
        no_address = dict(non_res, project_number="SYN-SOLAR-NOADDR", street_address=" ", purchase_type=None)
        residential = dict(
            non_res,
            project_number="SYN-SOLAR-RES",
            sector="Residential",
            street_address="99 Example Home St",
            purchase_type="Lease",
        )
        rows = [non_res, no_address, residential]
        results = list(
            nyserda_solar.fetch(
                limit=10,
                include_residential=True,
                fetcher=lambda url, params=None: rows if (params or {}).get("$offset", 0) == 0 else [],
                retrieved_at=FIXED_TS,
                synthetic=True,
            )
        )
        by_id = {s["signal_id"]: s for s in results}
        self.assertEqual(len(results), 3)
        for sig, raw in zip(results, rows):
            self._assert_strict_signal(sig, raw)
        with_address = by_id["us_ny.nyserda_solar:SYN-SOLAR-ADDR"]
        self.assertEqual(with_address["address"], "10 Example Pkwy")
        self.assertIn("Purchase type: Power Purchase Agreement", with_address["observed"])
        without_address = by_id["us_ny.nyserda_solar:SYN-SOLAR-NOADDR"]
        self.assertIsNone(without_address["address"])
        self.assertFalse(any(o.startswith("Purchase type") for o in without_address["observed"]))
        home = by_id["us_ny.nyserda_solar:SYN-SOLAR-RES"]
        self.assertIsNone(home["address"])
        self.assertNotIn("Example Home St", json.dumps(home))

    def test_cli_says_on_stderr_when_output_was_cut_off(self):
        """Pip, 2026-12-23: the default --limit 100 hid that a county had more matches.
        The CLI asks for one more signal than the limit, so the note is printed only when
        more records really matched."""
        pool = [{"signal_id": f"x:{i}"} for i in range(5)]

        def run(argv):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = _common.run_connector_cli(
                    source_id="us_ny.nyserda_solar",
                    description="test",
                    fetch_fn=lambda **k: iter(pool[: k["limit"]]),
                    argv=argv,
                )
            return code, json.loads(out.getvalue()), err.getvalue()

        code, shown, err = run(["--limit", "2"])
        self.assertEqual(code, 0)
        self.assertEqual(len(shown), 2)
        self.assertIn("cut off at --limit 2", err)
        self.assertIn("More than 2 records matched", err)

        code, shown, err = run(["--limit", "5"])  # exactly the limit matched: nothing was cut
        self.assertEqual(len(shown), 5)
        self.assertNotIn("cut off", err)

        code, shown, err = run(["--limit", "50"])
        self.assertEqual(len(shown), 5)
        self.assertNotIn("cut off", err)

        code, shown, err = run(["--limit", "0"])  # no request beyond zero
        self.assertEqual((code, shown, err), (0, [], ""))


if __name__ == "__main__":
    unittest.main()
