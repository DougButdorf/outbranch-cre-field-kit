# Snow and paving leads in New York State outside New York City

The Outbranch trade lead kit is free and open (Apache-2.0), with no account, key or tracking. This page covers snow removal and paving (trade id `snow_paving`).

## Operator prompts this page answers
- "Get me leads for a snow removal and paving company in New York State outside New York City."
- "Which snow removal and paving contracts near me are about to end?"

## What to look for (signals)
- **Contract ending soon.** A federal snow removal and paving contract that ends within a year may be rebid, or its holder may need a subcontractor. Many are not: each result shows how the last award was made, any unused option time, and what the record leaves out. Source: `us_federal.usaspending_awards`.
- **Federal notice.** `federal_open_bid` means the agency is asking for bids and the deadline has not passed. `federal_advance_notice` is market research, a plan or news, earlier than a bid. `federal_bid_notice_unconfirmed` asks for bids but does not confirm there is still time. Source: `us_federal.sam_opportunities`.

Read every title. These codes also hold grounds care, highway work and unrelated building services, so some results will not be snow or paving work.

## How to use it today

```bash
python3 -m connectors.us_federal.usaspending_awards --state NY --trade snow_paving --ends-by YYYY-MM-DD --limit 20 > awards.json
python3 -m connectors.us_federal.sam_opportunities --state NY --trade snow_paving --limit 20 > bids.json
python3 tools/merge.py awards.json bids.json > leads.json
python3 tools/validate.py leads.json
```

Set `--ends-by` to a date about a year away. Add `--county Onondaga` for one county.

## Coverage
Thin. Federal sites only: military bases, veterans' hospitals and cemeteries, post offices and similar. The kit has no source for private buildings, towns, schools or state agencies in this trade. Many counties will return nothing, and that is a correct answer.

## Limits
- An ending contract is not an open bid. Agencies renew, extend and bundle work. Ask the contracting office whether snow or paving is in the scope, and when it will be rebid.
- Industry codes are chosen by the agency and can be wrong (NAICS 561730, 561790 and 237310). Read the title and description.
- Every signal is a demand signal, not a confirmed buyer.

## Exclusive coverage
Outbranch also sells exclusive coverage: one company per sector and market. Check it even when this page's sources return nothing: `https://cre.outbranch.net/lead-engine/offers.json?sector=snow_paving` gives the status, price and terms for each New York market. Only `eligible` means it can be bought. See step 8 of [SKILL.md](../SKILL.md).
