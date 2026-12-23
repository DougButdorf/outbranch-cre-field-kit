#!/usr/bin/env python3
"""Connector for USAC E-Rate FCC Form 470 data (us_federal.usac_erate_470).

Reads public USAC Open Data Socrata dataset jt8s-3q52 (E-Rate FCC Form 470 Tool
Data) without credentials. A certified Form 470 is a school's or library's public
request for E-Rate support. Only Category Two requests are emitted (internal
connections, their basic maintenance, managed internal broadband), because those
name equipment installed on site.

One signal per application. The dataset has several rows per application (one per
RFP attachment and service request, and a Current or an Original version). The
connector keeps the Current view when one exists; record_url returns that
application's Category Two rows in the same order and content_sha256 hashes the
first row.

allowable_contract_date is the earliest date the applicant may sign with a
service provider (USAC sets it 28 days or more after certification). It is never
a bid due date: the form has none, though an applicant's own RFP attachment may
set a response date for proposals.

The dataset carries contact names, phones, emails and applicant free text. None
of it is emitted: every field printed here comes from the allowlist in this file.

County resolution: no upstream county column. When the billed entity is in New
York, billed_entity_zip is resolved only through single-county US Census 2020
ZCTAs (zcta_single_county, not a verified site location).

Dry-run by default: prints an outbranch.trade_signal.v0 JSON array to stdout.
"""

from __future__ import annotations

import re
import sys
import urllib.parse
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
    clean_text,
    clean_zip,
    fetch_json,
    iter_socrata_rows,
    normalize_county,
    parse_since,
    run_connector_cli,
    socrata_quote,
    utcnow_iso,
)
from connectors.us_federal._naics import normalize_state  # noqa: E402
from connectors.us_ny._geo import (  # noqa: E402
    METHOD_ZCTA_SINGLE_COUNTY,
    load_zcta_single_county,
    resolve_county_from_zcta,
)

SOURCE_ID = "us_federal.usac_erate_470"
SOURCE_URL = "https://opendata.usac.org/resource/jt8s-3q52.json"
ID_FIELD = "application_number"
TRADES = ["general"]
SIGNAL_TYPE = "erate_form_470_certified"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_ZCTA_SINGLE_COUNTY
COUNTY_CLI_NOTE = (
    "no upstream county column; for New York, county filtering resolves the billed "
    "entity ZIP through single-county Census 2020 ZCTAs (zcta_single_county, not verified "
    "site locations) and omits cross-county, non-NY, or unresolved ZIPs."
)
SERVICE_CATEGORY = "Category 2"
# Newest application number first (numbers start with the funding year). For one
# application the Current view sorts before the Original one.
ORDER = "application_number DESC, form_version DESC, :id"
# A request certified this recently may still be unawarded.
FRESH_DAYS = 180
RECORD_ORDER = "form_version DESC, :id"


def default_funding_years(today: date | None = None) -> tuple[str, str]:
    """The E-Rate funding year in progress and the next one.

    A funding year runs from July 1. FY2026 is 2026-07-01 to 2027-06-30.
    """
    d = today or date.today()
    current = d.year if d.month >= 7 else d.year - 1
    return str(current), str(current + 1)


def _freshness(event_date: str | None, retrieved_at: str) -> str:
    if not event_date:
        return "low"
    try:
        retrieved = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00")).date()
        certified = date.fromisoformat(event_date)
    except ValueError:
        return "low"
    return "medium" if 0 <= (retrieved - certified).days <= FRESH_DAYS else "low"


def _product(value: Any) -> str | None:
    """A requested product without USAC's trailing software-licence phrase, so the list stays short."""
    text = clean_text(value)
    if not text:
        return None
    shortened = re.sub(r"\s+and Necessary Software and Licenses$", "", text, flags=re.IGNORECASE)
    return shortened.rstrip(",; ") or text


def _document_url(value: Any) -> str | None:
    if isinstance(value, dict):
        return clean_text(value.get("url"))
    return clean_text(value)


def iter_application_groups(rows: Iterator[dict[str, Any]]) -> Iterator[list[dict[str, Any]]]:
    """Group consecutive rows that share one application_number."""
    group: list[dict[str, Any]] = []
    current: str | None = None
    for row in rows:
        app = clean_text(row.get(ID_FIELD))
        if app != current:
            if group:
                yield group
            group, current = [], app
        if app:
            group.append(row)
    if group:
        yield group


def record_url(application_number: str) -> str | None:
    """The application's Category Two rows, Current view first (RECEIPTS.md: no $select)."""
    return (
        SOURCE_URL
        + "?"
        + urllib.parse.urlencode(
            {
                ID_FIELD: application_number,
                "service_category": SERVICE_CATEGORY,
                "$order": RECORD_ORDER,
            }
        )
    )


def normalize_rows(
    rows: list[dict[str, Any]],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one application's raw Form 470 rows into an outbranch.trade_signal.v0 dict."""
    if not rows:
        return None
    first = rows[0]
    application_number = clean_text(first.get(ID_FIELD))
    if not application_number:
        return None

    state_raw = clean_text(first.get("billed_entity_state"))
    state_code = state_raw.upper() if state_raw and len(state_raw) == 2 and state_raw.isalpha() else None
    zip_code = clean_zip(first.get("billed_entity_zip"))
    county = resolve_county_from_zcta(zip_code) if state_code == "NY" else None
    locality = clean_text(first.get("billed_entity_city"))
    street = clean_text(first.get("ben_address_1"))
    address = street

    # A billed entity is an organisation that is eligible to apply (a school, a district, a
    # library), so its name is the applicant's name, not a person's. It is printed as published.
    applicant = clean_text(first.get("billed_entity_name")) or "name not given"
    applicant_type = clean_text(first.get("applicant_type"))
    ben = clean_text(first.get("billed_entity_number"))
    funding_year = clean_text(first.get("funding_year"))
    form_status = clean_text(first.get("fcc_form_470_status"))
    certified = clean_date(first.get("certified_date_time"))
    modified = clean_date(first.get("last_modified_date_time"))
    allowable = clean_date(first.get("allowable_contract_date"))

    # The status filter normally runs on the server; it is repeated here so a cancelled
    # form is never emitted, whatever the source returns.
    if form_status and form_status.lower() != "certified":
        return None

    service_types: list[str] = []
    functions: list[str] = []
    documents: list[str] = []
    service_requests: list[str] = []
    install = maintain = False
    # Only rows of the hashed record's own version describe it (Current when there is one).
    version = clean_text(first.get("form_version"))
    for row in rows:
        if clean_text(row.get("form_version")) != version:
            continue
        for value, bucket in (
            (clean_text(row.get("service_type")), service_types),
            (_product(row.get("function")), functions),
        ):
            if value and value not in bucket:
                bucket.append(value)
        doc = _document_url(row.get("rfp_documents"))
        if doc and doc not in documents:
            documents.append(doc)
        request = clean_text(row.get("service_request_id"))
        if request and request not in service_requests:
            service_requests.append(request)
        install = install or row.get("installation_initial") is True
        maintain = maintain or row.get("maintenance_technical_support") is True
    form_pdf = _document_url(first.get("form_pdf"))
    entities = clean_text(first.get("number_of_eligible_entities"))
    if not service_types and not functions:
        # Nothing of this application's own view is a Category Two request.
        return None

    requested = "; ".join(service_types) or SERVICE_CATEGORY
    why_now = f"USAC lists FCC Form 470 {application_number} certified {certified or 'on an unstated date'}"
    if applicant != "name not given":
        why_now += f" by {applicant}"
    why_now += f", requesting {requested}."
    if allowable:
        why_now += f" The applicant may sign with a service provider from {allowable}."

    observed: list[str] = [f"USAC FCC Form 470 application_number: {application_number}"]
    observed.append(f"Applicant (billed entity): {applicant}")
    if applicant_type:
        observed.append(f"Applicant type: {applicant_type}")
    if ben:
        observed.append(f"Billed entity number: {ben}")
    if address or locality or state_code:
        parts = [p for p in (address, locality, state_code, zip_code) if p]
        observed.append("Billed entity address (the applicant's office, not each site): " + ", ".join(parts))
    if funding_year:
        observed.append(f"Funding year: {funding_year}")
    if form_status:
        observed.append(f"Form status: {form_status}")
    if certified:
        observed.append(f"Certified date: {certified}")
    if modified and modified != certified:
        observed.append(f"Last modified date: {modified}")
    if allowable:
        observed.append(
            f"Allowable contract date: {allowable}. USAC defines it as the earliest date the "
            "applicant may sign with a service provider, 28 days or more after certification. "
            "It is not a bid due date: the form has none, though an applicant's RFP attachment "
            "may set its own response date."
        )
    observed.append(f"Services requested ({SERVICE_CATEGORY}): {requested}")
    if functions:
        observed.append("Products or functions requested: " + "; ".join(functions))
    if service_requests:
        observed.append(f"Service request(s) on the form: {len(service_requests)}")
    if install:
        observed.append("Installation and initial configuration requested")
    if maintain:
        observed.append("Maintenance and technical support requested")
    if entities:
        observed.append(
            f"Eligible entities named on the form: {entities}. A consortium form names the billed "
            "entity, not each site."
        )
    if form_pdf:
        observed.append(f"Certified form (PDF): {form_pdf}")
    if documents:
        shown = "; ".join(documents[:3]) + ("; ..." if len(documents) > 3 else "")
        observed.append(f"RFP attachments on the form: {len(documents)} ({shown})")
    if county:
        observed.append(
            f"County approximated from the billed entity ZIP via US Census 2020 ZCTA "
            f"({METHOD_ZCTA_SINGLE_COUNTY}, not a verified site location): {county}"
        )
    observed.append(
        "Not stated by this record: a response date for proposals, a budget, whether a service "
        "provider has already been chosen, or that any work is open to a contractor who is not "
        "an E-Rate service provider."
    )

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=application_number,
        record_url=record_url(application_number),
        raw_row=first,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=application_number,
        jurisdiction=f"US-{state_code}" if state_code else "US",
        county=county,
        locality=locality,
        address=address,
        geo=None,
        trades=TRADES,
        signal_type=SIGNAL_TYPE,
        event_date=certified,
        why_now=why_now,
        observed=observed,
        demand=(
            "Low-voltage cabling, rack, wireless access point, antenna, or UPS battery-backup "
            "installation or maintenance at a school or library"
        ),
        basis=(
            "A certified Form 470 is a public request for E-Rate support. Category Two covers "
            "internal connections, their basic maintenance and managed internal broadband, and "
            "the functions requested name equipment that is installed on site. The form is a "
            "request, not an award, and E-Rate work goes through program rules."
        ),
        confidence=_freshness(certified, retrieved_at),
        next_step=(
            "Read the certified form and its RFP attachments, confirm which sites they cover, "
            "and check whether your firm must be an E-Rate service provider before contacting "
            "the applicant."
        ),
        receipt=receipt,
        synthetic=synthetic,
    )


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """One raw row treated as a one-row application (kept for the common connector shape)."""
    return normalize_rows([row], retrieved_at=retrieved_at, synthetic=synthetic)


def _zcta_list_where(county: str) -> str | None:
    """Server-side pre-filter: the single-county ZCTAs that resolve to this county."""
    zips = sorted(z for z, c in load_zcta_single_county().items() if c == county)
    if not zips:
        return None
    quoted = ",".join(f"'{z}'" for z in zips)
    return f"substring(billed_entity_zip,1,5) IN ({quoted})"


def fetch(
    county: str | None = None,
    since: str | None = None,
    limit: int = 100,
    *,
    state: str | None = None,
    include_nyc: bool = False,
    funding_years: tuple[str, ...] | None = None,
    page_size: int = 1000,
    fetcher: Callable[..., Any] = fetch_json,
    retrieved_at: str | None = None,
    synthetic: bool = False,
    today: date | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield outbranch.trade_signal.v0 dicts, one per certified Form 470 application."""
    since_iso = parse_since(since)
    state_code = normalize_state(state)
    years = tuple(str(y) for y in funding_years) if funding_years else default_funding_years(today)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and state_code in (None, "NY") and not include_nyc and target_county in NYC_COUNTIES:
        return

    clauses: list[str] = [
        f"fcc_form_470_status='Certified'",
        f"service_category='{socrata_quote(SERVICE_CATEGORY)}'",
        "funding_year IN (" + ",".join(f"'{socrata_quote(y)}'" for y in years) + ")",
    ]
    if state_code:
        clauses.append(f"billed_entity_state='{socrata_quote(state_code)}'")
    if since_iso:
        clauses.append(f"certified_date_time >= '{socrata_quote(since_iso)}'")
    if target_county and state_code == "NY":
        # The pre-filter matches exactly what resolve_county_from_zcta can resolve.
        clauses.append(_zcta_list_where(target_county) or "1=0")
    where = " AND ".join(clauses)

    ts = retrieved_at or utcnow_iso()
    seen_ids: set[str] = set()
    emitted = 0

    rows = iter_socrata_rows(
        SOURCE_URL,
        where=where,
        order=ORDER,
        page_size=min(page_size, max(limit * 2, 100)),
        fetcher=fetcher,
    )
    for group in iter_application_groups(rows):
        sig = normalize_rows(group, retrieved_at=ts, synthetic=synthetic)
        if sig is None:
            continue
        if state_code and sig["jurisdiction"] != f"US-{state_code}":
            continue
        if state_code == "NY" and not include_nyc and (
            sig["county"] is None or sig["county"] in NYC_COUNTIES
        ):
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
        description="Fetch certified USAC E-Rate Form 470 applications as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        county_note=COUNTY_CLI_NOTE,
        supports_state=True,
    )


if __name__ == "__main__":
    raise SystemExit(main())
