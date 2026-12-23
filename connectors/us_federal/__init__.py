"""United States federal (foundation) public-source connectors.

Submodules are loaded lazily via PEP 562 ``__getattr__`` so running
``python3 -m connectors.us_federal.<module>`` never triggers a ``runpy``
``RuntimeWarning`` from pre-importing the target module in ``sys.modules``.
"""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import Any

_MODULES = {
    "sam_opportunities": "us_federal.sam_opportunities",
    "usaspending_awards": "us_federal.usaspending_awards",
    "usac_erate_470": "us_federal.usac_erate_470",
}

__all__ = [
    "CONNECTORS",
    "sam_opportunities",
    "usaspending_awards",
    "usac_erate_470",
]


def _load(name: str) -> ModuleType:
    return importlib.import_module(f"{__name__}.{name}")


def __getattr__(name: str) -> Any:
    if name == "CONNECTORS":
        return {sid: _load(mod_name) for mod_name, sid in _MODULES.items()}
    if name in _MODULES:
        return _load(name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
