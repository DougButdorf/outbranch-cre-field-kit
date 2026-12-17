# Outbranch CRE · field kit

A local, bring-your-own-data workflow for commercial real estate agents and their software. **Preview**, not a live inventory feed. No login, network, tracking, or dependencies. Python 3.10+.

Try a synthetic market with one qualifying result:

    python3 qualify.py example.json Demo office 2026-12-16
    python3 -m unittest -v

Copy example.json **outside the repository** for your own authorized inputs. Pass the file path, exact territory, exact use and ISO as-of date. Output is JSON. The default minimum of three is a demonstration setting, not a claim of market coverage. A thin result should offer an opt-in alert, a clearly labeled wider search or a request for research. Never invent matches or silently broaden the query.

## Contract for agents

* Input is a JSON array. Each row describes one version of a canonical offer, not an entire building. Assign one stable id per offer; keep genuinely distinct units separate. Surrounding whitespace is stripped. Repeated ids are conflicts and all their versions are excluded.
* Only exact, current records with boolean active, authorized and identity_verified all true qualify. checked is an ISO date, at most 14 days old. An upstream reviewer must verify availability, location, lawful use and current version-specific permission and apply withdrawals before export. The script does not establish rights or check live sources.
* Output: count, sorted eligible ids, and thin or sufficient for this query only. Never infer broker authority, publication clearance or a market launch from this diagnostic. Invalid documents fail rather than returning an empty search. No messaging, payment or publication actions.
* Keep real data, client requests, credentials and contact lists out of Git, examples and issues. Use fictional reproductions only.

## Roadmap

[Issues](https://github.com/DougButdorf/outbranch-cre-field-kit/issues) track the public workflow: multi-query coverage, source health, consent and withdrawal fixtures, CRM handoff and outcome receipts. Hosted data, private portfolios, prediction models and commercial agreements are outside this repo. No license decision implied by preview publication.
