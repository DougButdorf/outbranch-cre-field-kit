#!/usr/bin/env python3
"""Connector for NYS DEC Title V Air Permits (us_ny.dec_air_permits_title_v).

Reads public NY Open Data Socrata dataset ``4n3a-en4b`` without credentials.
This upstream table carries no ``county`` column; coordinates from ``georeference``
are placed inside NY counties using simplified US Census TIGER county boundaries
(``tiger_county_polygon``). Rows whose county cannot be resolved are omitted
from county-filtered and default non-NYC runs.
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
    clean_date,
    clean_text,
    clean_zip,
    extract_georeference,
    extract_url,
    fetch_json,
    iter_socrata_rows,
    normalize_county,
    parse_since,
    run_connector_cli,
    socrata_quote,
    socrata_record_url,
    utcnow_iso,
)
from connectors.us_ny._geo import (  # noqa: E402
    METHOD_TIGER_POLYGON,
    resolve_ny_county,
)

SOURCE_ID = "us_ny.dec_air_permits_title_v"
SOURCE_URL = "https://data.ny.gov/resource/4n3a-en4b.json"
ID_FIELD = "permit_id"
JURISDICTION = "US-NY"
TRADES = ["hvac_mep"]
SIGNAL_TYPE = "air_permit_title_v"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_TIGER_POLYGON
COUNTY_CLI_NOTE = (
    "no upstream county column; resolving georeference points via US Census "
    "TIGER county polygons (tiger_county_polygon) and omitting rows whose county "
    "cannot be resolved."
)


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw NYS DEC Title V air-permit row into an ``outbranch.trade_signal.v0`` dict."""
    permit_id = clean_text(row.get("permit_id"))
    if not permit_id:
        return None

    locality = clean_text(row.get("facility_city"))
    address = clean_text(row.get("facility_location"))
    zip_code = clean_zip(row.get("facility_zip"))
    facility_name = clean_text(row.get("facility_name"))
    issue_date = clean_date(row.get("issue_date"))
    exp_date = clean_date(row.get("expiration_date"))
    doc_url = extract_url(row.get("url_to_permit_text"))
    geo = extract_georeference(row.get("georeference"))
    county, method = resolve_ny_county(
        row.get("county"),
        geo=geo,
        allow_polygon=True,
        allow_zcta=False,
    )

    if issue_date and exp_date:
        why_now = (
            f"NYS DEC Title V air permit {permit_id} was issued {issue_date} "
            f"and expires {exp_date}."
        )
    elif issue_date:
        why_now = f"NYS DEC Title V air permit {permit_id} was issued {issue_date}."
    else:
        why_now = f"NYS DEC lists active Title V air permit {permit_id}."

    observed: list[str] = [f"NYS DEC Title V air permit_id: {permit_id}"]
    if facility_name:
        observed.append(f"Facility name: {facility_name}")
    if issue_date:
        observed.append(f"Permit issue date: {issue_date}")
    if exp_date:
        observed.append(f"Permit expiration date: {exp_date}")
    if zip_code:
        observed.append(f"Recorded ZIP code: {zip_code}")
    if county and method == METHOD_TIGER_POLYGON:
        observed.append(
            f"County resolved from georeference via US Census TIGER polygon "
            f"({METHOD_TIGER_POLYGON}): {county}"
        )
    if doc_url:
        observed.append(f"Public permit text URL: {doc_url}")

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=permit_id,
        record_url=socrata_record_url(SOURCE_URL, **{ID_FIELD: permit_id}),
        raw_row=row,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=permit_id,
        jurisdiction=JURISDICTION,
        county=county,
        locality=locality,
        address=address,
        geo=geo,
        trades=TRADES,
        signal_type=SIGNAL_TYPE,
        event_date=issue_date,
        why_now=why_now,
        observed=observed,
        demand="Large-scale combustion, chiller/boiler plant, emissions monitoring, or industrial MEP service",
        basis=(
            "Title V air permits apply to major stationary emission sources with recurring "
            "federal and state compliance testing, reporting, and mechanical maintenance cycles."
        ),
        confidence="low",
        next_step=(
            "Inspect the linked Title V permit document for covered boilers, turbines, or "
            "generators and verify renewal and compliance deadlines with plant operations."
        ),
        receipt=receipt,
        synthetic=synthetic,
    )


def fetch(
    county: str | None = None,
    since: str | None = None,
    limit: int = 100,
    *,
    include_nyc: bool = False,
    page_size: int = 1000,
    fetcher: Callable[..., Any] = fetch_json,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield ``outbranch.trade_signal.v0`` dicts from NYS DEC Title V Air Permits."""
    since_iso = parse_since(since)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and not include_nyc and target_county in NYC_COUNTIES:
        return

    where = f"issue_date >= '{socrata_quote(since_iso)}'" if since_iso else None
    ts = retrieved_at or utcnow_iso()
    seen_ids: set[str] = set()
    emitted = 0
    effective_page = page_size if target_county else min(page_size, max(limit * 2, 50))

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
        if since_iso and (sig["event_date"] is None or sig["event_date"] < since_iso):
            continue
        rec_id = sig["receipt"]["record_id"]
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
        description="Fetch NYS DEC Title V Air Permits as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        county_note=COUNTY_CLI_NOTE,
    )


if __name__ == "__main__":
    raise SystemExit(main())
