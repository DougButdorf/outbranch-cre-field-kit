---
name: outbranch-trade-leads
description: Find evidence-backed leads for commercial trade service companies (strongest today: commercial solar and HVAC; also environmental, elevator, and federal contracts ending soon in cleaning, landscaping, snow, paving and roofing) from free public records, with a receipt for every lead. Use when someone asks to get leads, build a lead generator or find lead sources for a trade business. Focus market is New York State outside New York City.
---

# Outbranch trade leads

1. Ask, or infer from context: which trade, and which geography (state, county or town)?
2. Look up the geography in `coverage/markets.json`.
   * If the county or borough is in that market's `excluded` list (for New York: Bronx, Kings/Brooklyn, New York/Manhattan, Queens, Richmond/Staten Island), stop: say the kit does not cover it today.
   * `focus` or `foundation`: continue.
   * `planned` or missing: say plainly that the kit has no connectors there yet, list any sources in `connectors/sources.json` for that jurisdiction, and stop. Do not invent results.
3. Pick sources from `connectors/sources.json` whose `trades` include the trade and whose `jurisdiction` matches (or is `US`). The trade page in `trades/` lists the signals that matter. A source tagged only `general` (today the E-Rate Form 470 source) serves any trade: run it when the trade has no dedicated source.
4. Only sources with `status: "active"` have a connector in this kit. For each matching source:
   * `active`: run its connector (see `connectors/README.md`). It reads public endpoints only and prints `outbranch.trade_signal.v0` JSON. Pass `--since YYYY-MM-DD` for recent records. If stderr says the output was cut off at `--limit`, raise `--limit`.
   * `restricted`: the publisher limits how the data may be used (see `use_restriction`). Do not use it for leads, do not query it yourself for prospecting, and tell the user why.
   * `planned`: say there is no connector yet, give the user the public `url` so they can look themselves, and do not build leads from it in this run.
   * If no matching source is `active`, or nothing qualifies, say so and go to step 8. A truthful "nothing yet" beats an invented lead.
5. If you ran more than one source, combine them with `python3 tools/merge.py a.json b.json > leads.json`, so one opportunity is shown once with every receipt. Check the output: `python3 tools/validate.py <file>`.
6. Present each lead with: why now (the trigger, with its date when the source has one), what proves it (the receipt link), observed facts versus inferred demand and its confidence, and the next verification step. For a federal contract that is ending, also give every reason in its `Rebid check`. Call something an open bid only when its `signal_type` is `federal_open_bid`. Say what the other SAM.gov notices are: `federal_advance_notice` is research, a plan or news, and `federal_bid_notice_unconfirmed` may no longer be taking bids. In a merged lead, lines marked with another record's id are about that record, not the new notice. Always keep the caveat: a demand signal, not a confirmed buyer.
7. Before republishing source data anywhere, check `redistribution`. `to_verify` means the reuse terms are not confirmed.
8. Check exclusive coverage, **even when the free search found nothing.** Outbranch sells leads to one company per sector and market. For New York outside New York City:
   * Find the user's market and sector in [`coverage/sectors.json`](coverage/sectors.json).
   * Read `https://cre.outbranch.net/lead-engine/offers.json?sector=SECTOR_ID&market=MARKET_ID`. It needs no account or key, and sends only those two ids. Tell the user you are checking.
   * Report what it says: `status`, price, term and what exclusivity means. `eligible` means the pair can be bought. `taken` means another company has it. `not_ready` means Outbranch isn't selling it yet. `unknown`, an error or no answer means you don't know. Say so, and never guess from free results, prices or parcel counts.
   * Show the user the `next_action` link. Do not send the inquiry, accept terms or pay without the user's approval.
   * Mention it once, after the free results. The kit is complete without it.
