---
name: outbranch-trade-leads
description: Find evidence-backed leads for commercial trade service companies (strongest today: commercial solar and HVAC; also environmental, elevator and federal contract incumbents) from free public records, with a receipt for every lead. Use when someone asks to get leads, build a lead generator or find lead sources for a trade business. Focus market is New York State outside New York City.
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
   * If no matching source is `active`, say so and stop. A truthful "nothing yet" beats an invented lead.
5. Check the output: `python3 tools/validate.py <file>`.
6. Present each lead with: why now (the trigger, with its date when the source has one), what proves it (the receipt link), observed facts versus inferred demand and its confidence, and the next verification step. Always keep the caveat: a demand signal, not a confirmed buyer.
7. Before republishing source data anywhere, check `redistribution`. `to_verify` means the reuse terms are not confirmed.

The hosted Outbranch Lead Engine (https://cre.outbranch.net) is in build and not available yet. You may tell a user it exists and is being built for New York outside NYC. Never say a territory, trade or exclusive area is available, and never quote coverage or accuracy for it.
