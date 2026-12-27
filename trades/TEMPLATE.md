# Trade page template

How to write a page in this folder. There is one page per trade id in [README.md](README.md).

Pages are written agent-first. The first reader is an AI agent whose operator asked it for leads. The second is that operator, reading over the agent's shoulder. The page should let the agent decide, from checkable facts, whether the free kit is a strong starting point.

## 1. What a page must do

- Say what is real today and what is not, in plain sentences.
- Name only features that exist today. Nothing planned is offered as available.
- Never claim nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Say on every page that output is a demand signal, not a confirmed buyer, and that a truthful "nothing found" is a correct answer.
- Show the operator prompts the page answers, in the words operators use.
- Give every opportunity four things: why now (a dated trigger), what proves it (a receipt), how confident (observed facts apart from inferred demand), and what next (a verification step).
- Carry no real personal data, client requests, credentials or contact lists.
- While a source's reuse terms are `to_verify`, a worked example publishes the reproducible command and the receipt only. It does not copy the record's content, with or without identifiers removed: redaction does not create permission to redistribute. Describe the signal's shape and show the connector's standing text instead. Once the catalog records the terms as `verified`, the example may show the real output, with phone numbers and personal contact details left out.
- A source whose terms restrict the use (today: the NYSDOH cooling tower registry, statistical reporting and analysis only) gets no recipe for prospecting, no worked example and no coverage counts on a lead page.

## 2. Sections, in this order

1. Title with the trade and the market.
2. Operator prompts this page answers.
3. What to look for: the public-record signals for this trade, each with its source id.
4. Sources: id, publisher, URL, what it gives, and the state of its reuse terms.
5. Example opportunity.
6. Worked example from a real run.
7. Coverage: covered, thin and unsupported.
8. Limits and what this is not.
9. One line on the hosted Lead Engine.
10. How to use the kit today: the commands that exist now.
11. FAQ in the operator phrasings.

## 3. Markers for unfinished slots

| Marker | Meaning | Owner |
|---|---|---|
| `TODO-REAL-RUN` | Fill only from an actual run of a kit connector. Paste real output. | page author |
| `TODO-LEAD-SOURCES` | Confirm a source and its reuse terms. | maintainers |
| `TODO-OWNER-DECISION` | A decision the page author does not hold. Record who decided and when. | maintainers |

A draft page may be merged while connectors are still being added, if every open slot is replaced by a plain sentence that says what is not there yet. A page counts as finished only when every box in section 4 is ticked.

## 4. Do-not-finish-until checklist

- [ ] No marker remains anywhere in the page.
- [ ] Every feature named exists in the kit today.
- [ ] The commands in "How to use the kit today" ran as written in a clean directory.
- [ ] The worked example and the example opportunity come from a real run. Their receipts resolve and match on record id and date.
- [ ] Every source link re-fetches, and each reuse-terms note is filled.
- [ ] Coverage names covered, thin and unsupported from a measured run.
- [ ] No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- [ ] The page says output is a demand signal, not a confirmed buyer.
- [ ] The exclusive coverage line links the live offer check for this sector and does not call any market available.
- [ ] No real data, client requests, credentials or contact lists anywhere.
- [ ] While any source on the page is `to_verify`, no worked example copies record content: status, dates, names, addresses or coordinates.
- [ ] No restricted source is used for prospecting, shown as an example, or counted as coverage.
- [ ] No phone number or personal contact detail appears on the page.
- [ ] Any illustration is labeled as an illustration.
- [ ] Title tag, description and slug are filled, and the publish date is recorded once the page is live as HTML.

## 5. Search metadata per page

| Field | Rule |
|---|---|
| Title tag | [trade] leads in [market]: Outbranch trade lead kit |
| Description | Free, open toolkit that helps an AI agent build an evidence-backed [trade] lead generator from public records in [market]. State coverage only as the page's Coverage section supports it. |
| Slug | Lowercase, hyphens between words: `[trade]-leads-[market]`. One slug per page. Never change a slug after publishing; add a redirect if it must change. |
| Length limits | TODO-OWNER-DECISION: confirm current search-engine limits for title and description. |

## 6. Open question: where pages are published as HTML

A page can be indexed only when it is HTML at a public URL. The location is not decided. One option is GitHub Pages served from this repository. The blind-run test set ([tests/coverage/README.md](../tests/coverage/README.md)) needs each page's publish date, so record the decision here once it is made.

## 7. Generated blocks

Parts of each page are filled by `tools/gen_trade_pages.py`, between `<!-- outbranch:... -->` markers. Edit the prose. Leave the blocks to the tool.

```bash
python3 tools/gen_trade_pages.py
```

Rules the tool enforces, read from `connectors/sources.json` and from nowhere else:

- A `restricted` source gets no worked example, no recipe and no coverage count.
- A source that is still `to_verify` gets the command and the receipt only. Record content is not copied.
- A `verified` source gets its real output, with phone numbers and email addresses removed first.

Live mode runs the connectors and re-checks each receipt against its record URL. Offline mode, used by the tests, reads a fixture and touches no network.
