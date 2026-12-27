#!/usr/bin/env python3
"""Fill the generated blocks in the trade pages. Standard library only.

The catalog decides. Nothing here hard-codes a source's status or reuse terms: both are read
from connectors/sources.json on every run.

* A restricted source gets no worked example, no recipe and no coverage count.
* A source whose reuse terms are still to_verify gets the command and the receipt only. Record
  content is not copied, because removing identifiers does not create permission to redistribute.
* A verified source gets its real output, with phone numbers and email addresses removed first.

Modes:
  live     run the connectors and re-check every receipt against its record URL (needs network)
  offline  take signals and records from a fixture file; used by the tests; no network

Blocks in trades/*.md. The tool replaces what sits between the markers and leaves all other
prose alone:

    <!-- outbranch:status SOURCE... -->
    <!-- outbranch:sources SOURCE... -->
    <!-- outbranch:example source=SOURCE county=COUNTY prompt="TEXT" [limit=N] -->
    <!-- outbranch:coverage SOURCE... -->

Usage:

    python3 tools/gen_trade_pages.py                                  # live
    python3 tools/gen_trade_pages.py --mode offline --fixture FILE    # tests

A fixture file is JSON: {"signals": {"SOURCE|COUNTY": [signal, ...], "SOURCE": [signal, ...]},
"records": {"RECORD_URL": [row, ...]}}.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib
import json
import re
import subprocess
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
STATEWIDE_LIMIT = 60000
THIN_BELOW = 3
TICK = chr(96)
BLOCK = re.compile(r"<!-- outbranch:(status|sources|example|coverage)([^>]*)-->(.*?)<!-- /outbranch:\1 -->", re.S)
CONTACT_KEY = re.compile(r"phone|mobile|fax|e-?mail|contact", re.I)
PHONE = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}")
REMOVED = "[contact detail removed]"
SIGNAL_FIELDS = ["schema_version", "signal_id", "synthetic", "jurisdiction", "county", "locality", "address", "geo",
                 "trades", "signal_type", "event_date", "why_now", "observed", "inferred", "next_step", "caveat",
                 "media", "receipt"]


def code(s: Any) -> str:
    return TICK + str(s) + TICK


def fence(body: str, lang: str = "") -> str:
    return TICK * 3 + lang + "\n" + body + "\n" + TICK * 3


def load_json(path: Path) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_catalog(root: Path = ROOT) -> dict:
    return {s["id"]: s for s in load_json(root / "connectors" / "sources.json")["sources"]}


def load_markets(root: Path = ROOT) -> list:
    return load_json(root / "coverage" / "markets.json")["markets"]


def is_restricted(entry: dict) -> bool:
    return entry.get("status") == "restricted" or entry.get("redistribution") == "restricted"


def example_mode(entry: dict) -> str:
    return "output" if entry.get("redistribution") == "verified" else "receipt"


def scrub(value: Any) -> Any:
    """Remove phone numbers and email addresses, whatever the source returns."""
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items() if not CONTACT_KEY.search(str(k))}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, str):
        return EMAIL.sub(REMOVED, PHONE.sub(REMOVED, value))
    return value


def canonical_sha256(record: Any) -> str:
    return hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()


def command_text(source_id: str, county: str, limit: int) -> str:
    cmd = f"python3 -m connectors.{source_id} --county {county} --limit {limit}"
    if source_id.startswith("us_federal."):
        cmd += " --state NY"
    return cmd


class Live:
    """Runs the real connectors and fetches the real records."""

    label = "the record URL returned HTTP 200 with"

    def __init__(self, root: Path = ROOT):
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))

    def signals(self, source_id: str, county: str | None = None, limit: int = 1) -> list:
        mod = importlib.import_module("connectors." + source_id)
        kwargs: dict[str, Any] = {"county": county, "since": None, "limit": limit}
        if source_id.startswith("us_federal."):
            kwargs["state"] = "NY"
        try:
            return list(mod.fetch(**kwargs))
        except TypeError:
            kwargs.pop("state", None)
            return list(mod.fetch(**kwargs))

    def records(self, url: str) -> list:
        req = urllib.request.Request(url, headers={"User-Agent": "outbranch-trade-lead-kit"})
        with urllib.request.urlopen(req, timeout=40) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data if isinstance(data, list) else [data]


class Offline:
    """Signals and records come from a fixture. No network."""

    label = "the fixture record for the record URL holds"

    def __init__(self, fixture: dict):
        self.signals_by_key = fixture.get("signals", {})
        self.records_by_url = fixture.get("records", {})

    def signals(self, source_id: str, county: str | None = None, limit: int = 1) -> list:
        key = source_id if county is None else f"{source_id}|{county}"
        return copy.deepcopy(self.signals_by_key.get(key, []))[:limit]

    def records(self, url: str) -> list:
        return copy.deepcopy(self.records_by_url.get(url, []))


def check_receipt(receipt: dict, catalog: dict, runner: Any) -> str:
    entry = catalog.get(receipt.get("source_id"), {})
    try:
        rows = runner.records(receipt.get("record_url") or "")
    except Exception as exc:  # noqa: BLE001 - a dead link is a result, not a crash
        return f"the record URL could not be fetched ({type(exc).__name__})"
    if not rows:
        return "the record URL returned no rows"
    row = rows[0]
    parts = [f"{runner.label} {len(rows)} row{'s' if len(rows) != 1 else ''}"]
    parts.append("the SHA-256 recomputed from the first row "
                 + ("matched " if canonical_sha256(row) == receipt.get("content_sha256") else "did NOT match ")
                 + code("content_sha256"))
    id_field = entry.get("id_field")
    if id_field:
        same = str(row.get(id_field)) == str(receipt.get("record_id"))
        parts.append("its " + code(id_field) + (" matched " if same else " did NOT match ") + code("record_id"))
    return "; ".join(parts) + "."


def render_status(source_ids: list, catalog: dict, date: str, sha: str) -> list:
    parts = []
    for sid in source_ids:
        e = catalog[sid]
        parts.append(f"{code(sid)} is {code(e.get('status'))} with reuse terms {code(e.get('redistribution'))}")
    # The commit is whatever --sha names, which is not always on main, so the page does not say main.
    text = (f"**Status:** draft page, refreshed {date} at commit {code(sha)}. "
            + "; ".join(parts) + ". The inferences on this page are recipes, not validated predictions.")
    if any(is_restricted(catalog[s]) for s in source_ids):
        text += " A restricted source gets no worked example, no recipe and no coverage count on this page."
    return [text, ""]


def render_sources(source_ids: list, catalog: dict) -> list:
    out = ["## Sources", "",
           "| Source id | Publisher | URL | What it gives | Status | County comes from | Reuse terms |",
           "|---|---|---|---|---|---|---|"]
    for sid in source_ids:
        s = catalog[sid]
        out.append(f"| {code(sid)} | {s.get('publisher')} | {s.get('url')} | {s.get('signal')} | {code(s.get('status'))} "
                   f"| {code(s.get('county_resolution') or 'not applicable')} | {code(s.get('redistribution'))} |")
    out += ["",
            f"- County sources: {code('source_county_field')} means the source publishes the county. "
            f"{code('tiger_county_polygon')} means the connector placed the record's coordinates inside a US Census "
            f"county boundary. {code('zcta_single_county')} means the record carries only a ZIP, and the connector used a "
            f"Census ZCTA that lies entirely in one county. That is an approximation, and the output labels it as one.",
            f"- {code('to_verify')} means the reuse terms have not been checked. Reading a record is not the right to "
            f"republish it.",
            f"- {code('verified')} means the reuse terms were checked and allow republishing published factual records. "
            f"{code('restricted')} means the terms limit the use itself, and the kit does not prospect from that source.",
            ""]
    return out


def render_example(source_id: str, county: str, prompt: str, catalog: dict, runner: Any, date: str, sha: str,
                   limit: int = 1) -> list:
    entry = catalog.get(source_id)
    if entry is None:
        raise SystemExit(f"{source_id} is not in connectors/sources.json")
    out = ["## Worked example from a real run", ""]
    if is_restricted(entry):
        return out + [f"{code(source_id)} is {code('restricted')} in the catalog. A restricted source gets no worked "
                      f"example, no recipe and no coverage count. The catalog entry links the terms.", ""]
    signals = runner.signals(source_id, county, limit)
    if not signals:
        return out + [f"A run for {county} returned no signal from {code(source_id)}. That is a correct result, not an error.", ""]
    signal = scrub(signals[0])  # scrubbed first: nothing with a contact detail is ever printed
    receipt = signal.get("receipt", {})
    out += [f"Run on {date} at commit {code(sha)}, with no account or key.", "",
            f'Prompt the operator gave: "{prompt}"', "", "Command:", "", "    " + command_text(source_id, county, limit), ""]
    if example_mode(entry) == "output":
        out += [f"Output, as printed. The catalog records this source's reuse terms as {code('verified')} (published "
                f"factual records). Phone numbers and email addresses are removed before printing.", "",
                fence(json.dumps([signal], indent=2, ensure_ascii=False), "json"), ""]
    else:
        out += [f"The run returned {len(signals)} signal. The record's content is not copied here: the catalog records "
                f"this source's reuse terms as {code('to_verify')}, and removing identifiers would not make copying it "
                f"permissible. Fetch the record yourself at the record URL.", "",
                "Receipt, as printed with the signal:", "",
                fence(json.dumps(receipt, indent=2, ensure_ascii=False), "json"), "",
                "Shape of a signal from this source: a JSON object with these fields: "
                + ", ".join(code(f) for f in SIGNAL_FIELDS) + ".",
                "The inference the connector applies is in its module, "
                + code("connectors/" + source_id.replace(".", "/") + ".py") + ", and is not reprinted here.", ""]
    out += ["Receipt check, same day: " + check_receipt(receipt, catalog, runner), ""]
    return out


def render_coverage(source_ids: list, catalog: dict, runner: Any, markets: list, date: str, sha: str) -> list:
    ny = next((m for m in markets if m.get("jurisdiction") == "US-NY"), {})
    counties = ny.get("counties", [])
    priority = [c for r in ny.get("priority_regions", []) for c in r.get("counties", [])]
    out = ["## Coverage", "",
           f"Measured on {date} with statewide dry runs at commit {code(sha)}. A county counts as thin "
           f"for a trade when a run returns fewer than {THIN_BELOW} signals.", ""]
    for sid in source_ids:
        if is_restricted(catalog[sid]):
            continue
        signals = runner.signals(sid, None, STATEWIDE_LIMIT)
        counts = Counter(s.get("county") for s in signals)
        cap = " at least" if len(signals) >= STATEWIDE_LIMIT else ""
        thin = [c for c in counties if counts.get(c, 0) < THIN_BELOW]
        thin_text = (", ".join(thin) + f" ({len(thin)} counties)") if len(thin) <= 12 else f"{len(thin)} of the {len(counties)} counties"
        priority_text = ", ".join(f"{c} {counts.get(c, 0)}" for c in priority)
        covered = sum(1 for c in counties if counts.get(c, 0) > 0)
        out.append(f"- {code(sid)}:{cap} {len(signals):,} signals in {covered} of the {len(counties)} counties. "
                   f"Priority counties: {priority_text}. Thin, fewer than {THIN_BELOW}: {thin_text}.")
    return out + [""]


def parse_attrs(text: str) -> tuple:
    sources, attrs = [], {}
    for tok in re.findall(r'"[^"]*"|\S+', text):
        if "=" in tok and not tok.startswith('"'):
            k, v = tok.split("=", 1)
            attrs[k] = v
        elif not tok.startswith('"'):
            sources.append(tok)
    match = re.search(r'prompt="([^"]*)"', text)
    if match:
        attrs["prompt"] = match.group(1)
    return sources, attrs


def render_block(kind: str, attrs_text: str, catalog: dict, runner: Any, markets: list, date: str, sha: str) -> list:
    sources, attrs = parse_attrs(attrs_text)
    if kind == "status":
        return render_status(sources, catalog, date, sha)
    if kind == "sources":
        return render_sources(sources, catalog)
    if kind == "coverage":
        return render_coverage(sources, catalog, runner, markets, date, sha)
    if kind == "example":
        return render_example(attrs["source"], attrs["county"], attrs.get("prompt", ""), catalog, runner, date, sha,
                              int(attrs.get("limit", "1")))
    raise ValueError(kind)


def update_page(path: Path, catalog: dict, runner: Any, markets: list, date: str, sha: str) -> bool:
    """Fill every block in one page. Returns True when a block's content changed."""
    text = path.read_text(encoding="utf-8")
    changed = False

    def repl(match: re.Match) -> str:
        nonlocal changed
        kind, attrs_text, old = match.group(1), match.group(2), match.group(3)
        body = "\n".join(render_block(kind, attrs_text, catalog, runner, markets, date, sha)).rstrip("\n") + "\n"
        if body != old:
            changed = True
        return f"<!-- outbranch:{kind}{attrs_text}-->{body}<!-- /outbranch:{kind} -->"

    new = BLOCK.sub(repl, text)
    if new != text:
        path.write_text(new, encoding="utf-8")
    return changed


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fill the generated blocks in the trade pages.")
    parser.add_argument("--mode", choices=("live", "offline"), default="live")
    parser.add_argument("--fixture", type=Path, help="fixture JSON, required in offline mode")
    parser.add_argument("--date", default=datetime.now(timezone.utc).date().isoformat())
    parser.add_argument("--sha", default=None, help="commit to name in the pages (default: git HEAD)")
    parser.add_argument("pages", nargs="*", type=Path, help="pages to fill (default: trades/*.md)")
    args = parser.parse_args(argv)
    if args.mode == "offline" and not args.fixture:
        parser.error("--fixture is required in offline mode")
    sha = args.sha or subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                                     text=True).stdout.strip() or "unknown"
    catalog = load_catalog()
    markets = load_markets()
    runner: Any
    if args.mode == "offline":
        runner = Offline(load_json(args.fixture))
    else:
        runner = Live()
    pages = args.pages or sorted(p for p in (ROOT / "trades").glob("*.md") if p.name not in ("README.md", "TEMPLATE.md"))
    for page in pages:
        print(("updated " if update_page(page, catalog, runner, markets, args.date, sha) else "unchanged ") + str(page))
    return 0


if __name__ == "__main__":
    sys.exit(main())
