"""United States federal (foundation) public-source connectors."""

from __future__ import annotations

from . import sam_opportunities, usaspending_awards

CONNECTORS = {
    sam_opportunities.SOURCE_ID: sam_opportunities,
    usaspending_awards.SOURCE_ID: usaspending_awards,
}

__all__ = [
    "CONNECTORS",
    "sam_opportunities",
    "usaspending_awards",
]
