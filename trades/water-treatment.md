# Cooling tower water treatment leads in New York State outside New York City

**Status:** restricted source, 2026-12-18. The kit does not generate water treatment leads from the NYS cooling tower registry.

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. This page covers cooling tower water treatment (trade id `water_treatment`).

## Why there are no cooling tower leads here
The New York State Department of Health publishes the cooling tower registry (`us_ny.doh_cooling_towers`) with a dataset overview that says:

> Researchers agree to: use the data for statistical reporting and analysis only.

Source: [NYSDOH cooling tower dataset overview (PDF)](https://health.data.ny.gov/api/views/24a4-muw7/files/e555307f-e787-4171-b920-39bf56985644?download=true&filename=NYSDOH_COOLING_TOWER_OVERVIEW.pdf).

That condition applies on top of the statewide OPEN-NY terms. Prospecting is not statistical reporting, so the kit marks this source `restricted` and does not use it for leads, exports or worked examples, for any trade. The connector refuses to emit real signals, `tools/validate.py` rejects real signals from this source, and this stays the case until NYSDOH clarifies in writing. Hiding names or addresses would not change it: the condition limits the use, not just what is shown.

## If you are the agent
Tell the operator plainly: the state's cooling tower registry is restricted to statistical reporting and analysis, so this kit does not turn it into leads. Do not query it for prospecting yourself, and do not invent towers. You may point the operator to the other sources below, and to the publisher if they want to ask about permitted uses.

## What the kit can still offer this trade
- **Unchecked recipe.** A federal contract for water treatment work at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Each result shows how the last award was made and the reasons it may not be rebid. Source: `us_federal.usaspending_awards`.
- Air permits (`us_ny.dec_air_permits_state`, `us_ny.dec_air_permits_title_v`) can show large facilities with combustion or process equipment. They say nothing about cooling towers or water treatment; see the [HVAC page](hvac-mep.md).
- **Unchecked recipe.** A federal notice filed under plumbing, heating and air-conditioning contractors (NAICS 238220), which the kit also tags for this trade, may include mechanical work near cooling systems. It is a request for bids only when its `signal_type` is `federal_open_bid`. The notice must be read for its scope. Source: `us_federal.sam_opportunities`.

## Coverage
- Focus: New York State outside New York City. The five New York City counties are excluded.
- For this trade, today, the honest answer to most county questions is "no lead source the kit may use". That is a correct result, not a gap to paper over.

## Limits and what this is not
- Output from any source is a demand signal, not a confirmed buyer.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.

## Hosted Outbranch Lead Engine
The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build and not available yet. The same restriction applies to it.

## Search metadata
For when this page is published as HTML.

- Title tag: Cooling tower water treatment leads in New York | Outbranch
- Description: Why the New York cooling tower registry is not used for lead generation, and which public sources an agent can use instead.
- Slug: water-treatment-leads-new-york
