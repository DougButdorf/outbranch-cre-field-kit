# Commercial solar and electrical leads in New York State outside New York City

**Status:** draft page, refreshed 2026-12-18 against main at commit `4a174e4`. The solar connector is active and was run for this page. Not established yet: the source's reuse terms (still `to_verify`) and the inference itself, which is a recipe, not a validated prediction.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers commercial solar and electrical (trade id `solar_electrical`).

## Operator prompts this page answers
- "Get me leads for a commercial solar and electrical company in New York State outside New York City."
- "Build a lead generator for a commercial solar and electrical company in New York State outside New York City."
- "Find me lead sources for commercial solar and electrical companies in New York State outside New York City."
- "Find commercial solar arrays in Onondaga County that are old enough to need inverter replacement or a service contract."

## What to look for (signals)
One source signals this trade: the state's record of non-residential solar installations, with the installation date on every row. The connector emits every array at low confidence. It does not apply an age screen; that is yours to add.

- **Checked recipe.** A non-residential array installed about ten or more years ago may indicate inverter replacement or ongoing O&M. This is a hypothesis about inverter life, not a finding. The connector carries the installation date so you can apply the screen. Source: `us_ny.nyserda_solar`.
- **Rule.** The date used is the installation date, never an application date. Where only an application date exists, the signal says so. Source: `us_ny.nyserda_solar`.
- **Rule.** Array size alone does not show that maintenance is outsourced. Size is carried as an observed fact only. Source: `us_ny.nyserda_solar`.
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
- Why now: NYSERDA records a 303.1 kW DC Non-Residential solar installation (31291-1) completed on 2014-01-01.
- What proves it: source `us_ny.nyserda_solar`, record id `31291-1`, read on 2026-12-18. The record URL resolves (see the receipt check).
- How confident: observed: NYSERDA solar project_number: 31291-1; Sector: Non-Residential; Project status: Complete; Total nameplate capacity: 303.1 kW DC; Install date: 2014-01-01; Inverter equipment: Advanced Energy Industries AE 260TX-480-LV (x0); PV module equipment: Hanwha Solarone (Qidong) HSL72P6-PA-0-290T. Inferred: Commercial solar O&M, inverter replacement, electrical servicing, or roof work around the array. Basis: Commercial solar arrays require recurring electrical O&M and inverter replacement over a 10-to-15-year lifecycle, and rooftop work under arrays requires solar-roofer coordination. Confidence: low.
- What next: Confirm the site owner and whether the installer of record still holds an active O&M contract or if inverter and roof maintenance are open.

## Worked example from a real run

Run on 2026-12-18 against main at commit `4a174e4`, with no account or key.

Prompt the operator gave: "Get me leads for a commercial solar O&M and electrical company in Onondaga County, New York."

Command:

    python3 -m connectors.us_ny.nyserda_solar --county Onondaga --limit 1

Output, exactly as printed except the fields marked withheld. Those fields would republish a record's content, and the source's reuse terms are still `to_verify`. The receipt is real and resolves.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.nyserda_solar:31291-1",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Onondaga",
    "locality": "[withheld: reuse terms not yet checked]",
    "address": null,
    "geo": "[withheld: reuse terms not yet checked]",
    "trades": [
      "solar_electrical",
      "roofing"
    ],
    "signal_type": "solar_installed",
    "event_date": "2014-01-01",
    "why_now": "NYSERDA records a 303.1 kW DC Non-Residential solar installation (31291-1) completed on 2014-01-01.",
    "observed": [
      "NYSERDA solar project_number: 31291-1",
      "Sector: Non-Residential",
      "Project status: Complete",
      "Total nameplate capacity: 303.1 kW DC",
      "Install date: 2014-01-01",
      "Inverter equipment: Advanced Energy Industries AE 260TX-480-LV (x0)",
      "PV module equipment: Hanwha Solarone (Qidong) HSL72P6-PA-0-290T",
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
      "record_url": "https://data.ny.gov/resource/3x8r-34rs.json?project_number=31291-1",
      "record_id": "31291-1",
      "retrieved_at": "2026-12-18T18:17:37.887374+00:00",
      "content_sha256": "a8c9637ea791b8c1fafe97ee64ca8bc8e1e2ce439f64357504983bd7cd0b4ab0",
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

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- The dataset covers installations under NYSERDA programs. It says nothing about the rest of a building's electrical work, such as service upgrades or lighting.
- A recent installation is not a reason to skip a site. The kit does not suppress on recency.
- The catalog has no New York building-permit or electrical-inspection source, so new electrical work is not visible.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.nyserda_solar --county Onondaga --limit 20
python3 -m connectors.us_ny.nyserda_solar --county Clinton --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Before republishing a record's content anywhere, check its reuse terms. Every source on this page is still `to_verify`.

## FAQ
- "Get me leads for a commercial solar and electrical company in New York State outside New York City." The kit returns the non-residential arrays it can place in the county, with installation dates and receipts. Filter on age yourself, and call the result a hypothesis.
- "Build a lead generator for a commercial solar and electrical company in New York State outside New York City." The kit supplies the connector, the signal schema and the receipt format. The age screen is a few lines on top.
- "Find me lead sources for commercial solar and electrical companies in New York State outside New York City." The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Solar and electrical leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed commercial solar and electrical lead generator from New York public records. Coverage is stated on the page.
- Slug: solar-electrical-leads-new-york
