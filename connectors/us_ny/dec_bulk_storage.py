#!/usr/bin/env python3
"""Connector for NYS DEC Bulk Storage Facilities (us_ny.dec_bulk_storage).

Reads public NY Open Data Socrata dataset ``pteg-c78n`` without credentials.
Note: ``program_number`` can occasionally appear across multiple ``program_type``
rows (e.g. PBS vs. CBS); per ``RECEIPTS.md``, ``record_url`` queries by
``program_number`` without ``$select`` and each raw row is hashed separately.
Dry-run by default: prints an ``outbranch.trade_signal.v0`` JSON array to stdout.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable, Iterator

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from connectors._common import (  # noqa: E402
    NYC_COUNTIES,
    build_receipt,
    build_signal,
    clean_float,
    clean_text,
    clean_zip,
    extract_georeference,
    fetch_json,
    iter_socrata_rows,
    normalize_county,
    ny_county_where,
    parse_since,
    run_connector_cli,
    socrata_record_url,
    utcnow_iso,
)

SOURCE_ID = "us_ny.dec_bulk_storage"
SOURCE_URL = "https://data.ny.gov/resource/pteg-c78n.json"
ID_FIELD = "program_number"
JURISDICTION = "US-NY"
TRADES = ["environmental_mep"]
SIGNAL_TYPE = "bulk_storage_facility_active"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = "source_county_field"


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw NYS DEC bulk-storage row into an ``outbranch.trade_signal.v0`` dict."""
    program_number = clean_text(row.get("program_number"))
    if not program_number:
        return None

    program_type = clean_text(row.get("program_type"))
    record_id = program_number
    county = normalize_county(row.get("county"))
    locality = clean_text(row.get("locality"))
    street = clean_text(row.get("address_1"))
    zip_code = clean_zip(row.get("zip_code"))
    geo = extract_georeference(row.get("georeference"))

    facility_name = clean_text(row.get("program_facility_name"))
    site_status = clean_text(row.get("site_status_name"))
    site_type = clean_text(row.get("site_type_name"))
    # Capacity is deliberately omitted (Lando, 2026-12-18): rows are per tank and
    # material, so neither one row nor a sum is a reliable facility capacity.

    status_lower = (site_status or "").lower()
    signal_type = (
        SIGNAL_TYPE
        if status_lower == "active"
        else "bulk_storage_facility_registered"
    )
    why_now = (
        f"NYS DEC lists {program_type or 'bulk storage'} facility {program_number} "
        f"as {site_status or 'registered'} in the statewide bulk storage registry."
    )

    observed: list[str] = [f"NYS DEC bulk storage program_number: {program_number}"]
    if program_type:
        observed.append(f"Program type: {program_type}")
    if facility_name:
        observed.append(f"Facility name: {facility_name}")
    if site_status:
        observed.append(f"Site status: {site_status}")
    if site_type:
        observed.append(f"Site type: {site_type}")
    if zip_code:
        observed.append(f"Recorded ZIP code: {zip_code}")
    observed.append(
        "Dataset granularity: NYS DEC pteg-c78n has multiple tank/material rows per "
        "program_number (and reuses some program_numbers across program_types); "
        "record_url returns all rows for program_number and content_sha256 hashes "
        "the first matching active row."
    )

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=record_id,
        # program_number repeats across program_type, so the record URL filters on both.
        record_url=socrata_record_url(
            SOURCE_URL,
            **{ID_FIELD: program_number, "program_type": program_type},
        ),
        raw_row=row,
        retrieved_at=retrieved_at,
    )

    sig = build_signal(
        source_id=SOURCE_ID,
        record_id=record_id,
        jurisdiction=JURISDICTION,
        county=county,
        locality=locality,
        address=street,
        geo=geo,
        trades=TRADES,
        signal_type=signal_type,
        event_date=None,
        why_now=why_now,
        observed=observed,
        demand="Bulk storage tank inspection, compliance testing, environmental remediation, or mechanical service",
        basis=(
            "Active NYS DEC petroleum and chemical bulk storage facilities carry recurring "
            "tank inspection, leak-detection, and environmental compliance obligations."
        ),
        confidence="low",
        next_step=(
            "Review the NYS DEC facility record for tank ages and inspection due dates, "
            "then verify who handles environmental and tank compliance for the site."
        ),
        receipt=receipt,
        synthetic=synthetic,
    )
    if program_type:
        # Unique per program: program_number alone collides across program types.
        sig["signal_id"] = f"{SOURCE_ID}:{program_type}:{program_number}"
    return sig


def fetch(
    county: str | None = None,
    since: str | None = None,
    limit: int = 100,
    *,
    include_nyc: bool = False,
    include_inactive: bool = False,
    page_size: int = 1000,
    fetcher: Callable[..., Any] = fetch_json,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield ``outbranch.trade_signal.v0`` dicts from NYS DEC Bulk Storage."""
    since_iso = parse_since(since)
    if limit <= 0:
        return
    # Socrata pteg-c78n carries no event date column; do not fabricate dates when --since is set.
    if since_iso is not None:
        return

    target_county = normalize_county(county) if county else None
    if target_county and not include_nyc and target_county in NYC_COUNTIES:
        return

    clauses: list[str] = []
    if not include_inactive:
        clauses.append("site_status_name='Active'")
    c_where = ny_county_where(target_county, include_nyc=include_nyc)
    if c_where:
        clauses.append(c_where)
    where = " AND ".join(clauses) if clauses else None

    ts = retrieved_at or utcnow_iso()
    seen_ids: set[str] = set()
    emitted = 0
    effective_page = min(page_size, max(limit * 2, 50))

    for row in iter_socrata_rows(
        SOURCE_URL,
        where=where,
        page_size=effective_page,
        fetcher=fetcher,
    ):
        sig = normalize_row(row, retrieved_at=ts, synthetic=synthetic)
        if sig is None:
            continue
        if not include_nyc and (sig["county"] is None or sig["county"] in NYC_COUNTIES):
            continue
        if target_county and sig["county"] != target_county:
            continue
        rec_id = sig["signal_id"]
        if rec_id in seen_ids:
            continue
        seen_ids.add(rec_id)
        yield sig
        emitted += 1
        if emitted >= limit:
            return


def main(argv: list[str] | None = None) -> int:
    return run_connector_cli(
        source_id=SOURCE_ID,
        description="Fetch NYS DEC Active Bulk Storage Facilities as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
    )


if __name__ == "__main__":
    raise SystemExit(main())
