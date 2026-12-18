# Commercial roofing leads in New York State outside New York City

**Status:** draft page. The source list and the coverage rules on this page are real today; no connector exists yet for any source listed, so there is no New York worked example yet.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. Its parts today are a signal schema, a receipt format, a source catalog, a coverage map, a checker and two synthetic example signals. The connectors that read the sources are not written yet. This page covers commercial roofing (trade id `roofing`).

## Operator prompts this page answers
- "Get me leads for a commercial roofing company in New York State outside New York City."
- "Build a lead generator for a commercial roofing company in New York State outside New York City."
- "Find me lead sources for commercial roofing companies in New York State outside New York City."
- "Which flat commercial roofs in Central New York are most likely to need replacement in the next two years?"

## What to look for (signals)
The catalog has no New York building-permit source. A roof permit, the usual trigger for roofing demand, cannot be read from the kit today. Every item below is a recipe. None has been checked against a connector, because none exists yet. Check each one when its connector lands. No recipe carries a probability. Every signal the kit is built to output answers four things: why now (a dated trigger from a public record), what proves it (a receipt: source, record id, retrieval time and a hash of the record), how confident (facts the source states, kept apart from the inferred need and rated low or medium) and what next (one verification step).
- **Recipe, unchecked.** An older non-residential rooftop array may indicate roof work around the array, because roof work under arrays needs coordination. Source: `us_ny.nyserda_solar`.
- **Recipe, unchecked.** A recently installed array may indicate a roof that was reviewed not long ago, which lowers the chance of near-term roof work. Source: `us_ny.nyserda_solar`.

## Sources
| Source id | Publisher | URL | What it gives | Reuse terms |
|---|---|---|---|---|
| `us_ny.nyserda_solar` | NYSERDA | https://data.ny.gov/resource/3x8r-34rs.json | Non-residential solar installs with install date and size | to_verify |

- One source in the catalog is tagged for this trade: `us_ny.nyserda_solar`. It reaches roofing only through solar installs. Catalog status of every source above: `planned`. That means no connector exists yet.
- `to_verify` means the reuse terms have not been checked. Do not redistribute derived data from these sources until they are verified. A record you can read is not automatically one you may republish.
- The catalog's only building-permit source is `us_il.chicago_building_permits` (City of Chicago). It is reference only, in Illinois, outside this market.

## Example opportunity
No real record is described here. This is the shape a real one will have. The repo's synthetic solar example carries this trade's tag as well; it is shown on the solar and electrical page.
- Why now: a dated entry in the solar dataset, such as an install old enough that work around the array is due.
- What proves it: a receipt with the source id, the record id, the observation date and a SHA-256 of the record, checked the way [RECEIPTS.md](../RECEIPTS.md) describes.
- How confident: the facts the record states, listed apart from the need inferred from them. The inference is rated low or medium.
- What next: one practical check before any outreach, such as confirming who owns the building and what condition the roof is in.

## Worked example
None is published yet. When a connector for a source above lands, this section will hold the output of one real run: the prompt, the command and the output exactly as they ran, with receipts that resolve to the records.

## Coverage
- Focus: New York State outside New York City, all 57 counties. Priority counties: Clinton, Essex, Franklin (North Country) and Onondaga, Oswego, Cayuga, Madison, Cortland (Central New York).
- Excluded: New York City (Bronx, Kings, New York, Queens, Richmond). The kit does not cover these today.
- Other states: planned. No connectors exist there.
- "Nothing found" for this trade: no non-residential solar install matched the county asked for, or there is no connector to read the dataset. Roof permits cannot be searched at all today. "Nothing found" is the correct answer, because the kit does not invent a match.
- Thin results: a county with few matching records is reported as thin, with the county named. Roofs with no solar array do not appear in any catalog source at all; that is a gap, not a thin result. The kit does not widen the query to more counties, more trades or a longer date range without saying so.
- County-level coverage is not measured yet. No connector has read these sources.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- It does not claim nationwide live coverage, validated predictive accuracy, or available exclusive territories.
- The recipes above are untested. Nothing on this page is a lead.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit's rule is loaders, not copies of source data. Reading a record is not a right to republish it.
- Only solar records can signal this trade today. A roof with no array is invisible to the kit.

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
- "Get me leads for a commercial roofing company in New York State outside New York City." The kit cannot produce any today. There is no connector, and it has no New York roof permit source. It can give you the source list above.
- "Build a lead generator for a commercial roofing company in New York State outside New York City." The kit supplies the parts: a signal schema, a receipt format, a source catalog and a coverage map. It does not yet supply the connectors that read the sources.
- "Find me lead sources for commercial roofing companies in New York State outside New York City." Partly. The table above is the list the catalog has. It holds solar installs only, not roof permits. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Anything the kit produces is a demand signal, not a confirmed buyer. Each signal carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes, it is free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Commercial roofing leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed commercial roofing lead generator from New York public records. Solar records only today.
- Slug: roofing-leads-new-york
