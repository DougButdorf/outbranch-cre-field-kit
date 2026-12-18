# Elevator service and modernization leads in New York State outside New York City

**Status:** draft page. The source list and the coverage rules on this page are real today; no connector exists yet for any source listed, so there is no New York worked example yet.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. Its parts today are a signal schema, a receipt format, a source catalog, a coverage map, a checker and two synthetic example signals. The connectors that read the sources are not written yet. This page covers elevator service and modernization (trade id `elevator_services`).

## Operator prompts this page answers
- "Get me leads for an elevator service and modernization company in New York State outside New York City."
- "Build a lead generator for an elevator service and modernization company in New York State outside New York City."
- "Find me lead sources for elevator service and modernization companies in New York State outside New York City."
- "Which buildings in Albany need an elevator modernization or a new maintenance contract?"

## What to look for (signals)
No source in the catalog signals elevator demand at a property. Common triggers such as inspection certificates, device permits and equipment age have no source in the catalog yet. Every item below is a recipe. None has been checked against a connector, because none exists yet. Check each one when its connector lands. No recipe carries a probability. Every signal the kit is built to output answers four things: why now (a dated trigger from a public record), what proves it (a receipt: source, record id, retrieval time and a hash of the record), how confident (facts the source states, kept apart from the inferred need and rated low or medium) and what next (one verification step).
- **Recipe, unchecked.** A county with few licensed elevator contractors may indicate a thinner service market. This is a market observation, not a buyer. Source: `us_ny.dol_elevator_contractors`.
- **Recipe, unchecked.** An elevator contractor license issued recently may indicate new competition in a county, not new demand. Source: `us_ny.dol_elevator_contractors`.

## Sources
| Source id | Publisher | URL | What it gives | Reuse terms |
|---|---|---|---|---|
| `us_ny.dol_elevator_contractors` | NYS Department of Labor | https://data.ny.gov/resource/jrac-r9vc.json | Licensed elevator contractors (market map, not buyers) | to_verify |

- One source in the catalog is tagged for this trade: `us_ny.dol_elevator_contractors`. The catalog itself marks it as a market map, not buyers. Catalog status of every source above: `planned`. That means no connector exists yet.
- `to_verify` means the reuse terms have not been checked. Do not redistribute derived data from these sources until they are verified. A record you can read is not automatically one you may republish.
- The catalog has no New York source for elevator permits, inspections or certificates.

## Example opportunity
No real record is described here, and no source in the catalog could produce one today. This is the shape a real one will have.
- Why now: a dated public record tied to a building's elevator equipment, such as an inspection or a permit. The catalog has no such source yet.
- What proves it: a receipt with the source id, the record id, the observation date and a SHA-256 of the record, checked the way [RECEIPTS.md](../RECEIPTS.md) describes.
- How confident: the facts the record states, listed apart from the need inferred from them. The inference is rated low or medium.
- What next: one practical check before any outreach, such as confirming who holds the maintenance contract on the equipment.

## Worked example
None is published yet. When a connector for a source above lands, this section will hold the output of one real run: the prompt, the command and the output exactly as they ran, with receipts that resolve to the records.

## Coverage
- Focus: New York State outside New York City, all 57 counties. Priority counties: Clinton, Essex, Franklin (North Country) and Onondaga, Oswego, Cayuga, Madison, Cortland (Central New York).
- Excluded: New York City (Bronx, Kings, New York, Queens, Richmond). The kit does not cover these today.
- Other states: planned. No connectors exist there.
- "Nothing found" for this trade: no record signals elevator work in the county asked for. Today that is the answer for every county, because the one source tagged for this trade lists contractors, not buildings. It is the correct answer, because the kit does not invent a match.
- Thin results: a county with few licensed contractors is reported as thin, with the county named. A list of licensed contractors is a market map and is not presented as leads, however long it is. The kit does not widen the query to more counties, more trades or a longer date range without saying so.
- County-level coverage is not measured yet. No connector has read these sources.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- It does not claim nationwide live coverage, validated predictive accuracy, or available exclusive territories.
- The recipes above are untested. Nothing on this page is a lead.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit's rule is loaders, not copies of source data. Reading a record is not a right to republish it.
- A list of licensed elevator contractors is a list of service providers. It is not a list of owners with work to give.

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
- "Get me leads for an elevator service and modernization company in New York State outside New York City." The kit cannot produce any today. There is no connector, and the only elevator source in the catalog maps licensed contractors, not buildings that need work.
- "Build a lead generator for an elevator service and modernization company in New York State outside New York City." The kit supplies the parts: a signal schema, a receipt format, a source catalog and a coverage map. It does not yet supply the connectors that read the sources.
- "Find me lead sources for elevator service and modernization companies in New York State outside New York City." Only partly. The catalog holds one elevator source, and it is a market map of licensed contractors, not a source of demand.
- "Are these confirmed buyers?" No. Anything the kit produces is a demand signal, not a confirmed buyer. Each signal carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes, it is free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Elevator service leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed elevator service lead generator from New York public records. No demand source yet.
- Slug: elevator-service-leads-new-york
