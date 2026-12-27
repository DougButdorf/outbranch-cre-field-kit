#!/usr/bin/env python3
"""Connector for US federal SAM.gov active contract opportunities (us_federal.sam_opportunities).

Reads the public Contract Opportunities extract that SAM.gov lists on its Data
Services page (https://sam.gov/data-services, folder Contract Opportunities,
file ContractOpportunitiesFullCSV.csv, privacy Public). No account or key. It
never reads the SAM.gov website or its search endpoints.

The extract is one CSV of about 220 MB, refreshed once a day, newest notice first.
The connector streams it and stops as soon as it has what was asked for (with
--since, soon after the notices get older than the date); it stores nothing. To
avoid downloading it more than once a day, download a copy yourself and pass
--cache-file PATH.

There is no per-record URL in a bulk file, so record_url is null and
content_sha256 hashes the CSV row as a JSON object of column name to value,
decoded as UTF-8 with each undecodable byte replaced by U+FFFD. A row can no
longer be found in a later file;
that means the file moved on, not that the signal was invented.

D&B owns some data in SAM.gov records dated before 2022-04-04. The extract has
no D&B column today; the connector drops any column named for D&B or DUNS and
emits no award notice.

The extract carries named contacts with phones and emails, and its free-text
columns can hold them too. None of it is emitted: every field printed here comes
from the allowlist in this file. The free-text Description and the street-address
column are not printed at all, and email addresses and phone numbers are removed
from the title.

County resolution: no upstream county column. When the place of performance is
in New York, PopZip is resolved only through single-county US Census 2020 ZCTAs
(zcta_single_county, not a verified facility location).

Dry-run by default: prints an outbranch.trade_signal.v0 JSON array to stdout.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterator

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from connectors._common import (  # noqa: E402
    NYC_COUNTIES,
    USER_AGENT,
    build_receipt,
    build_signal,
    clean_date,
    clean_text,
    clean_zip,
    normalize_county,
    parse_since,
    run_connector_cli,
    strip_contact_details,
    truncate_text,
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
    METHOD_ZCTA_SINGLE_COUNTY,
    resolve_county_from_zcta,
)

SOURCE_ID = "us_federal.sam_opportunities"
SOURCE_URL = (
    "https://sam.gov/api/prod/fileextractservices/v1/api/download/"
    "Contract%20Opportunities/datagov/ContractOpportunitiesFullCSV.csv?privacy=Public"
)
DATA_SERVICES_URL = "https://sam.gov/data-services"
ID_FIELD = "NoticeId"
TRADES = ALL_FEDERAL_TRADES
SIGNAL_TYPE = "federal_opportunity_active"
SUPPORTS_COUNTY_FILTER = True
COUNTY_RESOLUTION = METHOD_ZCTA_SINGLE_COUNTY
COUNTY_CLI_NOTE = (
    "no upstream county column on SAM.gov; for New York, county filtering resolves PopZip "
    "through single-county Census 2020 ZCTAs (zcta_single_county, not verified facility "
    "locations) and omits cross-county, non-NY, or unresolved ZIPs."
)
REQUIRED_COLUMNS = (ID_FIELD, "PostedDate", "Active", "PopState", "PopZip", "NaicsCode")
# Notice types that are not an opening to bid or to subcontract under. The first six are
# the labels in the extract on 2026-12-23; the last two are older labels kept for safety.
CLOSED_TYPES = frozenset(
    {
        "award notice",
        "justification",
        "justification and approval (j&a)",
        "consolidate/(substantially) bundle",
        "modification/amendment/cancel",
        "sale of surplus property",
        "fair opportunity/limited sources exception",
        "intent to bundle requirements",
    }
)
# The extract is newest first (checked 2026-12-23). With --since the scan stops after this
# many consecutive rows that are older than the date, which tolerates a little disorder.
SINCE_STOP_AFTER = 200
# D&B owns these columns where they exist; the kit does not print or hash them.
_DNB_COLUMN = re.compile(r"DUNS?\b|D&\b|DUN\s*&\s*BRADSTREET|BRADSTREET", re.IGNORECASE)
_NAICS_CODE = re.compile(r"\d{6}")
# A notice posted this recently with a deadline still ahead is a live one.
FRESH_DAYS = 90


def extract_codes(raw_naics: Any) -> list[str]:
    """Six-digit NAICS codes out of a cell that may hold several."""
    return _NAICS_CODE.findall(str(raw_naics or ""))


def open_extract(
    url: str,
    opener: Callable[..., Any] | None = None,
    timeout: int = 180,
) -> Any:
    """Open the extract for streaming. One request, and a 429 is reported, never retried."""
    # The download endpoint answers 406 to any Accept header that leaves out */* (checked
    # 2026-12-23), so the default Accept is sent.
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    open_fn = opener or urllib.request.urlopen
    try:
        return open_fn(req, timeout=timeout)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            when = f" Retry-After: {retry_after} seconds." if retry_after else ""
            raise ValueError(
                f"SAM.gov asked the kit to slow down (HTTP 429).{when} Run again later."
            ) from exc
        if exc.code in (503, 504):
            raise ValueError(f"SAM.gov is busy (HTTP {exc.code}). Run again later.") from exc
        raise


def drop_dnb_columns(record: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in record.items() if not _DNB_COLUMN.search(str(k))}


def iter_extract_rows(stream: Any) -> Iterator[dict[str, Any]]:
    """Yield each well-formed CSV row as a dict of column name to value."""
    # The file is mostly UTF-8 with stray single bytes from other encodings (seen 2026-12-23).
    # Replacing each undecodable byte with U+FFFD is deterministic, so the hash in a receipt
    # can be recomputed by anyone who decodes the same way.
    text = io.TextIOWrapper(stream, encoding="utf-8-sig", errors="replace", newline="")
    reader = csv.reader(text)
    header = next(reader, None)
    if not header:
        raise ValueError("The SAM.gov extract came back without a header row.")
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise ValueError(
            "The SAM.gov extract no longer has the columns this connector reads: "
            + ", ".join(missing)
            + ". See "
            + DATA_SERVICES_URL
        )
    try:
        for values in reader:
            if len(values) != len(header):
                continue  # a truncated or malformed line is skipped, never guessed at
            yield dict(zip(header, values))
    finally:
        text.close()


def _yes(value: Any) -> bool:
    return str(value or "").strip().lower() == "yes"


def _has_passed(deadline: Any, retrieved_at: str) -> bool:
    """Whether a deadline is behind us. A published time with an offset is compared to the minute.

    A date, or a time with no offset (whose zone is unknown), counts as open until that day ends.
    """
    raw = clean_text(deadline) or ""
    # Python before 3.11 cannot read a "Z" ending.
    try:
        moment = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
    except ValueError:
        moment = None
    if moment is not None and moment.tzinfo is not None:
        now = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
        return moment < (now if now.tzinfo else now.replace(tzinfo=timezone.utc))
    day = clean_date(raw)
    return day is not None and day < retrieved_at[:10]


def _freshness(posted: str | None, deadline: Any, retrieved_at: str) -> str:
    """Medium only for a recent notice whose deadline has not passed."""
    if not posted:
        return "low"
    today = retrieved_at[:10]
    try:
        age = (date.fromisoformat(today) - date.fromisoformat(posted)).days
    except ValueError:
        return "low"
    if _has_passed(deadline, retrieved_at):
        return "low"
    return "medium" if 0 <= age <= FRESH_DAYS else "low"


def normalize_row(
    record: dict[str, Any],
    *,
    retrieved_at: str,
    synthetic: bool = False,
) -> dict[str, Any] | None:
    """Convert one CSV row of the extract into an outbranch.trade_signal.v0 dict."""
    notice_id = clean_text(record.get(ID_FIELD))
    if not notice_id:
        return None

    # Only D&B-owned columns are removed; everything else is hashed as published.
    raw_record = drop_dnb_columns(record)

    # The title is typed by the buying agency. Email addresses and phone numbers are
    # removed from it before it is printed.
    title = truncate_text(strip_contact_details(record.get("Title")) or "", 200) or None
    solicitation = clean_text(record.get("Sol#"))
    notice_type = clean_text(record.get("Type")) or clean_text(record.get("BaseType"))
    agency = clean_text(record.get("Department/Ind.Agency"))
    sub_tier = clean_text(record.get("Sub-Tier"))
    office = clean_text(record.get("Office"))
    posted = clean_date(record.get("PostedDate"))
    deadline = clean_date(record.get("ResponseDeadLine"))
    archive = clean_date(record.get("ArchiveDate"))
    naics_codes = extract_codes(record.get("NaicsCode"))
    classification = clean_text(record.get("ClassificationCode"))
    set_aside = clean_text(record.get("SetASide"))

    state_raw = clean_text(record.get("PopState"))
    state_code = state_raw.upper() if state_raw and len(state_raw) == 2 and state_raw.isalpha() else None
    zip_code = clean_zip(record.get("PopZip"))
    pop_city = clean_text(record.get("PopCity"))
    # PopStreetAddress is free text, and on 2026-12-23 one New York row held a person's
    # name in front of the street. The kit does not print that column.
    address = None
    county = resolve_county_from_zcta(zip_code) if state_code == "NY" else None

    link = clean_text(record.get("Link")) or f"https://sam.gov/opp/{notice_id}/view"

    label = solicitation or title or notice_id
    why_now = (
        f"SAM.gov lists an active {notice_type or 'federal notice'} ({label}) "
        f"posted {posted or 'on an unstated date'}"
    )
    if deadline:
        why_now += f" with response deadline {deadline}"
    why_now += "."

    observed: list[str] = [f"SAM.gov NoticeId: {notice_id}"]
    if notice_type:
        observed.append(f"Notice type: {notice_type}")
    if solicitation:
        observed.append(f"Solicitation number: {solicitation}")
    if title:
        observed.append(f"Title: {title}")
    if agency or sub_tier or office:
        observed.append("Buying agency: " + " / ".join(p for p in (agency, sub_tier, office) if p))
    if posted:
        observed.append(f"Posted date: {posted}")
    if deadline:
        observed.append(f"Response deadline: {deadline}")
    if archive:
        observed.append(f"Archive date: {archive}")
    if naics_codes:
        observed.append("NAICS code(s): " + ", ".join(naics_codes))
    if classification:
        observed.append(f"Classification code (PSC): {classification}")
    if set_aside:
        observed.append(f"Set-aside: {set_aside}")
    if address or pop_city or state_code:
        parts = [p for p in (pop_city, state_code, zip_code) if p]
        observed.append("Place of performance (city, state, ZIP): " + ", ".join(parts))
    else:
        observed.append("Place of performance: not given in the extract")
    if county:
        observed.append(
            f"County approximated from the place-of-performance ZIP via US Census 2020 ZCTA "
            f"({METHOD_ZCTA_SINGLE_COUNTY}, not a verified facility location): {county}"
        )
    observed.append(f"Public notice page: {link}")
    observed.append(
        "Not stated by this record: the scope in detail, the attachments, the contacts, or "
        "that a business outside the listed set-aside may bid. Read the notice itself."
    )

    receipt = build_receipt(
        source_id=SOURCE_ID,
        source_url=SOURCE_URL,
        record_id=notice_id,
        # A bulk file has no per-record URL.
        record_url=None,
        raw_row=raw_record,
        retrieved_at=retrieved_at,
    )

    return build_signal(
        source_id=SOURCE_ID,
        record_id=notice_id,
        jurisdiction=f"US-{state_code}" if state_code else "US",
        county=county,
        locality=pop_city,
        address=address,
        geo=None,
        trades=trades_for_naics(naics_codes),
        signal_type=SIGNAL_TYPE,
        event_date=posted,
        why_now=why_now,
        observed=observed,
        demand="Active federal trade-service solicitation to bid on, or a prime contractor to subcontract under",
        basis=(
            "SAM.gov publishes active federal solicitations by NAICS code. An open notice with "
            "a trade NAICS code and a deadline that has not passed indicates a buying need. "
            "Most are competed among contractors registered in SAM.gov."
        ),
        confidence=_freshness(posted, record.get("ResponseDeadLine"), retrieved_at),
        next_step=(
            "Open the notice page, read the statement of work, the attachments and the "
            "set-aside eligibility, and confirm the deadline before bidding or approaching "
            "listed primes."
        ),
        receipt=receipt,
        synthetic=synthetic,
    )


def _open_cache(cache_file: str | None) -> Any:
    if not cache_file:
        return None
    path = Path(cache_file)
    if not path.is_file():
        raise ValueError(f"--cache-file {cache_file} does not exist.")
    return path.open("rb")


def fetch(
    county: str | None = None,
    since: str | None = None,
    limit: int = 100,
    *,
    state: str | None = None,
    naics: list[str] | tuple[str, ...] | None = None,
    include_nyc: bool = False,
    cache_file: str | None = None,
    opener: Callable[..., Any] | None = None,
    retrieved_at: str | None = None,
    synthetic: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield outbranch.trade_signal.v0 dicts from the public SAM.gov extract."""
    since_iso = parse_since(since)
    state_code = normalize_state(state)
    if limit <= 0:
        return

    target_county = normalize_county(county) if county else None
    if target_county and state_code in (None, "NY") and not include_nyc and target_county in NYC_COUNTIES:
        return

    naics_list = {str(n).strip() for n in (naics or DEFAULT_TRADE_NAICS)}
    ts = retrieved_at or utcnow_iso()
    seen_ids: set[str] = set()
    seen_solicitations: set[tuple[str, str]] = set()
    emitted = 0
    older_in_a_row = 0

    stream = _open_cache(cache_file)
    if stream is None:
        stream = open_extract(SOURCE_URL, opener=opener)
    try:
        for record in iter_extract_rows(stream):
            # The date check comes first so the early stop counts every row, not only
            # the few that pass the NAICS and state filters.
            if since_iso:
                posted_date = clean_date(record.get("PostedDate"))
                if posted_date is None:
                    continue
                if posted_date < since_iso:
                    older_in_a_row += 1
                    if older_in_a_row >= SINCE_STOP_AFTER:
                        return  # the file is newest first, so nothing newer follows
                    continue
                older_in_a_row = 0
            # Each amendment is its own row, newest first. Only the newest says whether the
            # bid is still open, so an award or a passed deadline there closes the older rows.
            solicitation = clean_text(record.get("Sol#"))
            if solicitation:
                key = (clean_text(record.get("Department/Ind.Agency")) or "", solicitation.upper())
                if key in seen_solicitations:
                    continue
                seen_solicitations.add(key)
            # The extract keeps "active" notices for years after their deadline.
            deadline = record.get("ResponseDeadLine")
            if _has_passed(deadline if clean_date(deadline) else record.get("ArchiveDate"), ts):
                continue
            if not _yes(record.get("Active")):
                continue
            notice_type = clean_text(record.get("Type")) or clean_text(record.get("BaseType")) or ""
            if notice_type.lower() in CLOSED_TYPES:
                continue
            codes = extract_codes(record.get("NaicsCode"))
            if not any(code in naics_list for code in codes):
                continue
            pop_state = clean_text(record.get("PopState"))
            if state_code and (pop_state or "").upper() != state_code:
                continue
            sig = normalize_row(record, retrieved_at=ts, synthetic=synthetic)
            if sig is None:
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
    finally:
        close = getattr(stream, "close", None)
        if close is not None:
            close()


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    add_trade_argument(parser)
    parser.add_argument(
        "--cache-file",
        default=None,
        metavar="PATH",
        help=(
            "Read the extract from a copy you already downloaded (for example with curl) "
            "instead of SAM.gov. The file is refreshed once a day."
        ),
    )


def _kwargs_from_args(args: argparse.Namespace) -> dict[str, Any]:
    return {"cache_file": args.cache_file, "naics": naics_for_trade(args.trade) if args.trade else None}


def main(argv: list[str] | None = None) -> int:
    return run_connector_cli(
        source_id=SOURCE_ID,
        description=(
            "Fetch active SAM.gov trade-service contract opportunities from the public "
            "extract as outbranch.trade_signal.v0 JSON."
        ),
        fetch_fn=fetch,
        argv=argv,
        supports_county=SUPPORTS_COUNTY_FILTER,
        county_note=COUNTY_CLI_NOTE,
        supports_state=True,
        add_arguments=_add_arguments,
        kwargs_from_args=_kwargs_from_args,
    )


if __name__ == "__main__":
    raise SystemExit(main())
