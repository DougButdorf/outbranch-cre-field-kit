# Commercial HVAC and mechanical leads in New York State outside New York City

**Status:** draft page, refreshed 2026-12-18 against main at commit `4a174e4`. The air permit connectors are active and were run for this page. Not established yet: every source's reuse terms (still `to_verify`) and the inferences, which are recipes, not validated predictions.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers commercial HVAC and mechanical (trade id `hvac_mep`).

## Operator prompts this page answers
- "Get me leads for a commercial HVAC and mechanical company in New York State outside New York City."
- "Build a lead generator for a commercial HVAC and mechanical company in New York State outside New York City."
- "Find me lead sources for commercial HVAC and mechanical companies in New York State outside New York City."
- "I run a mechanical contracting shop in Syracuse. Which permitted facilities within an hour of us might need boiler or chiller work?"

## What to look for (signals)
Two air permit sources and the cooling tower registry carry this trade's tag. An air permit is the strongest of them, because it names permitted equipment. None of the three says service work is due.

- **Checked recipe.** A state facility air permit may indicate combustion or process equipment on site that needs service. The connector emits each permit with its issue date and a link to the permit text. Read the permit before claiming any specific equipment. Source: `us_ny.dec_air_permits_state`.
- **Checked recipe.** A Title V air permit may indicate large combustion equipment that is serviced on contract. The same rule applies: read the permit text first. Source: `us_ny.dec_air_permits_title_v`.
- **Rule.** A cooling tower's water compliance status does not establish a mechanical problem. Tower records carry this tag, but a tower signal supports water-treatment outreach, not a repair claim. Source: `us_ny.doh_cooling_towers`.
- **Unchecked recipe.** A federal contract for this trade at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Source: `us_federal.usaspending_awards`.

## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_ny.dec_air_permits_state` | NYS Department of Environmental Conservation | https://data.ny.gov/resource/2wgt-bc53.json | State facility air permits (boilers, generators) | `active` | `zcta_single_county` | `to_verify` |
| `us_ny.dec_air_permits_title_v` | NYS Department of Environmental Conservation | https://data.ny.gov/resource/4n3a-en4b.json | Title V air permits (large combustion equipment) | `active` | `tiger_county_polygon` | `to_verify` |
| `us_ny.doh_cooling_towers` | NYS Department of Health | https://health.data.ny.gov/resource/24a4-muw7.json | Registered cooling towers, sampling and compliance status | `active` | `source_county_field` | `to_verify` |
| `us_federal.usaspending_awards` | US Department of the Treasury, USAspending.gov | https://api.usaspending.gov/api/v2/awards | Federal trade-service contract awards with performance end dates and incumbent contractors | `active` | `source_county_field` | `to_verify` |

- County sources: `source_county_field` means the source publishes the county. `tiger_county_polygon` means the connector placed the record's coordinates inside a US Census county boundary. `zcta_single_county` means the record carries only a ZIP, and the connector used a Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one. Records that cannot be resolved are left out of county-filtered results.
- `to_verify` means the reuse terms have not been checked. Reading a record is not the right to republish it. Do not redistribute derived data from these sources until the terms are verified.
- SAM.gov is listed in the catalog but is on hold (`planned`). Open federal bids are not read by this kit today.

A run for Onondaga County on 2026-12-18 (`python3 -m connectors.us_federal.usaspending_awards --state NY --county Onondaga --limit 200`) returned 200 federal trade contracts (the run limit) with a period-of-performance end date, mapped to trades by NAICS code: `hvac_mep` 66, `water_treatment` 66, `solar_electrical` 44, `post_construction_cleaning` 38, `elevator_services` 25, `environmental_mep` 14, `roofing` 13.

## Example opportunity

This is the signal in the worked example below, read through the kit's four questions.
- Why now: NYS DEC State Facility air permit 5-0913-00116/00002 was issued 2020-12-23.
- What proves it: source `us_ny.dec_air_permits_state`, record id `5-0913-00116/00002`, read on 2026-12-18. The record URL resolves (see the receipt check).
- How confident: observed: NYS DEC State Facility air permit_id: 5-0913-00116/00002; Permit issue date: 2020-12-23; County resolved from georeference via US Census TIGER polygon (tiger_county_polygon): Clinton. Inferred: Commercial boiler, generator, emissions testing, or industrial HVAC/mechanical service. Basis: State Facility air permits cover substantial stationary combustion or process equipment that requires periodic stack testing, tuning, and mechanical upkeep. Confidence: low.
- What next: Read the linked DEC permit PDF to confirm permitted boiler or generator equipment and check renewal or testing windows before contacting facility engineering.

## Worked example from a real run

Run on 2026-12-18 against main at commit `4a174e4`, with no account or key.

Prompt the operator gave: "Get me leads for a commercial HVAC and mechanical company in Clinton County, New York."

Command:

    python3 -m connectors.us_ny.dec_air_permits_state --county Clinton --limit 1

Output, exactly as printed except the fields marked withheld. Those fields would republish a record's content, and the source's reuse terms are still `to_verify`. The receipt is real and resolves.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.dec_air_permits_state:5-0913-00116/00002",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Clinton",
    "locality": "[withheld: reuse terms not yet checked]",
    "address": "[withheld: reuse terms not yet checked]",
    "geo": "[withheld: reuse terms not yet checked]",
    "trades": [
      "hvac_mep"
    ],
    "signal_type": "air_permit_state_facility",
    "event_date": "2020-12-23",
    "why_now": "NYS DEC State Facility air permit 5-0913-00116/00002 was issued 2020-12-23.",
    "observed": [
      "NYS DEC State Facility air permit_id: 5-0913-00116/00002",
      "Facility name: [withheld: reuse terms not yet checked]",
      "Permit issue date: 2020-12-23",
      "Recorded ZIP code: [withheld: reuse terms not yet checked]",
      "County resolved from georeference via US Census TIGER polygon (tiger_county_polygon): Clinton",
      "Public permit text URL: [withheld: reuse terms not yet checked]"
    ],
    "inferred": {
      "demand": "Commercial boiler, generator, emissions testing, or industrial HVAC/mechanical service",
      "basis": "State Facility air permits cover substantial stationary combustion or process equipment that requires periodic stack testing, tuning, and mechanical upkeep.",
      "confidence": "low"
    },
    "next_step": "Read the linked DEC permit PDF to confirm permitted boiler or generator equipment and check renewal or testing windows before contacting facility engineering.",
    "caveat": "demand signal, not a confirmed buyer",
    "media": [],
    "receipt": {
      "source_id": "us_ny.dec_air_permits_state",
      "source_url": "https://data.ny.gov/resource/2wgt-bc53.json",
      "record_url": "https://data.ny.gov/resource/2wgt-bc53.json?permit_id=5-0913-00116%2F00002",
      "record_id": "5-0913-00116/00002",
      "retrieved_at": "2026-12-18T18:17:35.316785+00:00",
      "content_sha256": "3aa04e0d882b871b8733693bf2be30a1485b097c38c6823cb9ac2dfa45829af8",
      "redistribution": "to_verify"
    }
  }
]
```

Receipt check, same day: the record URL returned HTTP 200 with 1 row; the SHA-256 recomputed from the first row matched `content_sha256`; its `permit_id` matched `record_id`.

## Coverage
Measured on 2026-12-18 with statewide dry runs against main at commit `4a174e4`. A county counts as thin for a trade when a run returns fewer than three signals.

- `us_ny.dec_air_permits_state`: 538 signals in 52 of the 57 counties. Priority counties: Clinton 10, Essex 2, Franklin 3, Onondaga 8, Oswego 4, Cayuga 0, Madison 5, Cortland 4. Thin, fewer than three: Allegany, Cayuga, Chenango, Essex, Hamilton, Livingston, Ontario, Otsego, Schoharie, Tioga, Tompkins, Yates (12 counties).
- `us_ny.dec_air_permits_title_v`: 217 signals in 47 of the 57 counties. Priority counties: Clinton 1, Essex 1, Franklin 1, Onondaga 11, Oswego 5, Cayuga 2, Madison 1, Cortland 1. Thin, fewer than three: 35 of the 57 counties.
- `us_ny.doh_cooling_towers`: 4,404 signals in 56 of the 57 counties. Priority counties: Clinton 22, Essex 6, Franklin 5, Onondaga 442, Oswego 49, Cayuga 37, Madison 45, Cortland 33. Thin, fewer than three: Greene, Hamilton, Schoharie, Schuyler, Washington (5 counties).
- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.
- The two permit sources are thin in many counties. Title V permits exist mainly where large plants are. A thin county here is a fact about the source, not a missed lead.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- An air permit lists permitted equipment. It does not say the equipment is due for service, who services it, or whether a contract exists.
- For state facility permits, some counties come from coordinates and some from a ZIP approximation. The output says which, record by record.
- The catalog has no New York building-permit source, so renovation and new-construction triggers are not visible to the kit.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.dec_air_permits_state --county Clinton --limit 20
python3 -m connectors.us_ny.dec_air_permits_title_v --county Onondaga --limit 20
python3 -m connectors.us_ny.doh_cooling_towers --county Onondaga --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Before republishing a record's content anywhere, check its reuse terms. Every source on this page is still `to_verify`.

## FAQ
- "Get me leads for a commercial HVAC and mechanical company in New York State outside New York City." The kit returns permitted facilities it can place in the county, each with a link to its permit text and a receipt. Read the permit before you name any equipment.
- "Build a lead generator for a commercial HVAC and mechanical company in New York State outside New York City." The kit supplies two permit connectors, the tower connector, the signal schema and the receipt format. Reading the permit is your step.
- "Find me lead sources for commercial HVAC and mechanical companies in New York State outside New York City." The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: HVAC and mechanical leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed commercial HVAC and mechanical lead generator from New York public records. Coverage is stated on the page.
- Slug: hvac-mechanical-leads-new-york
