"""Standard-library NY county resolution using public-domain US Census reference data.

Resolution priority:
1. Authoritative upstream county field (``source_county_field``).
2. Coordinate point-in-polygon against simplified US Census TIGER NY county
   boundaries (``tiger_county_polygon``).
3. Unambiguous single-county US Census 2020 ZCTA lookup (``zcta_single_county``).
   Census ZCTAs approximate USPS ZIP codes and are not identical to USPS
   delivery areas or verified facility locations; cross-county or cross-state
   ZCTAs are omitted so callers never guess.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from connectors._common import clean_zip, normalize_county

REFERENCE_DIR = Path(__file__).resolve().parent / "reference"
TIGER_COUNTIES_PATH = REFERENCE_DIR / "ny_counties_tiger.json"
ZCTA_SINGLE_COUNTY_PATH = REFERENCE_DIR / "ny_zcta_single_county.json"

METHOD_SOURCE_FIELD = "source_county_field"
METHOD_TIGER_POLYGON = "tiger_county_polygon"
METHOD_ZCTA_SINGLE_COUNTY = "zcta_single_county"


@lru_cache(maxsize=1)
def load_tiger_counties() -> list[dict[str, Any]]:
    data = json.loads(TIGER_COUNTIES_PATH.read_text(encoding="utf-8"))
    return list(data["counties"])


@lru_cache(maxsize=1)
def load_zcta_single_county() -> dict[str, str]:
    data = json.loads(ZCTA_SINGLE_COUNTY_PATH.read_text(encoding="utf-8"))
    return dict(data["zcta_to_county"])


def _point_on_segment(
    px: float,
    py: float,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    eps: float = 1e-9,
) -> bool:
    cross = (py - y1) * (x2 - x1) - (px - x1) * (y2 - y1)
    if abs(cross) > eps:
        return False
    return (
        min(x1, x2) - eps <= px <= max(x1, x2) + eps
        and min(y1, y2) - eps <= py <= max(y1, y2) + eps
    )


def point_in_ring(lon: float, lat: float, ring: list[list[float]]) -> bool:
    """Ray-casting point-in-ring check (inclusive of boundary edges)."""
    n = len(ring)
    if n < 3:
        return False
    inside = False
    x1, y1 = ring[0][0], ring[0][1]
    for i in range(1, n + 1):
        x2, y2 = ring[i % n][0], ring[i % n][1]
        if _point_on_segment(lon, lat, x1, y1, x2, y2):
            return True
        if (y1 > lat) != (y2 > lat):
            x_intersect = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < x_intersect:
                inside = not inside
        x1, y1 = x2, y2
    return inside


def point_in_polygon(
    lon: float,
    lat: float,
    rings: list[list[list[float]]],
) -> bool:
    """Check whether (lon, lat) lies inside exterior ring and outside all hole rings."""
    if not rings or not point_in_ring(lon, lat, rings[0]):
        return False
    for hole in rings[1:]:
        if point_in_ring(lon, lat, hole):
            return False
    return True


def resolve_county_from_point(lat: float | None, lon: float | None) -> str | None:
    """Place a WGS84 (lat, lon) point inside one of New York's 62 TIGER counties."""
    if lat is None or lon is None:
        return None
    for entry in load_tiger_counties():
        min_lon, min_lat, max_lon, max_lat = entry["bbox"]
        if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
            continue
        for poly in entry["polygons"]:
            if point_in_polygon(lon, lat, poly):
                return entry["name"]
    return None


def resolve_county_from_zcta(zip_code: Any) -> str | None:
    """Resolve a 5-digit ZIP only when its Census 2020 ZCTA lies wholly inside one NY county."""
    z = clean_zip(zip_code)
    if not z or len(z) != 5 or not z.isdigit():
        return None
    return load_zcta_single_county().get(z)


def resolve_ny_county(
    explicit_county: Any = None,
    *,
    geo: dict[str, float] | None = None,
    zip_code: Any = None,
    allow_polygon: bool = True,
    allow_zcta: bool = True,
) -> tuple[str | None, str | None]:
    """Resolve NY county and method label in strict authoritative order."""
    direct = normalize_county(explicit_county)
    if direct:
        return direct, METHOD_SOURCE_FIELD
    if allow_polygon and geo is not None:
        poly_county = resolve_county_from_point(geo.get("lat"), geo.get("lon"))
        if poly_county:
            return poly_county, METHOD_TIGER_POLYGON
    if allow_zcta and zip_code is not None:
        zcta_county = resolve_county_from_zcta(zip_code)
        if zcta_county:
            return zcta_county, METHOD_ZCTA_SINGLE_COUNTY
    return None, None
