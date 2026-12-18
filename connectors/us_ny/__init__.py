"""New York State (focus: 57 counties outside NYC) public-source connectors."""

from __future__ import annotations

from . import (
    dec_air_permits_state,
    dec_air_permits_title_v,
    dec_bulk_storage,
    doh_cooling_towers,
    dol_elevator_contractors,
    nyserda_solar,
)

CONNECTORS = {
    doh_cooling_towers.SOURCE_ID: doh_cooling_towers,
    dec_bulk_storage.SOURCE_ID: dec_bulk_storage,
    dec_air_permits_state.SOURCE_ID: dec_air_permits_state,
    dec_air_permits_title_v.SOURCE_ID: dec_air_permits_title_v,
    nyserda_solar.SOURCE_ID: nyserda_solar,
    dol_elevator_contractors.SOURCE_ID: dol_elevator_contractors,
}

__all__ = [
    "CONNECTORS",
    "dec_air_permits_state",
    "dec_air_permits_title_v",
    "dec_bulk_storage",
    "doh_cooling_towers",
    "dol_elevator_contractors",
    "nyserda_solar",
]
