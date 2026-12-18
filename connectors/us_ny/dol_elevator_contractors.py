#!/usr/bin/env python3
"""Connector for NYS DOL Licensed Elevator Contractors (us_ny.dol_elevator_contractors).

Reads public NY Open Data Socrata dataset ``jrac-r9vc`` without credentials.
This dataset maps licensed elevator service contractors (competitors or
partners, not building-owner buyers) and carries no ``county`` column. NY
``zip_code`` values are approximated to a county only when the US Census 2020
ZCTA lies wholly within one NY county (``zcta_single_county`` — Census ZCTAs
approximate USPS ZIP codes and are not verified facility locations). Cross-county,
out-of-state, and unresolved ZIPs leave ``county`` null and are omitted from
county-filtered and default non-NYC runs.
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
    METHOD_ZCTA_SINGLE_COUNTY,
    resolve_ny_county,
)

SOURCE_ID = "us_ny.dol_elevator_contractors"
SOURCE_URL = "https://data.ny.gov/resource/jrac-r9vc.json"
ID_FIELD = "license_number"
JURISDICTION = "US-NY"
TRADES = ["elevator_services"]
SIGNAL_TYPE = "elevator_contractor_licensed"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_ZCTA_SINGLE_COUNTY
COUNTY_CLI_NOTE = (
    "no upstream county column; approximating county from zip_code via "
    "single-county US Census 2020 ZCTAs (zcta_single_county, not verified "
    "facility locations) and omitting cross-county, out-of-state, or unresolved ZIPs."
)


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw NYS DOL elevator-contractor row into an ``outbranch.trade_signal.v0`` dict."""
    license_number = clean_text(row.get("license_number"))
    if not license_number:
        return None

    business = clean_text(row.get("business_name"))
    dba = clean_text(row.get("dba_name"))
    if business and dba and dba.upper() != business.upper():
        company = f"{business} (DBA {dba})"
    else:
        company = business or dba

    locality = clean_text(row.get("city"))
    address = clean_text(row.get("address"))
    state = clean_text(row.get("state"))
    zip_code = clean_zip(row.get("zip_code"))
    license_type = clean_text(row.get("license_type"))
    status = clean_text(row.get("license_status"))
    issued_date = clean_date(row.get("issued_date"))
    exp_date = clean_date(row.get("expiration_date"))

    ny_zip = zip_code if (not state or state.upper() == "NY") else None
    county, method = resolve_ny_county(
        row.get("county"),
        zip_code=ny_zip,
        allow_polygon=False,
        allow_zcta=True,
    )

    if issued_date and exp_date:
        why_now = (
            f"NYS DOL lists elevator contractor license {license_number} as "
            f"{status or 'recorded'} (issued {issued_date}, expires {exp_date})."
        )
    elif issued_date:
        why_now = (
            f"NYS DOL lists elevator contractor license {license_number} "
            f"issued {issued_date}."
        )
    else:
        why_now = (
            f"NYS DOL lists elevator contractor license {license_number} "
            f"as {status or 'recorded'}."
        )

    observed: list[str] = [f"NYS DOL elevator license_number: {license_number}"]
    if company:
        observed.append(f"Licensed contractor: {company}")
    if license_type:
        observed.append(f"License type: {license_type}")
    if status:
        observed.append(f"License status: {status}")
    if issued_date:
        observed.append(f"Issued date: {issued_date}")
    if exp_date:
        observed.append(f"Expiration date: {exp_date}")
    if state:
        observed.append(f"Recorded state: {state}")
    if zip_code:
        observed.append(f"Recorded ZIP code: {zip_code}")
    if county and method == METHOD_ZCTA_SINGLE_COUNTY:
        observed.append(
            f"County approximated from ZIP via US Census 2020 ZCTA "
            f"({METHOD_ZCTA_SINGLE_COUNTY}, not a verified facility location): {county}"
        )

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=license_number,
        record_url=socrata_record_url(SOURCE_URL, **{ID_FIELD: license_number}),
        raw_row=row,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=license_number,
        jurisdiction=JURISDICTION,
        county=county,
        locality=locality,
        address=address,
        geo=None,
        trades=TRADES,
        signal_type=SIGNAL_TYPE,
        event_date=issued_date,
        why_now=why_now,
        observed=observed,
        demand="Elevator service market map — licensed contractor (competitor or subcontracting partner, not a building buyer)",
        basis=(
            "NYS DOL elevator contractor licenses identify active licensed elevator service "
            "firms operating in New York rather than commercial building owners requesting bids."
        ),
        confidence="low",
        next_step=(
            "Use this record to map licensed competitors or potential subcontracting partners "
            "in the territory rather than for building-owner sales outreach."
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
    include_inactive: bool = False,
    page_size: int = 1000,
    fetcher: Callable[..., Any] = fetch_json,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield ``outbranch.trade_signal.v0`` dicts from NYS DOL Elevator Contractors."""
    since_iso = parse_since(since)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and not include_nyc and target_county in NYC_COUNTIES:
        return

    clauses: list[str] = []
    if not include_inactive:
        clauses.append("license_status='Active'")
    if since_iso:
        clauses.append(f"issued_date >= '{socrata_quote(since_iso)}'")
    where = " AND ".join(clauses) if clauses else None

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
        description="Fetch NYS DOL Active Elevator Contractors (market map) as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        county_note=COUNTY_CLI_NOTE,
    )


if __name__ == "__main__":
    raise SystemExit(main())
