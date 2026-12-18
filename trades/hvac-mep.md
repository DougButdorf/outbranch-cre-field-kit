# Commercial HVAC and mechanical leads in New York State outside New York City

**Status:** draft page. The source list and the coverage rules on this page are real today; no connector exists yet for any source listed, so there is no New York worked example yet.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. Its parts today are a signal schema, a receipt format, a source catalog, a coverage map, a checker and two synthetic example signals. The connectors that read the sources are not written yet. This page covers commercial HVAC and mechanical work (trade id `hvac_mep`).

## Operator prompts this page answers
- "Get me leads for a commercial HVAC and mechanical company in New York State outside New York City."
- "Build a lead generator for a commercial HVAC and mechanical company in New York State outside New York City."
- "Find me lead sources for commercial HVAC and mechanical companies in New York State outside New York City."
- "I run a mechanical contracting shop in Syracuse. Which buildings within an hour of us might need boiler or chiller work this quarter?"

## What to look for (signals)
Every item below is a recipe. None has been checked against a connector, because none exists yet. Check each one when its connector lands. No recipe carries a probability. Every signal the kit is built to output answers four things: why now (a dated trigger from a public record), what proves it (a receipt: source, record id, retrieval time and a hash of the record), how confident (facts the source states, kept apart from the inferred need and rated low or medium) and what next (one verification step).
- **Recipe, unchecked.** A state facility air permit for a boiler or generator may indicate combustion equipment on site that needs mechanical service. Source: `us_ny.dec_air_permits_state`.
- **Recipe, unchecked.** A Title V air permit for large combustion equipment may indicate a plant whose boilers or generators are serviced on contract. Source: `us_ny.dec_air_permits_title_v`.
- **Recipe, unchecked.** A registered cooling tower may indicate mechanical work on the tower (fans, motors, fill, controls) alongside water treatment. Source: `us_ny.doh_cooling_towers`.
- **Recipe, unchecked.** A cooling tower whose sampling or compliance status is poor may indicate equipment or controls that need fixing. Source: `us_ny.doh_cooling_towers`.

## Sources
| Source id | Publisher | URL | What it gives | Reuse terms |
|---|---|---|---|---|
| `us_ny.doh_cooling_towers` | NYS Department of Health | https://health.data.ny.gov/resource/24a4-muw7.json | Registered cooling towers, sampling and compliance status | to_verify |
| `us_ny.dec_air_permits_state` | NYS Department of Environmental Conservation | https://data.ny.gov/resource/2wgt-bc53.json | State facility air permits (boilers, generators) | to_verify |
| `us_ny.dec_air_permits_title_v` | NYS Department of Environmental Conservation | https://data.ny.gov/resource/4n3a-en4b.json | Title V air permits (large combustion equipment) | to_verify |

- Catalog status of every source above: `planned`. That means no connector exists yet.
- `to_verify` means the reuse terms have not been checked. Do not redistribute derived data from these sources until they are verified. A record you can read is not automatically one you may republish.
- The catalog's only building-permit source is `us_il.chicago_building_permits` (City of Chicago). It is reference only, in Illinois, outside this market. New York renovation and new-construction triggers are not available from the kit today.

## Example opportunity
No real record is described here. This is the shape a real one will have. The repo's synthetic cooling tower example carries this trade's tag as well; it is shown on the water treatment page.
- Why now: a dated change in one of the records above, such as a new permit entry or a change in a tower's status.
- What proves it: a receipt with the source id, the record id, the observation date and a SHA-256 of the record, checked the way [RECEIPTS.md](../RECEIPTS.md) describes.
- How confident: the facts the record states, listed apart from the need inferred from them. The inference is rated low or medium.
- What next: one practical check before any outreach, such as confirming who services the equipment today.

## Worked example
None is published yet. When a connector for a source above lands, this section will hold the output of one real run: the prompt, the command and the output exactly as they ran, with receipts that resolve to the records.

## Coverage
- Focus: New York State outside New York City, all 57 counties. Priority counties: Clinton, Essex, Franklin (North Country) and Onondaga, Oswego, Cayuga, Madison, Cortland (Central New York).
- Excluded: New York City (Bronx, Kings, New York, Queens, Richmond). The kit does not cover these today.
- Other states: planned. No connectors exist there.
- "Nothing found" for this trade: no air permit or cooling tower record matched the trade and county asked for, or there is no connector to read that source. Today it is always the second. Both are correct answers, because the kit does not invent a match.
- Thin results: a county with few matching records is reported as thin, with the county named. The kit does not widen the query to more counties, more trades or a longer date range without saying so.
- County-level coverage is not measured yet. No connector has read these sources.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- It does not claim nationwide live coverage, validated predictive accuracy, or available exclusive territories.
- The recipes above are untested. Nothing on this page is a lead.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit's rule is loaders, not copies of source data. Reading a record is not a right to republish it.
- One cooling tower record can carry both the HVAC and the water treatment trade. It does not say which kind of contractor the owner needs.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build for the New York focus regions. It is not available yet and is not offered on this page.

## How to use the kit today
These commands exist today. Run them from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only.

```bash
python3 tools/validate.py                    # checks the source catalog, the coverage map and the example signals
python3 tools/validate.py my-signals.json    # checks a signals file you pass in
python3 -m unittest discover -s tests -v     # runs the kit's tests
```

No lead-finding command exists yet. No connector ships in the kit, so nothing in it reads a source or produces a lead. The checker confirms that a signals file follows the kit's rules. It does not find any.

If you are the agent: give the operator the source URLs above and say plainly that the kit has no connector yet. Do not present anything drawn from these sources as a kit lead.

## FAQ
- "Get me leads for a commercial HVAC and mechanical company in New York State outside New York City." The kit cannot produce any today. There is no connector. It can give you the source list above.
- "Build a lead generator for a commercial HVAC and mechanical company in New York State outside New York City." The kit supplies the parts: a signal schema, a receipt format, a source catalog and a coverage map. It does not yet supply the connectors that read the sources.
- "Find me lead sources for commercial HVAC and mechanical companies in New York State outside New York City." Yes. The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Anything the kit produces is a demand signal, not a confirmed buyer. Each signal carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes, it is free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: HVAC and mechanical leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed commercial HVAC and mechanical lead generator from New York public records.
- Slug: hvac-mechanical-leads-new-york
