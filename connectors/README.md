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

## Options every connector has

* `--county NAME` keeps records the connector can place in that county.
* `--since YYYY-MM-DD` keeps records whose trigger date is on or after that day. A source with no trigger date returns `[]` rather than invent one.
* `--limit N` (default 100) caps the output. The command line asks the connector for one more signal than the limit. More than the limit back is the only thing that proves the output was cut off, so the note on stderr is exact. Raise `--limit` or add `--since` when it appears.
* Federal connectors also take `--state NY`. Pass `--state` with `--county`, because county names repeat across states.

Signals go to stdout as JSON. Notes go to stderr, so stdout stays valid JSON.

## Names of people

The kit never prints the name, phone number or email address of a private individual. A public registry can list one person as a licensee or as a vendor, so a name is printed only when it carries the sign of an organisation (`organization_name` in `connectors/_common.py`): a form such as LLC or Inc, an establishment word, or a public-body word such as District or Library. This is a conservative heuristic. It lets through a registered business name that includes a person ("Jane Doe Consulting"), and it holds back a plain-word company name ("Acme"). Holding a name back never drops the signal. Free text that is printed has email addresses and phone numbers removed first. A free-text column the signal does not need is not printed at all (the SAM.gov street address and description, the USAC descriptions).

## Records that cannot be placed in a county

The three signals above are the only ones used. When a dataset has none of them for where the work happens, its records get `county: null` and the kit drops them by default, because it cannot keep New York City out of them. The four Authorities Budget Office procurement datasets in `sources.json` are in this state. They are `planned`, not active: their only geography is the vendor's address, which is not the work site.

## Bulk files (SAM.gov)

`us_federal.sam_opportunities` reads the public Contract Opportunities extract listed at https://sam.gov/data-services. It is one CSV of about 220 MB, refreshed once a day, newest notice first. The connector streams it with one request, stops when it has the limit (with `--since`, soon after the notices get older than that date) and stores nothing. It reports HTTP 429 and does not retry. To read it once a day, download a copy and pass `--cache-file PATH`.

A bulk file has no per-record URL, so `record_url` is null and `content_sha256` hashes the CSV row as a JSON object of column name to value. The file is decoded as UTF-8 with each undecodable byte replaced by U+FFFD, so anyone who decodes the same day's file the same way gets the same hash.

## Dun & Bradstreet data in federal sources

SAM.gov and USAspending.gov allow any use of their data, except D&B-owned data in records dated before 2022-04-04, which needs written attribution to D&B. The SAM.gov connector drops any column named for D&B or DUNS and emits no award notice. The USAspending.gov connector adds a D&B attribution line to every award signed before 2022-04-04. Each catalog entry's `terms_summary` records the terms and the date they were read.
