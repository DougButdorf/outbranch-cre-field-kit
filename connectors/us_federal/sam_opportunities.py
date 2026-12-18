#!/usr/bin/env python3
"""Connector for US Federal SAM.gov Active Contract Opportunities (us_federal.sam_opportunities).

Reads public SAM.gov search and single-opportunity endpoints without an API key
(``Accept: application/hal+json``). Each receipt hashes the full canonical JSON
returned by ``record_url`` (``https://sam.gov/api/prod/opps/v2/opportunities/<opportunityId>``)
with no field projection so third parties can verify ``content_sha256`` directly.
Never echoes personal contact details (``pointOfContact``) into signals.

County resolution: SAM.gov has no upstream county column. When place of
performance is in New York, 5-digit ZIP codes are approximated via single-county
US Census 2020 ZCTAs (``zcta_single_county``, not a verified facility location).
Cross-county, out-of-state, and unresolved ZIPs leave ``county`` null.

Dry-run by default: prints an ``outbranch.trade_signal.v0`` JSON array to stdout.
"""

from __future__ import annotations

import sys
import urllib.parse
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
    normalize_county,
    parse_since,
    run_connector_cli,
    utcnow_iso,
)
from connectors.us_federal._naics import (  # noqa: E402
    ALL_FEDERAL_TRADES,
    DEFAULT_TRADE_NAICS,
    normalize_state,
    trades_for_naics,
)
from connectors.us_ny._geo import (  # noqa: E402
    METHOD_ZCTA_SINGLE_COUNTY,
    resolve_county_from_zcta,
)

SOURCE_ID = "us_federal.sam_opportunities"
SOURCE_URL = "https://sam.gov/api/prod/opps/v2/opportunities"
SEARCH_URL = "https://sam.gov/api/prod/sgs/v1/search/"
ID_FIELD = "opportunityId"
TRADES = ALL_FEDERAL_TRADES
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_ZCTA_SINGLE_COUNTY
HAL_HEADERS = {"Accept": "application/hal+json"}
COUNTY_CLI_NOTE = (
    "no upstream county column on SAM.gov; county filtering currently resolves "
    "NY single-county Census 2020 ZCTAs (zcta_single_county, not verified "
    "facility locations) and omits cross-county, non-NY, or unresolved ZIPs."
)


def _extract_naics_codes(raw_naics: Any) -> list[str]:
    codes: list[str] = []
    if isinstance(raw_naics, list):
        for item in raw_naics:
            if isinstance(item, dict):
                val = item.get("code")
                if isinstance(val, list):
                    codes.extend(str(c).strip() for c in val if str(c).strip())
                elif val:
                    codes.append(str(val).strip())
            elif item:
                codes.append(str(item).strip())
    elif isinstance(raw_naics, str) and raw_naics.strip():
        codes.append(raw_naics.strip())
    return codes


def _record_url(opportunity_id: str) -> str:
    return f"{SOURCE_URL}/{urllib.parse.quote(opportunity_id, safe='')}"


def normalize_row(
    detail: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one SAM.gov opportunity detail payload into an ``outbranch.trade_signal.v0`` dict."""
    opp_id = clean_text(detail.get("opportunityId") or detail.get("id"))
    if not opp_id:
        return None

    data2 = detail.get("data2") if isinstance(detail.get("data2"), dict) else {}
    title = clean_text(data2.get("title") or detail.get("title"))
    sol_num = clean_text(data2.get("solicitationNumber"))
    opp_type = clean_text(data2.get("type"))
    naics_codes = _extract_naics_codes(data2.get("naics"))
    trades = trades_for_naics(naics_codes)

    pop = data2.get("placeOfPerformance") if isinstance(data2.get("placeOfPerformance"), dict) else {}
    city_obj = pop.get("city")
    locality = clean_text(city_obj.get("name") if isinstance(city_obj, dict) else city_obj)
    state_obj = pop.get("state")
    state_raw = clean_text(state_obj.get("code") if isinstance(state_obj, dict) else state_obj)
    state_code = state_raw.upper() if state_raw and len(state_raw) == 2 and state_raw.isalpha() else None
    street1 = clean_text(pop.get("streetAddress"))
    street2 = clean_text(pop.get("streetAddress2"))
    address = ", ".join(p for p in (street1, street2) if p) or None
    zip_code = clean_zip(pop.get("zip"))

    jurisdiction = f"US-{state_code}" if state_code else "US"
    county: str | None = None
    county_method: str | None = None
    if state_code == "NY" and zip_code:
        county = resolve_county_from_zcta(zip_code)
        if county:
            county_method = METHOD_ZCTA_SINGLE_COUNTY

    posted_date = clean_date(
        detail.get("modifiedDate")
        or detail.get("createdDate")
        or detail.get("publishDate")
    )
    solicitation = data2.get("solicitation") if isinstance(data2.get("solicitation"), dict) else {}
    deadlines = solicitation.get("deadlines") if isinstance(solicitation.get("deadlines"), dict) else {}
    response_deadline = clean_date(deadlines.get("response") or data2.get("responseDeadLine"))
    set_aside = clean_text(solicitation.get("setAside"))

    label = title or sol_num or opp_id
    if posted_date and response_deadline:
        why_now = (
            f"Active SAM.gov federal opportunity ({label}) updated {posted_date} "
            f"with response deadline {response_deadline}."
        )
    elif posted_date:
        why_now = f"Active SAM.gov federal opportunity ({label}) posted/updated {posted_date}."
    else:
        why_now = f"Active SAM.gov federal opportunity ({label}) is listed on SAM.gov."

    observed: list[str] = [f"SAM.gov opportunityId: {opp_id}"]
    if sol_num:
        observed.append(f"Solicitation number: {sol_num}")
    if title:
        observed.append(f"Opportunity title: {title}")
    if opp_type:
        observed.append(f"Notice type code: {opp_type}")
    if naics_codes:
        observed.append(f"NAICS codes: {', '.join(naics_codes)}")
    if set_aside:
        observed.append(f"Set-aside: {set_aside}")
    if posted_date:
        observed.append(f"Posted/modified date: {posted_date}")
    if response_deadline:
        observed.append(f"Response deadline: {response_deadline}")
    if state_code:
        observed.append(f"Place of performance state: {state_code}")
    if zip_code:
        observed.append(f"Place of performance ZIP: {zip_code}")
    if county and county_method == METHOD_ZCTA_SINGLE_COUNTY:
        observed.append(
            f"County approximated from ZIP via US Census 2020 ZCTA "
            f"({METHOD_ZCTA_SINGLE_COUNTY}, not a verified facility location): {county}"
        )
    observed.append(f"Public SAM.gov notice page: https://sam.gov/opp/{opp_id}/view")

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=opp_id,
        record_url=_record_url(opp_id),
        raw_row=detail,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=opp_id,
        jurisdiction=jurisdiction,
        county=county,
        locality=locality,
        address=address,
        geo=None,
        trades=trades,
        signal_type="federal_opportunity_active",
        event_date=posted_date,
        why_now=why_now,
        observed=observed,
        demand="Active federal trade-service solicitation or subcontracting opportunity",
        basis=(
            "SAM.gov publishes active federal solicitations by trade NAICS code; "
            "an open notice with a response deadline indicates near-term bidding or subcontracting demand."
        ),
        confidence="medium",
        next_step=(
            "Review the solicitation statement of work, set-aside eligibility, and response deadline "
            "on SAM.gov before preparing a prime bid or contacting prime bidders."
        ),
        receipt=receipt,
        synthetic=synthetic,
    )


def _default_fetcher(url: str, params: dict[str, Any] | None = None) -> Any:
    return fetch_json(url, params=params, headers=HAL_HEADERS)


def fetch(
    county: str | None = None,
    since: str | None = None,
    limit: int = 100,
    *,
    state: str | None = None,
    naics: list[str] | tuple[str, ...] | None = None,
    include_nyc: bool = False,
    page_size: int = 25,
    fetcher: Callable[..., Any] = _default_fetcher,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield ``outbranch.trade_signal.v0`` dicts from active SAM.gov opportunities."""
    since_iso = parse_since(since)
    state_code = normalize_state(state)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and state_code in (None, "NY") and not include_nyc and target_county in NYC_COUNTIES:
        return

    naics_list = list(naics) if naics else list(DEFAULT_TRADE_NAICS)
    ts = retrieved_at or utcnow_iso()
    seen_ids: set[str] = set()
    emitted = 0
    page = 0

    while True:
        params: dict[str, Any] = {
            "index": "opp",
            "mode": "search",
            "is_active": "true",
            "sort": "-modifiedDate",
            "page": page,
            "size": min(page_size, 100),
            "naics": ",".join(naics_list),
        }
        if state_code:
            params["pop_state"] = state_code

        payload = fetcher(SEARCH_URL, params=params)
        embedded = payload.get("_embedded") if isinstance(payload, dict) else None
        results = embedded.get("results") if isinstance(embedded, dict) else None
        if not isinstance(results, list) or not results:
            break

        for item in results:
            if not isinstance(item, dict):
                continue
            opp_id = clean_text(item.get("_id"))
            if not opp_id or opp_id in seen_ids:
                continue
            # Cheap pre-filter on search summary modified/publish date before detail GET.
            summary_date = clean_date(item.get("modifiedDate") or item.get("publishDate"))
            if since_iso and summary_date and summary_date < since_iso:
                return

            detail = fetcher(_record_url(opp_id), params=None)
            if not isinstance(detail, dict):
                continue
            sig = normalize_row(detail, retrieved_at=ts, synthetic=synthetic)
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
            seen_ids.add(opp_id)
            yield sig
            emitted += 1
            if emitted >= limit:
                return

        page_info = payload.get("page") if isinstance(payload, dict) else None
        total_pages = int(page_info.get("totalPages", 0)) if isinstance(page_info, dict) else 0
        page += 1
        if total_pages and page >= total_pages:
            break
        if len(results) < min(page_size, 100):
            break


def main(argv: list[str] | None = None) -> int:
    return run_connector_cli(
        source_id=SOURCE_ID,
        description="Fetch active SAM.gov trade-service contract opportunities as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        county_note=COUNTY_CLI_NOTE,
        supports_state=True,
    )


if __name__ == "__main__":
    raise SystemExit(main())
