# Post-construction cleaning leads in New York State outside New York City

<!-- outbranch:status us_ny.abo_ida_projects us_ny.sla_liquor_pending us_ny.sla_liquor_active us_il.chicago_building_permits -->**Status:** draft page.
<!-- /outbranch:status -->

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers post-construction cleaning (trade id `post_construction_cleaning`).

## Operator prompts this page answers
- "Get me leads for a post-construction cleaning company in New York State outside New York City."
- "Build a lead generator for a post-construction cleaning company in New York State outside New York City."
- "Find me lead sources for post-construction cleaning companies in New York State outside New York City."
- "Which renovation projects in Central New York are wrapping up in the next two months?"

## What to look for (signals)
The catalog still has no New York building-permit source, so a permit cannot be the trigger. Two New York sources give an earlier signal instead: a construction or renovation project that an industrial development agency helped finance, and a premises that is applying for, or has just been issued, a liquor licence. The Chicago dataset stays a reference for how a permit-based recipe would work.

- **Checked recipe.** A project that an industrial development agency approved for financing, at a known address and with a total project amount, may need a final clean when its building work ends. The connector emits the approval date, the address and the amount. It does not say what work the project includes, or when any of it ends. Source: `us_ny.abo_ida_projects`.
- **Checked recipe.** A pending or a newly issued liquor licence can mean a bar, restaurant or store is opening or changing hands. An opening often follows a fit-out, and a fit-out ends with a clean. The connector emits the received or issue date, the licence type and the premises. It does not say that any work is planned. Source: `us_ny.sla_liquor_pending`, `us_ny.sla_liquor_active`.
- **Rule.** Permit age alone does not establish that construction is complete. A completion date, or the general contractor's schedule, is needed before a permit becomes a cleaning prospect. Source: `us_il.chicago_building_permits`.
- **Unchecked recipe.** An issued permit for renovation or new construction may indicate cleaning work once the job reaches completion. This cannot be checked until a New York permit source exists. Source: `us_il.chicago_building_permits`.
- **Rule.** The federal sources map no industry code to this trade. Janitorial contracts are filed under `general`, because janitorial work is not post-construction cleaning. Source: `us_federal.usaspending_awards`, `us_federal.sam_opportunities`.

<!-- outbranch:sources us_ny.abo_ida_projects us_ny.sla_liquor_pending us_ny.sla_liquor_active us_il.chicago_building_permits -->## Sources
<!-- /outbranch:sources -->

## Example opportunity

The worked example below returns one real signal. Read it through the kit's four questions:
- Why now: the connector restates that record's dated trigger in `why_now`.
- What proves it: the receipt, with a record URL that returns exactly that record and a hash of it.
- How confident: `observed` lists what the record states. `inferred` holds the connector's standing reasoning, with a confidence label and no probability.
- What next: the connector's standing verification step.

<!-- outbranch:example source=us_ny.abo_ida_projects county=Onondaga prompt="Which projects in Onondaga County, New York, might need a post-construction clean?" -->## Worked example from a real run
<!-- /outbranch:example -->

## Coverage
Measured with statewide dry runs. A county counts as thin for a trade when a run returns fewer than three signals.

<!-- outbranch:coverage us_ny.abo_ida_projects us_ny.sla_liquor_pending us_ny.sla_liquor_active -->## Coverage
<!-- /outbranch:coverage -->
- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.
- A thin county here is a fact about the source. It is not a missed lead.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- An IDA record names a financed project, not a construction schedule. A liquor licence names a licensee, not a fit-out. Neither says who cleans the site, when a job finishes, or whether the cleaning is already awarded.
- The IDA dataset lags up to a year, because IDAs report once a year.
- A janitorial contract is recurring cleaning, not post-construction cleaning.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.abo_ida_projects --county Onondaga --limit 20
python3 -m connectors.us_ny.sla_liquor_pending --county Onondaga --since 2026-11-01 --limit 20
python3 -m connectors.us_ny.sla_liquor_active --county Onondaga --since 2026-11-01 --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Check each signal's `receipt.redistribution` before you republish a record's content anywhere.

## FAQ
- "Get me leads for a post-construction cleaning company in New York State outside New York City." The kit returns IDA-financed projects and liquor licence records it can place in the county, each with a receipt. Confirm that building work is planned and when it ends before treating one as a cleaning job.
- "Build a lead generator for a post-construction cleaning company in New York State outside New York City." The kit supplies three New York connectors, the signal schema and the receipt format. Confirming the construction schedule is your step.
- "Find me lead sources for post-construction cleaning companies in New York State outside New York City." The table above is that list. Check the reuse terms of each source before you reuse what it returns.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Post-construction cleaning leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed post-construction cleaning lead generator from New York public records: IDA-financed projects and liquor licences. Coverage is stated on the page.
- Slug: post-construction-cleaning-leads-new-york
