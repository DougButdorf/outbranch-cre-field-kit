#!/usr/bin/env python3
"""Connector for NYS DEC State Facility Air Permits (us_ny.dec_air_permits_state).

Reads public NY Open Data Socrata dataset ``2wgt-bc53`` without credentials.
This upstream table carries no ``county`` or coordinate column; ``facility_zip``
is mapped to a county only when its US Census 2020 ZCTA lies wholly inside a
single NY county (``zcta_single_county`` — Census ZCTAs approximate USPS ZIP
codes and are not verified facility locations). Cross-county or unresolved ZIPs
leave ``county`` null and are omitted from county-filtered and default non-NYC
runs.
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
    METHOD_ZCTA_SINGLE_COUNTY,
    resolve_ny_county,
)

SOURCE_ID = "us_ny.dec_air_permits_state"
SOURCE_URL = "https://data.ny.gov/resource/2wgt-bc53.json"
ID_FIELD = "permit_id"
JURISDICTION = "US-NY"
TRADES = ["hvac_mep"]
SIGNAL_TYPE = "air_permit_state_facility"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_ZCTA_SINGLE_COUNTY
COUNTY_CLI_NOTE = (
    "no upstream county column; approximating county from facility_zip via "
    "single-county US Census 2020 ZCTAs (zcta_single_county, not verified "
    "facility locations) and omitting cross-county or unresolved ZIPs."
)


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw NYS DEC State Facility air-permit row into an ``outbranch.trade_signal.v0`` dict."""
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
        zip_code=zip_code,
        allow_polygon=True,
        allow_zcta=True,
    )

    if issue_date and exp_date:
        why_now = (
            f"NYS DEC State Facility air permit {permit_id} was issued {issue_date} "
            f"and expires {exp_date}."
        )
    elif issue_date:
        why_now = f"NYS DEC State Facility air permit {permit_id} was issued {issue_date}."
    else:
        why_now = f"NYS DEC lists active State Facility air permit {permit_id}."

    observed: list[str] = [f"NYS DEC State Facility air permit_id: {permit_id}"]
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
    elif county and method == METHOD_ZCTA_SINGLE_COUNTY:
        observed.append(
            f"County approximated from ZIP via US Census 2020 ZCTA "
            f"({METHOD_ZCTA_SINGLE_COUNTY}, not a verified facility location): {county}"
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
        demand="Commercial boiler, generator, emissions testing, or industrial HVAC/mechanical service",
        basis=(
            "State Facility air permits cover substantial stationary combustion or process "
            "equipment that requires periodic stack testing, tuning, and mechanical upkeep."
        ),
        confidence="low",
        next_step=(
            "Read the linked DEC permit PDF to confirm permitted boiler or generator equipment "
            "and check renewal or testing windows before contacting facility engineering."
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
    """Yield ``outbranch.trade_signal.v0`` dicts from NYS DEC State Facility Air Permits."""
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
        description="Fetch NYS DEC State Facility Air Permits as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        county_note=COUNTY_CLI_NOTE,
    )


if __name__ == "__main__":
    raise SystemExit(main())
