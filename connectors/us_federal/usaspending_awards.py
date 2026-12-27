#!/usr/bin/env python3
"""Connector for USAspending.gov Federal Trade Contract Awards (us_federal.usaspending_awards).

Reads the public, keyless USAspending.gov REST API (``POST /api/v2/search/spending_by_award/``
followed by ``GET /api/v2/awards/<generated_unique_award_id>/``). Each receipt
hashes the full canonical JSON returned by ``record_url`` so any caller can
verify ``content_sha256`` directly.

County resolution: uses the authoritative ``place_of_performance.county_name``
field published directly by USAspending.gov (``source_county_field``). For
New York county queries, county FIPS codes are pushed server-side using the
bundled Census TIGER county list.

Ownership of the recipient name: USAspending.gov licenses its data for any use,
commercial included, except D&B-owned data. Awards dated before 2022-04-04 may
carry recipient business data from Dun & Bradstreet, so those signals carry a
written D&B attribution line, as the terms require.

Dry-run by default: prints an ``outbranch.trade_signal.v0`` JSON array to stdout.
"""

from __future__ import annotations

import argparse
import json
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
    clean_float,
    clean_text,
    clean_zip,
    fetch_json,
    normalize_county,
    organization_name,
    parse_since,
    run_connector_cli,
    utcnow_iso,
)
from connectors.us_federal._naics import (  # noqa: E402
    add_trade_argument,
    naics_for_trade,
    ALL_FEDERAL_TRADES,
    DEFAULT_TRADE_NAICS,
    normalize_state,
    trades_for_naics,
)
from connectors.us_ny._geo import (  # noqa: E402
    METHOD_SOURCE_FIELD,
    load_tiger_counties,
)

SOURCE_ID = "us_federal.usaspending_awards"
SOURCE_URL = "https://api.usaspending.gov/api/v2/awards"
SEARCH_URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
ID_FIELD = "generated_unique_award_id"
TRADES = ALL_FEDERAL_TRADES
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_SOURCE_FIELD
AWARD_TYPE_CODES = ["A", "B", "C", "D"]
# USAspending.gov's licensing terms allow any use except for D&B-owned data. Awards
# dated before this day may carry recipient business name and address data that came
# from Dun & Bradstreet, which may be used only with written attribution to D&B.
DNB_CUTOFF = "2022-04-04"
DNB_ATTRIBUTION = (
    "D&B attribution: awards dated before 2022-04-04 may carry recipient business name and "
    "address data from Dun & Bradstreet (D&B Open Data), as USAspending.gov's terms note. "
    "D&B is the source of that data."
)

def _ny_county_fips3(county_name: str) -> str | None:
    target = normalize_county(county_name)
    if not target:
        return None
    for entry in load_tiger_counties():
        if entry["name"] == target:
            geoid = str(entry.get("geoid") or "")
            if len(geoid) == 5 and geoid.startswith("36"):
                return geoid[2:]
    return None


def _record_url(generated_unique_award_id: str) -> str:
    return f"{SOURCE_URL}/{urllib.parse.quote(generated_unique_award_id, safe='')}/"


def normalize_row(
    award: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one USAspending award detail payload into an ``outbranch.trade_signal.v0`` dict."""
    award_uid = clean_text(award.get("generated_unique_award_id"))
    if not award_uid:
        return None

    piid = clean_text(award.get("piid"))
    description = clean_text(award.get("description"))
    total_obligation = clean_float(award.get("total_obligation"))

    pop = award.get("place_of_performance") if isinstance(award.get("place_of_performance"), dict) else {}
    state_raw = clean_text(pop.get("state_code"))
    state_code = state_raw.upper() if state_raw and len(state_raw) == 2 and state_raw.isalpha() else None
    county = normalize_county(pop.get("county_name"))
    locality = clean_text(pop.get("city_name"))
    address = clean_text(pop.get("address_line1"))
    zip_code = clean_zip(pop.get("zip5"))
    jurisdiction = f"US-{state_code}" if state_code else "US"

    period = award.get("period_of_performance") if isinstance(award.get("period_of_performance"), dict) else {}
    start_date = clean_date(period.get("start_date") or award.get("date_signed"))
    end_date = clean_date(period.get("end_date") or period.get("potential_end_date"))
    event_date = end_date or start_date

    tx = (
        award.get("latest_transaction_contract_data")
        if isinstance(award.get("latest_transaction_contract_data"), dict)
        else {}
    )
    naics_code = clean_text(tx.get("naics"))
    naics_desc = clean_text(tx.get("naics_description"))
    psc_code = clean_text(tx.get("product_or_service_code"))
    psc_desc = clean_text(tx.get("product_or_service_description"))
    trades = trades_for_naics([naics_code] if naics_code else [])

    agency_obj = award.get("awarding_agency") if isinstance(award.get("awarding_agency"), dict) else {}
    agency_name = clean_text(agency_obj.get("toptier_agency", {}).get("name") if isinstance(agency_obj.get("toptier_agency"), dict) else None)
    recip_obj = award.get("recipient") if isinstance(award.get("recipient"), dict) else {}
    # A recipient can be an individual; a name that could be one person's is left out.
    recipient_name = organization_name(recip_obj.get("recipient_name"))
    signed = clean_date(award.get("date_signed")) or start_date

    label = piid or award_uid
    if end_date:
        why_now = (
            f"USAspending lists federal trade contract {label} with period of performance "
            f"ending {end_date}."
        )
    elif start_date:
        why_now = f"USAspending lists federal trade contract {label} signed/started {start_date}."
    else:
        why_now = f"USAspending lists federal trade contract award {label}."

    observed: list[str] = [f"USAspending generated_unique_award_id: {award_uid}"]
    if piid:
        observed.append(f"Contract award ID (PIID): {piid}")
    if description:
        observed.append(f"Award description: {description}")
    if naics_code:
        observed.append(
            f"NAICS: {naics_code}" + (f" ({naics_desc})" if naics_desc else "")
        )
    if psc_code:
        observed.append(
            f"PSC: {psc_code}" + (f" ({psc_desc})" if psc_desc else "")
        )
    if agency_name:
        observed.append(f"Awarding agency: {agency_name}")
    if recipient_name:
        observed.append(f"Incumbent award recipient: {recipient_name}")
    if recipient_name and (signed is None or signed < DNB_CUTOFF):
        observed.append(DNB_ATTRIBUTION)
    if total_obligation is not None:
        observed.append(f"Total obligation: ${total_obligation:,.2f}")
    if start_date:
        observed.append(f"Period of performance start: {start_date}")
    if end_date:
        observed.append(f"Period of performance end: {end_date}")
    if zip_code:
        observed.append(f"Place of performance ZIP: {zip_code}")
    observed.append(f"Public USAspending award page: https://www.usaspending.gov/award/{award_uid}")

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=award_uid,
        record_url=_record_url(award_uid),
        raw_row=award,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=award_uid,
        jurisdiction=jurisdiction,
        county=county,
        locality=locality,
        address=address,
        geo=None,
        trades=trades,
        signal_type="federal_contract_award",
        event_date=event_date,
        why_now=why_now,
        observed=observed,
        demand="Federal facility service contract renewal, re-compete, or incumbent subcontracting opportunity",
        basis=(
            "Federal trade-service awards with documented NAICS codes and performance end dates "
            "identify facilities with recurring contract spend and upcoming renewal windows."
        ),
        confidence="low",
        next_step=(
            "Check SAM.gov for a follow-on solicitation or contact the incumbent contractor and "
            "contracting office ahead of the contract end date."
        ),
        receipt=receipt,
        synthetic=synthetic,
    )


def _default_search_fetcher(url: str, payload: dict[str, Any]) -> Any:
    return fetch_json(
        url,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
    )


def _default_detail_fetcher(url: str) -> Any:
    return fetch_json(url)


def _is_running(award: dict[str, Any], today: str, ends_by: str | None) -> bool:
    """Whether the award's own record says it is under way now and, if asked, ends in time.

    The search list can disagree with the record, and the record is what the receipt proves. An
    award with no stated end date is left out: a signing or start date never stands in for one.
    """
    period = award.get("period_of_performance") if isinstance(award.get("period_of_performance"), dict) else {}
    start, end = clean_date(period.get("start_date")), clean_date(period.get("end_date"))
    return end is not None and today <= end <= (ends_by or end) and (start is None or start <= today)


def fetch(
    county: str | None = None,
    since: str | None = None,
    limit: int = 100,
    *,
    state: str | None = None,
    naics: list[str] | tuple[str, ...] | None = None,
    include_nyc: bool = False,
    ends_by: str | None = None,
    page_size: int = 25,
    search_fetcher: Callable[[str, dict[str, Any]], Any] = _default_search_fetcher,
    detail_fetcher: Callable[[str], Any] = _default_detail_fetcher,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield ``outbranch.trade_signal.v0`` dicts from USAspending federal trade contracts."""
    since_iso = parse_since(since)
    state_code = normalize_state(state)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and state_code in (None, "NY") and not include_nyc and target_county in NYC_COUNTIES:
        return

    naics_list = list(naics) if naics else list(DEFAULT_TRADE_NAICS)
    filters: dict[str, Any] = {
        "award_type_codes": AWARD_TYPE_CODES,
        "naics_codes": {"require": naics_list},
    }
    if state_code:
        loc: dict[str, str] = {"country": "USA", "state": state_code}
        if state_code == "NY" and target_county:
            fips3 = _ny_county_fips3(target_county)
            if fips3:
                loc["county"] = fips3
        filters["place_of_performance_locations"] = [loc]
    if since_iso:
        filters["time_period"] = [{"start_date": since_iso, "end_date": "2035-12-31"}]

    ts = retrieved_at or utcnow_iso()
    last_day = parse_since(ends_by)
    if last_day:
        # The API sorts by end date but cannot filter on it, so page down to the window.
        page_size = 100
    seen_ids: set[str] = set()
    emitted = 0
    page = 1
    window: list[dict[str, Any]] = []

    while True:
        body: dict[str, Any] = {
            "fields": [
                "Award ID",
                "generated_internal_id",
                "Start Date",
                "End Date",
                "Place of Performance State Code",
            ],
            "filters": filters,
            "sort": "End Date",
            "order": "desc",
            "limit": min(page_size, 100),
            "page": page,
        }
        resp = search_fetcher(SEARCH_URL, body)
        results = resp.get("results") if isinstance(resp, dict) else None
        if not isinstance(results, list) or not results:
            break

        rows = [row for row in results if isinstance(row, dict)]
        # Latest end date first: once a contract has already ended, so has every one after it.
        running = [row for row in rows if (clean_date(row.get("End Date")) or ts[:10]) >= ts[:10]]
        reached_ended = len(running) < len(rows)
        if last_day:
            window += [row for row in running if (clean_date(row.get("End Date")) or "9999") <= last_day]
            more = isinstance(resp, dict) and bool(resp.get("page_metadata", {}).get("hasNext"))
            if more and not reached_ended:
                page += 1
                continue
            running = window[::-1]  # soonest to end first
            reached_ended = True

        for row in running:
            uid = clean_text(row.get("generated_internal_id"))
            if not uid or uid in seen_ids:
                continue
            detail = detail_fetcher(_record_url(uid))
            if not isinstance(detail, dict):
                continue
            if not _is_running(detail, ts[:10], last_day):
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
            seen_ids.add(uid)
            yield sig
            emitted += 1
            if emitted >= limit:
                return

        if reached_ended:
            break
        has_next = bool(resp.get("page_metadata", {}).get("hasNext")) if isinstance(resp, dict) else False
        if not has_next or len(results) < min(page_size, 100):
            break
        page += 1


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    add_trade_argument(parser)
    parser.add_argument(
        "--ends-by",
        default=None,
        help="Only contracts still running that end by this date (YYYY-MM-DD), soonest first.",
    )


def _kwargs_from_args(args: argparse.Namespace) -> dict[str, Any]:
    return {"ends_by": args.ends_by, "naics": naics_for_trade(args.trade) if args.trade else None}


def main(argv: list[str] | None = None) -> int:
    return run_connector_cli(
        source_id=SOURCE_ID,
        description="Fetch USAspending.gov federal trade contract awards as outbranch.trade_signal.v0 JSON.",
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        supports_state=True,
        add_arguments=_add_arguments,
        kwargs_from_args=_kwargs_from_args,
    )


if __name__ == "__main__":
    raise SystemExit(main())
