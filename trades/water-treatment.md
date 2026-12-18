# Cooling tower water treatment leads in New York State outside New York City

**Status:** draft page, refreshed 2026-12-18 against main at commit `4a174e4`. The cooling tower connector is active and was run for this page. Not established yet: the source's reuse terms (still `to_verify`) and the inference itself, which is a recipe, not a validated prediction.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers cooling tower water treatment (trade id `water_treatment`).

## Operator prompts this page answers
- "Get me leads for a cooling tower water treatment company in New York State outside New York City."
- "Build a lead generator for a cooling tower water treatment company in New York State outside New York City."
- "Find me lead sources for cooling tower water treatment companies in New York State outside New York City."
- "Which cooling towers in Onondaga County are behind on sampling and might need a water treatment vendor?"

## What to look for (signals)
One source signals this trade: the state's cooling tower registry. It carries an explicit status for each tower, and that status is the trigger. The connector leaves out decommissioned and out-of-service towers, emits every other tower, and rates it: an explicit action status is medium confidence, everything else is low.

- **Checked recipe.** A tower the registry lists with an explicit action status (`Sample_Required`, `Disinfection Required` or `Missing Legionella Result`) may indicate water treatment or sampling work. Source: `us_ny.doh_cooling_towers`.
- **Checked as a field, not a trigger.** A recorded last Legionella sample date and the registry's own days-since count are carried as observed facts. Source: `us_ny.doh_cooling_towers`.
- **Rule.** A missing sample date is reported as a missing field. On its own it is not evidence of overdue sampling. Source: `us_ny.doh_cooling_towers`.
- **Unchecked recipe.** A tower marked non-compliant with no action status may indicate a facility that needs help getting back into compliance. The registry does not say why it is non-compliant, so treat this as a question to ask, not a finding. Source: `us_ny.doh_cooling_towers`.
- **Unchecked recipe.** A federal contract for this trade at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Source: `us_federal.usaspending_awards`.

## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_ny.doh_cooling_towers` | NYS Department of Health | https://health.data.ny.gov/resource/24a4-muw7.json | Registered cooling towers, sampling and compliance status | `active` | `source_county_field` | `to_verify` |
| `us_federal.usaspending_awards` | US Department of the Treasury, USAspending.gov | https://api.usaspending.gov/api/v2/awards | Federal trade-service contract awards with performance end dates and incumbent contractors | `active` | `source_county_field` | `to_verify` |

- County sources: `source_county_field` means the source publishes the county. `tiger_county_polygon` means the connector placed the record's coordinates inside a US Census county boundary. `zcta_single_county` means the record carries only a ZIP, and the connector used a Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one. Records that cannot be resolved are left out of county-filtered results.
- `to_verify` means the reuse terms have not been checked. Reading a record is not the right to republish it. Do not redistribute derived data from these sources until the terms are verified.
- SAM.gov is listed in the catalog but is on hold (`planned`). Open federal bids are not read by this kit today.

A run for Onondaga County on 2026-12-18 (`python3 -m connectors.us_federal.usaspending_awards --state NY --county Onondaga --limit 200`) returned 200 federal trade contracts (the run limit) with a period-of-performance end date, mapped to trades by NAICS code: `hvac_mep` 66, `water_treatment` 66, `solar_electrical` 44, `post_construction_cleaning` 38, `elevator_services` 25, `environmental_mep` 14, `roofing` 13.

## Example opportunity

This is the signal in the worked example below, read through the kit's four questions.
- Why now: NYS DOH lists cooling tower 30 as Missing Legionella Result with no Legionella sample date recorded in this dataset.
- What proves it: source `us_ny.doh_cooling_towers`, record id `30`, read on 2026-12-18. The record URL resolves (see the receipt check).
- How confident: observed: NYS DOH cooling tower equipment_id: 30; Registration compliance status: Non-compliant; Cooling tower status: Missing Legionella Result. Inferred: Cooling tower water treatment, Legionella sampling, or HVAC mechanical maintenance. Basis: Registered New York cooling towers require recurring inspection, disinfection, and Legionella sampling under NYS DOH rules; non-compliant or sample-required status may indicate an open service need. Confidence: medium.
- What next: Confirm the property owner or facility manager at this address and verify whether an active water-treatment and cooling-tower service contract is in place.

## Worked example from a real run

Run on 2026-12-18 against main at commit `4a174e4`, with no account or key.

Prompt the operator gave: "Get me leads for a cooling tower water treatment company in Onondaga County, New York."

Command:

    python3 -m connectors.us_ny.doh_cooling_towers --county Onondaga --limit 1

Output, exactly as printed except the fields marked withheld. Those fields would republish a record's content, and the source's reuse terms are still `to_verify`. The receipt is real and resolves.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.doh_cooling_towers:30",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Onondaga",
    "locality": "[withheld: reuse terms not yet checked]",
    "address": "[withheld: reuse terms not yet checked]",
    "geo": null,
    "trades": [
      "hvac_mep",
      "water_treatment"
    ],
    "signal_type": "cooling_tower_registered",
    "event_date": null,
    "why_now": "NYS DOH lists cooling tower 30 as Missing Legionella Result with no Legionella sample date recorded in this dataset.",
    "observed": [
      "NYS DOH cooling tower equipment_id: 30",
      "Registration compliance status: Non-compliant",
      "Cooling tower status: Missing Legionella Result",
      "Recorded ZIP code: [withheld: reuse terms not yet checked]"
    ],
    "inferred": {
      "demand": "Cooling tower water treatment, Legionella sampling, or HVAC mechanical maintenance",
      "basis": "Registered New York cooling towers require recurring inspection, disinfection, and Legionella sampling under NYS DOH rules; non-compliant or sample-required status may indicate an open service need.",
      "confidence": "medium"
    },
    "next_step": "Confirm the property owner or facility manager at this address and verify whether an active water-treatment and cooling-tower service contract is in place.",
    "caveat": "demand signal, not a confirmed buyer",
    "media": [],
    "receipt": {
      "source_id": "us_ny.doh_cooling_towers",
      "source_url": "https://health.data.ny.gov/resource/24a4-muw7.json",
      "record_url": "https://health.data.ny.gov/resource/24a4-muw7.json?equipment_id=30",
      "record_id": "30",
      "retrieved_at": "2026-12-18T18:17:33.509730+00:00",
      "content_sha256": "8805b20bdc2b8975608e0566ddab9b990670627a5e386dbfce3858e1e02cd80f",
      "redistribution": "to_verify"
    }
  }
]
```

Receipt check, same day: the record URL returned HTTP 200 with 1 row; the SHA-256 recomputed from the first row matched `content_sha256`; its `equipment_id` matched `record_id`.

## Coverage
Measured on 2026-12-18 with statewide dry runs against main at commit `4a174e4`. A county counts as thin for a trade when a run returns fewer than three signals.

- `us_ny.doh_cooling_towers`: 4,404 signals in 56 of the 57 counties. Priority counties: Clinton 22, Essex 6, Franklin 5, Onondaga 442, Oswego 49, Cayuga 37, Madison 45, Cortland 33. Thin, fewer than three: Greene, Hamilton, Schoharie, Schuyler, Washington (5 counties).
- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- The registry shows a tower's status on file. It does not show who treats the water now, or whether the owner is unhappy.
- The same tower also carries the HVAC tag. A tower's water status says nothing about its mechanical condition.
- The registry has no source here for drinking-water, wastewater or process-water systems. This page is about cooling towers only.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.doh_cooling_towers --county Onondaga --limit 20
python3 -m connectors.us_ny.doh_cooling_towers --county Essex --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Before republishing a record's content anywhere, check its reuse terms. Every source on this page is still `to_verify`.

## FAQ
- "Get me leads for a cooling tower water treatment company in New York State outside New York City." The kit returns every active registered tower it can place in the county, with its status and receipt. Towers with an action status carry medium confidence; sort on `inferred.confidence`.
- "Build a lead generator for a cooling tower water treatment company in New York State outside New York City." The kit supplies the connector, the signal schema and the receipt format. A county filter is built in; a status filter is yours to add.
- "Find me lead sources for cooling tower water treatment companies in New York State outside New York City." The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Cooling tower water treatment leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed cooling tower water treatment lead generator from New York public records. Coverage is stated on the page.
- Slug: water-treatment-leads-new-york
