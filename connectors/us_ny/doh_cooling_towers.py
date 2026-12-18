#!/usr/bin/env python3
"""Connector for NYS DOH Registered Cooling Towers (us_ny.doh_cooling_towers).

Reads public NY Open Data Socrata dataset ``24a4-muw7`` without credentials.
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
    ny_county_where,
    parse_since,
    run_connector_cli,
    socrata_record_url,
    utcnow_iso,
)

SOURCE_ID = "us_ny.doh_cooling_towers"
SOURCE_URL = "https://health.data.ny.gov/resource/24a4-muw7.json"
ID_FIELD = "equipment_id"
JURISDICTION = "US-NY"
TRADES = ["hvac_mep", "water_treatment"]
SIGNAL_TYPE = "cooling_tower_registered"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = "source_county_field"

INACTIVE_CT_STATUSES = frozenset({"decommissioned", "out of service"})
ACTION_CT_STATUSES = frozenset({
    "sample_required",
    "disinfection required",
    "missing legionella result",
})


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw NYS DOH cooling-tower row into an ``outbranch.trade_signal.v0`` dict."""
    equipment_id = clean_text(row.get("equipment_id"))
    if not equipment_id:
        return None

    county = normalize_county(row.get("county"))
    city = clean_text(row.get("equipment_location_city"))
    street = clean_text(row.get("equipment_street_address"))
    zip_code = clean_zip(row.get("equipment_location_zip"))

    raw_comp = clean_text(row.get("reg_comp"))
    comp_lower = (raw_comp or "").lower()
    is_non_compliant = "non" in comp_lower
    ct_status = clean_text(row.get("ct_status"))
    ct_status_lower = (ct_status or "").lower()
    is_inactive = ct_status_lower in INACTIVE_CT_STATUSES
    is_action_status = ct_status_lower in ACTION_CT_STATUSES

    # NYS DOH's live dataset spells `legionellla` with 3 Ls; support both spellings.
    last_sample_date = clean_date(
        row.get("equipment_last_legionellla_sample_collection_date")
        or row.get("equipment_last_legionella_sample_collection_date")
    )
    legionella_result = clean_text(row.get("equipment_last_legionella_test_result"))
    last_sampled_days = clean_text(row.get("last_sampled_days"))
    op_duration = clean_text(row.get("equipment_tower_operation_duration"))

    status_label = ct_status if is_action_status else (raw_comp or ct_status)
    if not is_inactive and (is_non_compliant or is_action_status) and last_sample_date:
        why_now = (
            f"NYS DOH lists cooling tower {equipment_id} as {status_label} "
            f"with last Legionella sample on {last_sample_date}."
        )
    elif not is_inactive and (is_non_compliant or is_action_status):
        why_now = (
            f"NYS DOH lists cooling tower {equipment_id} as {status_label} "
            f"with no Legionella sample date recorded in this dataset."
        )
    elif last_sample_date:
        why_now = (
            f"NYS DOH lists registered cooling tower {equipment_id} "
            f"with last Legionella sample on {last_sample_date}."
        )
    else:
        why_now = (
            f"NYS DOH lists registered cooling tower {equipment_id} "
            f"with no Legionella sample date recorded in this dataset."
        )

    observed: list[str] = [f"NYS DOH cooling tower equipment_id: {equipment_id}"]
    if raw_comp:
        observed.append(f"Registration compliance status: {raw_comp}")
    if ct_status:
        observed.append(f"Cooling tower status: {ct_status}")
    if last_sample_date:
        observed.append(f"Last Legionella sample collection date: {last_sample_date}")
    if last_sampled_days:
        observed.append(f"Days since last sample (source field): {last_sampled_days}")
    if legionella_result:
        observed.append(f"Last Legionella test result: {legionella_result}")
    if op_duration:
        observed.append(f"Tower operation duration: {op_duration}")
    if zip_code:
        observed.append(f"Recorded ZIP code: {zip_code}")

    confidence = "medium" if (not is_inactive and (is_non_compliant or is_action_status)) else "low"
    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=equipment_id,
        record_url=socrata_record_url(SOURCE_URL, equipment_id=equipment_id),
        raw_row=row,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=equipment_id,
        jurisdiction=JURISDICTION,
        county=county,
        locality=city,
        address=street,
        geo=None,
        trades=TRADES,
        signal_type=SIGNAL_TYPE,
        event_date=last_sample_date,
        why_now=why_now,
        observed=observed,
        demand="Cooling tower water treatment, Legionella sampling, or HVAC mechanical maintenance",
        basis=(
            "Registered New York cooling towers require recurring inspection, disinfection, "
            "and Legionella sampling under NYS DOH rules; non-compliant or sample-required "
            "status may indicate an open service need."
        ),
        confidence=confidence,
        next_step=(
            "Confirm the property owner or facility manager at this address and verify "
            "whether an active water-treatment and cooling-tower service contract is in place."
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
    """Yield ``outbranch.trade_signal.v0`` dicts from NYS DOH Cooling Towers."""
    since_iso = parse_since(since)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and not include_nyc and target_county in NYC_COUNTIES:
        return

    clauses: list[str] = []
    if not include_inactive:
        clauses.append(
            "(ct_status IS NULL OR ct_status NOT IN ('Decommissioned','Out of Service'))"
        )
    c_where = ny_county_where(target_county, include_nyc=include_nyc)
    if c_where:
        clauses.append(c_where)
    where = " AND ".join(clauses) if clauses else None

    ts = retrieved_at or utcnow_iso()
    seen_ids: set[str] = set()
    emitted = 0
    effective_page = min(page_size, max(limit * 2, 50)) if not since_iso else page_size

    for row in iter_socrata_rows(
        SOURCE_URL,
        where=where,
        page_size=effective_page,
        fetcher=fetcher,
    ):
        if not include_inactive:
            ct_status_raw = (clean_text(row.get("ct_status")) or "").lower()
            if ct_status_raw in INACTIVE_CT_STATUSES:
                continue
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
        description="Fetch NYS DOH Registered Cooling Towers as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
    )


if __name__ == "__main__":
    raise SystemExit(main())
