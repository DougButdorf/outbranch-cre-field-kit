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
) -> int:
    """Dry-run-by-default CLI that prints a JSON array of signals to stdout."""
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
    args = parser.parse_args(argv)
    if args.county:
        if not supports_county:
            print(
                f"note: {source_id} cannot filter by county; returning [].",
                file=sys.stderr,
            )
        elif county_note:
            print(f"note: {source_id}: {county_note}", file=sys.stderr)
        elif supports_state and not getattr(args, "state", None):
            print(
                f"note: {source_id}: --county passed without --state on a nationwide federal source; pass --state (e.g. --state NY) to avoid cross-state county name collisions.",
                file=sys.stderr,
            )
    try:
        kwargs: dict[str, Any] = {
            "county": args.county,
            "since": args.since,
            "limit": args.limit,
        }
        if supports_state:
            kwargs["state"] = args.state
        signals = list(fetch_fn(**kwargs))
    except ValueError as exc:
        print(f"{source_id}: {exc}", file=sys.stderr)
        return 2
    json.dump(signals, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0
