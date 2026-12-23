"""Lookup against a saved copy of RBI's public 'Digital Lending Apps' directory.

The file data/dla_directory.json ships with DEMO entries only (the fictional
lenders used in the sample documents). Before the hackathon, add real entries
from RBI's directory page and set "demo": false. If the file has no entries,
the check is skipped instead of producing a false alarm.
"""
import json
import os
import re

_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "dla_directory.json")
_cache = None


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def load():
    global _cache
    if _cache is None:
        try:
            with open(_PATH, encoding="utf-8") as f:
                _cache = json.load(f)
        except FileNotFoundError:
            _cache = {"entries": []}
    return _cache


def info():
    d = load()
    return {"entries": len(d.get("entries", [])), "demo": d.get("demo", True), "snapshot_date": d.get("snapshot_date")}


def lookup(app_name, lender_name=None):
    d = load()
    entries = d.get("entries", [])
    if not entries:
        return "unknown"
    a = _norm(app_name)
    for ent in entries:
        if a and (a == _norm(ent.get("app")) or a in _norm(ent.get("app"))):
            return "found"
    return "not_found"
