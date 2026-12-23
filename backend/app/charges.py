"""Turns charge clauses into exact rules the scenario simulator can calculate with.

A rule is only produced when its numbers and basis are stated clearly. Anything unclear is
reported as low confidence and is not used in calculations."""
import re

from .textutil import AMT, money
from . import clauses as cl

I = re.IGNORECASE


def parse_rule(text):
    """'2% per day on the loan amount' -> {kind: pct, value: 0.02, per: day, base: loan, compounding: False}"""
    pct = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%", text)
    flat = re.search(AMT, text, I)
    if pct:
        kind, value = "pct", float(pct.group(1)) / 100
    elif flat:
        kind, value = "flat", money(flat.group(1))
    else:
        return None
    per = None
    if re.search(r"(per day|a day|daily|each day|every day|per diem)", text, I):
        per = "day"
    elif re.search(r"(per month|a month|monthly|each month|every month|month of delay|p\.\s?m\.)", text, I):
        per = "month"
    elif re.search(r"(per annum|p\.\s?a\.|per year|a year)", text, I):
        per = "year"
    elif re.search(r"(per|for each|for every|each)\s+(missed|dishono|failed|bounce|presentation|instance|emi|instal+ment|attempt|occasion)", text, I) \
            or re.search(r"(for each|for every)\s+\w+\s+(not paid|missed|dishono)", text, I):
        per = "event"
    base = None
    if re.search(r"(principal outstanding|outstanding principal)", text, I):
        base = "principal_outstanding"
    elif re.search(r"(overdue (instal+ment|amount|emi)|unpaid (amount|instal+ment|emi)|missed (emi|instal+ment)|on the overdue)", text, I):
        base = "overdue"
    elif re.search(r"((entire|whole|full|total) (outstanding|loan)|outstanding loan|on the loan amount|sanctioned amount|loan amount)", text, I):
        base = "loan"
    if kind == "pct" and base is None:
        base = None  # a percentage of an unstated amount can't be calculated
    return {"kind": kind, "value": value, "per": per, "base": base,
            "compounding": bool(re.search(r"compound", text, I)), "text": text}


def _rule_status(rule):
    if not rule:
        return "low"
    if rule["kind"] == "pct" and (rule["base"] is None or rule["per"] is None):
        return "low"
    if rule["kind"] == "flat" and rule["per"] is None:
        rule["per"] = "event"
    return "found"


def _item(clause, rule=None, status=None, **extra):
    if clause is None:
        return {"status": "not_found"}
    out = {"status": status or "found", "clause": clause["id"], "page": clause["page"], "quote": clause["text"]}
    if rule is not None:
        out["rule"] = rule
    out.update(extra)
    return out


def foreclosure(clause):
    if clause is None:
        return {"status": "not_found"}
    t = clause["text"]
    allowed, lock_in = True, 0
    lk = re.search(r"(after|first)\s+([0-9]+)\s*(emis?|instal+ments|months)", t, I)
    if lk:
        lock_in = int(lk.group(2))
    if re.search(r"not (permitted|allowed)", t, I) and not lk and not re.search(r"thereafter", t, I):
        allowed = False
    if re.search(r"\bno (foreclosure|prepayment|pre-?closure)[\w\s-]*charges?\b", t, I):
        rule = {"kind": "pct", "value": 0.0, "per": "event", "base": "principal_outstanding", "compounding": False, "text": t}
        return _item(clause, rule, "found", allowed=allowed, lock_in=lock_in)
    rule = parse_rule(t) if allowed else None
    if allowed and rule:
        rule["per"] = "event"
        if rule["kind"] == "pct" and rule["base"] is None:
            rule["base"] = "principal_outstanding" if re.search(r"outstanding", t, I) else None
    status = "found" if (not allowed or (rule and (rule["kind"] == "flat" or rule["base"]))) else "low"
    return _item(clause, rule, status, allowed=allowed, lock_in=lock_in)


def rate_type(cls, ext):
    reset = cl.find(cls, "rate_reset")
    it = ext.get("interest") or {}
    q = (it.get("quote") or "")
    if reset or re.search(r"floating|repo|mclr|eblr", q, I):
        c = reset or cl.by_quote(cls, q)
        method = None
        txt = " ".join(x["text"] for x in cls if "rate_reset" in x["types"])
        if re.search(r"emi will be kept (the )?same|tenure (will be )?adjusted|tenure adjusted", txt, I):
            method = "tenure"
        elif re.search(r"emi will (change|be revised)|revised emi", txt, I):
            method = "emi"
        return _item(c, None, "found", value="floating", reset_method=method)
    if re.search(r"\b(fixed|flat)\b", q, I):
        return _item(cl.by_quote(cls, q), None, "found", value="fixed")
    return {"status": "not_found"}


def sim_inputs(cls, ext, money_):
    """Everything the four scenarios need, each with a status and the clause it came from."""
    late_c = cl.find(cls, "late_fee")
    pen_c = cl.find(cls, "penal")
    if pen_c is late_c:
        pen_c = None
    bounce_c = cl.find(cls, "bounce")
    out = {}
    for key, c in (("late_fee", late_c), ("penal", pen_c), ("bounce", bounce_c)):
        if c is None:
            out[key] = {"status": "not_found"}
        else:
            r = parse_rule(c["text"])
            out[key] = _item(c, r, _rule_status(r))
    out["foreclosure"] = foreclosure(cl.find(cls, "foreclosure"))
    out["rate_type"] = rate_type(cls, ext)
    out["autodebit"] = _item(cl.find(cls, "autodebit", avoid=("bounce",)))
    out["default"] = _item(cl.find(cls, "default"))
    return out
