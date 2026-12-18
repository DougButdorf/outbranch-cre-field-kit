# Connectors

One interface for every jurisdiction, so adding a state never breaks an agent that already uses this kit.

Layout: `connectors/<jurisdiction_pack>/<source>.py`, for example `connectors/us_ny/doh_cooling_towers.py`. Packs today: `us_ny` (focus: the 57 counties outside New York City), `us_federal`. Every source is listed in `sources.json` first.

Each connector module:

* is Python 3.10+ standard library only, needs no account or key, and reads public endpoints only;
* exposes `SOURCE_ID` matching its `sources.json` entry;
* exposes `fetch(county=None, since=None, limit=100)` that yields `outbranch.trade_signal.v0` dicts (see `schema/`), each with a receipt per `RECEIPTS.md`;
* is dry-run by default (prints JSON to stdout, writes no files) and has offline tests with recorded synthetic fixtures under `tests/`.

Rules: no credentials, no paid APIs, no bulk redistribution of source data. Publish derived data from a source only after its `redistribution` is `verified`. Collection, inference, lead generation and publication are separate permissions.
