"""AI provider wrapper (Gemini or Claude). Returns parsed JSON or raises LLMError.

Choose with env vars:
  FINEPRINT_LLM = gemini | anthropic | none   (default: whichever key is set)
  GEMINI_API_KEY, GEMINI_MODEL (comma-separated fallback list)
  ANTHROPIC_API_KEY, ANTHROPIC_MODEL (default claude-haiku-5-5)
"""
import json
import os
import re

import httpx


class LLMError(Exception):
    pass


def provider():
    p = os.getenv("FINEPRINT_LLM", "").lower()
    if p in ("gemini", "anthropic", "none"):
        return None if p == "none" else p
    if os.getenv("GEMINI_API_KEY"):
        return "gemini"
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    return None


def _parse(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise LLMError("AI did not return JSON")


last_model = None


def _gemini_models():
    raw = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite,gemini-3.5-flash,gemini-2.5-flash")
    return [m.strip() for m in raw.split(",") if m.strip()]


def _thinking(model):
    """Turn reasoning down: extraction is look-up work, and thinking adds most of the latency."""
    if model.startswith("gemini-2.5"):
        return {"thinkingBudget": 0}
    if model.startswith("gemini-3"):
        return {"thinkingLevel": "low"}
    return None


def call_json(system: str, user: str, timeout=45) -> dict:
    """Calls the AI. With Gemini, GEMINI_MODEL may list several models (comma-separated):
    if one is busy (503), rate-limited (429) or unavailable (404), the next is tried."""
    global last_model
    p = provider()
    if p is None:
        raise LLMError("no AI provider configured")
    errors = []
    try:
        if p == "gemini":
            text = None
            for model in _gemini_models():
                think = _thinking(model)
                for attempt in range(3):
                    gen = {"responseMimeType": "application/json", "temperature": 0}
                    if think:
                        gen["thinkingConfig"] = think
                    r = httpx.post(
                        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "content-type": "application/json"},
                        json={"systemInstruction": {"parts": [{"text": system}]},
                              "contents": [{"role": "user", "parts": [{"text": user}]}],
                              "generationConfig": gen},
                        timeout=timeout)
                    if r.status_code == 400 and think:
                        think = None          # model doesn't accept this thinking setting: retry plain
                        continue
                    if r.status_code == 503 and attempt == 0:
                        import time; time.sleep(1.0); continue
                    break
                if r.status_code in (404, 429, 500, 503):
                    errors.append(f"{model}: {r.status_code}")
                    continue
                r.raise_for_status()
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                last_model = model
                break
            if text is None:
                raise LLMError("all Gemini models failed (" + ", ".join(errors) + ")")
        else:
            model = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
            r = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                         "content-type": "application/json"},
                json={"model": model, "max_tokens": 4096, "temperature": 0, "system": system,
                      "messages": [{"role": "user", "content": user}]},
                timeout=timeout)
            r.raise_for_status()
            text = "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")
            last_model = model
        return _parse(text)
    except LLMError:
        raise
    except Exception as ex:  # network, quota, bad key, schema
        raise LLMError(f"{p} call failed: {type(ex).__name__}: {str(ex)[:200]}")


EXTRACT_SYSTEM = """You read Indian loan agreements, loan-app terms, Key Facts Statements and health-insurance policies.
Extract facts ONLY from the document. Never guess or calculate. For every fact give "quote": the exact sentence or table row
copied character-for-character from the document, and "page": its page number. If a fact is not in the document, use null.
Return JSON only, no commentary."""

EXTRACT_USER = """Document type hint: {mode}

Return JSON with this shape (omit nothing; use null when absent):
{{
 "doc_type": "loan" | "insurance",
 "lender_name": {{"value": str|null, "vague": bool, "quote": str, "page": int}} | null,   // the bank/NBFC actually lending; vague=true if only 'partners'/'as assigned'
 "app_name": {{"value": str, "quote": str, "page": int}} | null,                         // lending app / platform name
 "sanctioned_amount": {{"value": number, "quote": str, "page": int}} | null,
 "net_disbursed": {{"value": number, "quote": str, "page": int}} | null,
 "deductions": [{{"name": str, "amount": number, "quote": str, "page": int}}],            // fees deducted BEFORE disbursal, in rupees
 "interest": {{"rate_percent": number, "period": "year"|"month"|"day", "flat": bool, "quote": str, "page": int}} | null,
 "stated_apr": {{"percent": number, "quote": str, "page": int}} | null,
 "tenure": {{"days": number|null, "months": number|null, "quote": str, "page": int}} | null,
 "emi": {{"amount": number, "count": int|null, "quote": str, "page": int}} | null,
 "total_repayment": {{"value": number, "quote": str, "page": int}} | null,
 "permissions": [{{"name": "contacts"|"call_logs"|"sms"|"files"|"location", "quote": str, "page": int}}],  // phone data the app may access
 "autodebit": {{"max_amount": number|null, "quote": str, "page": int}} | null,
 "cooling_off": {{"days": number|null, "quote": str, "page": int}} | null,
 "kfs": {{"quote": str, "page": int}} | null,                                            // a Key Facts Statement is included
 "penal": {{"on_full_loan": bool, "compounding": bool, "quote": str, "page": int}} | null,
 "vague_charges": [{{"quote": str, "page": int}}],                                       // 'other charges as applicable' etc.
 "sum_insured": {{"value": number, "quote": str, "page": int}} | null,
 "premium": {{"value": number, "quote": str, "page": int}} | null,
 "ped_wait": {{"months": number, "quote": str, "page": int}} | null,                     // pre-existing disease waiting period
 "room_rent": {{"pct": number|null, "amount": number|null, "quote": str, "page": int}} | null,  // pct = % of sum insured per day
 "copay": {{"pct": number, "quote": str, "page": int}} | null,
 "sublimits": [{{"name": str, "amount": number, "quote": str, "page": int}}],
 "exclusions": [{{"text": str, "quote": str, "page": int}}],                              // max 8, short plain text
 "cis": {{"quote": str, "page": int}} | null                                              // Customer Information Sheet included
}}

DOCUMENT (personal identifiers already masked):
{doc}"""


import re as _re

_KEY = _re.compile(r"[0-9₹%]|lender|lending|default|charge|fee|permission|access|contact|foreclos|prepay|mandate|"
                   r"auto-?debit|nach|cooling|look-?up|key fact|floating|repo|interest|apr|insur|exclu|waiting|co-?pay|room", _re.I)


def compact_doc(pages, clauses=None, limit=14000):
    """Only the clauses that can hold a term, tagged with page numbers. Usually 3-10x less text
    than the full document, which is what makes the AI pass fast."""
    if clauses:
        keep = [c for c in clauses if _KEY.search(c["text"])]
        text = "\n".join(f"[p{c['page']}] {c['text']}" for c in keep)
        if len(text) <= limit:
            return text
    doc = "\n\n".join(f"=== PAGE {p['page']} ===\n{p['text']}" for p in pages)
    return doc[:60000]


def extract(pages, mode="auto", clauses=None):
    doc = compact_doc(pages, clauses)
    raw = call_json(EXTRACT_SYSTEM + " Lines start with a page tag like [p2]; never include the tag in a quote.",
                    EXTRACT_USER.format(mode=mode, doc=doc))
    return normalise(raw)


def normalise(raw: dict) -> dict:
    """Convert the AI's shape into the internal shape used by calc/rules."""
    e = {k: v for k, v in raw.items() if v not in (None, [], {})}
    it = e.get("interest")
    if isinstance(it, dict) and it.get("rate_percent") is not None:
        raw_rate = float(it["rate_percent"]) / 100
        per = it.get("period") or "year"
        mult = 365 if per == "day" else 12 if per == "month" else 1
        e["interest"] = {"value": raw_rate * mult, "raw": raw_rate, "period": per, "flat": bool(it.get("flat")),
                         "quote": it.get("quote"), "page": it.get("page", 1), "_num": it["rate_percent"]}
    sa = e.get("stated_apr")
    if isinstance(sa, dict) and sa.get("percent") is not None:
        e["stated_apr"] = {"value": float(sa["percent"]) / 100, "quote": sa.get("quote"), "page": sa.get("page", 1),
                           "_num": sa["percent"]}
    return e
