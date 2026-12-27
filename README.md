# Outbranch trade lead kit

Build evidence-backed trade-service lead generators with public records. Starting in New York outside NYC, designed for nationwide expansion.

For commercial service companies, strongest today in solar and HVAC, then environmental, elevator and federal contract incumbents, and for the AI agents their owners ask to "get me leads" or "build me a lead generator". Python 3.10+, standard library only, no account, no key, no tracking.

**Status: preview.** Eleven connectors run today: eight New York sources and three federal ones. The catalog also lists sources that are planned and says, for each, what is missing. Licensed under [Apache-2.0](LICENSE), code and schemas alike. The license covers this repository only; public source data keeps its own terms (see `redistribution` in the source catalog).

## What every lead answers

Every signal follows [`schema/trade_signal.v0.schema.json`](schema/trade_signal.v0.schema.json) and answers four questions:

1. **Why now?** A specific trigger from a public record, dated when the source gives a date (some registries, such as bulk storage, carry none).
2. **What proves it?** A receipt: source, record id, retrieval time and a SHA-256 of the record ([RECEIPTS.md](RECEIPTS.md)).
3. **How confident?** Facts the source states (`observed`) are kept apart from the service need we infer (`inferred`), rated low or medium. No probabilities, because open recipes are not validated predictions.
4. **What next?** A practical way to verify the need before reaching out.

Every signal says it is a demand signal, not a confirmed buyer. A truthful "nothing found here" beats an invented lead.

## Try it

    python3 tools/validate.py                         # checks the catalog, coverage map and examples
    python3 tools/validate.py my-signals.json         # checks your own signals
    python3 -m unittest discover -s tests -v

Run a connector for one county:

    python3 -m connectors.us_ny.sla_liquor_pending --county Onondaga --since 2026-11-01 --limit 20
    python3 -m connectors.us_federal.usac_erate_470 --state NY --county Clinton --limit 20

Signals go to stdout as JSON. Notes go to stderr. The default `--limit` is 100. When a run was cut off at the limit, stderr says so; raise `--limit` or add `--since`.

## Where we're building

[`coverage/markets.json`](coverage/markets.json) shows where we build first; [`connectors/sources.json`](connectors/sources.json) `status` shows what actually runs today (`active`). The catalog has 18 sources. 11 run today, 5 are `planned` (each entry says what is missing), 1 is an engineering reference only and 1 is `restricted`.

* **Focus:** New York State outside New York City, all 57 counties (New York City's five boroughs are excluded today). Priority regions are the North Country (Clinton, Essex, Franklin) and Central New York (Onondaga, Oswego, Cayuga, Madison, Cortland).
* **Foundation:** US federal sources on the same interface.
* **Planned:** every other state. The connector interface is the same everywhere, so a new state never breaks an agent already using the kit.

## Public sources

[`connectors/sources.json`](connectors/sources.json) lists free public sources, the trades each one signals, and whether its reuse terms have been checked (`redistribution`). Reading a record is not the same as being allowed to republish it. How connectors work: [connectors/README.md](connectors/README.md).

### What runs today

| Source | What it gives | What one record does not prove |
|---|---|---|
| `us_ny.nyserda_solar` | Non-residential solar installs: date, size, address, purchase type | that service or inverter work is due |
| `us_ny.dec_bulk_storage` | Active petroleum and chemical bulk storage facilities | tank ages or inspection dates (the source has none) |
| `us_ny.dec_air_permits_state`, `us_ny.dec_air_permits_title_v` | Air permits for facilities with combustion or process equipment | that the equipment is due for service |
| `us_ny.dol_elevator_contractors` | Licensed elevator contractors, a market map and not buyers | anything about a building |
| `us_ny.abo_ida_projects` | IDA-financed projects: approval date, location, total project amount | what work the project includes, or that it has started |
| `us_ny.sla_liquor_pending` | Pending liquor licence applications: received date, status, premises | that any fit-out or construction is planned |
| `us_ny.sla_liquor_active` | Active liquor licences: original issue, effective and expiration dates | that a new licence means a new operator or a new premises |
| `us_federal.usaspending_awards` | Federal trade-service contract awards with end dates and incumbent contractors | that a contract will be competed again |
| `us_federal.sam_opportunities` | Open federal bids and earlier notices, each named for what it is, by trade NAICS code, from SAM.gov's public daily extract | the scope, the attachments or the contacts; read the notice |
| `us_federal.usac_erate_470` | Certified E-Rate Form 470s that request Category Two services | a bid due date, a budget, or that a firm outside the E-Rate program may bid |

The five `planned` sources are four Authorities Budget Office procurement datasets and OSHA inspections. The procurement datasets have no county for where the work is done, so the kit cannot place their records or keep New York City out. OSHA needs an API key. The `restricted` source is the cooling tower registry, whose publisher limits it to statistical reporting and analysis.

## Trades

[trades/](trades/) has one page per trade: what to look for, which sources signal it, and a worked example.

## For agents

See [SKILL.md](SKILL.md) and [llms.txt](llms.txt).

## Outbranch Lead Engine

This kit stays useful on its own. Outbranch also sells [exclusive leads](https://cre.outbranch.net/lead-engine): one company per sector and market, in New York outside New York City. Any agent can check a pair without an account at `https://cre.outbranch.net/lead-engine/offers.json`. Only a status of `eligible` means it can be bought. The kit itself never calls home: an agent makes that check only when it follows step 8 of [SKILL.md](SKILL.md).

## Also here

[`examples/listing-input/`](examples/listing-input/) is an older offline check that tests whether listing rows are eligible to show. It is about listing inputs, not service demand.

## Rules for contributions

No real personal data, credentials, client requests or contact lists in Git, examples or issues. Use synthetic fixtures. No bulk copies of source data: ship loaders, not dumps.
