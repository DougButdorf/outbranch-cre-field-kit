"""Shared NAICS-to-trade mapping for US federal procurement connectors."""

from __future__ import annotations

import argparse
import re

# Official 6-digit US NAICS codes mapped to trade ids from trades/README.md.
# NAICS 561720 (Janitorial Services) is commercial_cleaning, never
# post_construction_cleaning: recurring janitorial work is not cleanup after a build.
# 561730 (Landscaping) also covers snow plowing sold with grounds care, and 561790
# covers snow plowing on its own along with other building services, so read the title.
# 238990 is left out: it holds parking lot paving but mostly unrelated site work.
NAICS_TO_TRADES: dict[str, list[str]] = {
    "238220": ["hvac_mep", "water_treatment"],
    "238160": ["roofing"],
    "238210": ["solar_electrical"],
    "238290": ["elevator_services"],
    "562910": ["environmental_mep"],
    "561720": ["commercial_cleaning"],
    "561730": ["landscaping", "snow_paving"],
    "561790": ["snow_paving"],
    "237310": ["snow_paving"],
}

DEFAULT_TRADE_NAICS: tuple[str, ...] = tuple(NAICS_TO_TRADES.keys())

ALL_FEDERAL_TRADES: list[str] = [
    "hvac_mep",
    "water_treatment",
    "roofing",
    "solar_electrical",
    "elevator_services",
    "environmental_mep",
    "commercial_cleaning",
    "snow_paving",
    "landscaping",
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


def naics_for_trade(trade: str) -> list[str]:
    codes = [code for code, trades in NAICS_TO_TRADES.items() if trade in trades]
    if not codes:
        known = sorted({t for trades in NAICS_TO_TRADES.values() for t in trades})
        raise ValueError(f"no federal industry code for trade {trade!r}; use one of: {', '.join(known)}")
    return codes


def add_trade_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--trade", default=None, help="Optional trade id from trades/README.md (e.g. commercial_cleaning).")


def trades_for_naics(codes: list[str] | tuple[str, ...]) -> list[str]:
    found: list[str] = []
    for raw in codes:
        code = str(raw).strip()
        for trade in NAICS_TO_TRADES.get(code, []):
            if trade not in found:
                found.append(trade)
    return found or ["general"]
