# Connectors

One interface for every jurisdiction, so adding a state never breaks an agent that already uses this kit.

Layout: `connectors/<jurisdiction_pack>/<source>.py`, for example `connectors/us_ny/nyserda_solar.py`. Packs today: `us_ny` (focus: the 57 counties outside New York City), `us_federal`. Every source is listed in `sources.json` first.

Each connector module:

* is Python 3.10+ standard library only, needs no account or key, and reads public endpoints only;
* exposes `SOURCE_ID` matching its `sources.json` entry;
* exposes `fetch(county=None, since=None, limit=100)` that yields `outbranch.trade_signal.v0` dicts (see `schema/`), each with a receipt per `RECEIPTS.md`;
* is dry-run by default (prints JSON to stdout, writes no files) and has offline tests with recorded synthetic fixtures under `tests/`.

Rules: no credentials, no paid APIs, no bulk redistribution of source data. Publish derived data from a source only after its `redistribution` is `verified`. A source with `status: "restricted"` has a publisher use condition (see its `use_restriction`); its connector refuses to emit real signals and the validator rejects them. Collection, inference, lead generation and publication are separate permissions.

## County resolution (every state pack)

ZIP codes cross county lines, so use the strongest evidence a source offers, in this order:

1. A county name or county FIPS code published by the source itself.
2. Coordinates from the source, placed inside a county boundary (US Census TIGER, public domain).
3. A ZIP only when its Census ZCTA lies entirely within one county. ZCTAs approximate USPS ZIP codes but are not the same thing, so label these matches `zcta_single_county`, never as a verified facility location.

If none of these resolves a county, leave `county` null. Unresolved records are left out of county-filtered results and out of any result that promises an exclusion (for example New York City). Never guess. Record each connector's method in its `sources.json` entry (`county_resolution`).
