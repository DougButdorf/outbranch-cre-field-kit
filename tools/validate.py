#!/usr/bin/env python3
"""Check signals, the source catalog and the coverage map. Standard library only, no network.

    python3 tools/validate.py                       # repo files
    python3 tools/validate.py path/to/signals.json  # your own signals
"""
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "outbranch.trade_signal.v0"
CAVEAT = "demand signal, not a confirmed buyer"
ID = re.compile(r"^[a-z][a-z0-9_]*$")
JUR = re.compile(r"^US(-[A-Z]{2})?$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_date(value, field, errors, nullable=True):
    if value is None and nullable:
        return
    try:
        date.fromisoformat(value)
    except (TypeError, ValueError):
        errors.append(f"{field}: not an ISO date")


RESTRICTED = set()


def check_signal(sig, source_ids, where="signal"):
    e = []
    if not isinstance(sig, dict):
        return [f"{where}: not an object"]
    if sig.get("schema_version") != SCHEMA:
        e.append(f"{where}.schema_version must be {SCHEMA}")
    for k in ("signal_id", "why_now", "next_step", "signal_type"):
        if not isinstance(sig.get(k), str) or not sig[k].strip():
            e.append(f"{where}.{k} is required text")
    if not isinstance(sig.get("synthetic"), bool):
        e.append(f"{where}.synthetic must be true or false")
    if not isinstance(sig.get("jurisdiction"), str) or not JUR.match(sig["jurisdiction"]):
        e.append(f"{where}.jurisdiction must look like US or US-NY")
    trades = sig.get("trades")
    if not isinstance(trades, list) or not trades or not all(isinstance(t, str) and ID.match(t) for t in trades):
        e.append(f"{where}.trades must be a non-empty list of trade ids")
    if isinstance(sig.get("signal_type"), str) and not ID.match(sig["signal_type"]):
        e.append(f"{where}.signal_type must be a lowercase id")
    check_date(sig.get("event_date"), f"{where}.event_date", e)
    obs = sig.get("observed")
    if not isinstance(obs, list) or not obs or not all(isinstance(o, str) and o.strip() for o in obs):
        e.append(f"{where}.observed must list at least one fact from the source")
    inf = sig.get("inferred")
    if not isinstance(inf, dict) or not all(isinstance(inf.get(k), str) and inf[k].strip() for k in ("demand", "basis")):
        e.append(f"{where}.inferred needs demand and basis")
    elif inf.get("confidence") not in ("low", "medium"):
        e.append(f"{where}.inferred.confidence must be low or medium (no probabilities)")
    if sig.get("caveat") != CAVEAT:
        e.append(f"{where}.caveat must be exactly: {CAVEAT}")
    r = sig.get("receipt")
    if not isinstance(r, dict):
        e.append(f"{where}.receipt is required")
    else:
        if r.get("source_id") not in source_ids:
            e.append(f"{where}.receipt.source_id {r.get('source_id')!r} is not in connectors/sources.json")
        for k in ("source_url", "record_id"):
            if not isinstance(r.get(k), str) or not r[k]:
                e.append(f"{where}.receipt.{k} is required")
        try:
            datetime.fromisoformat(str(r.get("retrieved_at")).replace("Z", "+00:00"))
        except ValueError:
            e.append(f"{where}.receipt.retrieved_at must be an ISO date-time")
        if not isinstance(r.get("content_sha256"), str) or not HEX64.match(r["content_sha256"]):
            e.append(f"{where}.receipt.content_sha256 must be 64 lowercase hex characters")
        if r.get("redistribution") not in ("verified", "to_verify"):
            e.append(f"{where}.receipt.redistribution must be verified or to_verify")
        if r.get("source_id") in RESTRICTED and sig.get("synthetic") is not True:
            e.append(f"{where}: source {r.get('source_id')} is restricted by its publisher; real signals from it are rejected (CRM export, MCP and any other output must refuse them)")
    return e


STATUSES = ("active", "planned", "reference_only", "restricted")


def trade_ids():
    text = (ROOT / "trades" / "README.md").read_text(encoding="utf-8")
    return set(re.findall(r"^\| `([a-z][a-z0-9_]*)` \|", text, re.M))


def check_catalog(sources, markets):
    e = []
    known_trades = trade_ids()
    RESTRICTED.clear()
    RESTRICTED.update(s["id"] for s in sources["sources"] if s.get("status") == "restricted")
    jurs = {m["jurisdiction"] for m in markets["markets"]}
    seen = set()
    for i, s in enumerate(sources["sources"]):
        sid = s.get("id", f"#{i}")
        if sid in seen:
            e.append(f"sources: duplicate id {sid}")
        seen.add(sid)
        if s.get("jurisdiction") not in jurs:
            e.append(f"sources.{sid}: jurisdiction {s.get('jurisdiction')} missing from coverage/markets.json")
        if s.get("redistribution") not in ("verified", "to_verify"):
            e.append(f"sources.{sid}: redistribution must be verified or to_verify")
        if not s.get("trades"):
            e.append(f"sources.{sid}: list at least one trade")
        for t in s.get("trades", []):
            if t not in known_trades:
                e.append(f"sources.{sid}: trade {t!r} is not listed in trades/README.md")
        if s.get("status") not in STATUSES:
            e.append(f"sources.{sid}: status must be one of {', '.join(STATUSES)}")
        if "id_field" not in s:
            e.append(f"sources.{sid}: id_field is required (null if unknown)")
        if s.get("status") == "restricted":
            r = s.get("use_restriction") or {}
            if not (r.get("text") and r.get("source")):
                e.append(f"sources.{sid}: restricted sources need use_restriction text and source")
            if s.get("redistribution") == "verified":
                e.append(f"sources.{sid}: a restricted source cannot be redistribution verified")
        if s.get("status") == "active" and not s.get("id_field"):
            e.append(f"sources.{sid}: active sources need an id_field for record_url")
    for m in markets["markets"]:
        if m.get("coverage_tier") not in markets["tiers"]:
            e.append(f"markets.{m.get('jurisdiction')}: unknown coverage_tier")
    return e, seen


def main(argv):
    sources = load(ROOT / "connectors" / "sources.json")
    markets = load(ROOT / "coverage" / "markets.json")
    errors, source_ids = check_catalog(sources, markets)
    paths = [Path(a) for a in argv] or [ROOT / "examples" / "signals.example.json"]
    for path in paths:
        data = load(path)
        if not isinstance(data, list):
            errors.append(f"{path}: expected a JSON array of signals")
            continue
        for i, sig in enumerate(data):
            errors += check_signal(sig, source_ids, f"{path.name}[{i}]")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(json.dumps({"ok": True, "sources": len(source_ids), "files": [str(p) for p in paths]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
