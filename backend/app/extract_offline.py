"""Rule-based extractor. Works with no internet and no API key.

It is used (a) as the fallback when the AI is unavailable and (b) to fill any
field the AI missed. Every value carries the exact line it came from.
"""
import re
from .textutil import AMT, NUM, lines_of, money, full_text

I = re.IGNORECASE


def _first(lines, rx, need=None, skip=None):
    for pg, ln in lines:
        if need and not re.search(need, ln, I):
            continue
        if skip and re.search(skip, ln, I):
            continue
        m = re.search(rx, ln, I)
        if m:
            return m, ln, pg
    return None, None, None


def _amount_after(ln, start_rx):
    m = re.search(start_rx, ln, I)
    if not m:
        return None
    a = re.search(AMT, ln[m.end():], I)
    return money(a.group(1)) if a else None


def detect_type(text: str) -> str:
    t = text.lower()
    ins = sum(k in t for k in ["sum insured", "policyholder", "insured person", "insurer", "waiting period", "co-payment", "room rent"])
    loan = sum(k in t for k in ["loan", "borrower", "lender", "emi", "repay", "interest", "disburs"])
    return "insurance" if ins >= 3 and ins >= loan / 2 else "loan"


# ---------------------------------------------------------------------- loans
FEE_RX = r"(processing fee|processing charge|platform fee|convenience fee|documentation charge|onboarding fee|service fee|login fee|verification fee|gst on)"
NOT_UPFRONT = r"(late|penal|overdue|foreclos|prepay|bounce|dishonour|delay|cancellation)"
PERM_MAP = [
    ("contacts", r"(contact list|contacts|phone ?book|address book)"),
    ("call_logs", r"(call logs?|call history|call records)"),
    ("sms", r"(\bsms\b|text messages)"),
    ("files", r"(gallery|photos|media|files|storage)"),
]


def extract_loan(lines):
    e = {"doc_type": "loan"}

    # lender / app ------------------------------------------------------
    m, ln, pg = _first(lines, r"^(?:lender|lending partner|name of (?:the )?(?:lender|regulated entity|re)|regulated entity|financier)\s*(?:name)?\s*[:\-]\s*(.+)$")
    if m:
        name = m.group(1).strip().rstrip(".")
        vague = re.search(r"(as assigned|from time to time|one or more|partner(s)? of the platform|our partners|to be (decided|assigned))", name, I)
        e["lender_name"] = {"value": None if vague else name, "quote": ln, "page": pg, "vague": bool(vague)}
    m, ln, pg = _first(lines, r"^(?:app|platform|app name|digital lending app|dla)\s*(?:name)?\s*[:\-]\s*([A-Za-z0-9][\w .&-]{1,40})$")
    if m:
        e["app_name"] = {"value": m.group(1).strip(), "quote": ln, "page": pg}

    # amounts -------------------------------------------------------------
    m, ln, pg = _first(lines, r"(loan amount|sanctioned amount|amount of loan|loan sanctioned|principal amount|credit limit|purchase amount|amount financed)[^0-9₹]{0,40}" + AMT,
                       skip=r"(per cent of|% of (the )?loan amount|on the loan amount)")
    if m:
        e["sanctioned_amount"] = {"value": money(m.group(2)), "quote": ln, "page": pg}

    m, ln, pg = _first(lines, r"(net disbursed|net disbursal|amount disbursed|disbursed amount|amount to be disbursed|net amount (?:credited|disbursed|paid)|you will receive|disbursal amount)[^0-9₹]{0,40}" + AMT)
    if m:
        e["net_disbursed"] = {"value": money(m.group(2)), "quote": ln, "page": pg}

    deds = []
    for pg, ln in lines:
        if re.search(FEE_RX, ln, I) and not re.search(NOT_UPFRONT, ln, I):
            amts = [money(a) for a in re.findall(AMT, ln, I)]
            amts = [a for a in amts if a]
            if amts:
                name = re.search(FEE_RX, ln, I).group(1)
                deds.append({"name": name.strip().capitalize(), "amount": amts[-1], "quote": ln, "page": pg})
    if deds:
        e["deductions"] = deds

    # rates ----------------------------------------------------------------
    m, ln, pg = _first(lines, r"(annual percentage rate|\bAPR\b)[^0-9]{0,60}?" + NUM + r"\s*%")
    if m:
        e["stated_apr"] = {"value": float(m.group(2)) / 100, "quote": ln, "page": pg}

    m, ln, pg = _first(lines, r"(rate of interest|interest rate|interest)[^0-9%]{0,30}?" + NUM + r"\s*%\s*(?:\(?flat\)?\s*)?(per annum|p\.?\s?a\.?|per year|annual|yearly|per month|p\.?\s?m\.?|monthly|a month|per day|daily|a day)",
                       skip=r"(annual percentage rate|\bAPR\b|penal|late|overdue)")
    if m:
        val = float(m.group(2)) / 100
        per = m.group(3).lower()
        period = "day" if ("day" in per or "daily" in per) else ("month" if ("month" in per or "p.m" in per or "pm" == per.replace(".", "").replace(" ", "")) else "year")
        annual = val * (365 if period == "day" else 12 if period == "month" else 1)
        e["interest"] = {"value": annual, "raw": val, "period": period, "flat": bool(re.search(r"\bflat\b", ln, I)),
                         "quote": ln, "page": pg}

    # tenure / repayment ---------------------------------------------------
    m, ln, pg = _first(lines, r"(tenure|loan term|term of (?:the )?loan|repayment period|loan period|duration)[^0-9]{0,30}" + NUM + r"\s*(days?|months?|years?)")
    if m:
        n = float(m.group(2)); unit = m.group(3).lower()
        days = n if unit.startswith("day") else n * 30 if unit.startswith("month") else n * 365
        e["tenure"] = {"days": days, "months": n if unit.startswith("month") else (n * 12 if unit.startswith("year") else None),
                       "quote": ln, "page": pg}

    m, ln, pg = _first(lines, r"(EMI amount|monthly instal+ment amount|instal+ment amount|\bEMI\b|monthly instal+ment)[^0-9₹]{0,30}" + AMT,
                       skip=r"(bounce|late|penal|e-?mandate|nach|up to|maximum)")
    if m:
        e["emi"] = {"amount": money(m.group(2)), "quote": ln, "page": pg}
        m2, ln2, pg2 = _first(lines, r"(number of (?:EMIs|instal+ments)|no\.? of (?:EMIs|instal+ments)|total (?:EMIs|instal+ments))[^0-9]{0,20}" + NUM)
        if m2:
            e["emi"]["count"] = int(float(m2.group(2)))
        else:
            m3, _, _ = _first(lines, NUM + r"\s*(?:equated monthly instal+ments|EMIs|monthly instal+ments|instal+ments)")
            if m3:
                e["emi"]["count"] = int(float(m3.group(1)))

    m, ln, pg = _first(lines, r"(total amount payable|total repayment amount|total repayment|total amount repayable|total repayable|amount repayable|total amount to be (?:re)?paid|repayment amount)[^0-9₹]{0,40}" + AMT)
    if m:
        e["total_repayment"] = {"value": money(m.group(2)), "quote": ln, "page": pg}

    # due date of a single repayment ("repay ... on day 60")
    m, ln, pg = _first(lines, r"(?:on|by|within|after)\s+(?:day\s+)?" + NUM + r"\s*(?:days?)?\s*(?:from|of|after)\s*(?:the\s*)?(?:date of\s*)?disburs")
    if m and "tenure" not in e:
        e["tenure"] = {"days": float(m.group(1)), "months": None, "quote": ln, "page": pg}

    # permissions --------------------------------------------------------
    perms = []
    for pg, ln in lines:
        if re.search(r"(access|permission|collect|read|upload)", ln, I) and not re.search(r"(not|never|shall not|will not|won't)\s+(?:\w+\s+){0,3}(access|collect|read)", ln, I):
            for key, rx in PERM_MAP:
                if re.search(rx, ln, I) and key not in [p["name"] for p in perms]:
                    perms.append({"name": key, "quote": ln, "page": pg})
    if perms:
        e["permissions"] = perms

    # auto-debit -----------------------------------------------------------
    m, ln, pg = _first(lines, r"(e-?mandate|\bNACH\b|auto-?debit|standing instruction|autopay)",
                       skip=r"(bounce|dishono|failed|return charge)")
    if m:
        mx = _amount_after(ln, r"(up to|upto|maximum|max\.?|limit of|not exceeding)")
        capped = mx is not None
        if mx is None:
            a = re.findall(AMT, ln, I)
            mx = money(a[-1]) if a else None
        e["autodebit"] = {"max_amount": mx, "capped": capped, "quote": ln, "page": pg}

    # cooling off ---------------------------------------------------------
    m, ln, pg = _first(lines, r"(cooling[- ]?off|look[- ]?up period|free[- ]?look)")
    if m:
        d = re.search(NUM + r"\s*(?:\(\w+\)\s*)?days?", ln, I)
        e["cooling_off"] = {"days": float(d.group(1)) if d else None, "quote": ln, "page": pg}

    m, ln, pg = _first(lines, r"key facts? statement")
    if m:
        e["kfs"] = {"quote": ln, "page": pg}

    # penal charges -------------------------------------------------------
    for pg, ln in lines:
        if re.search(r"(penal|late payment|overdue charge|delayed payment|late fee)", ln, I) and re.search(r"(%|₹|Rs)", ln, I):
            full = bool(re.search(r"(on the (?:entire |whole |full |total )?(?:loan|sanctioned) amount|entire (?:loan|outstanding)|whole loan|full loan|total outstanding loan|principal amount)", ln, I)) \
                and not re.search(r"(overdue (?:amount|instal+ment|EMI)|unpaid (?:amount|instal+ment|EMI)|missed (?:EMI|instal+ment))", ln, I)
            comp = bool(re.search(r"compound", ln, I))
            e["penal"] = {"on_full_loan": full, "compounding": comp, "quote": ln, "page": pg}
            if full or comp:
                break

    vag = []
    for pg, ln in lines:
        if re.search(r"(as applicable|other charges|any other (?:fees|charges)|at (?:its|the lender's|the platform's) (?:sole )?discretion|from time to time|as may be (?:decided|determined))", ln, I) \
                and re.search(r"(charge|fee|cost|levy|levied)", ln, I):
            vag.append({"quote": ln, "page": pg})
    if vag:
        e["vague_charges"] = vag[:3]
    return e


# ---------------------------------------------------------------------- insurance
SUBLIMIT_RX = r"(cataract|knee|hip|joint replacement|hernia|hysterectomy|kidney stone|gall ?bladder|piles|sinus|tonsil|cancer|modern treatment|maternity|ambulance)"


def extract_insurance(lines):
    e = {"doc_type": "insurance"}
    m, ln, pg = _first(lines, r"sum insured[^0-9₹]{0,40}" + AMT, skip=r"(of (?:the )?sum insured|% of sum)")
    if m:
        e["sum_insured"] = {"value": money(m.group(1)), "quote": ln, "page": pg}
    m, ln, pg = _first(lines, r"(annual premium|premium)[^0-9₹]{0,40}" + AMT)
    if m:
        e["premium"] = {"value": money(m.group(2)), "quote": ln, "page": pg}
    m, ln, pg = _first(lines, r"pre-?existing[^.]{0,160}?" + NUM + r"\s*(months?|years?)")
    if m:
        n = float(m.group(1)); unit = m.group(2).lower()
        e["ped_wait"] = {"months": n if unit.startswith("month") else n * 12, "quote": ln, "page": pg}
    m, ln, pg = _first(lines, r"room rent")
    if m:
        p = re.search(NUM + r"\s*%\s*of\s*(?:the\s*)?sum insured", ln, I)
        a = re.search(AMT, ln, I)
        e["room_rent"] = {"pct": float(p.group(1)) if p else None, "amount": money(a.group(1)) if a else None, "quote": ln, "page": pg}
    m, ln, pg = _first(lines, r"co-?pay(?:ment)?[^.]{0,80}?" + NUM + r"\s*%")
    if m:
        e["copay"] = {"pct": float(m.group(1)), "quote": ln, "page": pg}
    subs = []
    for pg, ln in lines:
        if re.search(SUBLIMIT_RX, ln, I):
            a = re.search(AMT, ln, I)
            if a and re.search(r"(up to|upto|limit|maximum|capped|sub-?limit)", ln, I):
                name = re.split(r"[:\-–]|up to|upto", ln, maxsplit=1, flags=I)[0].strip(" •-0123456789.)")
                subs.append({"name": name[:40] or "Treatment", "amount": money(a.group(1)), "quote": ln, "page": pg})
    if subs:
        e["sublimits"] = subs
    excl, inside = [], False
    for pg, ln in lines:
        if re.search(r"^(?:[0-9.]+\s*)?(?:permanent |specific |general |standard )?exclusions\b", ln, I):
            inside = True
            continue
        if inside:
            if re.match(r"^(?:[-•*]|\(?[a-z0-9]{1,2}[.)])\s+", ln, I):
                excl.append({"text": re.sub(r"^(?:[-•*]|\(?[a-z0-9]{1,2}[.)])\s+", "", ln, flags=I), "quote": ln, "page": pg})
            elif len(excl) > 0:
                inside = False
    if excl:
        e["exclusions"] = excl[:8]
    m, ln, pg = _first(lines, r"customer information sheet")
    if m:
        e["cis"] = {"quote": ln, "page": pg}
    return e


def extract(pages, mode="auto"):
    lines = lines_of(pages)
    kind = detect_type(full_text(pages)) if mode == "auto" else mode
    return extract_insurance(lines) if kind == "insurance" else extract_loan(lines)
