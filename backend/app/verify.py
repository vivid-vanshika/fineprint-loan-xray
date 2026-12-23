"""Quote verification: an AI value is kept only if its quote really exists in the
document and the number really appears in that quote. This is what stops made-up values."""
import re

from rapidfuzz import fuzz

from .textutil import norm

THRESHOLD = 90

# key -> name of the numeric attribute that must appear in the quote
NUMERIC = {
    "sanctioned_amount": "value", "net_disbursed": "value", "total_repayment": "value",
    "sum_insured": "value", "premium": "value", "emi": "amount", "autodebit": "max_amount",
    "interest": "_num", "stated_apr": "_num", "copay": "pct", "room_rent": None, "cooling_off": "days",
    "ped_wait": None,
}
LIST_NUMERIC = {"deductions": "amount", "sublimits": "amount"}


def _squash(s):
    return re.sub(r"\s+", " ", norm(s).lower()).strip()


def quote_ok(quote, haystack):
    if not quote:
        return False
    q = _squash(quote)
    if len(q) < 4:
        return False
    if q in haystack:
        return True
    return fuzz.partial_ratio(q, haystack) >= THRESHOLD


def _numbers(s):
    out = []
    for m in re.findall(r"[0-9][0-9,]*(?:\.[0-9]+)?", s or ""):
        try:
            out.append(float(m.replace(",", "")))
        except ValueError:
            pass
    return out


def number_ok(value, quote):
    if value is None:
        return True
    try:
        v = float(value)
    except (TypeError, ValueError):
        return False
    return any(abs(n - v) <= max(0.5, abs(v) * 0.005) for n in _numbers(quote))


def _locate(quote, lines_sq, hay):
    """Return the real document text a quote refers to, or None.

    Exact (whitespace-insensitive) matches return the quote itself. Otherwise the best
    fuzzy-matching document line is returned, so numbers are checked against what the
    document really says, not against the AI's version of it."""
    if not quote:
        return None
    q = _squash(quote)
    if len(q) < 4:
        return None
    if q in hay:
        return q
    return _fuzzy(q, lines_sq)


def _fuzzy(q, lines_sq):
    best, score = None, 0
    for i, ln in enumerate(lines_sq):
        sc = fuzz.partial_ratio(q, ln) if len(q) <= len(ln) else fuzz.partial_ratio(ln, q)
        if sc > score:
            best, score = i, sc
    if best is None or score < THRESHOLD:
        return None
    window = lines_sq[best] + (" " + lines_sq[best + 1] if best + 1 < len(lines_sq) else "")
    return window


def verify(ext: dict, pages) -> tuple[dict, dict]:
    from .textutil import lines_of
    hay = _squash("\n".join(p["text"] for p in pages))
    lines_sq = [_squash(ln) for _, ln in lines_of(pages)]
    kept, dropped, fuzzy = {}, [], set()

    def ok(item, num_attr, key=None):
        real = _locate(item.get("quote"), lines_sq, hay)
        if real is None:
            return False
        good = number_ok(item.get(num_attr) if num_attr else None, real)
        if good and key and _squash(item.get("quote") or "") not in hay:
            fuzzy.add(key)   # matched only approximately: shown as low confidence
        return good

    for k, v in ext.items():
        if k == "doc_type":
            kept[k] = v
            continue
        if isinstance(v, list):
            good = [it for it in v if isinstance(it, dict) and ok(it, LIST_NUMERIC.get(k), k)]
            if len(good) < len(v):
                dropped.append(k)
            if good:
                kept[k] = good
        elif isinstance(v, dict):
            if ok(v, NUMERIC.get(k), k):
                kept[k] = v
            else:
                dropped.append(k)
    return kept, {"dropped": dropped, "fuzzy": sorted(fuzzy)}


def merge(ai: dict, offline: dict) -> dict:
    """AI values win when verified; offline values fill the gaps."""
    out = dict(offline)
    for k, v in ai.items():
        if v not in (None, [], {}):
            out[k] = v
    return out
