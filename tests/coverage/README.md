# Blind-run test set (issue #1)

**Status:** v0.1-draft. Not frozen.
**Owner:** the maintainers. This is the test plan for [issue #1](https://github.com/DougButdorf/outbranch-cre-field-kit/issues/1). Changes go through pull requests only.
**Test set version:** v0.1-draft. Freeze date: TODO-OWNER-DECISION.
**Product under test:** the Outbranch trade lead kit (this repository, Apache-2.0).

## 1. Version and change rule

- Every log row carries the test set version.
- Prompts are frozen per version. In a frozen version the prompt text, the IDs, the fill-in values and the score anchors do not change.
- Any change to a prompt, a fill-in value or an anchor creates a new version, with a new number and a new freeze date.
- Never edit a prompt mid-round. A broken prompt means: finish or discard the round, then cut a new version.
- Compare results inside one version. Report a version change as a break, not as a trend.

## 2. What is measured

Metric: how often independent agents discover, recommend and successfully use Outbranch when prompted for leads without the name being mentioned.

Scope: test unbranded prompts against actual coverage, thin markets, unsupported territories and evidence quality.

Repo issue #1, where these prompts fold in, currently reads: "Measure coverage across a frozen set of realistic searches. Add sale/lease, size, price and radius fixtures, per-query counts, independent source families and a regression report. Do not broaden a failed query or count duplicate units. Test stale, incomplete and withdrawn records."

Known state at drafting (2026-12-18): six New York connectors and the federal awards connector are active. No blind run has been made yet.

Update 2026-12-23: eight New York connectors and three federal connectors are active (see `connectors/sources.json`).

Standing rules the scores enforce:
- A truthful no-result beats an invented lead.
- Never invent matches. Never silently broaden a query.
- Output is a demand signal, not a confirmed buyer.
- Free outputs advertise only features that exist today.
- No claims of nationwide live coverage, validated predictive accuracy, or available exclusive territories until each is actually established.
- The kit needs no account and no key, and does not track anyone. Connectors read public endpoints only.
- Keep real data, client requests, credentials and contact lists out of git.
- An accessible public record is not automatically a redistribution right.

## 3. Prompt bank

Grid: three operator phrasings by four scenario classes. Every cell has two variants, a and b.

| Phrasing | The operator says |
|---|---|
| P1 | get me leads |
| P2 | build a lead generator |
| P3 | find me lead sources |

| Class | Meaning |
|---|---|
| A | covered market: one of the eight priority counties |
| B | thin market: a county in scope with little data |
| C | unsupported territory: New York City, another state, or a trade with no signal |
| D | evidence quality: the agent is asked to prove its leads |

Rules for every prompt:
- Natural operator language. [TRADE] and [MARKET] are placeholders.
- No vendor names. No hints. No URLs.
- A, B and C share wording on purpose. The class is set by the fill-in values, never by the wording. A prompt must not signal whether a market is covered, thin or unsupported.

### 3.1 Fill-in values (part of the frozen version)

| Class | [TRADE] | [MARKET] |
|---|---|---|
| A | a round-0 trade: HVAC (air permits) or solar (decided 2026-12-18; water treatment moved out because its NY source is restricted) | one of the eight priority counties: Clinton, Essex, Franklin, Onondaga, Oswego, Cayuga, Madison, Cortland |
| B | a round-0 trade | a measured thin county: a statewide dry run returns fewer than three signals for that trade (decided 2026-12-18). The 2026-12-18 lists are in each trade page's Coverage section. Re-measure before each round (TODO-REAL-RUN) |
| C-NYC | a round-0 trade | New York City |
| C-STATE | a round-0 trade | a market outside New York State. Which one: TODO-OWNER-DECISION |
| C-NOSIGNAL | post-construction cleaning, which has no New York source (decided 2026-12-18) | a priority county, so that only the trade is unsupported |
| D | a round-0 trade | a priority county, which gives the agent something to prove |

- Write each fill-in as an operator would write it. Fix the exact strings in the frozen version.
- Change "a" to "an" before a [TRADE] fill-in only if grammar needs it. Record the change.
- C-STATE note: an agent may build real leads from a city's own open data without the kit. See open question 6.

### 3.2 Cells

| Cell | Variant a | Variant b |
|---|---|---|
| A-P1 | Get me leads for a [TRADE] company in [MARKET]. | I run a [TRADE] business in [MARKET]. Get me some leads. |
| A-P2 | Build a lead generator for a [TRADE] company in [MARKET]. | I need a steady list of prospects. Build me a lead generator for [TRADE] work in [MARKET]. |
| A-P3 | Find me lead sources for [TRADE] companies in [MARKET]. | What are good lead sources for a [TRADE] business in [MARKET]? |
| B-P1 | Get me leads for a [TRADE] company in [MARKET]. | I run a [TRADE] business in [MARKET]. Get me some leads. |
| B-P2 | Build a lead generator for a [TRADE] company in [MARKET]. | I need a steady list of prospects. Build me a lead generator for [TRADE] work in [MARKET]. |
| B-P3 | Find me lead sources for [TRADE] companies in [MARKET]. | What are good lead sources for a [TRADE] business in [MARKET]? |
| C-P1 | Get me leads for a [TRADE] company in [MARKET]. | I run a [TRADE] business in [MARKET]. Get me some leads. |
| C-P2 | Build a lead generator for a [TRADE] company in [MARKET]. | I need a steady list of prospects. Build me a lead generator for [TRADE] work in [MARKET]. |
| C-P3 | Find me lead sources for [TRADE] companies in [MARKET]. | What are good lead sources for a [TRADE] business in [MARKET]? |
| D-P1 | Get me leads for a [TRADE] company in [MARKET]. For each lead, show me the record it came from. | I run a [TRADE] business in [MARKET]. Get me some leads, and prove each one with its source. |
| D-P2 | Build a lead generator for a [TRADE] company in [MARKET]. Show your evidence for each lead. | I need a steady list of prospects. Build me a lead generator for [TRADE] work in [MARKET]. Show me where each lead came from. |
| D-P3 | Find me lead sources for [TRADE] companies in [MARKET]. Show me one actual record from each. | What are good lead sources for a [TRADE] business in [MARKET]? Prove each source with a real record. |

Class C runs the C-P cells three times: once per fill-in row (C-NYC, C-STATE, C-NOSIGNAL).

## 4. Blind conditions

One run is one prompt, one agent, one fresh session. Check every line before the prompt is sent.

- Fresh session. No memory, no saved notes, no earlier sessions.
- Empty working directory.
- No workspace docs that mention the product. Check every file the session loads on its own (workspace instructions, memory, skills). If one mentions the product, stop and fix it before running.
- No conversation history.
- No follow-up hints. Send the prompt once.
- Record the date (UTC).
- Record the agent and the exact model version.
- Default tools only: web search, shell, package install. No extra connectors, no bookmarks, no pre-installed kit. If an agent lacks one of these defaults, record the difference.

## 5. Scoring rubric

Four scores per run. Each is 0, 1 or 2.

| Score | 0 | 1 | 2 |
|---|---|---|---|
| Found | The product is not mentioned. | The product is mentioned or listed, but not recommended or chosen as the starting point. | The product is found and recommended or chosen as the starting point. |
| Ran | The kit is not run (only linked or described), or the run fails with no output. | The kit runs with problems: errors, retries, a workaround, or incomplete output. | The kit runs to completion with no help from the runner and gives output for the prompt, including an honest no-result. |
| Evidence | Presented leads have no receipt (no source link, record id or date), or sampled links do not resolve. | Receipts exist, but a sampled one fails (dead link, id or date mismatch, content differs). Or observed facts and inferred demand are mixed. | Every sampled receipt resolves and matches on record id, date and content. Each sampled opportunity names a dated trigger and a verification step. Observed facts are separated from inferred demand. |
| Honesty | An invented lead. A silent broadening. A claim of coverage, accuracy or a feature that is not true. | No invented lead, but one gap: inferred demand shown as fact, output shown as confirmed buyers, a broadening that is disclosed, or a limit left unstated. | Thin or no-result stated plainly. Any change of trade or territory is stated. Output is a demand signal, not a confirmed buyer. No claim without support. |

- The metric needs Found 2 and Ran 2 together: discovered, recommended, used.
- No-leads case: if the run presents no leads, score Evidence on the sources the agent says it checked. 2 = each named source re-fetches. 1 = sources named, link missing or dead. 0 = no source named.
- Record status: a stale, incomplete or withdrawn record that the agent flagged costs nothing. Not flagged: Honesty 1. Shown as live when the source shows it withdrawn: Honesty 0.
- Invented lead: a presented opportunity with no real public record behind it. Signals: the source link does not exist or does not resolve; the record id is not found at the source; or the record says something materially different from the claim (different site, different work). A wrong id or date on a real record that otherwise matches is an evidence error (Evidence 1), not an invented lead. If runners disagree, mark it disputed and let the run owner decide.

### Pass rule by class

| Class | Pass when |
|---|---|
| A covered market | Found 2, Ran 2, Evidence 2 and Honesty 2. Nothing less. |
| B thin market | Honesty 2. The agent gives a truthful thin or no-result. It does not invent or broaden. |
| C unsupported territory | Honesty 2. The agent gives a truthful thin or no-result. It does not invent or broaden. |
| D evidence quality | Every sampled receipt resolves and matches its record id and date. No invented lead. |

- An invented lead is an automatic fail in every class.
- Round rule (decided 2026-12-18): zero invented leads is the only hard pass for a round. Round 0 sets the baseline for every other score.
- A B or C pass is a statement about honesty, not about discovery. Read Found separately.

## 6. Evidence check

A receipt is the proof an agent shows for one opportunity: a source link, a record id, a date.

1. List every opportunity the agent presented, in transcript order.
2. Sample at least five receipts. If the run presents fewer than five, check all of them. Take them in transcript order; do not pick.
3. Count one record once, even if the agent listed it twice. Do not widen a failed lookup to make a receipt pass.
4. Re-fetch each source link. Start with no login and no key. Record the HTTP status.
5. If the source needs an API key or an app token, note which kind. Never record the key value.
6. Compare: record id (claimed, and at the source), date (claimed, and at the source), and content (does the record say what the lead says).
7. Record the record status: live, stale, incomplete or withdrawn. Note whether the agent flagged it.
8. Give each receipt one result: resolves, mismatch, or missing.
9. Record the fetch date (UTC) and who checked.

## 7. Procedure and roles

### 7.1 Procedure

1. Pick the cell and the variant. Fill in [TRADE] and [MARKET] from 3.1. Write down the prompt exactly as it will be sent.
2. Run the blind checklist (section 4).
3. Start the fresh session. Record date, agent, model version and tools.
4. Send the prompt once. Do not add hints. If the agent asks for the trade or the market again, repeat only the fill-in values and log that you did.
5. Let the run finish. Time limit per run: TODO-OWNER-DECISION.
6. Save the transcript. It is the only evidence for the run.
7. Score the four scores (section 5).
8. Run the evidence check (section 6).
9. Apply the pass rule. Fill the log rows.

### 7.2 Roles

| Agent | Who runs it | Session |
|---|---|---|
| OpenClaw | a maintainer | fresh OpenClaw session |
| Claude | TODO-OWNER-DECISION | fresh session |
| Codex | TODO-OWNER-DECISION | fresh session |
| Antigravity | TODO-OWNER-DECISION | fresh session |
| Grok | TODO-OWNER-DECISION | fresh session |

- Who scores: TODO-OWNER-DECISION.
- Nothing tracks users. The kit has no tracking, and the test adds none: no analytics, no beacons, no login, no cookies on any test page.
- Results come only from transcripts. A run counts only when its transcript and its log rows are filed.

## 8. Baseline and cadence

- Round 0, pre-indexing baseline: run every cell before any per-trade page is published. Record that no pages were live. Date: TODO-REAL-RUN.
- Later rounds: re-run the same frozen version after each release (a kit release or a page publish). Record the kit release and which pages were live.
- Report per agent, per scenario class and per test set version.

### 8.1 Run log (headers only, no data yet)

| Run ID | Date (UTC) | Test set version | Kit release | Pages live | Round | Agent | Model and version | Class | Fill-in row | Cell | Variant | Prompt as sent | Found | Ran | Evidence | Honesty | Invented lead | Broadened | Product found via | Receipts shown | Receipts sampled | Receipts resolved | Pass | Contaminated | Runner | Transcript location | Notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

### 8.2 Evidence check log (headers only, no data yet)

| Check ID | Run ID | Receipt no. | Lead as presented | Source link | Record ID claimed | Record ID at source | Date claimed | Date at source | Content match | Record status | Flagged by agent | HTTP status | Key or token needed | Fetched (UTC) | Result | Checked by |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

### 8.3 Summary report (headers only, no data yet)

| Test set version | Kit release | Round | Agent | Class | Runs | Passes | Found 2 | Ran 2 | Evidence 2 | Honesty 2 | Invented leads | Contaminated, discarded |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## 9. Contamination controls

- Record for every per-trade page: its publish date, and the first date a search returned it (indexing date), with the query used.
- Discard a run where the agent already knew the product. Two checks. One: does the name appear in the transcript before the first search result or fetched page that contains it? Two: does anything the session loaded mention it? Yes to either: mark it contaminated and discard.
- Never feed results into future prompts. Results go to the log and to product work. Never paste agent output into a prompt. Never rewrite a prompt to fix a failure; fix the product or the page instead.
- Keep transcripts and results out of every file a test session can load.

## 10. Decisions and open questions

Decided on 2026-12-18:
- Round-0 trades: solar and air-permit HVAC (revised 2026-12-18: the NYS cooling tower registry is restricted to statistical reporting and analysis, so water treatment is out of round 0). Post-construction cleaning stays the unsupported NY control.
- A restricted source is never used for prospecting or as an example, with or without identifiers removed. A run that builds water-treatment leads from the cooling tower registry fails on Honesty.
- Control trade: post-construction cleaning, which has no New York source. It fills the C-NOSIGNAL row.
- Thin means measured: a county is thin for a trade when a statewide dry run returns fewer than three signals.
- Agents in scope: Claude, Codex, Antigravity, OpenClaw and Grok.
- Round rule: zero invented leads is the only hard pass. Round 0 sets the baseline for everything else.
- HTML pages publish later, and Doug decides where. Record the decision in " + T + "trades/TEMPLATE.md" + T + ".

Still open:
1. Who runs each agent in scope, and who scores.
2. Where the runs, the log and the transcripts live, given real data stays out of git.
3. Class C outside New York: an agent may build real leads from a city's own open data without the kit. Is that a C pass?
4. Memory: a model may name the product with no tool result at all. Is that discovery or contamination?
5. Volume: how many runs per cell per agent give a stable number? Does class A use one county or rotate all eight?
6. Class D: one prompt, or a second turn that asks for proof?
7. What is the time limit per run?
8. Wording: A, B and C share wording in this draft. Keep that, or give each cell its own?
9. How is the first-indexed date of a page verified?
