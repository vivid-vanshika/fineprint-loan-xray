"""The full pipeline.

redact -> clauses -> extract (rules, then optional AI) -> verify -> confidence
       -> exposure (code) -> rules/findings -> simulator inputs -> clause graph

`use_ai=False` returns in milliseconds; the website shows that first and then asks again
with `use_ai=True` in the background."""
from . import calc, charges, dla, extract_offline, graph, llm, rules, terms, verify
from . import clauses as cl
from .i18n import LANGS, M, fmt_inr, fmt_pct, t
from .redact import redact_pages
from .textutil import full_text, lines_of

LOW_OCR = 70  # page OCR confidence below this => values on that page are low confidence


def _money_display(m):
    d = {}
    if m.get("received") is not None and m.get("total_repay") is not None:
        d["line"] = t("money_line", received=fmt_inr(m["received"]), repay=fmt_inr(m["total_repay"]))
        if m.get("emi_count"):
            d["sub"] = t("money_emis", n=m["emi_count"], emi=fmt_inr(m["emi"]))
        elif m.get("days"):
            d["sub"] = t("money_days", days=m["days"])
    if m.get("advertised_amount") is not None and m.get("received") is not None and m["advertised_amount"] != m["received"]:
        d["advertised"] = t("advertised", what=fmt_inr(m["advertised_amount"]))
    if m.get("apr") is not None:
        d["apr_label"] = t("apr_label")
        d["apr_text"] = fmt_pct(m["apr"])
        d["apr_level"] = "red" if m["apr"] > rules.APR_RED else "amber" if m["apr"] > rules.APR_AMBER else "green"
    return d


def _summary(verdict, money_disp, flags):
    reds = [f for f in flags if f["severity"] == "red"]
    ambers = [f for f in flags if f["severity"] == "amber"]
    out = {}
    for lang in LANGS:
        end = "।" if lang == "hi" else "."
        parts = [verdict["title"][lang] + end]
        if money_disp.get("line"):
            line = money_disp["line"][lang]
            if money_disp.get("sub"):
                line += " (" + money_disp["sub"][lang] + ")"
            parts.append(line + end)
        if money_disp.get("apr_text"):
            parts.append(f"{M['apr_label'][lang]}: {money_disp['apr_text']}{end}")
        parts.append(M["summary_flags"][lang].format(n_red=len(reds), n_amber=len(ambers)))
        for f in (reds + ambers)[:4]:
            parts.append("• " + f["title"][lang])
        out[lang] = "\n".join(parts)
    return out


def _metric(value, status, clause=None, note=None):
    return {"value": value, "display": fmt_inr(value) if value is not None else None,
            "status": status if value is not None else ("low" if status == "low" else "not_found"),
            "clause": clause, "note": note}


def _exposure(ext, money, cls, low_keys):
    def cid(key):
        v = ext.get(key) or {}
        c = cl.by_quote(cls, v.get("quote")) if isinstance(v, dict) else None
        return c["id"] if c else None

    def st(*keys):
        return "low" if any(k in low_keys for k in keys) else "found"

    deds = ext.get("deductions") or []
    adv = _metric(money.get("advertised_amount"), st("loan_amount"), cid("sanctioned_amount"))
    net = _metric(money.get("received"), st("net_disbursed", "upfront_fees", "loan_amount"), cid("net_disbursed"))
    rep = _metric(money.get("total_repay"), st("total_repayment", "emi", "emi_count"), cid("total_repayment") or cid("emi"))
    cost = _metric(money.get("total_cost"), "found" if net["status"] == rep["status"] == "found" else "low")
    method = money.get("method")
    meth = {
        "emi_irr": {"en": "Monthly internal rate of return on the actual cash flows (amount received at the start, each EMI on its due date), multiplied by 12.",
                    "hi": "असल नकद प्रवाह (शुरुआत में मिली राशि, हर EMI उसकी तारीख पर) पर मासिक आंतरिक प्रतिफल दर × 12।"},
        "single_simple": {"en": "Borrowing cost divided by the amount received, scaled to a year: (cost ÷ received) × (365 ÷ days).",
                          "hi": "उधार की लागत ÷ मिली राशि, साल के हिसाब से: (लागत ÷ मिली राशि) × (365 ÷ दिन)।"},
    }.get(method)
    assumptions = [
        {"en": "Borrowing cost = total repayment − amount received. It includes interest and the upfront fees listed in the agreement.",
         "hi": "उधार की लागत = कुल भुगतान − मिली राशि। इसमें ब्याज और एग्रीमेंट में बताई गई पहले कटने वाली फीस शामिल हैं।"},
        {"en": "Late fees, penal interest and bounce charges are not included: they apply only if a payment is late (see Scenarios).",
         "hi": "लेट फीस, पेनल ब्याज और बाउंस चार्ज शामिल नहीं हैं: ये सिर्फ़ देरी होने पर लगते हैं (Scenarios देखें)।"},
        {"en": "Compare this APR with the APR in the lender's Key Facts Statement, which follows RBI's cash-flow method.",
         "hi": "इस APR की तुलना लेंडर के Key Facts Statement वाले APR से करें, जो RBI के नकद-प्रवाह तरीके पर आधारित है।"},
    ]
    for d in money.get("derived") or []:
        assumptions.append({"en": "Calculated, not stated: " + d, "hi": "गणना से निकाला गया: " + d})
    return {
        "advertised": adv, "received": net, "total_repay": rep, "cost": cost,
        "apr": {"value": money.get("apr"), "display": fmt_pct(money["apr"], 1) if money.get("apr") is not None else None,
                "status": "found" if money.get("apr") is not None and cost["status"] == "found" else ("low" if money.get("apr") is not None else "not_found"),
                "method": meth},
        "stated_apr": money.get("stated_apr"), "stated_rate": money.get("stated_rate"),
        "deductions": [{"name": d["name"], "amount": d["amount"], "display": fmt_inr(d["amount"]),
                        "clause": (cl.by_quote(cls, d["quote"]) or {}).get("id")} for d in deds],
        "interest_cost": (money["total_repay"] - money["advertised_amount"]) if money.get("total_repay") and money.get("advertised_amount") else None,
        "assumptions": assumptions, "days": money.get("days"), "emi": money.get("emi"), "emi_count": money.get("emi_count"),
    }


def _attach_clause_ids(flags, cls):
    for f in flags:
        c = f.get("clause")
        if c:
            hit = cl.by_quote(cls, c.get("quote"))
            if hit:
                c["id"] = hit["id"]
    return flags


def analyze(pages, mode="auto", use_ai=None):
    """use_ai: None = use AI if configured (old behaviour), False = rules only, True = AI if configured."""
    pages = [{"page": int(p.get("page", i + 1)), "text": p.get("text", ""), "ocr_conf": p.get("ocr_conf")}
             for i, p in enumerate(pages)]
    low_pages = {p["page"] for p in pages if p.get("ocr_conf") is not None and p["ocr_conf"] < LOW_OCR}
    red_pages, n_redacted = redact_pages(pages)
    if mode == "auto":
        mode = extract_offline.detect_type(full_text(red_pages))
    cls = cl.segment(red_pages)

    offline = extract_offline.extract(red_pages, mode)
    engine, note, dropped, fuzzy, model = "offline", None, [], set(), None
    ext = offline
    want_ai = llm.provider() is not None and use_ai is not False
    if want_ai:
        try:
            ai_raw = llm.extract(red_pages, mode, cls)
            ai_ok, stats = verify.verify(ai_raw, red_pages)
            dropped, fuzzy = stats["dropped"], set(stats.get("fuzzy", []))
            # a fuzzy AI value never replaces an exact rules-based one
            ai_ok = {k: v for k, v in ai_ok.items() if not (k in fuzzy and offline.get(k))}
            ext = verify.merge(ai_ok, offline)
            ext["doc_type"] = mode
            engine, model = "ai", llm.last_model
        except llm.LLMError as ex:
            note = str(ex)
    elif llm.provider() is None:
        note = "AI not configured: using the offline extractor"

    # values on low-OCR pages or matched only approximately are shown but never calculated with
    def on_low_page(v):
        return isinstance(v, dict) and v.get("page") in low_pages

    ext_calc = {k: v for k, v in ext.items() if k not in fuzzy and not on_low_page(v)}

    result = {"doc_type": mode, "engine": engine, "engine_model": model, "engine_note": note,
              "redactions": n_redacted, "dla": dla.info(), "ai_values_dropped": dropped,
              "clauses": [{k: c[k] for k in ("id", "page", "text", "section", "primary")} for c in cls],
              "pages": len(pages), "low_ocr_pages": sorted(low_pages)}

    if mode == "insurance":
        flags = rules.insurance_rules(ext_calc)
        money = {"sum_insured": (ext.get("sum_insured") or {}).get("value"), "premium": (ext.get("premium") or {}).get("value")}
        disp = {}
        if money["sum_insured"]:
            disp["line"] = t("ins_line", sum=fmt_inr(money["sum_insured"]), premium=fmt_inr(money["premium"]))
        flags = _attach_clause_ids(rules.sort_flags(flags), cls)
        v = rules.verdict(flags)
        result.update(verdict=v, money=money, money_display=disp, flags=flags, summary=_summary(v, disp, flags),
                      disclaimer=t("disclaimer"))
        return result

    money = calc.compute(ext_calc)
    flags = rules.loan_rules(ext_calc, money)
    sim = charges.sim_inputs(cls, ext_calc, money)
    for k, s in sim.items():
        if s.get("page") in low_pages and s.get("status") == "found":
            s["status"] = "low"
    lines = lines_of(red_pages)
    term_groups, low_keys = terms.build(ext, cls, sim, money, low_pages, fuzzy, lines)
    flags = _attach_clause_ids(rules.sort_flags(flags), cls)
    v = rules.verdict(flags)
    disp = _money_display(money)
    result.update(
        verdict=v, money=money, money_display=disp, flags=flags, summary=_summary(v, disp, flags),
        disclaimer=t("disclaimer"),
        terms=term_groups,
        exposure=_exposure(ext_calc, money, cls, low_keys),
        schedule=calc.schedule(ext_calc, money),
        sim=sim,
        graph=graph.build(cls, sim, money, flags),
    )
    return result
