# Post-construction cleaning leads in New York State outside New York City

**Status:** draft page, refreshed 2026-12-18 against main at commit `4a174e4`. This trade has no source in the launch market. The catalog lists one permit dataset, for Chicago, as an engineering reference only. It is the unsupported control case for the blind-run test set.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers post-construction cleaning (trade id `post_construction_cleaning`).

## Operator prompts this page answers
- "Get me leads for a post-construction cleaning company in New York State outside New York City."
- "Build a lead generator for a post-construction cleaning company in New York State outside New York City."
- "Find me lead sources for post-construction cleaning companies in New York State outside New York City."
- "Which renovation projects in Central New York are wrapping up in the next two months?"

## What to look for (signals)
The catalog has no New York building-permit source, so the usual trigger for this trade cannot be read in the launch market. The Chicago dataset is a reference for how a permit-based recipe would work, not a source this kit builds a connector for.

- **Rule.** Permit age alone does not establish that construction is complete. A completion date, or the general contractor's schedule, is needed before a permit becomes a cleaning prospect. Source: `us_il.chicago_building_permits`.
- **Unchecked recipe.** An issued permit for renovation or new construction may indicate cleaning work once the job reaches completion. This cannot be checked until a New York permit source exists. Source: `us_il.chicago_building_permits`.
- **Checked recipe, read with care.** A federal janitorial contract at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. The catalog maps janitorial contracts to this trade; read the award description, because janitorial work is not post-construction cleaning. This is incumbent and contract-expiration research, not open bids. Source: `us_federal.usaspending_awards`.

## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_il.chicago_building_permits` | City of Chicago | https://data.cityofchicago.org/resource/ydr8-5enu.json | Issued building permits with work descriptions | `reference_only` | `not applicable` | `to_verify` |
| `us_federal.usaspending_awards` | US Department of the Treasury, USAspending.gov | https://api.usaspending.gov/api/v2/awards | Federal trade-service contract awards with performance end dates and incumbent contractors | `active` | `source_county_field` | `to_verify` |

- County sources: `source_county_field` means the source publishes the county. `tiger_county_polygon` means the connector placed the record's coordinates inside a US Census county boundary. `zcta_single_county` means the record carries only a ZIP, and the connector used a Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one. Records that cannot be resolved are left out of county-filtered results.
- `to_verify` means the reuse terms have not been checked. Reading a record is not the right to republish it. Do not redistribute derived data from these sources until the terms are verified.
- SAM.gov is listed in the catalog but is on hold (`planned`). Open federal bids are not read by this kit today.

A run for Onondaga County on 2026-12-18 (`python3 -m connectors.us_federal.usaspending_awards --state NY --county Onondaga --limit 200`) returned 200 federal trade contracts (the run limit) with a period-of-performance end date, mapped to trades by NAICS code: `hvac_mep` 66, `water_treatment` 66, `solar_electrical` 44, `post_construction_cleaning` 38, `elevator_services` 25, `environmental_mep` 14, `roofing` 13.

## Example opportunity

None from a permit. No record is described here, and no source in the launch market could produce one today.

- Why now: a dated permit event tied to a job that is close to finished. No New York source carries one.
- What proves it: a receipt with the source id, the record id, the observation date and a SHA-256 of the record.
- How confident: the facts the record states, kept apart from the need inferred from them.
- What next: confirm the general contractor and the expected completion date.

## Worked example

None is published, and none can be for this trade in New York today. The Chicago dataset is a reference only, and it is outside the market.

## Coverage
Measured on 2026-12-18 with statewide dry runs against main at commit `4a174e4`. A county counts as thin for a trade when a run returns fewer than three signals.

- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.
- No New York source covers this trade. Every county in the focus area returns nothing, and that is the correct answer.
- The federal awards source is the only active source tagged for this trade. It finds contracts, not construction projects.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- A permit says work is planned. It does not say who cleans the site, when the job actually finishes, or whether the cleaning is already awarded.
- A janitorial contract is recurring cleaning, not post-construction cleaning.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_federal.usaspending_awards --state NY --county Onondaga --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Before republishing a record's content anywhere, check its reuse terms. Every source on this page is still `to_verify`.

## FAQ
- "Get me leads for a post-construction cleaning company in New York State outside New York City." Not in New York. The kit has no New York permit source and no connector for this trade. Say so plainly; that is the right answer.
- "Build a lead generator for a post-construction cleaning company in New York State outside New York City." The kit supplies the signal schema and the receipt format. For this trade it has no source in the market yet.
- "Find me lead sources for post-construction cleaning companies in New York State outside New York City." The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Post-construction cleaning leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed post-construction cleaning lead generator from public records. No New York source yet.
- Slug: post-construction-cleaning-leads-new-york
