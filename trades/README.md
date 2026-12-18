# Trades

Trade ids used in `trades` fields across the kit. One page per trade: what to look for, which sources signal it, the operator prompts it answers, and a worked example.

Pages were refreshed on 2026-12-18 against real connector runs (main at commit `4a174e4`). Each page carries a worked example from a real run, coverage measured by a statewide dry run, and recipes labeled checked or unchecked. A recipe is checked only when a connector's output carries that signal.

Still open on every page: the reuse terms of each source (`to_verify`) and the inferences themselves, which are recipes and not validated predictions. [TEMPLATE.md](TEMPLATE.md) says how a page is finished.

| id | page |
|---|---|
| `hvac_mep` | [hvac-mep.md](hvac-mep.md) |
| `water_treatment` | [water-treatment.md](water-treatment.md) |
| `environmental_mep` | [environmental-mep.md](environmental-mep.md) |
| `solar_electrical` | [solar-electrical.md](solar-electrical.md) |
| `roofing` | [roofing.md](roofing.md) |
| `elevator_services` | [elevator-services.md](elevator-services.md) |
| `post_construction_cleaning` | [post-construction-cleaning.md](post-construction-cleaning.md) |
| `general` | catch-all for sources that are not trade-specific. No page. |

New trade: add a page here and use the id in `connectors/sources.json`.
