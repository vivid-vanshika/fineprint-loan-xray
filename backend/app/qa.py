"""Evidence-grounded Q&A. Every answer points to one clause (ID + page) or says the
document doesn't say. Offline keyword matching answers instantly; the AI, when configured,
only sees the few most relevant clauses, which keeps it fast."""
import re

from . import clauses as cl
from . import llm
from .i18n import M

SYN = [
    (r"(\blate\b|\bder\b|\bderi\b|delay|देर|लेट|मोड़ा|મોડું|\blete\b|overdue|\bmiss)", ["late", "penal", "overdue", "delay"]),
    (r"(\bfee\b|fees|charge|shulk|शुल्क|फीस|ફી|ચાર્જ|kharcha|खर्च|\bcost\b|\bgst\b)", ["fee", "charge", "gst", "cost"]),
    (r"(interest|byaj|ब्याज|\bvyaj\b|વ્યાજ|\brate\b|\bapr\b)", ["interest", "rate", "apr", "annual percentage"]),
    (r"(cancel|\bband\b|\bradd\b|रद्द|રદ|वापस|\bexit\b|cooling|chhod|छोड़|છોડ|return)", ["cooling", "cancel", "exit", "look-up", "free look"]),
    (r"(foreclos|prepay|pre-pay|jaldi|जल्दी|pehle|पहले|close|બંધ|early)", ["foreclos", "prepay", "pre-pay", "part payment", "pre-closure"]),
    (r"(contact|sampark|संपर्क|સંપર્ક|permission|\bdata\b|privacy|photo|gallery|\bcall\b)", ["contact", "access", "permission", "data", "gallery", "call log"]),
    (r"(\bemi\b|kisht|किस्त|hapta|હપ્તો|instal|installment|monthly)", ["emi", "instal"]),
    (r"(lender|\bbank\b|\bnbfc\b|\bkaun\b|कौन|કોણ|company)", ["lender", "lending partner", "lending", "nbfc", "regulated entity", "financier"]),
    (r"(recover|vasooli|वसूली|agent|harass)", ["recover", "collection", "agent"]),
    (r"(bounce|बाउंस|dishono|mandate|nach|auto.?debit|\bkat\b|कट|કપા)", ["bounce", "dishono", "mandate", "nach", "auto-debit"]),
    (r"(claim|क्लेम|ક્લેમ)", ["claim", "cashless", "reimbursement", "intimat"]),
    (r"(\broom\b|kamra|कमर|किराय|રૂમ|ભાડ|\bicu\b)", ["room", "icu"]),
    (r"(\bwait\b|intezaar|इंतज़ार|pre-existing|purani|पुरानी|જૂની|\bold\b|illness|बीमारि|બીમારી|diabetes|\bbp\b)", ["waiting", "pre-existing"]),
    (r"(exclu|cover nahi|कवर नहीं|not covered|કવર નથી)", ["exclu", "not covered"]),
    (r"(co-?pay|को-पे)", ["co-pay", "copay", "co-payment"]),
    (r"(cataract|motiyabind|मोतियाबिंद|મોતિયો)", ["cataract"]),
    (r"(premium|प्रीमियम)", ["premium"]),
    (r"(\bdate\b|kab|कब|due|तारीख)", ["date", "due"]),
    (r"(floating|repo|rate change|दर बदल)", ["floating", "repo", "rate of interest changes"]),
]
STOP = {"what", "will", "agar", "kitna", "karun", "lagega", "does", "this", "kya", "mein", "hai", "have", "when",
        "with", "there", "they", "loan", "policy", "much", "pay", "how", "the", "can", "who", "which"}

NONE = {"en": "This document doesn't say.", "hi": "यह दस्तावेज़ इस बारे में कुछ नहीं कहता।",
        "gu": "આ દસ્તાવેજ આ વિશે કંઈ કહેતો નથી."}
FOUND = {"en": "Clause {c} on page {p} covers this:", "hi": "पेज {p} की शर्त {c} में इसका जवाब है:",
         "gu": "પાનું {p} ની શરત {c} માં આનો જવાબ છે:"}


def rank(clauses, question):
    q = question.lower()
    topic = []
    for rx, words in SYN:
        if re.search(rx, q, re.I):
            topic += words
    generic = [w for w in re.findall(r"[a-z]{4,}", q) if w not in STOP]
    scored = []
    for i, c in enumerate(clauses):
        l = ((c.get("section") or "") + " " + c["text"]).lower()
        t_score = sum(2 if len(s) > 5 else 1 for s in set(topic) if s in l)
        if topic and t_score == 0:
            continue
        score = t_score + 0.5 * sum(1 for w in set(generic) if w in l)
        if score > 0:
            scored.append((score, -i, c))
    scored.sort(reverse=True)
    return [c for _, _, c in scored]


def _offline(clauses, question, lang):
    ranked = rank(clauses, question)
    if not ranked:
        return {"found": False, "answer": NONE.get(lang, NONE["en"]), "clause": None, "page": None, "quote": None, "engine": "offline"}
    best = ranked[0]
    return {"found": True, "answer": FOUND.get(lang, FOUND["en"]).format(c=best["id"], p=best["page"]),
            "clause": best["id"], "page": best["page"], "quote": best["text"], "engine": "offline",
            "section": best.get("section"), "related": [c["id"] for c in ranked[1:3]]}


QA_SYSTEM = """You answer a borrower's question about ONE loan or insurance document, using ONLY the clauses given.
Each clause starts with its ID and page, like [C07 p2]. Reply in the requested language, in 1-3 short sentences a
first-time borrower understands, with rupee amounts when the clause gives them. Do not calculate anything that the
clause doesn't state. Return JSON: {"found": bool, "answer": str, "clause_id": "Cnn" | null}.
If none of the clauses answers the question, return found=false."""

LANG_NAME = {"en": "English", "hi": "Hindi (Devanagari script)", "gu": "Gujarati (Gujarati script)"}


def answer(pages, question, lang="en", clauses=None):
    clauses = clauses or cl.segment(pages)
    off = _offline(clauses, question, lang)
    if not llm.provider():
        return off
    ranked = rank(clauses, question)
    pool = ranked[:8] if ranked else clauses[:40]
    ctx = "\n".join(f"[{c['id']} p{c['page']}] {c['text']}" for c in pool)
    try:
        r = llm.call_json(QA_SYSTEM, f"Language: {LANG_NAME.get(lang, 'English')}\nQuestion: {question}\n\nCLAUSES:\n{ctx}", timeout=25)
    except llm.LLMError:
        return off
    if not r.get("found"):
        if off["found"] and ranked:
            return off  # keyword match exists: show the clause rather than nothing
        return {"found": False, "answer": NONE.get(lang, NONE["en"]), "clause": None, "page": None, "quote": None, "engine": "ai"}
    c = next((c for c in clauses if c["id"] == r.get("clause_id")), None)
    if not c:
        return off
    return {"found": True, "answer": r.get("answer", ""), "clause": c["id"], "page": c["page"], "quote": c["text"], "engine": "ai"}
