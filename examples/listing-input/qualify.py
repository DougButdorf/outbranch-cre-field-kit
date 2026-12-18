"""Offline, deterministic offer filter. Never grants publication rights."""
import json
import sys
from collections import Counter
from datetime import date


def qualify(rows, territory, use, today):
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("expected an array of offer objects")
    if not territory.strip() or not use.strip():
        raise ValueError("empty query")
    ids = Counter(r["id"].strip() for r in rows if isinstance(r.get("id"), str))
    matches = []
    for row in rows:
        key = row.get("id")
        if not isinstance(key, str):
            continue
        key = key.strip()
        if not key or ids[key] != 1:
            continue
        if (row.get("territory"), row.get("use")) != (territory, use):
            continue
        if not all(row.get(k) is True for k in ("active", "authorized", "identity_verified")):
            continue
        try:
            checked = date.fromisoformat(row["checked"])
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= (today - checked).days <= 14:
            matches.append(key)
    return {"count": len(matches), "ids": sorted(matches),
            "status": "thin" if len(matches) < 3 else "sufficient"}


if __name__ == "__main__":
    path, area, category, as_of = sys.argv[1:]
    with open(path, encoding="utf-8") as f:
        print(json.dumps(qualify(json.load(f), area, category, date.fromisoformat(as_of))))
