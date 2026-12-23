"""New York State (focus: 57 counties outside NYC) public-source connectors.

Submodules are loaded lazily via PEP 562 ``__getattr__`` so running
``python3 -m connectors.us_ny.<module>`` never triggers a ``runpy``
``RuntimeWarning`` from pre-importing the target module in ``sys.modules``.
"""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any

_MODULES = {
    "dec_air_permits_state": "us_ny.dec_air_permits_state",
    "dec_air_permits_title_v": "us_ny.dec_air_permits_title_v",
    "dec_bulk_storage": "us_ny.dec_bulk_storage",
    "doh_cooling_towers": "us_ny.doh_cooling_towers",
    "dol_elevator_contractors": "us_ny.dol_elevator_contractors",
    "nyserda_solar": "us_ny.nyserda_solar",
    "abo_ida_projects": "us_ny.abo_ida_projects",
    "sla_liquor_pending": "us_ny.sla_liquor_pending",
    "sla_liquor_active": "us_ny.sla_liquor_active",
}

__all__ = [
    "CONNECTORS",
    "dec_air_permits_state",
    "dec_air_permits_title_v",
    "dec_bulk_storage",
    "doh_cooling_towers",
    "dol_elevator_contractors",
    "nyserda_solar",
    "abo_ida_projects",
    "sla_liquor_pending",
    "sla_liquor_active",
]


def _load(name: str) -> ModuleType:
    return importlib.import_module(f"{__name__}.{name}")


def __getattr__(name: str) -> Any:
    if name == "CONNECTORS":
        return {sid: _load(mod_name) for mod_name, sid in _MODULES.items()}
    if name in _MODULES:
        return _load(name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
