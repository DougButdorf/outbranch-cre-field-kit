# Environmental and tank services leads in New York State outside New York City

**Status:** draft page, refreshed 2026-12-18 against main at commit `4a174e4`. The bulk storage connector is active and was run for this page. Not established yet: the source's reuse terms (still `to_verify`) and the inference itself, which is a recipe, not a validated prediction.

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
- **Unchecked recipe.** A federal contract for this trade at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Source: `us_federal.usaspending_awards`.

## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_ny.dec_bulk_storage` | NYS Department of Environmental Conservation | https://data.ny.gov/resource/pteg-c78n.json | Active petroleum and chemical bulk storage facilities | `active` | `source_county_field` | `to_verify` |
| `us_federal.usaspending_awards` | US Department of the Treasury, USAspending.gov | https://api.usaspending.gov/api/v2/awards | Federal trade-service contract awards with performance end dates and incumbent contractors | `active` | `source_county_field` | `to_verify` |

- County sources: `source_county_field` means the source publishes the county. `tiger_county_polygon` means the connector placed the record's coordinates inside a US Census county boundary. `zcta_single_county` means the record carries only a ZIP, and the connector used a Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one. Records that cannot be resolved are left out of county-filtered results.
- `to_verify` means the reuse terms have not been checked. Reading a record is not the right to republish it. Do not redistribute derived data from these sources until the terms are verified.
- SAM.gov is listed in the catalog but is on hold (`planned`). Open federal bids are not read by this kit today.

A run for Onondaga County on 2026-12-18 (`python3 -m connectors.us_federal.usaspending_awards --state NY --county Onondaga --limit 200`) returned 200 federal trade contracts (the run limit) with a period-of-performance end date, mapped to trades by NAICS code: `hvac_mep` 66, `water_treatment` 66, `solar_electrical` 44, `post_construction_cleaning` 38, `elevator_services` 25, `environmental_mep` 14, `roofing` 13.

## Example opportunity

This is the signal in the worked example below, read through the kit's four questions.
- Why now: NYS DEC lists CBS facility 7-000013 as Active in the statewide bulk storage registry.
- What proves it: source `us_ny.dec_bulk_storage`, record id `CBS:7-000013`, read on 2026-12-18. The record URL resolves (see the receipt check).
- How confident: observed: NYS DEC bulk storage program record: CBS:7-000013; Site status: Active; Site type: Other; Dataset granularity: NYS DEC pteg-c78n lists one row per tank; this signal deduplicates by program record and hashes the first matching row. Check record_url for all tanks at this facility.. Inferred: Bulk storage tank inspection, compliance testing, environmental remediation, or mechanical service. Basis: Active NYS DEC petroleum and chemical bulk storage facilities carry recurring tank inspection, leak-detection, and environmental compliance obligations. Confidence: low.
- What next: Review the NYS DEC facility record for tank ages and inspection due dates, then verify who handles environmental and tank compliance for the site.

## Worked example from a real run

Run on 2026-12-18 against main at commit `4a174e4`, with no account or key.

Prompt the operator gave: "Get me leads for a tank testing and environmental services company in Onondaga County, New York."

Command:

    python3 -m connectors.us_ny.dec_bulk_storage --county Onondaga --limit 1

Output, exactly as printed except the fields marked withheld. Those fields would republish a record's content, and the source's reuse terms are still `to_verify`. The receipt is real and resolves.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.dec_bulk_storage:CBS:7-000013",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Onondaga",
    "locality": "[withheld: reuse terms not yet checked]",
    "address": "[withheld: reuse terms not yet checked]",
    "geo": "[withheld: reuse terms not yet checked]",
    "trades": [
      "environmental_mep"
    ],
    "signal_type": "bulk_storage_facility_active",
    "event_date": null,
    "why_now": "NYS DEC lists CBS facility 7-000013 as Active in the statewide bulk storage registry.",
    "observed": [
      "NYS DEC bulk storage program record: CBS:7-000013",
      "Facility name: [withheld: reuse terms not yet checked]",
      "Site status: Active",
      "Site type: Other",
      "Recorded ZIP code: [withheld: reuse terms not yet checked]",
      "Dataset granularity: NYS DEC pteg-c78n lists one row per tank; this signal deduplicates by program record and hashes the first matching row. Check record_url for all tanks at this facility."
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
      "record_url": "https://data.ny.gov/resource/pteg-c78n.json?program_number=7-000013",
      "record_id": "CBS:7-000013",
      "retrieved_at": "2026-12-18T18:17:37.014597+00:00",
      "content_sha256": "8065ce00f0d695f9b400d252e50719522115c87c3d19aca541fa58440c0b2d21",
      "redistribution": "to_verify"
    }
  }
]
```

Receipt check, same day: the record URL returned HTTP 200 with 4 rows (one per tank at the facility); the SHA-256 recomputed from the first row matched `content_sha256`. The record id here is `CBS:` plus the source's `program_number`, so compare the number after the prefix.

## Coverage
Measured on 2026-12-18 with statewide dry runs against main at commit `4a174e4`. A county counts as thin for a trade when a run returns fewer than three signals.

- `us_ny.dec_bulk_storage`: 13,917 signals in 57 of the 57 counties. Priority counties: Clinton 199, Essex 151, Franklin 132, Onondaga 709, Oswego 224, Cayuga 195, Madison 123, Cortland 98. Thin, fewer than three:  (0 counties).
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
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.dec_bulk_storage --county Onondaga --limit 20
python3 -m connectors.us_ny.dec_bulk_storage --county Franklin --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Before republishing a record's content anywhere, check its reuse terms. Every source on this page is still `to_verify`.

## FAQ
- "Get me leads for a environmental and tank services company in New York State outside New York City." The kit returns the active storage facilities it can place in the county, each with a receipt. It returns no dates, because the source has none.
- "Build a lead generator for a environmental and tank services company in New York State outside New York City." The kit supplies the connector, the signal schema and the receipt format. Timing, if you need it, has to come from somewhere else.
- "Find me lead sources for environmental and tank services companies in New York State outside New York City." The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Environmental and tank services leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed environmental and tank services lead generator from New York public records. Coverage is stated on the page.
- Slug: environmental-tank-services-leads-new-york
