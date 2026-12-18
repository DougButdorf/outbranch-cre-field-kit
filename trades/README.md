# Trades

Trade ids used in `trades` fields across the kit. One page per trade: what to look for, which sources signal it, the operator prompts it answers, and a worked example.

Each page is a draft. It states what is real today (the source list and the coverage rules) and what is not (no connector yet, so no worked example). [TEMPLATE.md](TEMPLATE.md) says how a page is finished.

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
