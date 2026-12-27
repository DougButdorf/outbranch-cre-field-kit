#!/usr/bin/env python3
"""Connector for NYS Liquor Authority active licences (us_ny.sla_liquor_active).

Reads public NY Open Data Socrata dataset 9s3h-dpkz (Current Liquor Authority
Active Licenses, updated daily) without credentials. County comes from the
source's own premisescounty column (source_county_field). The trigger date is
the original issue date: a licence first issued recently may belong to a new
operator or a new premises.

Terms: OPEN-NY statewide terms (connectors/sources.json terms_url).

Dry-run by default: prints an outbranch.trade_signal.v0 JSON array to stdout.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable, Iterator

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from connectors._common import (  # noqa: E402
    NYC_COUNTIES,
    fetch_json,
    iter_socrata_rows,
    normalize_county,
    ny_county_where,
    parse_since,
    run_connector_cli,
    socrata_quote,
    utcnow_iso,
)
from connectors.us_ny import _sla  # noqa: E402

SOURCE_ID = "us_ny.sla_liquor_active"
SOURCE_URL = "https://data.ny.gov/resource/9s3h-dpkz.json"
ID_FIELD = "licensepermitid"
TRADES = _sla.TRADES
SIGNAL_TYPE = "liquor_license_issued"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = "source_county_field"
# This dataset spells its columns without underscores.
COUNTY_COLUMN = "premisescounty"
DATE_COLUMN = "originalissuedate"
FIELD_MAP = {
    "id": "licensepermitid",
    "county": "premisescounty",
    "type": "type",
    "class": "class",
    "description": "description",
    "legal_name": "legalname",
    "dba": "dba",
    "street": "actualaddressofpremises",
    "street_extra": "additionaladdressinformation",
    "city": "city",
    "state": "statename",
    "zip": "zipcode",
    "georeference": "georeference",
    "original_issue": "originalissuedate",
    "last_issue": "lastissuedate",
    "effective": "effectivedate",
    "expiration": "expirationdate",
}
ORDER = f"{DATE_COLUMN} DESC NULLS LAST, :id"


def normalize_row(
    row: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one raw SLA active-licence row into an outbranch.trade_signal.v0 dict."""
    return _sla.build(
        row,
        FIELD_MAP,
        pending=False,
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        id_field=ID_FIELD,
        retrieved_at=retrieved_at,
        synthetic=synthetic,
    )


def fetch(
    county: str | None = None,
    since: str | None = None,
    limit: int = 100,
    *,
    include_nyc: bool = False,
    include_temporary: bool = False,
    page_size: int = 1000,
    fetcher: Callable[..., Any] = fetch_json,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield outbranch.trade_signal.v0 dicts from NYS SLA active licences."""
    since_iso = parse_since(since)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and not include_nyc and target_county in NYC_COUNTIES:
        return

    clauses: list[str] = []
    c_where = ny_county_where(target_county, include_nyc=include_nyc, column=COUNTY_COLUMN)
    if c_where:
        clauses.append(c_where)
    if since_iso:
        clauses.append(f"{DATE_COLUMN} >= '{socrata_quote(since_iso)}'")
    where = " AND ".join(clauses) if clauses else None

    ts = retrieved_at or utcnow_iso()
    seen_ids: set[str] = set()
    emitted = 0
    effective_page = page_size if target_county else min(page_size, max(limit * 2, 100))

    for row in iter_socrata_rows(
        SOURCE_URL,
        where=where,
        order=ORDER,
        page_size=effective_page,
        fetcher=fetcher,
    ):
        if not include_temporary and _sla.is_temporary(row, FIELD_MAP):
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
        description="Fetch NYS Liquor Authority active licences as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
    )


if __name__ == "__main__":
    raise SystemExit(main())
