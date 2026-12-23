"""Splits a document into numbered clauses (C01, C02 ...) with page numbers, and tags each
clause with the kinds of terms it contains. Every later feature (terms table, clause graph,
simulator, Q&A) points back to these clause IDs."""
import re

from .textutil import lines_of

I = re.IGNORECASE

DATE_RX = r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s+\d{4}\b|\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"

# Order matters: the first match is the clause's primary type.
TYPES = [
    ("stated_apr", r"(annual percentage rate|\bAPR\b)\s*(\(APR\))?\s*[:\-]?\s*[0-9]"),
    ("bounce", r"(bounce|dishono|failed (auto-?debit|nach)|nach return|cheque return)"),
    ("late_fee", r"(late (payment )?(fee|charge)|delayed payment charge)"),
    ("penal", r"(penal (interest|charge)|overdue interest|default interest)"),
    ("cooling_off", r"(cooling[- ]?off|look[- ]?up period|free[- ]?look)"),
    ("foreclosure", r"(foreclos|pre-?payment|prepay|pre-?closure|part-?payment|early repayment)"),
    ("permissions", r"(access|permission).{0,80}(contact|call log|gallery|photos|\bsms\b|files|storage)"),
    ("recovery", r"(recover|collection|agents|family members|references)"),
    ("default", r"(fails? to pay|failure to pay|shall be in default|event of default|deemed to be in default|is not paid)"),
    ("autodebit", r"(e-?mandate|\bNACH\b|auto-?debit|standing instruction|autopay)"),
    ("other_charges", r"(as applicable|other charges|any other (fees|charges)|at (?:its|the lender's|the platform's) (?:sole )?discretion|as (?:may be )?decided)"),
    ("fee_schedule", r"(schedule of charges|annexure|all (the )?(fees|charges)( and charges)? payable|key facts? statement)"),
    ("rate_reset", r"(floating|repo rate|\bMCLR\b|\bEBLR\b|rate of interest changes|interest reset)"),
    ("upfront_fee", r"(processing fee|processing charge|platform fee|convenience fee|documentation charge|onboarding fee|gst on processing)"),
    ("disbursal", r"(net disburs|amount disbursed|disbursed amount)"),
    ("repayment", r"(total (amount )?(payable|repay)|repayment amount|emi amount|instal+ment amount)"),
    ("interest", r"(rate of interest|interest rate)"),
    ("lender", r"^(lender|lending partner|name of (the )?lender|regulated entity|financier)\b"),
    ("loan_amount", r"(loan amount|purchase amount|amount of loan|principal amount)"),
    ("tenure", r"(tenure|number of instal+ments|repayment period)"),
    ("date", DATE_RX),
]


def _is_heading(text):
    t = text.strip()
    if re.match(r"^([-•*▪●]|\(?[a-z]\))\s", t):   # list items are content, not headings
        return False
    if len(t) > 48 or t.endswith((".", ";")):
        return False
    if re.search(r":\s*\S", t) or re.search(r"[₹%]|\d{3,}", t):
        return False
    return True


def segment(pages):
    """-> list of {id, page, text, section, types, primary}"""
    out, section, n = [], None, 0
    for pg, line in lines_of(pages):
        if _is_heading(line):
            section = re.sub(r"^[0-9.]+\s*", "", line)
            continue
        n += 1
        types = [k for k, rx in TYPES if re.search(rx, line, I)]
        out.append({"id": f"C{n:02d}", "page": pg, "text": line, "section": section,
                    "types": types, "primary": types[0] if types else None})
    return out


def find(clauses, kind, avoid=()):
    """Best clause for a kind: primary match first, then any match not dominated by `avoid` kinds."""
    for c in clauses:
        if c["primary"] == kind:
            return c
    for c in clauses:
        if kind in c["types"] and not any(a in c["types"] for a in avoid):
            return c
    for c in clauses:
        if kind in c["types"]:
            return c
    return None


def by_quote(clauses, quote):
    """Clause that contains a quote (whitespace-insensitive)."""
    if not quote:
        return None
    q = re.sub(r"\s+", " ", quote).strip().lower()
    for c in clauses:
        t = re.sub(r"\s+", " ", c["text"]).lower()
        if q in t or t in q:
            return c
    return None
