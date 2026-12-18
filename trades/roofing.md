# Commercial roofing leads in New York State outside New York City

**Status:** draft page, refreshed 2026-12-18 against main at commit `4a174e4`. The one source tagged for this trade, the solar connector, is active and was run for this page. It does not establish roof work. Not established yet: reuse terms (still `to_verify`) and any roof-side inference.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers commercial roofing (trade id `roofing`).

## Operator prompts this page answers
- "Get me leads for a commercial roofing company in New York State outside New York City."
- "Build a lead generator for a commercial roofing company in New York State outside New York City."
- "Find me lead sources for commercial roofing companies in New York State outside New York City."
- "Which commercial buildings in Central New York are likely to need roof work in the next two years?"

## What to look for (signals)
**Rule for this page.** A solar installation does not establish rooftop mounting, roof age or roof condition. A roofing opportunity requires independent confirmation that the array is on the roof and that the roof needs work. A signal from this kit is never enough on its own.

The catalog has no New York building-permit source, so a reroofing permit, the usual trigger for this trade, cannot be read today. What follows is the one indirect source and what it cannot do.

- **Unchecked recipe.** An older array may indicate roof work around it, once rooftop mounting and the roof's need are confirmed independently. The kit's output carries neither confirmation. Source: `us_ny.nyserda_solar`.
- **Rule.** No recency rule. A recent installation is not a reason to skip a site, and an old one is not a reason to call it. Source: `us_ny.nyserda_solar`.
- **Unchecked recipe.** A federal contract for this trade at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Source: `us_federal.usaspending_awards`.

## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_ny.nyserda_solar` | NYSERDA | https://data.ny.gov/resource/3x8r-34rs.json | Non-residential solar installs with install date and size | `active` | `source_county_field` | `to_verify` |
| `us_federal.usaspending_awards` | US Department of the Treasury, USAspending.gov | https://api.usaspending.gov/api/v2/awards | Federal trade-service contract awards with performance end dates and incumbent contractors | `active` | `source_county_field` | `to_verify` |

- County sources: `source_county_field` means the source publishes the county. `tiger_county_polygon` means the connector placed the record's coordinates inside a US Census county boundary. `zcta_single_county` means the record carries only a ZIP, and the connector used a Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one. Records that cannot be resolved are left out of county-filtered results.
- `to_verify` means the reuse terms have not been checked. Reading a record is not the right to republish it. Do not redistribute derived data from these sources until the terms are verified.
- SAM.gov is listed in the catalog but is on hold (`planned`). Open federal bids are not read by this kit today.

A run for Onondaga County on 2026-12-18 (`python3 -m connectors.us_federal.usaspending_awards --state NY --county Onondaga --limit 200`) returned 200 federal trade contracts (the run limit) with a period-of-performance end date, mapped to trades by NAICS code: `hvac_mep` 66, `water_treatment` 66, `solar_electrical` 44, `post_construction_cleaning` 38, `elevator_services` 25, `environmental_mep` 14, `roofing` 13.

## Example opportunity

This is the signal in the worked example below, read through the kit's four questions.
- Why now: NYSERDA records a 54.9 kW DC Non-Residential solar installation (2013-540603-Sola) completed on 2014-09-24.
- What proves it: source `us_ny.nyserda_solar`, record id `2013-540603-Sola`, read on 2026-12-18. The record URL resolves (see the receipt check).
- How confident: observed: NYSERDA solar project_number: 2013-540603-Sola; Sector: Non-Residential; Project status: Complete; Total nameplate capacity: 54.9 kW DC; Install date: 2014-09-24; Inverter equipment: Fronius US (x1); PV module equipment: Trina Sola. Inferred: Commercial solar O&M, inverter replacement, electrical servicing, or roof work around the array. Basis: Commercial solar arrays require recurring electrical O&M and inverter replacement over a 10-to-15-year lifecycle, and rooftop work under arrays requires solar-roofer coordination. Confidence: low.
- What next: Confirm the site owner and whether the installer of record still holds an active O&M contract or if inverter and roof maintenance are open.

The solar connector tags its output with this trade. The example below is one of those signals. Read it for what it does not contain: anything about a roof.

## Worked example from a real run

Run on 2026-12-18 against main at commit `4a174e4`, with no account or key.

Prompt the operator gave: "Get me leads for a commercial roofing company in Oswego County, New York."

Command:

    python3 -m connectors.us_ny.nyserda_solar --county Oswego --limit 1

Output, exactly as printed except the fields marked withheld. Those fields would republish a record's content, and the source's reuse terms are still `to_verify`. The receipt is real and resolves.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.nyserda_solar:2013-540603-Sola",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Oswego",
    "locality": "[withheld: reuse terms not yet checked]",
    "address": null,
    "geo": "[withheld: reuse terms not yet checked]",
    "trades": [
      "solar_electrical",
      "roofing"
    ],
    "signal_type": "solar_installed",
    "event_date": "2014-09-24",
    "why_now": "NYSERDA records a 54.9 kW DC Non-Residential solar installation (2013-540603-Sola) completed on 2014-09-24.",
    "observed": [
      "NYSERDA solar project_number: 2013-540603-Sola",
      "Sector: Non-Residential",
      "Project status: Complete",
      "Total nameplate capacity: 54.9 kW DC",
      "Install date: 2014-09-24",
      "Inverter equipment: Fronius US (x1)",
      "PV module equipment: Trina Sola",
      "Recorded installer/contractor: [withheld: reuse terms not yet checked]",
      "Recorded ZIP code: [withheld: reuse terms not yet checked]"
    ],
    "inferred": {
      "demand": "Commercial solar O&M, inverter replacement, electrical servicing, or roof work around the array",
      "basis": "Commercial solar arrays require recurring electrical O&M and inverter replacement over a 10-to-15-year lifecycle, and rooftop work under arrays requires solar-roofer coordination.",
      "confidence": "low"
    },
    "next_step": "Confirm the site owner and whether the installer of record still holds an active O&M contract or if inverter and roof maintenance are open.",
    "caveat": "demand signal, not a confirmed buyer",
    "media": [],
    "receipt": {
      "source_id": "us_ny.nyserda_solar",
      "source_url": "https://data.ny.gov/resource/3x8r-34rs.json",
      "record_url": "https://data.ny.gov/resource/3x8r-34rs.json?project_number=2013-540603-Sola",
      "record_id": "2013-540603-Sola",
      "retrieved_at": "2026-12-18T18:17:38.822400+00:00",
      "content_sha256": "b1676ef45174ea5e30e646ed4fa0699677351e26f9ff8db9f11a50423b100e62",
      "redistribution": "to_verify"
    }
  }
]
```

Receipt check, same day: the record URL returned HTTP 200 with 1 row; the SHA-256 recomputed from the first row matched `content_sha256`; its `project_number` matched `record_id`.

## Coverage
Measured on 2026-12-18 with statewide dry runs against main at commit `4a174e4`. A county counts as thin for a trade when a run returns fewer than three signals.

- `us_ny.nyserda_solar`: 8,193 signals in 57 of the 57 counties. Priority counties: Clinton 49, Essex 47, Franklin 34, Onondaga 241, Oswego 124, Cayuga 61, Madison 59, Cortland 50. Thin, fewer than three:  (0 counties).
- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.
- These counts are of solar arrays, not of roofs. A roof with no array does not appear in any catalog source. That is a gap, not a thin result.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- Nothing in the kit establishes roof age, roof condition, or even that an array is on a roof rather than on the ground.
- Read a roofing signal as a reason to go and check a roof, never as evidence that a roof needs work.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.nyserda_solar --county Oswego --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Before republishing a record's content anywhere, check its reuse terms. Every source on this page is still `to_verify`.

## FAQ
- "Get me leads for a commercial roofing company in New York State outside New York City." The kit returns solar installations tagged for this trade. Each is a reason to go and check a roof, not evidence that a roof needs work.
- "Build a lead generator for a commercial roofing company in New York State outside New York City." The kit supplies the connector, the signal schema and the receipt format. Rooftop confirmation is your step, and this page requires it.
- "Find me lead sources for commercial roofing companies in New York State outside New York City." The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Commercial roofing leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent find solar arrays in New York public records that may lead to roofing work. Rooftop confirmation is required. Coverage is stated on the page.
- Slug: roofing-leads-new-york
