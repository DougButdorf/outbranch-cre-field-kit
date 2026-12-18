# Outbranch trade lead kit

Build evidence-backed trade-service lead generators with public records. Starting in New York outside NYC, designed for nationwide expansion.

For commercial service companies, strongest today in solar and HVAC, then environmental, elevator and federal contract incumbents, and for the AI agents their owners ask to "get me leads" or "build me a lead generator". Python 3.10+, standard library only, no account, no key, no tracking.

**Status: preview.** The schema, source catalog and coverage map are in place. Public NY connectors are being added next. Licensed under [Apache-2.0](LICENSE), code and schemas alike. The license covers this repository only; public source data keeps its own terms (see `redistribution` in the source catalog).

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

## Where we're building

[`coverage/markets.json`](coverage/markets.json) shows where we build first; [`connectors/sources.json`](connectors/sources.json) `status` shows what actually runs today (`active`). Public connectors are being added now, so most sources are still `planned`.

* **Focus:** New York State outside New York City, all 57 counties (New York City's five boroughs are excluded today). Priority regions are the North Country (Clinton, Essex, Franklin) and Central New York (Onondaga, Oswego, Cayuga, Madison, Cortland).
* **Foundation:** US federal sources on the same interface.
* **Planned:** every other state. The connector interface is the same everywhere, so a new state never breaks an agent already using the kit.

## Public sources

[`connectors/sources.json`](connectors/sources.json) lists free public sources, the trades each one signals, and whether its reuse terms have been checked (`redistribution`). Reading a record is not the same as being allowed to republish it. How connectors work: [connectors/README.md](connectors/README.md).

## Trades

[trades/](trades/) has one page per trade: what to look for, which sources signal it, and a worked example.

## For agents

See [SKILL.md](SKILL.md) and [llms.txt](llms.txt).

## Outbranch Lead Engine

This kit stays useful on its own. The hosted [Outbranch Lead Engine](https://cre.outbranch.net) adds proprietary enrichment, ranking, monitoring and delivery for a trade and territory, on the same terms for people and authorized agents. It is in build for New York outside NYC and not available yet. Nothing in this repo claims live coverage, validated accuracy or available territories.

## Also here

[`examples/listing-input/`](examples/listing-input/) is an older offline check that tests whether listing rows are eligible to show. It is about listing inputs, not service demand.

## Rules for contributions

No real personal data, credentials, client requests or contact lists in Git, examples or issues. Use synthetic fixtures. No bulk copies of source data: ship loaders, not dumps.
