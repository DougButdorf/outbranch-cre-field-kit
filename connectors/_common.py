"""Shared standard-library utilities for public-source trade signal connectors.

All connectors are dry-run by default: they read public endpoints only, need no
account or API key, write no files, and emit ``outbranch.trade_signal.v0`` dicts
with verifiable SHA-256 receipts (see ``RECEIPTS.md``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from typing import Any, Callable, Iterator

SCHEMA_VERSION = "outbranch.trade_signal.v0"
CAVEAT = "demand signal, not a confirmed buyer"
DEFAULT_REDISTRIBUTION = "to_verify"
USER_AGENT = "OutbranchTradeLeadKit/0.1 (public open-data connector)"
RETRYABLE_HTTP = frozenset({429, 500, 502, 503, 504})

NYC_COUNTIES = frozenset({"Bronx", "Kings", "New York", "Queens", "Richmond"})

COUNTY_ALIASES: dict[str, str] = {
    "ST LAWRENCE": "St. Lawrence",
    "ST. LAWRENCE": "St. Lawrence",
    "SAINT LAWRENCE": "St. Lawrence",
    "STLAWRENCE": "St. Lawrence",
    "NEW YORK": "New York",
    "NEWYORK": "New York",
}


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_bytes(value: Any) -> bytes:
    """Serialize ``value`` as canonical JSON UTF-8 bytes matching RECEIPTS.md."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    ).encode("utf-8")


def sha256_json(value: Any) -> str:
    """Return the 64-char lowercase hex SHA-256 of canonical JSON."""
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def clean_text(value: Any) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(str(value).strip().split())
    return cleaned or None


def clean_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def clean_date(value: Any) -> str | None:
    """Return YYYY-MM-DD from ISO timestamps or YYYY-MM-DD strings, else None."""
    raw = clean_text(value)
    if not raw:
        return None
    match = re.match(r"^(\d{4}-\d{2}-\d{2})", raw)
    if not match:
        return None
    candidate = match.group(1)
    try:
        date.fromisoformat(candidate)
    except ValueError:
        return None
    return candidate


def parse_since(value: str | None) -> str | None:
    """Validate an optional ISO YYYY-MM-DD ``since`` filter."""
    if value is None:
        return None
    cleaned = clean_text(value)
    if not cleaned:
        return None
    try:
        return date.fromisoformat(cleaned).isoformat()
    except ValueError as exc:
        raise ValueError(f"since must be an ISO date (YYYY-MM-DD), got {value!r}") from exc


def clean_zip(value: Any) -> str | None:
    raw = clean_text(value)
    if not raw:
        return None
    match = re.match(r"^(\d{5})", raw)
    return match.group(1) if match else raw[:10]


def normalize_county(value: Any) -> str | None:
    raw = clean_text(value)
    if not raw:
        return None
    stripped = re.sub(r"\s+COUNTY$", "", raw, flags=re.IGNORECASE).strip()
    upper = stripped.upper()
    if upper in COUNTY_ALIASES:
        return COUNTY_ALIASES[upper]
    return stripped.title()


def extract_url(value: Any) -> str | None:
    if isinstance(value, dict):
        return clean_text(value.get("url"))
    return clean_text(value)


# The kit never prints the name of a private individual. Public registries mix
# people and organisations: a liquor licence or a public-authority vendor can be
# one person. A name is printed only when it carries the sign of an
# organisation. This is a conservative heuristic, not a registry lookup. It lets
# through a registered business name that includes a person ("Jane Doe
# Consulting") and holds back a plain-word company name ("Acme"). Holding a name
# back never drops the signal; the record's other facts are still emitted.
# Starts at a word boundary and must end at a word end, so short forms never match inside
# other words (CO does not match Company) and a final full stop does not break the match
# (L.P. at the end of a name).
_BUSINESS_FORM = re.compile(
    r"\b(LLC|L\.L\.C\.?|INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|LP|L\.P\.|LLP"
    r"|L\.L\.P\.?|PLLC|PC|P\.C\.|PLC|PARTNER|PARTNERSHIP|ASSOCIATION|FOUNDATION|AUTHORITY|AGENCY"
    r"|DIST|DISTRICT|BANK|TRUST|CREDIT UNION|CLUB|HOSPITAL"
    r"|ACADEMY|CHURCH|TEMPLE|MINISTRY|FELLOWSHIP|UNIVERSITY|COLLEGE|INSTITUTE|SOCIETY|COUNCIL|COMMITTEE"
    r"|ALLIANCE|COOPERATIVE|CITY OF|TOWN OF|VILLAGE OF|COUNTY OF|STATE OF|BOCES|UFSD|CSD|SCH|PUBLIC"
    r"|FREE|SYSTEMS?|YESHIVA|CONSORTIUM|MEMORIAL|CENTRAL|CHARTER|INTERNATIONAL|AMERICA|PIPELINE"
    r"|NETWORK|PROGRAMS?|HOUSING)(?![A-Za-z])",
    re.IGNORECASE,
)
# Word starts, so plurals and longer forms match too (LIBRAR matches LIBRARY).
_BUSINESS_START = re.compile(
    r"\b(SCHOOL|LIBRAR|GOVERNMENT|COMMISSION|DEPARTMENT|BUREAU|MUNICIPAL|TOWNSHIP)"
    r"|^\s*THE\s",
    re.IGNORECASE,
)
# Whole words only, because they are also parts of family names (BAR in Barlow).
_ESTABLISHMENT_WORD = re.compile(
    r"\b(BAR|GRILL|TAVERN|STORE|SHOP|MARKET|DELI|PIZZA|CAFE|CAFÉ|WINE|BEER|FOOD|MART|INN|HOUSE"
    r"|WORKS|SUPPLY|CORNER|SHACK|SOLAR|MEDIA|GYM|SPA|SALON|BOWL|GOLF|GROUP|OUTLET|DEPOT|LUMBER"
    r"|BANK|DINER|PUB|BOCES)\b",
    re.IGNORECASE,
)
# Word starts, so plurals and longer forms match too (BREWER matches BREWERY).
_ESTABLISHMENT_START = re.compile(
    r"\b(RESTAURANT|LOUNGE|COFFEE|WINER|BREWER|BREWING|DISTILLER|LIQUOR|SUPERMARKET|GROCER|HOTEL"
    r"|KITCHEN|EATER|HOLDING|ENTERPRISE|PROPERT|ASSOCIATE|VENTURE|SERVICE|SOLUTION|FARM|CONSTRUCT"
    r"|BUILDER|DEVELOP|MANAGEMENT|MANAGER|MANAGING|INVESTMENT|REALTY|CONSULT|INDUSTRI|FACTOR|MANUFACTUR"
    r"|ENERGY|TECHNOLOG|STUDIO|CENTER|CENTRE|PLAZA|PHARMAC|DRUG|CONVENIENCE|BANQUET|CATERING|CIDER"
    r"|MARKETPLACE|GALLER|THEATRE|THEATER|CINEMA|FITNESS|DISTRIBUT|ELECTRIC|PLUMBING|HEATING|COOLING"
    r"|MECHANICAL|ROOFING|ENVIRONMENTAL|ENGINEERING|ARCHITECT|TRANSPORT|LOGISTICS|PACKAGING|PRINTING"
    r"|PUBLISHING|RENTAL|LEASING|MOTOR|AUTO)",
    re.IGNORECASE,
)
_DBA_SPLIT = re.compile(r"\s+d/?b/?a\s+", re.IGNORECASE)


def looks_like_person_name(value: Any) -> bool:
    """True when ``value`` could be a private individual's name, not an organisation's."""
    name = clean_text(value)
    if not name:
        return False
    # "John Smith d/b/a Smith Consulting" is still a person's name: judge the owner part.
    parts = [p.strip() for p in _DBA_SPLIT.split(name) if p.strip()]
    candidate = parts[0] if len(parts) > 1 else name
    return _bare_person_name(candidate)


def _bare_person_name(name: str) -> bool:
    """One to four plain words with nothing an organisation name usually carries."""
    if _BUSINESS_FORM.search(name) or _BUSINESS_START.search(name):
        return False
    if _ESTABLISHMENT_WORD.search(name) or _ESTABLISHMENT_START.search(name):
        return False
    if any(ch.isdigit() for ch in name) or "&" in name:
        return False
    tokens = [t for t in re.split(r"[\s,]+", name.strip()) if t]
    if not 1 <= len(tokens) <= 4:
        return False
    # An apostrophe is ordinary in a person's name in New York (O'Brien, D'Angelo). It makes a
    # name an organisation's only together with an organisation word, which is checked above.
    return all(re.fullmatch(r"[A-Za-z.\-\u2019']+", t) for t in tokens)


# Free text from a public record can carry an email address or a phone number. They
# are removed wherever the kit prints such text.
_EMAIL_IN_TEXT = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_IN_TEXT = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
CONTACT_REMOVED = "[contact detail removed]"


def strip_contact_details(text: Any) -> str | None:
    """Remove email addresses and phone numbers from free text, whatever the source wrote."""
    cleaned = clean_text(text)
    if not cleaned:
        return None
    return _EMAIL_IN_TEXT.sub(CONTACT_REMOVED, _PHONE_IN_TEXT.sub(CONTACT_REMOVED, cleaned))


def organization_name(value: Any) -> str | None:
    """Return ``value`` cleaned when it reads as an organisation's name, else None."""
    name = clean_text(value)
    if not name or looks_like_person_name(name):
        return None
    return name


def extract_georeference(value: Any) -> dict[str, float] | None:
    if isinstance(value, dict):
        coords = value.get("coordinates")
        if isinstance(coords, list) and len(coords) >= 2:
            return make_geo(clean_float(coords[1]), clean_float(coords[0]))
    return None


def make_geo(lat: float | None, lon: float | None) -> dict[str, float] | None:
    if lat is None or lon is None:
        return None
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return None
    return {"lat": lat, "lon": lon}


def socrata_quote(value: str) -> str:
    return value.replace("'", "''")


def socrata_record_url(source_url: str, **fields: str | None) -> str | None:
    query_fields = {k: v for k, v in fields.items() if v}
    if not query_fields:
        return None
    return f"{source_url}?{urllib.parse.urlencode(query_fields)}"


def ny_county_where(
    county: str | None,
    *,
    include_nyc: bool = False,
    column: str = "county",
) -> str | None:
    """Build a Socrata $where predicate for a NY county-bearing dataset."""
    if county is not None:
        normalized = normalize_county(county) or county
        upper = normalized.upper()
        variants = [upper]
        if normalized == "St. Lawrence":
            variants = ["ST. LAWRENCE", "ST LAWRENCE", "SAINT LAWRENCE"]
        if len(variants) == 1:
            return f"upper({column})='{socrata_quote(variants[0])}'"
        quoted = ",".join(f"'{socrata_quote(v)}'" for v in variants)
        return f"upper({column}) IN ({quoted})"
    if not include_nyc:
        excluded = ",".join(f"'{socrata_quote(c.upper())}'" for c in sorted(NYC_COUNTIES))
        return f"({column} IS NULL OR upper({column}) NOT IN ({excluded}))"
    return None


def fetch_json(
    url: str,
    params: dict[str, Any] | None = None,
    timeout: int = 30,
    max_retries: int = 3,
    opener: Callable[..., Any] | None = None,
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    method: str | None = None,
) -> Any:
    """Fetch JSON from a public HTTP endpoint with bounded retry on 429/5xx."""
    full_url = url
    if params:
        query = urllib.parse.urlencode(
            {k: v for k, v in params.items() if v is not None}
        )
        sep = "&" if "?" in url else "?"
        full_url = f"{url}{sep}{query}"
    req_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if headers:
        req_headers.update(headers)
    last_error: Exception | None = None
    for attempt in range(max_retries):
        req = urllib.request.Request(
            full_url,
            data=data,
            headers=req_headers,
            method=method,
        )
        try:
            open_fn = opener or urllib.request.urlopen
            with open_fn(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in RETRYABLE_HTTP or attempt + 1 >= max_retries:
                raise
            time.sleep(min(2**attempt, 8))
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt + 1 >= max_retries:
                raise
            time.sleep(min(2**attempt, 8))
    if last_error:
        raise last_error
    raise RuntimeError(f"Failed fetching {full_url}")


def iter_socrata_rows(
    endpoint: str,
    *,
    where: str | None = None,
    order: str = ":id",
    page_size: int = 1000,
    fetcher: Callable[..., Any] = fetch_json,
) -> Iterator[dict[str, Any]]:
    """Deterministically paginate a public Socrata JSON resource."""
    offset = 0
    while True:
        params: dict[str, Any] = {
            "$limit": page_size,
            "$offset": offset,
            "$order": order,
        }
        if where:
            params["$where"] = where
        page = fetcher(endpoint, params=params)
        if not isinstance(page, list):
            raise ValueError(
                f"Expected JSON list from {endpoint}, got {type(page).__name__}"
            )
        if not page:
            break
        for row in page:
            if isinstance(row, dict):
                yield row
        if len(page) < page_size:
            break
        offset += len(page)


def truncate_text(text: str, max_len: int = 300) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


_CATALOG_PATH = __import__("pathlib").Path(__file__).resolve().parent / "sources.json"
_CATALOG_CACHE: dict[str, dict[str, Any]] | None = None


class RestrictedSourceError(ValueError):
    """Raised when a source's publisher restricts use so it may not feed lead generation."""


class CatalogUnavailableError(RuntimeError):
    """Raised when connectors/sources.json cannot be read; real signals fail closed."""


def _load_catalog() -> dict[str, dict[str, Any]]:
    global _CATALOG_CACHE
    if _CATALOG_CACHE is None:
        try:
            with open(_CATALOG_PATH, encoding="utf-8") as f:
                entries = json.load(f).get("sources", [])
            _CATALOG_CACHE = {e["id"]: e for e in entries}
        except (OSError, ValueError, KeyError, AttributeError) as exc:
            # Do not cache: fail closed now and retry next time.
            raise CatalogUnavailableError(f"cannot read source catalog {_CATALOG_PATH}: {exc}") from exc
    return _CATALOG_CACHE


def catalog_entry(source_id: str) -> dict[str, Any]:
    """A source's entry in connectors/sources.json, the single source of truth for status and rights."""
    return _load_catalog().get(source_id, {})


def require_active(source_id: str) -> None:
    """Fail closed: real signals only from sources the catalog explicitly marks active."""
    entry = catalog_entry(source_id)
    status = entry.get("status")
    if status == "restricted":
        raise RestrictedSourceError(restriction_message(source_id))
    if status != "active":
        raise RestrictedSourceError(
            f"{source_id} is not marked active in connectors/sources.json (status: {status!r}); no real signals."
        )


def catalog_redistribution(source_id: str) -> str:
    """Redistribution status from the catalog. Callers cannot override it."""
    value = catalog_entry(source_id).get("redistribution", DEFAULT_REDISTRIBUTION)
    return value if value in ("verified", "to_verify") else DEFAULT_REDISTRIBUTION


def is_restricted(source_id: str) -> bool:
    try:
        return catalog_entry(source_id).get("status") == "restricted"
    except CatalogUnavailableError:
        return True


def restriction_message(source_id: str) -> str:
    try:
        r = catalog_entry(source_id).get("use_restriction") or {}
    except CatalogUnavailableError as exc:
        return f"{source_id}: {exc}"
    return (
        f"{source_id} is restricted by its publisher and is not used for lead generation: "
        f"{r.get('text', 'see connectors/sources.json')} ({r.get('source', 'no link recorded')})"
    )


def build_receipt(
    *,
    source_id: str,
    source_url: str,
    record_id: str,
    raw_row: dict[str, Any],
    retrieved_at: str,
    record_url: str | None = None,
) -> dict[str, Any]:
    # Redistribution always comes from the catalog; there is deliberately no override.
    redistribution = catalog_redistribution(source_id)
    return {
        "source_id": source_id,
        "source_url": source_url,
        "record_url": record_url,
        "record_id": record_id,
        "retrieved_at": retrieved_at,
        "content_sha256": sha256_json(raw_row),
        "redistribution": redistribution,
    }


def build_signal(
    *,
    source_id: str,
    record_id: str,
    jurisdiction: str,
    trades: list[str],
    signal_type: str,
    event_date: str | None,
    why_now: str,
    observed: list[str],
    demand: str,
    basis: str,
    confidence: str,
    next_step: str,
    receipt: dict[str, Any],
    county: str | None = None,
    locality: str | None = None,
    address: str | None = None,
    geo: dict[str, float] | None = None,
    media: list[dict[str, Any]] | None = None,
    synthetic: bool = False,
) -> dict[str, Any]:
    """Build a schema-conformant ``outbranch.trade_signal.v0`` dictionary."""
    if not synthetic:
        require_active(source_id)
    return {
        "schema_version": SCHEMA_VERSION,
        "signal_id": f"{source_id}:{record_id}",
        "synthetic": synthetic,
        "jurisdiction": jurisdiction,
        "county": county,
        "locality": locality,
        "address": address,
        "geo": geo,
        "trades": list(trades),
        "signal_type": signal_type,
        "event_date": event_date,
        "why_now": truncate_text(why_now, 300),
        "observed": [item for item in observed if item and item.strip()],
        "inferred": {
            "demand": demand,
            "basis": basis,
            "confidence": confidence,
        },
        "next_step": next_step,
        "caveat": CAVEAT,
        "media": list(media) if media is not None else [],
        "receipt": receipt,
    }


def run_connector_cli(
    *,
    source_id: str,
    description: str,
    fetch_fn: Callable[..., Iterator[dict[str, Any]]],
    argv: list[str] | None = None,
    supports_county: bool = True,
    county_note: str | None = None,
    supports_state: bool = False,
    add_arguments: Callable[[argparse.ArgumentParser], None] | None = None,
    kwargs_from_args: Callable[[argparse.Namespace], dict[str, Any]] | None = None,
) -> int:
    """Dry-run-by-default CLI that prints a JSON array of signals to stdout.

    A connector with options of its own (for example --cache-file) adds them through
    add_arguments and turns them into fetch keyword arguments with kwargs_from_args.
    """
    try:
        require_active(source_id)
    except (RestrictedSourceError, CatalogUnavailableError) as exc:
        print(str(exc), file=sys.stderr)
        return 3
    parser = argparse.ArgumentParser(description=description)
    if supports_state:
        parser.add_argument(
            "--state",
            default=None,
            help="Optional two-letter US state code filter (e.g. NY).",
        )
    parser.add_argument(
        "--county",
        default=None,
        help=(
            "Optional county name filter (e.g. Onondaga)."
            if supports_county
            else "Optional county name filter (not supported by this source; prints a note on stderr and returns [])."
        ),
    )
    parser.add_argument(
        "--since",
        default=None,
        help="Optional ISO start date filter (YYYY-MM-DD) applied to event_date.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Maximum signals to emit (default: 100).",
    )
    if add_arguments is not None:
        add_arguments(parser)
    args = parser.parse_args(argv)
    if args.county:
        if not supports_county:
            print(
                f"note: {source_id} cannot filter by county; returning [].",
                file=sys.stderr,
            )
        else:
            if county_note:
                print(f"note: {source_id}: {county_note}", file=sys.stderr)
            if supports_state and not getattr(args, "state", None):
                print(
                    f"note: {source_id}: --county passed without --state on a nationwide federal source; pass --state (e.g. --state NY) to avoid cross-state county name collisions.",
                    file=sys.stderr,
                )
    # Ask the connector for one more signal than the limit. Getting more than the
    # limit back is the only thing that proves the output was cut off, so the note
    # on stderr is exact and never says "there may be more" when nothing is.
    fetch_limit = args.limit + 1 if args.limit > 0 else 0
    try:
        kwargs: dict[str, Any] = {
            "county": args.county,
            "since": args.since,
            "limit": fetch_limit,
        }
        if supports_state:
            kwargs["state"] = args.state
        if kwargs_from_args is not None:
            kwargs.update(kwargs_from_args(args))
        signals = list(fetch_fn(**kwargs))
    except ValueError as exc:
        print(f"{source_id}: {exc}", file=sys.stderr)
        return 2
    cut_off = len(signals) > args.limit
    if cut_off:
        signals = signals[: args.limit]
        print(
            f"note: {source_id}: output was cut off at --limit {args.limit}. "
            f"More than {args.limit} records matched; raise --limit to see them.",
            file=sys.stderr,
        )
    json.dump(signals, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0
