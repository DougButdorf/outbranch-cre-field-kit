#!/usr/bin/env python3
"""Connector for NYS Authorities Budget Office IDA project data (us_ny.abo_ida_projects).

Reads public NY Open Data Socrata dataset 9rtk-3fkw (Industrial Development
Agencies' Project Data, self-reported once a year by each IDA to the Authorities
Budget Office) without credentials. The dataset repeats a project for every fiscal
year it was reported in, so the connector emits one signal per project and keeps
the row from its latest report.

County resolution: the dataset has no county or coordinate column. The project
ZIP (project_postal_code) is resolved only when its US Census 2020 ZCTA lies
wholly inside one NY county (zcta_single_county, an approximation, not a verified
project location). The applicant's address is never used for the county.

Dry-run by default: prints an outbranch.trade_signal.v0 JSON array to stdout.
"""

from __future__ import annotations

import sys
from datetime import date, datetime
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
    fetch_json,
    iter_socrata_rows,
    normalize_county,
    organization_name,
    parse_since,
    run_connector_cli,
    socrata_quote,
    socrata_record_url,
    utcnow_iso,
)
from connectors.us_ny._geo import (  # noqa: E402
    METHOD_ZCTA_SINGLE_COUNTY,
    load_zcta_single_county,
    resolve_county_from_zcta,
)

SOURCE_ID = "us_ny.abo_ida_projects"
SOURCE_URL = "https://data.ny.gov/resource/9rtk-3fkw.json"
ID_FIELD = "project_code"
JURISDICTION = "US-NY"
TRADES = ["general", "hvac_mep", "roofing", "elevator_services", "post_construction_cleaning"]
SIGNAL_TYPE = "ida_project_approved"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_ZCTA_SINGLE_COUNTY
COUNTY_CLI_NOTE = (
    "no upstream county column; county filtering resolves project_postal_code through "
    "NY single-county Census 2020 ZCTAs (zcta_single_county, not verified project "
    "locations) and omits cross-county, non-NY, or unresolved ZIPs."
)
# Most recently approved first. For one project the latest report row sorts first.
ORDER = "date_project_approved DESC NULLS LAST, fiscal_year_end_date DESC, :id"
# An approval this recent describes a project that may still be built out.
FRESH_DAYS = 730


def _money(value: Any) -> str | None:
    amount = clean_float(value)
    if amount is None:
        return None
    return "$" + f"{amount:,.0f}"


def project_key(row: dict[str, Any]) -> str:
    """One project across fiscal years: the IDA plus the code that IDA assigned."""
    authority = clean_text(row.get("authority_name")) or ""
    return f"{authority}|{clean_text(row.get('project_code')) or ''}"


def record_url(row: dict[str, Any], project_code: str) -> str | None:
    """All report rows for one project, newest report first (RECEIPTS.md: no $select)."""
    authority = clean_text(row.get("authority_name"))
    if not authority:
        return None
    return (
        socrata_record_url(SOURCE_URL, authority_name=authority, project_code=project_code)
        + "&$order=fiscal_year_end_date%20DESC"
    )


def _freshness(event_date: str | None, retrieved_at: str) -> str:
    """A recently approved project may still be ahead; an approval from years ago is history."""
    if not event_date:
        return "low"
    try:
        retrieved = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00")).date()
        approved = date.fromisoformat(event_date)
    except ValueError:
        return "low"
    return "medium" if 0 <= (retrieved - approved).days <= FRESH_DAYS else "low"


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw ABO IDA project row into an outbranch.trade_signal.v0 dict."""
    project_code = clean_text(row.get("project_code"))
    if not project_code:
        return None

    authority = organization_name(row.get("authority_name"))
    project_name = organization_name(row.get("project_name"))
    applicant = organization_name(row.get("applicant_name"))
    project_type = clean_text(row.get("project_type"))
    purpose = clean_text(row.get("project_purpose"))
    state = (clean_text(row.get("project_state")) or "").upper()
    zip_code = clean_zip(row.get("project_postal_code"))

    county = resolve_county_from_zcta(zip_code) if state == "NY" else None

    street = clean_text(row.get("project_address_line_1"))
    street2 = clean_text(row.get("project_address_line2"))
    # A project whose applicant and project names could each be one person's may be an
    # individual's home. Only the city and ZIP are printed for it.
    address = ", ".join(p for p in (street, street2) if p) or None if (applicant or project_name) else None
    locality = clean_text(row.get("project_city"))

    approved = clean_date(row.get("date_project_approved"))
    fiscal_year_end = clean_date(row.get("fiscal_year_end_date"))
    planned_end_year = clean_text(row.get("planned_end_year"))
    last_year_flag = clean_text(row.get("current_year_is_last_year_of_project"))
    label = project_name or applicant or project_code
    ida = authority or "a New York IDA"

    if approved:
        why_now = f"NYS ABO records an IDA project ({label}) approved by {ida} on {approved}."
    elif fiscal_year_end:
        why_now = (
            f"NYS ABO lists an IDA project ({label}) in the report for the fiscal year "
            f"ending {fiscal_year_end}; no approval date is recorded."
        )
    else:
        why_now = f"NYS ABO lists an IDA project ({label}) with no approval date."

    observed: list[str] = [
        f"NYS ABO IDA project_code: {project_code}",
        f"IDA (reporting authority): {ida}",
    ]
    if project_name:
        observed.append(f"Project name: {project_name}")
    if applicant and applicant.upper() != (project_name or "").upper():
        observed.append(f"Applicant: {applicant}")
    if project_type:
        observed.append(f"Project type: {project_type}")
    if purpose:
        observed.append(f"Project purpose category: {purpose}")
    if address:
        observed.append(f"Project address: {address}")
    elif street or street2:
        observed.append(
            "Project street address is left out: neither the applicant nor the project name "
            "reads as an organisation's, so this may be an individual's project."
        )
    if locality:
        observed.append(f"Project city: {locality}")
    if zip_code:
        observed.append(f"Project ZIP code: {zip_code}")
    if approved:
        observed.append(f"Date project approved: {approved}")
    total = _money(row.get("total_project_amount"))
    if total:
        observed.append(f"Total project amount: {total}")
    benefited = _money(row.get("benefited_project_amount"))
    if benefited:
        observed.append(f"Benefited project amount: {benefited}")
    if planned_end_year:
        observed.append(f"Planned end year of IDA financial assistance: {planned_end_year}")
    if fiscal_year_end:
        observed.append(f"Reported for fiscal year ending: {fiscal_year_end}")
    if last_year_flag:
        observed.append(f"Reporting year is the last year of the project: {last_year_flag}")
    if county:
        observed.append(
            f"County approximated from the project ZIP via US Census 2020 ZCTA "
            f"({METHOD_ZCTA_SINGLE_COUNTY}, not a verified project location): {county}"
        )
    observed.append(
        "Not stated by this record: what work the project includes, whether construction "
        "has started, or which contractors are involved."
    )

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=project_code,
        # One project is reported once per fiscal year. The record URL returns all of
        # its rows newest report first, and content_sha256 hashes that first row.
        record_url=record_url(row, project_code),
        raw_row=row,
        retrieved_at=retrieved_at,
    )

    sig = build_signal(
        source_id=SOURCE_ID,
        record_id=project_code,
        jurisdiction=JURISDICTION,
        county=county,
        locality=locality,
        address=address,
        geo=None,
        trades=TRADES,
        signal_type=SIGNAL_TYPE,
        event_date=approved,
        why_now=why_now,
        observed=observed,
        demand=(
            "Mechanical, roofing, elevator, or post-construction cleaning scope in a "
            "construction or renovation project that an IDA helped finance"
        ),
        basis=(
            "IDA financial assistance attaches to a defined project at a stated location "
            "with a stated total cost. Many such projects include building work, which is "
            "let early, but this record does not say that the project includes any."
        ),
        confidence=_freshness(approved, retrieved_at),
        next_step=(
            "Look the project up on the IDA's own project list, then confirm with the "
            "applicant's site or the IDA what work is planned, at what stage it is, and who "
            "holds the design and construction contracts."
        ),
        receipt=receipt,
        synthetic=synthetic,
    )
    # Project codes are assigned by each IDA, so the same code can exist at another IDA.
    sig["signal_id"] = f"{SOURCE_ID}:{project_key(row)}"
    return sig


def _zcta_list_where(county: str) -> str | None:
    """Server-side pre-filter: the single-county ZCTAs that resolve to this county."""
    zips = sorted(z for z, c in load_zcta_single_county().items() if c == county)
    if not zips:
        return None
    quoted = ",".join(f"'{z}'" for z in zips)
    return f"substring(project_postal_code,1,5) IN ({quoted})"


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
    """Yield outbranch.trade_signal.v0 dicts from NYS ABO IDA project data."""
    since_iso = parse_since(since)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and not include_nyc and target_county in NYC_COUNTIES:
        return

    clauses: list[str] = ["project_state='NY'"]
    if since_iso:
        clauses.append(f"date_project_approved >= '{socrata_quote(since_iso)}'")
    if target_county:
        # The pre-filter matches exactly what resolve_county_from_zcta can resolve.
        clauses.append(_zcta_list_where(target_county) or "1=0")
    where = " AND ".join(clauses)

    ts = retrieved_at or utcnow_iso()
    seen_keys: set[str] = set()
    emitted = 0
    effective_page = page_size if target_county else min(page_size, max(limit * 2, 100))

    for row in iter_socrata_rows(
        SOURCE_URL,
        where=where,
        order=ORDER,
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
        if sig["signal_id"] in seen_keys:
            continue
        seen_keys.add(sig["signal_id"])
        yield sig
        emitted += 1
        if emitted >= limit:
            return


def main(argv: list[str] | None = None) -> int:
    return run_connector_cli(
        source_id=SOURCE_ID,
        description="Fetch NYS ABO IDA project approvals as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        county_note=COUNTY_CLI_NOTE,
    )


if __name__ == "__main__":
    raise SystemExit(main())
