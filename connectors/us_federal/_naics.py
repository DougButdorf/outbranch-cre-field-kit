"""Shared NAICS-to-trade mapping for US federal procurement connectors."""

from __future__ import annotations

import re

# Official 6-digit US NAICS codes mapped to trade ids from trades/README.md.
# NAICS 561720 (Janitorial Services) is intentionally mapped to ["general"]
# rather than post_construction_cleaning because recurring janitorial work is
# broader than post-construction cleanup.
NAICS_TO_TRADES: dict[str, list[str]] = {
    "238220": ["hvac_mep", "water_treatment"],
    "238160": ["roofing"],
    "238210": ["solar_electrical"],
    "238290": ["elevator_services"],
    "562910": ["environmental_mep"],
}

DEFAULT_TRADE_NAICS: tuple[str, ...] = tuple(NAICS_TO_TRADES.keys())

ALL_FEDERAL_TRADES: list[str] = [
    "hvac_mep",
    "water_treatment",
    "roofing",
    "solar_electrical",
    "elevator_services",
    "environmental_mep",
    "general",
]

_STATE_RE = re.compile(r"^[A-Z]{2}$")


def normalize_state(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().upper()
    if not cleaned:
        return None
    if not _STATE_RE.match(cleaned):
        raise ValueError(f"state must be a two-letter US code (e.g. NY), got {value!r}")
    return cleaned


def trades_for_naics(codes: list[str] | tuple[str, ...]) -> list[str]:
    found: list[str] = []
    for raw in codes:
        code = str(raw).strip()
        for trade in NAICS_TO_TRADES.get(code, []):
            if trade not in found:
                found.append(trade)
    return found or ["general"]
