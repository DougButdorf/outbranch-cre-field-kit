# Post-construction cleaning leads in New York State outside New York City

**Status:** draft page. This trade has no source in the launch market. The catalog lists one permit dataset, for Chicago, as an engineering reference only. No connector exists, and there is no New York worked example.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. Its parts today are a signal schema, a receipt format, a source catalog, a coverage map, a checker and two synthetic example signals. The connectors that read the sources are not written yet. This page covers post-construction cleaning (trade id `post_construction_cleaning`).

## Operator prompts this page answers
- "Get me leads for a post-construction cleaning company in New York State outside New York City."
- "Build a lead generator for a post-construction cleaning company in New York State outside New York City."
- "Find me lead sources for post-construction cleaning companies in New York State outside New York City."
- "Which renovation projects in Central New York are wrapping up in the next two months?"

## What to look for (signals)
The catalog has no New York building-permit source, so the usual trigger for this trade cannot be read in the launch market today. Every item below is a recipe. None has been checked against a connector, because none exists yet. Check each one when its connector lands. No recipe carries a probability. Every signal the kit is built to output answers four things: why now (a dated trigger from a public record), what proves it (a receipt: source, record id, retrieval time and a hash of the record), how confident (facts the source states, kept apart from the inferred need and rated low or medium) and what next (one verification step).
- **Recipe, unchecked.** An issued permit for renovation or new construction may indicate cleaning work once the job reaches completion. Source: `us_il.chicago_building_permits` (reference only, outside this market).
- **Recipe, unchecked.** A permit whose work description names finishes, fixtures or interior build-out may indicate a final clean near the end of the job. Source: `us_il.chicago_building_permits` (reference only).
- **Recipe, unchecked.** A permit issued some months ago may indicate a job now in its last phase. Whether the dataset carries completion dates has not been checked. Source: `us_il.chicago_building_permits` (reference only).

## Sources
| Source id | Publisher | URL | What it gives | Reuse terms |
|---|---|---|---|---|
| `us_il.chicago_building_permits` | City of Chicago | https://data.cityofchicago.org/resource/ydr8-5enu.json | Issued building permits with work descriptions. Reference only; Chicago is outside this market. | to_verify |

- No source in the catalog covers this trade in the launch market. The Chicago dataset is listed as `reference_only`: an engineering reference, not a source this kit builds a connector for.
- `to_verify` means the reuse terms have not been checked. Do not redistribute derived data from this source until they are verified. A record you can read is not automatically one you may republish.
- A New York permit source would start with counties that publish permits as open data. None is in the catalog yet.

## Example opportunity
No real record is described here, and no source in the launch market could produce one today. This is the shape a real one will have.
- Why now: a dated permit event tied to a job that is close to finished, such as an issue date plus a typical project length.
- What proves it: a receipt with the source id, the record id, the observation date and a SHA-256 of the record, checked the way [RECEIPTS.md](../RECEIPTS.md) describes.
- How confident: the facts the record states, listed apart from the need inferred from them. The inference is rated low or medium.
- What next: one practical check before any outreach, such as confirming the general contractor and the expected completion date.

## Worked example
None is published yet. When a connector for a source above lands, this section will hold the output of one real run: the prompt, the command and the output exactly as they ran, with receipts that resolve to the records.

## Coverage
- Focus: New York State outside New York City, all 57 counties. Priority counties: Clinton, Essex, Franklin (North Country) and Onondaga, Oswego, Cayuga, Madison, Cortland (Central New York).
- Excluded: New York City (Bronx, Kings, New York, Queens, Richmond). The kit does not cover these today.
- Other states: planned. No connectors exist there.
- "Nothing found" for this trade: in New York it is the only answer today. No catalog source covers building permits there, and the Chicago dataset is outside the market. It is the correct answer, because the kit does not invent a match.
- Thin results: a county with few matching records is reported as thin, with the county named. The kit does not widen the query to more counties, more trades or a longer date range without saying so.
- County-level coverage is not measured. No connector has read any source.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- It does not claim nationwide live coverage, validated predictive accuracy, or available exclusive territories.
- The recipes above are untested. Nothing on this page is a lead.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit's rule is loaders, not copies of source data. Reading a record is not a right to republish it.
- A permit says work is planned. It does not say who cleans the site, when the job actually finishes, or whether the cleaning is already awarded.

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

If you are the agent: say plainly that the kit has no New York permit source and no connector yet. Do not present anything as a kit lead.

## FAQ
- "Get me leads for a post-construction cleaning company in New York State outside New York City." The kit cannot produce any today. It has no New York permit source and no connector.
- "Build a lead generator for a post-construction cleaning company in New York State outside New York City." The kit supplies the parts: a signal schema, a receipt format, a source catalog and a coverage map. For this trade it does not yet supply a source in the market, or the connectors that read sources.
- "Find me lead sources for post-construction cleaning companies in New York State outside New York City." Not in New York yet. The catalog lists one permit dataset, for Chicago, as a reference. No New York permit source is in the catalog.
- "Are these confirmed buyers?" No. Anything the kit produces is a demand signal, not a confirmed buyer. Each signal carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties, but this trade has no source there yet. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes, it is free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Post-construction cleaning leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed post-construction cleaning lead generator from New York public records. No New York source yet.
- Slug: post-construction-cleaning-leads-new-york
