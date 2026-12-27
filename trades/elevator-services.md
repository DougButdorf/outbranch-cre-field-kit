# Elevator service and modernization leads in New York State outside New York City

<!-- outbranch:status us_ny.dol_elevator_contractors us_ny.abo_ida_projects us_federal.usaspending_awards us_federal.sam_opportunities -->**Status:** draft page, refreshed 2026-12-23 at commit `3ddb750`. `us_ny.dol_elevator_contractors` is `active` with reuse terms `verified`; `us_ny.abo_ida_projects` is `active` with reuse terms `verified`; `us_federal.usaspending_awards` is `active` with reuse terms `verified`; `us_federal.sam_opportunities` is `active` with reuse terms `verified`. The inferences on this page are recipes, not validated predictions.
<!-- /outbranch:status -->

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers elevator service and modernization (trade id `elevator_services`).

## Operator prompts this page answers
- "Get me leads for a elevator service and modernization company in New York State outside New York City."
- "Build a lead generator for a elevator service and modernization company in New York State outside New York City."
- "Find me lead sources for elevator service and modernization companies in New York State outside New York City."
- "Which buildings in Albany need an elevator modernization or a new maintenance contract?"

## What to look for (signals)
No source in the catalog signals elevator demand at a building. Inspection certificates, device permits and equipment age have no source here yet. What exists is a map of licensed contractors and, separately, federal contracts.

- **Checked as a map, not as demand.** The connector lists active licensed elevator contractors by county. These are competitors or possible subcontracting partners, not buildings that need work. Source: `us_ny.dol_elevator_contractors`.
- **Rule.** A contractor's registered address is not its service territory. Source: `us_ny.dol_elevator_contractors`.
- **Checked recipe.** A federal contract for this trade at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Each result shows how the last award was made and the reasons it may not be rebid. Source: `us_federal.usaspending_awards`.
- **Unchecked recipe.** A multi-storey construction or renovation project that an industrial development agency helped finance may include elevator work. The record does not say whether the building has an elevator. Source: `us_ny.abo_ida_projects`.
- **Unchecked recipe.** A federal notice with a trade NAICS code, from SAM.gov's public daily extract. It is a request for bids only when its `signal_type` is `federal_open_bid`. The others are market research, plans, news, or requests whose deadline is not confirmed. The notice itself must be read for scope, attachments and set-aside eligibility. Source: `us_federal.sam_opportunities`.
- **Rule.** Building-level demand (a certificate due, a permit filed, equipment past a service age) still has no source in the catalog. It cannot be looked for today. Source: `none in the catalog`.

<!-- outbranch:sources us_ny.dol_elevator_contractors us_ny.abo_ida_projects us_federal.usaspending_awards us_federal.sam_opportunities -->## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_ny.dol_elevator_contractors` | NYS Department of Labor | https://data.ny.gov/resource/jrac-r9vc.json | Licensed elevator contractors (market map, not buyers) | `active` | `zcta_single_county` | `verified` |
| `us_ny.abo_ida_projects` | NYS Authorities Budget Office | https://data.ny.gov/resource/9rtk-3fkw.json | IDA-financed projects with approval date, project location and total project amount | `active` | `zcta_single_county` | `verified` |
| `us_federal.usaspending_awards` | US Department of the Treasury, USAspending.gov | https://api.usaspending.gov/api/v2/awards | Federal trade-service contract awards with performance end dates and incumbent contractors | `active` | `source_county_field` | `verified` |
| `us_federal.sam_opportunities` | US General Services Administration, SAM.gov | https://sam.gov/api/prod/fileextractservices/v1/api/download/Contract%20Opportunities/datagov/ContractOpportunitiesFullCSV.csv?privacy=Public | Active federal contract opportunities by trade NAICS code, from SAM.gov's public daily extract | `active` | `zcta_single_county` | `verified` |

- County sources: `source_county_field` means the source publishes the county. `tiger_county_polygon` means the connector placed the record's coordinates inside a US Census county boundary. `zcta_single_county` means the record carries only a ZIP, and the connector used a Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one.
- `to_verify` means the reuse terms have not been checked. Reading a record is not the right to republish it.
- `verified` means the reuse terms were checked and allow republishing published factual records. `restricted` means the terms limit the use itself, and the kit does not prospect from that source.
<!-- /outbranch:sources -->

## Example opportunity

The worked example below returns one real signal. Read it through the kit's four questions:
- Why now: the connector restates that record's dated trigger or stated status in `why_now`.
- What proves it: the receipt, with a record URL that returns exactly that record and a hash of it.
- How confident: `observed` lists what the record states. `inferred` holds the connector's standing reasoning, with a confidence label and no probability.
- What next: the connector's standing verification step.

<!-- outbranch:example source=us_ny.dol_elevator_contractors county=Onondaga prompt="Map the licensed elevator contractors in Onondaga County, New York, for a service company thinking about the area." -->## Worked example from a real run

Run on 2026-12-23 at commit `3ddb750`, with no account or key.

Prompt the operator gave: "Map the licensed elevator contractors in Onondaga County, New York, for a service company thinking about the area."

Command:

    python3 -m connectors.us_ny.dol_elevator_contractors --county Onondaga --limit 1

Output, as printed. The catalog records this source's reuse terms as `verified` (published factual records). Phone numbers and email addresses are removed before printing.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.dol_elevator_contractors:25-6LU6T-SHEL",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Onondaga",
    "locality": "Syracuse",
    "address": "210 Marcellus Street",
    "geo": null,
    "trades": [
      "elevator_services"
    ],
    "signal_type": "elevator_contractor_licensed",
    "event_date": "2025-11-18",
    "why_now": "NYS DOL lists elevator contractor license 25-6LU6T-SHEL as Active (issued 2025-11-18, expires 2027-12-31).",
    "observed": [
      "NYS DOL elevator license_number: 25-6LU6T-SHEL",
      "Licensed contractor: Elevattitt, Inc.",
      "License type: Elevator Contractor License (SH131)",
      "License status: Active",
      "Issued date: 2025-11-18",
      "Expiration date: 2027-12-31",
      "Recorded state: NY",
      "Recorded ZIP code: 13204",
      "County approximated from ZIP via US Census 2020 ZCTA (zcta_single_county, not a verified facility location): Onondaga"
    ],
    "inferred": {
      "demand": "Elevator service market map — licensed contractor (competitor or subcontracting partner, not a building buyer)",
      "basis": "NYS DOL elevator contractor licenses identify active licensed elevator service firms operating in New York rather than commercial building owners requesting bids.",
      "confidence": "low"
    },
    "next_step": "Use this record to map licensed competitors or potential subcontracting partners in the territory rather than for building-owner sales outreach.",
    "caveat": "demand signal, not a confirmed buyer",
    "media": [],
    "receipt": {
      "source_id": "us_ny.dol_elevator_contractors",
      "source_url": "https://data.ny.gov/resource/jrac-r9vc.json",
      "record_url": "https://data.ny.gov/resource/jrac-r9vc.json?license_number=25-6LU6T-SHEL",
      "record_id": "25-6LU6T-SHEL",
      "retrieved_at": "2026-12-23T17:49:06.635842+00:00",
      "content_sha256": "68f44b9c14cf494984cc70634a6a45695cebf31536aded367906150149afaa46",
      "redistribution": "verified"
    }
  }
]
```

Receipt check, same day: the record URL returned HTTP 200 with 1 row; the SHA-256 recomputed from the first row matched `content_sha256`; its `license_number` matched `record_id`.
<!-- /outbranch:example -->

## Coverage

<!-- outbranch:coverage us_ny.dol_elevator_contractors us_ny.abo_ida_projects -->## Coverage

Measured on 2026-12-23 with statewide dry runs at commit `3ddb750`. A county counts as thin for a trade when a run returns fewer than 3 signals.

- `us_ny.dol_elevator_contractors`: 68 signals in 19 of the 57 counties. Priority counties: Clinton 0, Essex 0, Franklin 0, Onondaga 2, Oswego 0, Cayuga 0, Madison 0, Cortland 0. Thin, fewer than 3: 49 of the 57 counties.
- `us_ny.abo_ida_projects`: 5,505 signals in 55 of the 57 counties. Priority counties: Clinton 36, Essex 8, Franklin 12, Onondaga 226, Oswego 25, Cayuga 9, Madison 2, Cortland 1. Thin, fewer than 3: Cortland, Fulton, Hamilton, Madison, Montgomery, Schoharie (6 counties).
<!-- /outbranch:coverage -->
- An IDA record names a financed project, not a construction schedule. It does not say the building has an elevator.
- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.
- The contractor map is thin by nature: the active licenses were placed in 19 counties statewide. A county with no licensed contractor is a fact about the registry, not a missed lead.
- The county on a contractor record comes from a ZIP approximation. The output labels it as one.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- A list of licensed contractors is a list of service providers. It is not a list of owners with work to give.
- For the question the operator actually asks, which buildings need work, the honest answer today is that the kit has no source.

## Hosted Outbranch Lead Engine
Outbranch also sells exclusive coverage: one company per sector and market. Check it even when this page's sources return nothing: `https://cre.outbranch.net/lead-engine/offers.json?sector=elevator_services` gives the status, price and terms for each New York market. Only `eligible` means it can be bought. See step 8 of [SKILL.md](../SKILL.md).

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.dol_elevator_contractors --county Onondaga --limit 20
python3 -m connectors.us_federal.usaspending_awards --state NY --county Onondaga --limit 20
python3 -m connectors.us_ny.abo_ida_projects --county Onondaga --limit 20
python3 -m connectors.us_federal.sam_opportunities --state NY --county Onondaga --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Check each signal's `receipt.redistribution` before you republish a record's content anywhere.

## FAQ
- "Get me leads for a elevator service and modernization company in New York State outside New York City." For building owners: not yet. The kit has no source for elevator demand at a building. It can map licensed competitors and flag federal contracts that are ending.
- "Build a lead generator for a elevator service and modernization company in New York State outside New York City." The kit supplies a contractor map and a federal contract source for this trade. Building-level demand needs a source the catalog does not have.
- "Find me lead sources for elevator service and modernization companies in New York State outside New York City." The table above is that list. Check the reuse terms of each source before you reuse what it returns.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Elevator service leads in New York | Outbranch
- Description: Free, open toolkit that maps licensed elevator contractors and ending federal elevator contracts in New York public records. No building-demand source yet.
- Slug: elevator-service-leads-new-york
