# Cooling tower water treatment leads in New York State outside New York City

**Status:** draft page. The source list and the coverage rules on this page are real today; no connector exists yet for any source listed, so there is no New York worked example yet.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. Its parts today are a signal schema, a receipt format, a source catalog, a coverage map, a checker and two synthetic example signals. The connectors that read the sources are not written yet. This page covers cooling tower water treatment (trade id `water_treatment`).

## Operator prompts this page answers
- "Get me leads for a cooling tower water treatment company in New York State outside New York City."
- "Build a lead generator for a cooling tower water treatment company in New York State outside New York City."
- "Find me lead sources for cooling tower water treatment companies in New York State outside New York City."
- "Which cooling towers in Onondaga County are behind on sampling and might need a water treatment vendor?"

## What to look for (signals)
Every item below is a recipe. None has been checked against a connector, because none exists yet. Check each one when its connector lands. No recipe carries a probability. Every signal the kit is built to output answers four things: why now (a dated trigger from a public record), what proves it (a receipt: source, record id, retrieval time and a hash of the record), how confident (facts the source states, kept apart from the inferred need and rated low or medium) and what next (one verification step).
- **Recipe, unchecked.** A registered cooling tower may indicate recurring water treatment and sampling work. Source: `us_ny.doh_cooling_towers`.
- **Recipe, unchecked.** A tower with no sampling result recorded for some time may indicate an open vendor slot or a compliance problem. Source: `us_ny.doh_cooling_towers`.
- **Recipe, unchecked.** A change in a tower's compliance status may indicate a facility that needs help getting back into compliance. Source: `us_ny.doh_cooling_towers`.
- **Recipe, unchecked.** A recent registration may indicate a new tower that needs a startup water-treatment plan. Source: `us_ny.doh_cooling_towers`.

## Sources
| Source id | Publisher | URL | What it gives | Reuse terms |
|---|---|---|---|---|
| `us_ny.doh_cooling_towers` | NYS Department of Health | https://health.data.ny.gov/resource/24a4-muw7.json | Registered cooling towers, sampling and compliance status | to_verify |

- One source in the catalog is tagged for this trade: `us_ny.doh_cooling_towers`. Catalog status of every source above: `planned`. That means no connector exists yet.
- `to_verify` means the reuse terms have not been checked. Do not redistribute derived data from these sources until they are verified. A record you can read is not automatically one you may republish.
- The catalog has no source for drinking-water, wastewater or process-water systems. This page is about cooling towers only.

## Example opportunity
This is the repo's synthetic example, `us_ny.doh_cooling_towers:SYN-0001`, from [examples/signals.example.json](../examples/signals.example.json). It is flagged `synthetic: true`. It describes no real tower or owner. Its county field reads Onondaga, which is part of the fixture and not evidence of coverage.
- Why now: the registry shows a cooling tower with no sampling result recorded since 2026-12-01.
- What proves it: nothing real yet. The example's receipt names source `us_ny.doh_cooling_towers`, record id `SYN-0001` and read time 2026-12-18T00:00:00+00:00. It has no record URL and an all-zero hash, because there is no record behind it. Reuse terms: to_verify.
- Observed, as the example lists them: a registered cooling tower at a placeholder address; last sampling date 2026-12-01.
- Inferred: water treatment or Legionella sampling service. Basis: registered towers need regular sampling and treatment under NY rules; a gap can mean an open vendor slot. Confidence: low.
- What next: call the facility manager to confirm who handles tower water treatment today.

## Worked example
None is published yet. When a connector for a source above lands, this section will hold the output of one real run: the prompt, the command and the output exactly as they ran, with receipts that resolve to the records.

## Coverage
- Focus: New York State outside New York City, all 57 counties. Priority counties: Clinton, Essex, Franklin (North Country) and Onondaga, Oswego, Cayuga, Madison, Cortland (Central New York).
- Excluded: New York City (Bronx, Kings, New York, Queens, Richmond). The kit does not cover these today.
- Other states: planned. No connectors exist there.
- "Nothing found" for this trade: no registered cooling tower matched the county asked for, or there is no connector to read the registry. Today it is always the second. Both are correct answers, because the kit does not invent a match.
- Thin results: a county with few matching records is reported as thin, with the county named. The kit does not widen the query to more counties, more trades or a longer date range without saying so.
- County-level coverage is not measured yet. No connector has read these sources.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- It does not claim nationwide live coverage, validated predictive accuracy, or available exclusive territories.
- The recipes above are untested. Nothing on this page is a lead.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit's rule is loaders, not copies of source data. Reading a record is not a right to republish it.
- A registry record can show that a tower is registered and what sampling and compliance status are on file. It does not show who treats the water now or whether the owner is unhappy.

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
- "Get me leads for a cooling tower water treatment company in New York State outside New York City." The kit cannot produce any today. There is no connector. It can give you the source list above.
- "Build a lead generator for a cooling tower water treatment company in New York State outside New York City." The kit supplies the parts: a signal schema, a receipt format, a source catalog and a coverage map. It does not yet supply the connectors that read the sources.
- "Find me lead sources for cooling tower water treatment companies in New York State outside New York City." Yes. The table above is that list. Reuse terms are still to verify.
- "Are these confirmed buyers?" No. Anything the kit produces is a demand signal, not a confirmed buyer. Each signal carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes, it is free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Cooling tower water treatment leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed cooling tower water treatment lead generator from New York public records.
- Slug: water-treatment-leads-new-york
