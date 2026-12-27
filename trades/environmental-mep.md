# Environmental and tank services leads in New York State outside New York City

<!-- outbranch:status us_ny.dec_bulk_storage us_federal.usaspending_awards us_federal.sam_opportunities -->**Status:** draft page, refreshed 2026-12-23 at commit `3ddb750`. `us_ny.dec_bulk_storage` is `active` with reuse terms `verified`; `us_federal.usaspending_awards` is `active` with reuse terms `verified`; `us_federal.sam_opportunities` is `active` with reuse terms `verified`. The inferences on this page are recipes, not validated predictions.
<!-- /outbranch:status -->

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers environmental and tank services (trade id `environmental_mep`).

## Operator prompts this page answers
- "Get me leads for a environmental and tank services company in New York State outside New York City."
- "Build a lead generator for a environmental and tank services company in New York State outside New York City."
- "Find me lead sources for environmental and tank services companies in New York State outside New York City."
- "I handle tank testing for an environmental services firm. Which petroleum and chemical storage sites in the North Country are active?"

## What to look for (signals)
One source signals this trade: the state's bulk storage registry. An active facility is a legitimate prospect for work that recurs. The registry carries no event date, so nothing here is dated.

- **Checked recipe.** An active petroleum or chemical bulk storage facility may indicate tank inspection, compliance testing or environmental service work that comes round on a cycle. The connector emits each active facility. Source: `us_ny.dec_bulk_storage`.
- **Rule.** The connector emits no event date for these records. It cannot say a facility is newly active, or that a test is due. Source: `us_ny.dec_bulk_storage`.
- **Rule.** Capacity is not reported. The dataset lists one row per tank and material, so neither one row nor a sum is a reliable facility capacity. Source: `us_ny.dec_bulk_storage`.
- **Unchecked recipe.** A federal contract for this trade at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Each result shows how the last award was made and the reasons it may not be rebid. Source: `us_federal.usaspending_awards`.
- **Unchecked recipe.** A federal notice with a trade NAICS code, from SAM.gov's public daily extract. It is a request for bids only when its `signal_type` is `federal_open_bid`. The others are market research, plans, news, or requests whose deadline is not confirmed. The notice itself must be read for scope, attachments and set-aside eligibility. Source: `us_federal.sam_opportunities`.

<!-- outbranch:sources us_ny.dec_bulk_storage us_federal.usaspending_awards us_federal.sam_opportunities -->## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_ny.dec_bulk_storage` | NYS Department of Environmental Conservation | https://data.ny.gov/resource/pteg-c78n.json | Active petroleum and chemical bulk storage facilities | `active` | `source_county_field` | `verified` |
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

<!-- outbranch:example source=us_ny.dec_bulk_storage county=Onondaga prompt="Get me leads for a tank testing and environmental services company in Onondaga County, New York." -->## Worked example from a real run

Run on 2026-12-23 at commit `3ddb750`, with no account or key.

Prompt the operator gave: "Get me leads for a tank testing and environmental services company in Onondaga County, New York."

Command:

    python3 -m connectors.us_ny.dec_bulk_storage --county Onondaga --limit 1

Output, as printed. The catalog records this source's reuse terms as `verified` (published factual records). Phone numbers and email addresses are removed before printing.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.dec_bulk_storage:CBS:7-000013",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Onondaga",
    "locality": "LIVERPOOL",
    "address": "103 LUTHER AVENUE",
    "geo": {
      "lat": 43.08773,
      "lon": -76.16654
    },
    "trades": [
      "environmental_mep"
    ],
    "signal_type": "bulk_storage_facility_active",
    "event_date": null,
    "why_now": "NYS DEC lists CBS facility 7-000013 as Active in the statewide bulk storage registry.",
    "observed": [
      "NYS DEC bulk storage program_number: 7-000013",
      "Program type: CBS",
      "Facility name: UNIFIRST CORP.",
      "Site status: Active",
      "Site type: Other",
      "Recorded ZIP code: 13088",
      "Dataset granularity: NYS DEC pteg-c78n has multiple tank/material rows per program_number (and reuses some program_numbers across program_types); record_url returns all rows for program_number and content_sha256 hashes the first matching active row."
    ],
    "inferred": {
      "demand": "Bulk storage tank inspection, compliance testing, environmental remediation, or mechanical service",
      "basis": "Active NYS DEC petroleum and chemical bulk storage facilities carry recurring tank inspection, leak-detection, and environmental compliance obligations.",
      "confidence": "low"
    },
    "next_step": "Review the NYS DEC facility record for tank ages and inspection due dates, then verify who handles environmental and tank compliance for the site.",
    "caveat": "demand signal, not a confirmed buyer",
    "media": [],
    "receipt": {
      "source_id": "us_ny.dec_bulk_storage",
      "source_url": "https://data.ny.gov/resource/pteg-c78n.json",
      "record_url": "https://data.ny.gov/resource/pteg-c78n.json?program_number=7-000013&program_type=CBS",
      "record_id": "7-000013",
      "retrieved_at": "2026-12-23T17:50:02.761201+00:00",
      "content_sha256": "8065ce00f0d695f9b400d252e50719522115c87c3d19aca541fa58440c0b2d21",
      "redistribution": "verified"
    }
  }
]
```

Receipt check, same day: the record URL returned HTTP 200 with 4 rows; the SHA-256 recomputed from the first row matched `content_sha256`; its `program_number` matched `record_id`.
<!-- /outbranch:example -->

## Coverage

<!-- outbranch:coverage us_ny.dec_bulk_storage -->## Coverage

Measured on 2026-12-23 with statewide dry runs at commit `3ddb750`. A county counts as thin for a trade when a run returns fewer than 3 signals.

- `us_ny.dec_bulk_storage`: 13,914 signals in 57 of the 57 counties. Priority counties: Clinton 199, Essex 151, Franklin 132, Onondaga 709, Oswego 224, Cayuga 195, Madison 123, Cortland 98. Thin, fewer than 3:  (0 counties).
<!-- /outbranch:coverage -->
- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- The registry says a facility exists and is active. It does not say work is due, who does it, or when it was last done.
- One program record can cover several tank rows. The receipt hashes the first row, and the record URL returns all of them.
- The catalog has no source for spills, tank tests or violation history.

## Hosted Outbranch Lead Engine
Outbranch also sells exclusive coverage: one company per sector and market. Check it even when this page's sources return nothing: `https://cre.outbranch.net/lead-engine/offers.json?sector=environmental_mep` gives the status, price and terms for each New York market. Only `eligible` means it can be bought. See step 8 of [SKILL.md](../SKILL.md).

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.dec_bulk_storage --county Onondaga --limit 20
python3 -m connectors.us_federal.sam_opportunities --state NY --county Onondaga --limit 20
python3 -m connectors.us_ny.dec_bulk_storage --county Franklin --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Check each signal's `receipt.redistribution` before you republish a record's content anywhere.

## FAQ
- "Get me leads for a environmental and tank services company in New York State outside New York City." The kit returns the active storage facilities it can place in the county, each with a receipt. It returns no dates, because the source has none.
- "Build a lead generator for a environmental and tank services company in New York State outside New York City." The kit supplies the connector, the signal schema and the receipt format. Timing, if you need it, has to come from somewhere else.
- "Find me lead sources for environmental and tank services companies in New York State outside New York City." The table above is that list. Check the reuse terms of each source before you reuse what it returns.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Environmental and tank services leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed environmental and tank services lead generator from New York public records. Coverage is stated on the page.
- Slug: environmental-tank-services-leads-new-york
