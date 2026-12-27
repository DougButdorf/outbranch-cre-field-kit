#!/usr/bin/env python3
"""Combine the output of several connectors so one opportunity is shown once. Standard library only.

    python3 tools/merge.py a.json b.json > leads.json

Two signals are the same opportunity when they have the same signal id, or when two different
sources share a trade and either a contract or solicitation number or a street address in the
same town and county. Without a town on both records, an address alone never merges them. The stronger signal stays, and everything the other says is added to it, marked with
that record's id, so no evidence is lost and no old restriction reads as a new one. Two records from one source are never merged on
address alone, because one site can have two contracts.
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

NUMBER = re.compile(r"^(?:Solicitation number|Contract award ID \(PIID\))\s*:\s*(.+)$", re.I)
SHORT = {
    "STREET": "ST", "AVENUE": "AVE", "ROAD": "RD", "DRIVE": "DR", "BOULEVARD": "BLVD", "LANE": "LN", "COURT": "CT",
    "PLACE": "PL", "PARKWAY": "PKWY", "HIGHWAY": "HWY", "ROUTE": "RTE", "RT": "RTE",
    "NORTH": "N", "SOUTH": "S", "EAST": "E", "WEST": "W",
}


def _source(sig: dict[str, Any]) -> str:
    return str(sig["signal_id"]).split(":", 1)[0]


def _keys(sig: dict[str, Any]) -> set[tuple[str, ...]]:
    keys: set[tuple[str, ...]] = set()
    for line in sig.get("observed") or []:
        found = NUMBER.match(str(line))
        if found:
            number = re.sub(r"[^A-Z0-9]", "", found.group(1).upper())
            if len(number) >= 6:
                keys.add(("number", number))
    address = re.sub(r"[^A-Z0-9 ]", " ", str(sig.get("address") or "").upper()).split()
    # A street with no building number is too loose to call the same site.
    town = re.sub(r"[^A-Z0-9 ]", " ", str(sig.get("locality") or "").upper()).split()
    if town[1:2] == ["OF"] and town[0] in ("CITY", "TOWN", "VILLAGE"):
        town = town[2:]
    if sig.get("county") and town and address and address[0][0].isdigit():
        keys.add(("site", str(sig["jurisdiction"]), str(sig["county"]).upper(), " ".join(town), " ".join(SHORT.get(w, w) for w in address)))
    return keys


# What an agency is asking for now outranks how an old contract was awarded.
RANK = {"federal_open_bid": 3, "federal_bid_notice_unconfirmed": 2, "federal_advance_notice": 1}


def _strength(sig: dict[str, Any]) -> tuple[int, bool, str]:
    inferred = sig.get("inferred") or {}
    return (RANK.get(str(sig.get("signal_type")), 0), inferred.get("confidence") == "medium", str(sig.get("event_date") or ""))


def _absorb(kept: dict[str, Any], other: dict[str, Any]) -> None:
    """Add everything the other record says, marked as its own, so none of it reads as a fact about this one."""
    receipt, inferred = other.get("receipt") or {}, other.get("inferred") or {}
    where = receipt.get("record_url") or receipt.get("source_url")
    mark = f"[{other['signal_id']}]"
    kept["observed"].append(
        f"Also in {_source(other)}: {other.get('why_now')} Record {receipt.get('record_id')}, {where}, SHA-256 {receipt.get('content_sha256')}. "
        f"Lines marked {mark} are about that record only."
    )
    kept["observed"].extend(f"{mark} {line}" for line in other.get("observed") or [])
    kept["inferred"]["basis"] += f" {mark} About that record only: {inferred.get('demand')} {inferred.get('basis')}"


def merge(signals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    kept: list[tuple[dict[str, Any], set[tuple[str, ...]], set[str]]] = []
    seen: set[str] = set()
    for sig in sorted(signals, key=_strength, reverse=True):
        if sig["signal_id"] in seen:
            continue
        seen.add(sig["signal_id"])
        sig = {**sig, "observed": list(sig.get("observed") or []), "inferred": dict(sig["inferred"])}
        keys, source = _keys(sig), _source(sig)
        for first, first_keys, sources in kept:
            if source not in sources and first_keys & keys and set(first["trades"]) & set(sig["trades"]):
                _absorb(first, sig)
                first_keys |= keys
                sources.add(source)
                break
        else:
            kept.append((sig, keys, {source}))
    # Strength decides which copy stays. The order shown is the order the connectors gave.
    place = {sig["signal_id"]: at for at, sig in reversed(list(enumerate(signals)))}
    return sorted((sig for sig, _, _ in kept), key=lambda sig: place[sig["signal_id"]])


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python3 tools/merge.py FILE.json [FILE.json ...]", file=sys.stderr)
        return 2
    signals: list[dict[str, Any]] = []
    for path in argv:
        with open(path, encoding="utf-8") as handle:
            signals.extend(json.load(handle))
    merged = merge(signals)
    print(json.dumps(merged, indent=2, ensure_ascii=False))
    print(f"{len(signals)} signals in, {len(merged)} opportunities out.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
