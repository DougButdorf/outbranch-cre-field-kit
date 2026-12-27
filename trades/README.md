# Trades

Trade ids used in `trades` fields across the kit. One page per trade: what to look for, which sources signal it, the operator prompts it answers, and a worked example.

Pages were refreshed on 2026-12-23 against real connector runs. Each page with a usable source carries a worked example from a real run, coverage measured by a statewide dry run, and recipes labeled checked or unchecked. The water treatment page is maintained by hand, because its only state source is restricted. A recipe is checked only when a connector's output carries that signal.

Reuse terms: the eight New York sources are recorded as `verified` in the catalog under the statewide OPEN-NY terms, the three federal sources are `verified` under their publishers' terms, and the cooling tower registry is `restricted` to statistical reporting and analysis. The inferences themselves remain recipes, not validated predictions. [TEMPLATE.md](TEMPLATE.md) says how a page is finished. The blocks between `<!-- outbranch:... -->` markers in each page are filled by `python3 tools/gen_trade_pages.py`.

| id | page |
|---|---|
| `hvac_mep` | [hvac-mep.md](hvac-mep.md) |
| `water_treatment` | [water-treatment.md](water-treatment.md) |
| `environmental_mep` | [environmental-mep.md](environmental-mep.md) |
| `solar_electrical` | [solar-electrical.md](solar-electrical.md) |
| `roofing` | [roofing.md](roofing.md) |
| `elevator_services` | [elevator-services.md](elevator-services.md) |
| `post_construction_cleaning` | [post-construction-cleaning.md](post-construction-cleaning.md) |
| `commercial_cleaning` | [commercial-cleaning.md](commercial-cleaning.md) |
| `snow_paving` | [snow-paving.md](snow-paving.md) |
| `landscaping` | [landscaping.md](landscaping.md) |
| `general` | catch-all for sources that are not trade-specific. No page. |

New trade: add a page here and use the id in `connectors/sources.json`.
