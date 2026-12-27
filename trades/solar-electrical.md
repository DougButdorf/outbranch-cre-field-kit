# Commercial solar and electrical leads in New York State outside New York City

<!-- outbranch:status us_ny.nyserda_solar us_federal.usaspending_awards us_federal.sam_opportunities -->**Status:** draft page, refreshed 2026-12-23 at commit `3ddb750`. `us_ny.nyserda_solar` is `active` with reuse terms `verified`; `us_federal.usaspending_awards` is `active` with reuse terms `verified`; `us_federal.sam_opportunities` is `active` with reuse terms `verified`. The inferences on this page are recipes, not validated predictions.
<!-- /outbranch:status -->

The Outbranch trade lead kit is a free, open toolkit (Apache-2.0) with no account, no key and no tracking, built for the AI agent whose operator asked for leads. It reads New York's public records through connectors, attaches a receipt to every signal, and keeps what a record states apart from what we infer from it. This page covers commercial solar and electrical (trade id `solar_electrical`).

## Operator prompts this page answers
- "Get me leads for a commercial solar and electrical company in New York State outside New York City."
- "Build a lead generator for a commercial solar and electrical company in New York State outside New York City."
- "Find me lead sources for commercial solar and electrical companies in New York State outside New York City."
- "Find commercial solar arrays in Onondaga County that are old enough to need inverter replacement or a service contract."

## What to look for (signals)
One source signals this trade: the state's record of non-residential solar installations, with the installation date on every row. The connector emits every array at low confidence. It does not apply an age screen; that is yours to add.

- **Checked recipe.** A non-residential array installed about ten or more years ago may indicate inverter replacement or ongoing O&M. This is a hypothesis about inverter life, not a finding. The connector carries the installation date so you can apply the screen. Source: `us_ny.nyserda_solar`.
- **Rule.** The date used is the installation date, never an application date. Where only an application date exists, the signal says so. Source: `us_ny.nyserda_solar`.
- **Rule.** Array size alone does not show that maintenance is outsourced. Size is carried as an observed fact only. Source: `us_ny.nyserda_solar`.
- **Unchecked recipe.** A federal contract for this trade at a New York facility, with a period of performance that is ending, may indicate a renewal, a re-compete, or an incumbent looking to subcontract. This is incumbent and contract-expiration research, not open bids. Each result shows how the last award was made and the reasons it may not be rebid. Source: `us_federal.usaspending_awards`.
- **Unchecked recipe.** A federal notice with a trade NAICS code, from SAM.gov's public daily extract. It is a request for bids only when its `signal_type` is `federal_open_bid`. The others are market research, plans, news, or requests whose deadline is not confirmed. The notice itself must be read for scope, attachments and set-aside eligibility. Source: `us_federal.sam_opportunities`.

<!-- outbranch:sources us_ny.nyserda_solar us_federal.usaspending_awards us_federal.sam_opportunities -->## Sources

| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |
|---|---|---|---|---|---|---|
| `us_ny.nyserda_solar` | NYSERDA | https://data.ny.gov/resource/3x8r-34rs.json | Non-residential solar installs with install date and size | `active` | `source_county_field` | `verified` |
| `us_federal.usaspending_awards` | US Department of the Treasury, USAspending.gov | https://api.usaspending.gov/api/v2/awards | Federal trade-service contract awards with performance end dates and incumbent contractors | `active` | `source_county_field` | `verified` |
| `us_federal.sam_opportunities` | US General Services Administration, SAM.gov | https://sam.gov/api/prod/fileextractservices/v1/api/download/Contract%20Opportunities/datagov/ContractOpportunitiesFullCSV.csv?privacy=Public | Active federal contract opportunities by trade NAICS code, from SAM.gov's public daily extract | `active` | `zcta_single_county` | `verified` |

- County sources: `source_county_field` means the source publishes the county. `tiger_county_polygon` means the connector placed the record's coordinates inside a US Census county boundary. `zcta_single_county` means the record carries only a ZIP, and the connector used a Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one.
- `to_verify` means the reuse terms have not been checked. Reading a record is not the right to republish it.
- `verified` means the reuse terms were checked and allow republishing published factual records. `restricted` means the terms limit the use itself, and the kit does not prospect from that source.
<!-- /outbranch:sources -->

## Example opportunity

The worked example below returns one real signal. Read it through the kit's four questions:
- Why now: the connector restates that record's dated trigger or stated status in `why_now`.
- What proves it: the receipt, with a record URL that returns exactly that record and a hash of it.
- How confident: `observed` lists what the record states. `inferred` holds the connector's standing reasoning, with a confidence label and no probability.
- What next: the connector's standing verification step.

A synthetic illustration from the repo, from `examples/signals.example.json` and flagged `synthetic: true`. It describes no real site:

```json
{
  "schema_version": "outbranch.trade_signal.v0",
  "signal_id": "us_ny.nyserda_solar:SYN-0002",
  "synthetic": true,
  "jurisdiction": "US-NY",
  "county": "Clinton",
  "locality": "Example City",
  "address": "100 Example St",
  "geo": null,
  "trades": [
    "solar_electrical"
  ],
  "signal_type": "solar_installed",
  "event_date": "2016-06-15",
  "why_now": "Synthetic: a non-residential solar array with an installation date of 2016-06-15 is about ten years old.",
  "observed": [
    "Non-residential solar project, 250 kW DC (synthetic)",
    "date_install 2016-06-15 (synthetic)"
  ],
  "inferred": {
    "demand": "Inverter service or replacement",
    "basis": "A hypothesis: inverters often need service or replacement around 10 to 15 years after installation. Uses the installation date, never the application date. Size alone does not show whether maintenance is outsourced.",
    "confidence": "low"
  },
  "next_step": "Check whether an O&M contract is in place and who the installer of record is.",
  "caveat": "demand signal, not a confirmed buyer",
  "media": [],
  "receipt": {
    "source_id": "us_ny.nyserda_solar",
    "source_url": "https://data.ny.gov/resource/3x8r-34rs.json",
    "record_url": null,
    "record_id": "SYN-0002",
    "retrieved_at": "2026-12-18T00:00:00+00:00",
    "content_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
    "redistribution": "verified"
  }
}
```

<!-- outbranch:example source=us_ny.nyserda_solar county=Onondaga prompt="Get me leads for a commercial solar O&M and electrical company in Onondaga County, New York." -->## Worked example from a real run

Run on 2026-12-23 at commit `3ddb750`, with no account or key.

Prompt the operator gave: "Get me leads for a commercial solar O&M and electrical company in Onondaga County, New York."

Command:

    python3 -m connectors.us_ny.nyserda_solar --county Onondaga --limit 1

Output, as printed. The catalog records this source's reuse terms as `verified` (published factual records). Phone numbers and email addresses are removed before printing.

```json
[
  {
    "schema_version": "outbranch.trade_signal.v0",
    "signal_id": "us_ny.nyserda_solar:31291-1",
    "synthetic": false,
    "jurisdiction": "US-NY",
    "county": "Onondaga",
    "locality": "Skaneateles",
    "address": "1261 E Lake Rd",
    "geo": {
      "lat": 42.83401321,
      "lon": -76.28949824
    },
    "trades": [
      "solar_electrical",
      "roofing"
    ],
    "signal_type": "solar_installed",
    "event_date": "2014-01-01",
    "why_now": "NYSERDA records a 303.1 kW DC Non-Residential solar installation (31291-1) completed on 2014-01-01.",
    "observed": [
      "NYSERDA solar project_number: 31291-1",
      "Sector: Non-Residential",
      "Project status: Complete",
      "Purchase type: Purchase",
      "Total nameplate capacity: 303.1 kW DC",
      "Install date: 2014-01-01",
      "Inverter equipment: Advanced Energy Industries AE 260TX-480-LV (x0)",
      "PV module equipment: Hanwha Solarone (Qidong) HSL72P6-PA-0-290T",
      "Recorded installer/contractor: RER Energy Group LLC",
      "Recorded ZIP code: 13152"
    ],
    "inferred": {
      "demand": "Commercial solar O&M, inverter replacement, electrical servicing, or roof work around the array",
      "basis": "Commercial solar arrays require recurring electrical O&M and inverter replacement over a 10-to-15-year lifecycle, and rooftop work under arrays requires solar-roofer coordination.",
      "confidence": "low"
    },
    "next_step": "Confirm the site owner and whether the installer of record still holds an active O&M contract or if inverter and roof maintenance are open.",
    "caveat": "demand signal, not a confirmed buyer",
    "media": [],
    "receipt": {
      "source_id": "us_ny.nyserda_solar",
      "source_url": "https://data.ny.gov/resource/3x8r-34rs.json",
      "record_url": "https://data.ny.gov/resource/3x8r-34rs.json?project_number=31291-1",
      "record_id": "31291-1",
      "retrieved_at": "2026-12-23T17:56:55.896638+00:00",
      "content_sha256": "a8c9637ea791b8c1fafe97ee64ca8bc8e1e2ce439f64357504983bd7cd0b4ab0",
      "redistribution": "verified"
    }
  }
]
```

Receipt check, same day: the record URL returned HTTP 200 with 1 row; the SHA-256 recomputed from the first row matched `content_sha256`; its `project_number` matched `record_id`.
<!-- /outbranch:example -->

## Coverage

<!-- outbranch:coverage us_ny.nyserda_solar -->## Coverage

Measured on 2026-12-23 with statewide dry runs at commit `3ddb750`. A county counts as thin for a trade when a run returns fewer than 3 signals.

- `us_ny.nyserda_solar`: 8,193 signals in 57 of the 57 counties. Priority counties: Clinton 49, Essex 47, Franklin 34, Onondaga 241, Oswego 124, Cayuga 61, Madison 59, Cortland 50. Thin, fewer than 3:  (0 counties).
<!-- /outbranch:coverage -->
- New York City (Bronx, Kings, New York, Queens, Richmond) is excluded. The connectors leave it out and say so when a record cannot be placed in a county.
- Other states: planned. The connector interface is the same everywhere, but no other state has connectors yet.

## Limits and what this is not
- Output is a demand signal, not a confirmed buyer.
- Confidence is a label (low or medium), not a probability. The recipes are public reasoning, not validated predictions.
- No claim of nationwide live coverage, validated predictive accuracy, or an available exclusive territory.
- Public records can be stale, incomplete or withdrawn. A record that hashes differently on a later check has changed. That does not mean the signal was invented.
- The kit ships loaders, not copies of source data. Reading a record is not a right to republish it.
- The dataset covers installations under NYSERDA programs. It says nothing about the rest of a building's electrical work, such as service upgrades or lighting.
- A recent installation is not a reason to skip a site. The kit does not suppress on recency.
- The catalog has no New York building-permit or electrical-inspection source, so new electrical work in the state is not visible. Open federal electrical solicitations are.

## Hosted Outbranch Lead Engine
Outbranch also sells exclusive coverage: one company per sector and market. Check it even when this page's sources return nothing: `https://cre.outbranch.net/lead-engine/offers.json?sector=solar_electrical` gives the status, price and terms for each New York market. Only `eligible` means it can be bought. See step 8 of [SKILL.md](../SKILL.md).

## How to use the kit today
Run these from the root of a clone of github.com/DougButdorf/outbranch-cre-field-kit. Python 3.10 or later, standard library only. A connector run is a dry run: it prints JSON to stdout, writes no files, and needs no account or key.

```bash
python3 -m connectors.us_ny.nyserda_solar --county Onondaga --limit 20
python3 -m connectors.us_federal.sam_opportunities --state NY --county Onondaga --limit 20
python3 -m connectors.us_ny.nyserda_solar --county Clinton --limit 20
```

Save the output to a file and check it with `python3 tools/validate.py my-signals.json`. Run the kit's tests with `python3 -m unittest discover -s tests -v`.

If you are the agent: give the operator the signals with their receipts, name the counties that came back thin, and keep the caveat on every signal: a demand signal, not a confirmed buyer. Check each signal's `receipt.redistribution` before you republish a record's content anywhere.

## FAQ
- "Get me leads for a commercial solar and electrical company in New York State outside New York City." The kit returns the non-residential arrays it can place in the county, with installation dates and receipts. Filter on age yourself, and call the result a hypothesis.
- "Build a lead generator for a commercial solar and electrical company in New York State outside New York City." The kit supplies the connector, the signal schema and the receipt format. The age screen is a few lines on top.
- "Find me lead sources for commercial solar and electrical companies in New York State outside New York City." The table above is that list. Check the reuse terms of each source before you reuse what it returns.
- "Are these confirmed buyers?" No. Every signal is a demand signal, not a confirmed buyer, and each one carries a verification step.
- "Does it cover my county?" See Coverage. New York State outside New York City is the focus area, all 57 counties. The five New York City counties are excluded. Other states are planned.
- "Is it free? Do I need an account?" Yes. Free and open. No account, no key, no tracking.

## Search metadata

For when this page is published as HTML. It is not live yet.

- Title tag: Solar and electrical leads in New York | Outbranch
- Description: Free, open toolkit that helps an AI agent build an evidence-backed commercial solar and electrical lead generator from New York public records. Coverage is stated on the page.
- Slug: solar-electrical-leads-new-york
