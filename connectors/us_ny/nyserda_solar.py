#!/usr/bin/env python3
"""Connector for NYSERDA Non-Residential Solar Installations (us_ny.nyserda_solar).

Reads public NY Open Data Socrata dataset ``3x8r-34rs`` without credentials.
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
    clean_float,
    clean_text,
    clean_zip,
    extract_georeference,
    fetch_json,
    iter_socrata_rows,
    make_geo,
    normalize_county,
    ny_county_where,
    parse_since,
    run_connector_cli,
    socrata_quote,
    socrata_record_url,
    utcnow_iso,
)

SOURCE_ID = "us_ny.nyserda_solar"
SOURCE_URL = "https://data.ny.gov/resource/3x8r-34rs.json"
ID_FIELD = "project_number"
JURISDICTION = "US-NY"
TRADES = ["solar_electrical", "roofing"]
SIGNAL_TYPE = "solar_installed"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = "source_county_field"


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw NYSERDA solar row into an ``outbranch.trade_signal.v0`` dict."""
    project_number = clean_text(row.get("project_number"))
    if not project_number:
        return None

    county = normalize_county(row.get("county"))
    locality = clean_text(row.get("city")) or clean_text(row.get("incorporated_municipality"))
    zip_code = clean_zip(row.get("zip_code"))
    # NYSERDA publishes street_address for non-residential projects only (for a
    # residential project the address would be a home). Keep that line here too: the
    # address is emitted only when the row itself says its sector is Non-Residential,
    # whatever the caller asked for.
    sector = clean_text(row.get("sector"))
    street_address = (
        clean_text(row.get("street_address"))
        if sector is not None and sector.lower() == "non-residential"
        else None
    )
    purchase_type = clean_text(row.get("purchase_type"))
    geo = make_geo(clean_float(row.get("latitude")), clean_float(row.get("longitude")))
    if geo is None:
        geo = extract_georeference(row.get("georeference"))

    kw = clean_float(row.get("totalnameplatekwdc"))
    status = clean_text(row.get("project_status"))
    contractor = clean_text(row.get("contractor"))
    inv_mfr = clean_text(row.get("inverter_manufacturer"))
    inv_model = clean_text(row.get("primary_inverter_model_number"))
    inv_qty = clean_text(row.get("inverter_quantity"))
    pv_mfr = clean_text(row.get("pv_module_manufacturer"))
    pv_model = clean_text(row.get("pv_module_model_number"))

    install_date = clean_date(row.get("date_install"))
    app_date = clean_date(row.get("date_application_received"))
    event_date = install_date or app_date

    if install_date and kw is not None:
        why_now = (
            f"NYSERDA records a {kw:.1f} kW DC {sector or 'non-residential'} solar "
            f"installation ({project_number}) completed on {install_date}."
        )
    elif install_date:
        why_now = (
            f"NYSERDA records {sector or 'non-residential'} solar installation "
            f"{project_number} completed on {install_date}."
        )
    elif event_date:
        why_now = (
            f"NYSERDA records {sector or 'non-residential'} solar project "
            f"{project_number} with application date {event_date}."
        )
    else:
        why_now = (
            f"NYSERDA lists {sector or 'non-residential'} solar project "
            f"{project_number} ({status or 'recorded'})."
        )

    observed: list[str] = [f"NYSERDA solar project_number: {project_number}"]
    if sector:
        observed.append(f"Sector: {sector}")
    if status:
        observed.append(f"Project status: {status}")
    if purchase_type:
        observed.append(f"Purchase type: {purchase_type}")
    if kw is not None:
        observed.append(f"Total nameplate capacity: {kw:.1f} kW DC")
    if install_date:
        observed.append(f"Install date: {install_date}")
    elif app_date:
        observed.append(f"Application received date: {app_date}")
    if inv_mfr or inv_model:
        inv_text = " ".join(p for p in (inv_mfr, inv_model) if p)
        if inv_qty:
            inv_text += f" (x{inv_qty})"
        observed.append(f"Inverter equipment: {inv_text}")
    if pv_mfr or pv_model:
        pv_text = " ".join(p for p in (pv_mfr, pv_model) if p)
        observed.append(f"PV module equipment: {pv_text}")
    if contractor:
        observed.append(f"Recorded installer/contractor: {contractor}")
    if zip_code:
        observed.append(f"Recorded ZIP code: {zip_code}")

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=project_number,
        record_url=socrata_record_url(SOURCE_URL, project_number=project_number),
        raw_row=row,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=project_number,
        jurisdiction=JURISDICTION,
        county=county,
        locality=locality,
        address=street_address,
        geo=geo,
        trades=TRADES,
        signal_type=SIGNAL_TYPE,
        event_date=event_date,
        why_now=why_now,
        observed=observed,
        demand="Commercial solar O&M, inverter replacement, electrical servicing, or roof work around the array",
        basis=(
            "Commercial solar arrays require recurring electrical O&M and inverter replacement "
            "over a 10-to-15-year lifecycle, and rooftop work under arrays requires solar-roofer coordination."
        ),
        confidence="low",
        next_step=(
            "Confirm the site owner and whether the installer of record still holds an active "
            "O&M contract or if inverter and roof maintenance are open."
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
    include_residential: bool = False,
    page_size: int = 1000,
    fetcher: Callable[..., Any] = fetch_json,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield ``outbranch.trade_signal.v0`` dicts from NYSERDA Commercial Solar."""
    since_iso = parse_since(since)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and not include_nyc and target_county in NYC_COUNTIES:
        return

    clauses: list[str] = []
    if not include_residential:
        clauses.append("sector='Non-Residential'")
    c_where = ny_county_where(target_county, include_nyc=include_nyc)
    if c_where:
        clauses.append(c_where)
    if since_iso:
        q = socrata_quote(since_iso)
        clauses.append(f"(date_install >= '{q}' OR date_application_received >= '{q}')")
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
        description="Fetch NYSERDA Non-Residential Solar projects as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
    )


if __name__ == "__main__":
    raise SystemExit(main())
