"""Mask personal identifiers before any text leaves the server for an AI provider.

The Android app runs the same masking on the phone first; this is the second layer.
"""
import re

PATTERNS = [
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")),
    ("AADHAAR", re.compile(r"\b[2-9][0-9]{3}[ -]?[0-9]{4}[ -]?[0-9]{4}\b")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("PHONE", re.compile(r"(?<![\d,])(?:\+91[\s-]?|0)?[6-9][0-9]{4}[\s-]?[0-9]{5}(?!\d)")),
    ("ACCOUNT", re.compile(r"(?i)((?:a/?c|account)\s*(?:no\.?|number)?\s*[:#]?\s*)([0-9Xx*]{9,18})")),
]


def redact(text: str) -> tuple[str, int]:
    count = 0
    for name, rx in PATTERNS:
        if name == "ACCOUNT":
            text, n = rx.subn(lambda m: m.group(1) + "[ACCOUNT]", text)
        else:
            text, n = rx.subn(f"[{name}]", text)
        count += n
    return text, count


def redact_pages(pages):
    total = 0
    out = []
    for p in pages:
        txt, n = redact(p.get("text", ""))
        total += n
        out.append({"page": p.get("page", 1), "text": txt})
    return out, total
