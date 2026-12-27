"""Shared row handling for the two NYS Liquor Authority licence datasets.

The pending (f8i8-k2gm) and active (9s3h-dpkz) datasets describe the same licence
with different column spellings, so each connector passes its field map in here.

No individual's name is ever emitted. A licensee can be one person (a sole
proprietor applying for a small licence), so both name fields are printed only
when they read as an organisation's name (connectors._common.organization_name).
"""

from __future__ import annotations

from typing import Any

from connectors._common import (
    build_receipt,
    build_signal,
    clean_date,
    clean_text,
    clean_zip,
    extract_georeference,
    normalize_county,
    organization_name,
    socrata_record_url,
)

JURISDICTION = "US-NY"
TRADES = ["hvac_mep", "post_construction_cleaning", "general"]
NAME_NOTE = (
    "Licensee name is left out of this signal: it does not read as an organisation's "
    "name. The source record carries it."
)

# Keys each connector must map to its own column names.
FIELDS = (
    "id",
    "county",
    "type",
    "class",
    "description",
    "legal_name",
    "dba",
    "street",
    "street_extra",
    "city",
    "state",
    "zip",
    "georeference",
)


def is_temporary(row: dict[str, Any], f: dict[str, str]) -> bool:
    """A temporary permit (an event, a season) says nothing about a premises being fitted out."""
    return "temporary" in (clean_text(row.get(f["description"])) or "").lower()


def build(
    row: dict[str, Any],
    f: dict[str, str],
    *,
    pending: bool,
    source_id: str,
    source_url: str,
    id_field: str,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw SLA row into an outbranch.trade_signal.v0 dict."""
    record_id = clean_text(row.get(f["id"]))
    if not record_id:
        return None

    county = normalize_county(row.get(f["county"]))
    locality = clean_text(row.get(f["city"]))
    street = clean_text(row.get(f["street"]))
    street_extra = clean_text(row.get(f["street_extra"]))
    address = ", ".join(p for p in (street, street_extra) if p) or None
    zip_code = clean_zip(row.get(f["zip"]))
    geo = extract_georeference(row.get(f["georeference"]))

    description = clean_text(row.get(f["description"]))
    type_code = clean_text(row.get(f["type"]))
    class_code = clean_text(row.get(f["class"]))
    licence_type = description or "liquor licence"

    legal_name = organization_name(row.get(f["legal_name"]))
    dba = organization_name(row.get(f["dba"]))

    dates = {
        "received": clean_date(row.get(f["received"])) if f.get("received") else None,
        "original_issue": clean_date(row.get(f["original_issue"])) if f.get("original_issue") else None,
        "last_issue": clean_date(row.get(f["last_issue"])) if f.get("last_issue") else None,
        "effective": clean_date(row.get(f["effective"])) if f.get("effective") else None,
        "expiration": clean_date(row.get(f["expiration"])) if f.get("expiration") else None,
    }
    status = clean_text(row.get(f["status"])) if f.get("status") else None
    where = locality or county or "New York State"

    observed: list[str] = [f"NYS Liquor Authority {id_field}: {record_id}"]
    licence = f"Licence type: {licence_type}"
    codes = ", ".join(f"{label} {code}" for label, code in (("type", type_code), ("class", class_code)) if code)
    if codes:
        licence += f" ({codes})"
    observed.append(licence)
    if legal_name:
        observed.append(f"Licensee: {legal_name}")
    if dba and (not legal_name or dba.upper() != legal_name.upper()):
        observed.append(f"Doing business as: {dba}")
    if not legal_name and not dba and (clean_text(row.get(f["legal_name"])) or clean_text(row.get(f["dba"]))):
        observed.append(NAME_NOTE)
    if address:
        observed.append(f"Premises address: {address}")
    if locality:
        observed.append(f"Premises city: {locality}")
    if zip_code:
        observed.append(f"Premises ZIP code: {zip_code}")

    if pending:
        event_date = dates["received"]
        parts = [f"NYS Liquor Authority lists a pending {licence_type} application ({record_id})"]
        if where:
            parts.append(f"for a premises in {where}")
        if event_date:
            parts.append(f"received {event_date}")
        if status:
            parts.append(f"with status {status}")
        why_now = ", ".join(parts) + "."
        if status:
            observed.append(f"Application status: {status}")
        if event_date:
            observed.append(f"Application received: {event_date}")
        confidence = "low"
        demand = (
            "Kitchen exhaust and make-up air work, HVAC, or post-construction cleaning at a "
            "bar, restaurant, tasting room, or store that is opening or changing hands"
        )
        basis = (
            "A liquor licence application often precedes an opening or a change of operator, "
            "and both often bring fit-out work. The record does not say which: an application "
            "can also be a renewal, a paperwork change, or an application that is withdrawn."
        )
        next_step = (
            "Check the application type and status on the State Liquor Authority's licence "
            "search, then look for a building permit or signs of fit-out at the premises before "
            "treating it as construction work."
        )
        signal_type = "liquor_license_pending"
    else:
        event_date = dates["original_issue"]
        parts = [f"NYS Liquor Authority lists an active {licence_type} licence ({record_id})"]
        if event_date:
            parts.append(f"first issued {event_date}")
        if dates["effective"]:
            parts.append(f"effective {dates['effective']}")
        if dates["expiration"]:
            parts.append(f"expiring {dates['expiration']}")
        why_now = ", ".join(parts) + "."
        for label, key in (
            ("Original issue date", "original_issue"),
            ("Last issue date", "last_issue"),
            ("Effective date", "effective"),
            ("Expiration date", "expiration"),
        ):
            if dates[key]:
                observed.append(f"{label}: {dates[key]}")
        confidence = "low"
        demand = (
            "Kitchen exhaust and make-up air work, HVAC, or post-construction cleaning at a "
            "bar, restaurant, tasting room, or store that has just been licensed"
        )
        basis = (
            "A licence issued for the first time in the last year can belong to a new operator "
            "or a new premises, and both often follow fit-out work. The record does not say "
            "which: it can also be a paperwork change at a long-open business."
        )
        next_step = (
            "Check on the State Liquor Authority's licence search whether this is a new "
            "licence or a transfer, then look for a building permit or signs of fit-out at the "
            "premises before treating it as construction work."
        )
        signal_type = "liquor_license_issued"

    receipt = build_receipt(
        source_id=source_id,
        source_url=source_url,
        record_id=record_id,
        record_url=socrata_record_url(source_url, **{id_field: record_id}),
        raw_row=row,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=source_id,
        record_id=record_id,
        jurisdiction=JURISDICTION,
        county=county,
        locality=locality,
        address=address,
        geo=geo,
        trades=TRADES,
        signal_type=signal_type,
        event_date=event_date,
        why_now=why_now,
        observed=observed,
        demand=demand,
        basis=basis,
        confidence=confidence,
        next_step=next_step,
        receipt=receipt,
        synthetic=synthetic,
    )
