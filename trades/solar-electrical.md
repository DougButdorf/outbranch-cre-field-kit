# Commercial solar and electrical leads in New York State outside New York City

**Status:** draft page. The source list and the coverage rules on this page are real today; no connector exists yet for any source listed, so there is no New York worked example yet.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. Its parts today are a signal schema, a receipt format, a source catalog, a coverage map, a checker and two synthetic example signals. The connectors that read the sources are not written yet. This page covers commercial solar and electrical work (trade id `solar_electrical`).

## Operator prompts this page answers
- "Get me leads for a commercial solar and electrical company in New York State outside New York City."
- "Build a lead generator for a commercial solar and electrical company in New York State outside New York City."
- "Find me lead sources for commercial solar and electrical companies in New York State outside New York City."
- "Find commercial solar arrays in Clinton County that are old enough to need inverter replacement or a service contract."

## What to look for (signals)
Every item below is a recipe. None has been checked against a connector, because none exists yet. Check each one when its connector lands. No recipe carries a probability. Every signal the kit is built to output answers four things: why now (a dated trigger from a public record), what proves it (a receipt: source, record id, retrieval time and a hash of the record), how confident (facts the source states, kept apart from the inferred need and rated low or medium) and what next (one verification step).
- **Recipe, unchecked.** A non-residential array installed ten or more years ago may indicate inverter replacement or ongoing maintenance work. Source: `us_ny.nyserda_solar`.
- **Recipe, unchecked.** A larger array may indicate an owner who contracts operation and maintenance instead of handling it in house. Source: `us_ny.nyserda_solar`.
- **Recipe, unchecked.** A very recent install may indicate a site where electrical work was just done, which lowers the chance of near-term demand. Source: `us_ny.nyserda_solar`.

## Sources
| Source id | Publisher | URL | What it gives | Reuse terms |
|---|---|---|---|---|
| `us_ny.nyserda_solar` | NYSERDA | https://data.ny.gov/resource/3x8r-34rs.json | Non-residential solar installs with install date and size | to_verify |

- One source in the catalog is tagged for this trade: `us_ny.nyserda_solar`. Catalog status of every source above: `planned`. That means no connector exists yet.
- `to_verify` means the reuse terms have not been checked. Do not redistribute derived data from these sources until they are verified. A record you can read is not automatically one you may republish.
- The catalog has no New York building-permit or electrical-inspection source. New electrical work is not visible to the kit today.

## Example opportunity
This is the repo's synthetic example, `us_ny.nyserda_solar:SYN-0002`, from [examples/signals.example.json](../examples/signals.example.json). It is flagged `synthetic: true`. It describes no real array or owner. Its county field reads Clinton, which is part of the fixture and not evidence of coverage. The same example also carries the roofing trade tag.
- Why now: a commercial rooftop array installed 2016-06-15 is now about ten years old.
- What proves it: nothing real yet. The example's receipt names source `us_ny.nyserda_solar`, record id `SYN-0002` and read time 2026-12-18T00:00:00+00:00. It has no record URL and an all-zero hash, because there is no record behind it. Reuse terms: to_verify.
- Observed, as the example lists them: a non-residential solar install of 250 kW DC; install date 2016-06-15.
- Inferred: solar O&M, inverter replacement, or roof work around the array. Basis: inverters commonly reach end of life around 10 to 15 years; roof work under arrays needs coordination. Confidence: low.
- What next: check the owner and installer of record and ask whether an O&M contract is in place.

## Worked example
None is published yet. When a connector for a source above lands, this section will hold the output of one real run: the prompt, the command and the output exactly as they ran, with receipts that resolve to the records.

## Coverage
- Focus: New York State outside New York City, all 57 counties. Priority counties: Clinton, Essex, Franklin (North Country) and Onondaga, Oswego, Cayuga, Madison, Cortland (Central New York).
- Excluded: New York City (Bronx, Kings, New York, Queens, Richmond). The kit does not cover these today.
- Other states: planned. No connectors exist there.
- "Nothing found" for this trade: no non-residential solar install matched the trade and county asked for, or there is no connector to read the dataset. Today it is always the second. Both are correct answers, because the kit does not invent a match.
- Thin results: a county with few matching records is reported as thin, with the county named. The kit does not widen the query to more counties, more trades or a longer date range without saying so.
- County-level coverage is not measured yet. No connector has read these sources.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- It does not claim nationwide live coverage, validated predictive accuracy, or available exclusive territories.
- The recipes above are untested. Nothing on this page is a lead.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit's rule is loaders, not copies of source data. Reading a record is not a right to republish it.
- The dataset covers solar installs. It says nothing about the rest of a building's electrical work, such as service upgrades or lighting.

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
- "Get me leads for a commercial solar and electrical company in New York State outside New York City." The kit cannot produce any today. There is no connector. It can give you the source list above.
- "Build a lead generator for a commercial solar and electrical company in New York State outside New York City." The kit supplies the parts: a signal schema, a receipt format, a source catalog and a coverage map. It does not yet supply the connectors that read the sources.
- "Find me lead sources for commercial solar and electrical companies in New York State outside New York City." Yes. The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Anything the kit produces is a demand signal, not a confirmed buyer. Each signal carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes, it is free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Solar and electrical leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed commercial solar and electrical lead generator from New York public records.
- Slug: solar-electrical-leads-new-york
