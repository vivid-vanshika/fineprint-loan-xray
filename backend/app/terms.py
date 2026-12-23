"""The extracted-terms table: every term with its value, status (found / low / not_found)
and the clause + page it came from."""
import re

from . import clauses as cl
from .i18n import fmt_inr, fmt_pct
from .textutil import AMT, money

I = re.IGNORECASE

LABELS = {
    "lender": ("Lender", "लेंडर (लोन देने वाला)"),
    "app": ("Lending app", "लोन ऐप"),
    "loan_amount": ("Loan amount", "लोन राशि"),
    "upfront_fees": ("Upfront fees deducted", "पहले काटी गई फीस"),
    "net_disbursed": ("Net amount received", "असल में मिलने वाली राशि"),
    "interest": ("Interest rate", "ब्याज दर"),
    "rate_type": ("Rate type", "दर का प्रकार"),
    "tenure": ("Tenure", "अवधि"),
    "emi": ("EMI", "EMI (किस्त)"),
    "emi_count": ("Number of instalments", "किस्तों की संख्या"),
    "total_repayment": ("Total repayment", "कुल चुकाने की राशि"),
    "stated_apr": ("APR stated by lender", "लेंडर द्वारा बताया गया APR"),
    "late_fee": ("Late-payment fee", "लेट पेमेंट फीस"),
    "penal": ("Penal interest / charges", "पेनल ब्याज / शुल्क"),
    "bounce": ("Bounce charge", "बाउंस चार्ज"),
    "foreclosure": ("Foreclosure / prepayment", "फ़ोरक्लोज़र / प्रीपेमेंट"),
    "autodebit": ("Auto-debit mandate", "ऑटो-डेबिट मैंडेट"),
    "cooling_off": ("Cooling-off period", "कूलिंग-ऑफ़ अवधि"),
    "kfs": ("Key Facts Statement", "Key Facts Statement (KFS)"),
    "contact_access": ("Phone data access", "फ़ोन डेटा एक्सेस"),
    "dates": ("Important dates", "ज़रूरी तारीखें"),
}

GROUPS = [
    ("parties", ("Parties", "पक्ष"), ["lender", "app"]),
    ("money", ("Money", "पैसा"), ["loan_amount", "upfront_fees", "net_disbursed", "total_repayment"]),
    ("pricing", ("Interest and repayment", "ब्याज और भुगतान"), ["interest", "rate_type", "stated_apr", "tenure", "emi", "emi_count", "dates"]),
    ("charges", ("Charges if things go wrong", "गड़बड़ होने पर शुल्क"), ["late_fee", "penal", "bounce", "foreclosure"]),
    ("rights", ("Permissions and rights", "अनुमतियाँ और अधिकार"), ["autodebit", "cooling_off", "kfs", "contact_access"]),
]


def L(en, hi=None):
    return {"en": en, "hi": hi if hi is not None else en}


def _cat(*parts):
    parts = [p if isinstance(p, dict) else L(p) for p in parts if p]
    return {lang: " ".join(p[lang] for p in parts).strip() for lang in ("en", "hi")}


def _rule_text(rule):
    if not rule:
        return None
    v = fmt_pct(rule["value"], 2) if rule["kind"] == "pct" else fmt_inr(rule["value"])
    per = {"day": L("per day", "प्रतिदिन"), "month": L("per month", "प्रति माह"), "year": L("per year", "प्रति वर्ष"),
           "event": L("each time", "हर बार")}.get(rule["per"])
    base = {"loan": L("of the loan amount", "लोन राशि का"), "overdue": L("of the overdue amount", "बकाया राशि का"),
            "principal_outstanding": L("of principal outstanding", "बकाया मूलधन का")}.get(rule["base"]) if rule["kind"] == "pct" else None
    if rule["kind"] == "pct":
        out = _cat(base, v, per) if base else _cat(v, per)
        out["en"] = " ".join(x for x in [v, (base or {}).get("en"), (per or {}).get("en")] if x)
    else:
        out = _cat(v, per)
    if rule.get("compounding"):
        out = {"en": out["en"] + ", compounding", "hi": out["hi"] + ", चक्रवृद्धि"}
    return out


def _conflict(pages_lines, rx):
    """True if the same kind of amount is stated with two different values."""
    vals = set()
    for _, ln in pages_lines:
        if re.match(rx, ln, I):
            a = re.search(AMT, ln, I)
            if a:
                vals.add(money(a.group(1)))
    return len(vals) > 1


def build(ext, cls, sim, money_, low_pages, fuzzy_keys, lines):
    """Returns (terms list, set of term keys that are low confidence)."""
    T = {}

    def put(key, value, src=None, status=None, clause=None):
        c = clause or (cl.by_quote(cls, src.get("quote")) if isinstance(src, dict) else None)
        st = status or ("found" if value not in (None, "") else "not_found")
        if st == "found" and c and c["page"] in low_pages:
            st = "low"
        if isinstance(value, str):
            value = L(value)
        T[key] = {"key": key, "label": {"en": LABELS[key][0], "hi": LABELS[key][1]},
                  "value": value if st != "not_found" else None, "status": st,
                  "clause": c["id"] if c else None, "page": c["page"] if c else None,
                  "quote": c["text"] if c else None}

    def fz(key, k2=None):
        return "low" if (k2 or key) in fuzzy_keys else None

    ln = ext.get("lender_name") or {}
    vague = not ln.get("value") or ln.get("vague")
    put("lender", None if vague else ln.get("value"), ln, "not_found" if vague else fz("lender_name"))
    if ln and vague and ln.get("quote"):  # keep the evidence of a vague lender line
        T["lender"].update(status="not_found", clause=(cl.by_quote(cls, ln["quote"]) or {}).get("id"),
                           quote=ln["quote"], note={"en": "Only 'as assigned' wording, no named bank or NBFC",
                                                    "hi": "सिर्फ़ 'as assigned' लिखा है, किसी बैंक/NBFC का नाम नहीं"})
    app = ext.get("app_name") or {}
    put("app", app.get("value"), app, fz("app_name"))

    sa = ext.get("sanctioned_amount") or {}
    st = "low" if _conflict(lines, r"(loan amount|purchase amount|amount of loan)") else fz("sanctioned_amount")
    put("loan_amount", fmt_inr(sa["value"]) if sa.get("value") else None, sa, st)
    deds = ext.get("deductions") or []
    if deds:
        put("upfront_fees", fmt_inr(sum(d["amount"] for d in deds)), deds[0], fz("deductions"))
    else:
        put("upfront_fees", None)
    nd = ext.get("net_disbursed") or {}
    if nd.get("value"):
        put("net_disbursed", fmt_inr(nd["value"]), nd, fz("net_disbursed"))
    elif money_.get("received") and deds:
        put("net_disbursed", L(fmt_inr(money_["received"]) + " (calculated)", fmt_inr(money_["received"]) + " (गणना से)"), deds[0])
    else:
        put("net_disbursed", None)
    tr = ext.get("total_repayment") or {}
    if tr.get("value"):
        put("total_repayment", fmt_inr(tr["value"]), tr, fz("total_repayment"))
    elif money_.get("total_repay") and (ext.get("emi") or {}).get("count"):
        put("total_repayment", L(fmt_inr(money_["total_repay"]) + " (calculated)", fmt_inr(money_["total_repay"]) + " (गणना से)"), ext["emi"])
    else:
        put("total_repayment", None)

    it = ext.get("interest") or {}
    if it.get("raw") is not None:
        per = {"day": L("per day", "प्रतिदिन"), "month": L("per month", "प्रति माह"), "year": L("per year", "प्रति वर्ष")}[it["period"]]
        v = _cat(fmt_pct(it["raw"], 2), per, L("(flat)", "(फ़्लैट)") if it.get("flat") else None)
        put("interest", v, it, fz("interest"))
    else:
        put("interest", None)
    rt = sim.get("rate_type", {})
    if rt.get("status") == "found":
        put("rate_type", {"floating": L("Floating", "फ्लोटिंग"), "fixed": L("Fixed", "फ़िक्स्ड")}[rt["value"]], None, "found",
            next((c for c in cls if c["id"] == rt.get("clause")), None))
    else:
        put("rate_type", None)
    sp = ext.get("stated_apr") or {}
    put("stated_apr", fmt_pct(sp["value"], 1) if sp.get("value") is not None else None, sp, fz("stated_apr"))
    te = ext.get("tenure") or {}
    if te.get("months"):
        put("tenure", L(f"{int(te['months'])} months", f"{int(te['months'])} महीने"), te, fz("tenure"))
    elif te.get("days"):
        put("tenure", L(f"{int(te['days'])} days", f"{int(te['days'])} दिन"), te, fz("tenure"))
    else:
        put("tenure", None)
    em = ext.get("emi") or {}
    st = "low" if _conflict(lines, r"(emi amount|instal+ment amount)") else fz("emi")
    put("emi", fmt_inr(em["amount"]) if em.get("amount") else None, em, st)
    if em.get("count"):
        c = next((c for c in cls if re.search(r"(number of|no\.? of) (emis|instal+ments)", c["text"], I)), None)
        put("emi_count", str(em["count"]), None, "found", c)
    else:
        put("emi_count", None)
    date_cls = [c for c in cls if "date" in c["types"] and re.search(r"(date|due|first emi)", c["text"], I)]
    if date_cls:
        put("dates", "; ".join(c["text"] for c in date_cls[:3]), None, "found", date_cls[0])
    else:
        put("dates", None)

    for key in ("late_fee", "penal", "bounce"):
        s = sim.get(key, {})
        c = next((c for c in cls if c["id"] == s.get("clause")), None)
        put(key, _rule_text(s.get("rule")) if s.get("status") == "found" else (L(c["text"]) if c else None),
            None, s.get("status", "not_found"), c)
    fc = sim.get("foreclosure", {})
    c = next((c for c in cls if c["id"] == fc.get("clause")), None)
    if fc.get("status") == "not_found":
        put("foreclosure", None)
    elif not fc.get("allowed"):
        put("foreclosure", L("Not permitted", "अनुमति नहीं"), None, "found", c)
    else:
        v = (L("No charge", "कोई शुल्क नहीं") if fc.get("rule") and fc["rule"]["value"] == 0 else _rule_text(fc.get("rule")) or L(c["text"]))
        if fc.get("lock_in"):
            v = {"en": v["en"] + f" (allowed after {fc['lock_in']} months/EMIs)", "hi": v["hi"] + f" ({fc['lock_in']} महीने/EMI के बाद)"}
        put("foreclosure", v, None, fc.get("status"), c)

    ad = ext.get("autodebit") or {}
    if ad.get("max_amount") and ad.get("capped"):
        put("autodebit", L("Up to " + fmt_inr(ad["max_amount"]), fmt_inr(ad["max_amount"]) + " तक"), ad)
    elif ad.get("max_amount"):
        put("autodebit", L(fmt_inr(ad["max_amount"]) + " per instalment", fmt_inr(ad["max_amount"]) + " प्रति किस्त"), ad)
    else:
        put("autodebit", L("Stated", "बताया गया") if ad else None, ad)
    co = ext.get("cooling_off") or {}
    put("cooling_off", L(f"{int(co['days'])} day{'s' if int(co['days']) != 1 else ''}", f"{int(co['days'])} दिन") if co.get("days") else (L("Stated", "बताया गया") if co else None), co)
    kfs = ext.get("kfs")
    put("kfs", L("Included", "शामिल है") if kfs else None, kfs)
    perms = ext.get("permissions") or []
    put("contact_access", ", ".join(p["name"].replace("_", " ") for p in perms) if perms else None,
        perms[0] if perms else None)

    out = []
    for gid, glabel, keys in GROUPS:
        out.append({"group": gid, "label": {"en": glabel[0], "hi": glabel[1]}, "items": [T[k] for k in keys if k in T]})
    low = {k for k, v in T.items() if v["status"] == "low"}
    return out, low
