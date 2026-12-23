import glob
import json
import os

import pytest
from fastapi.testclient import TestClient

from app import calc, engine, llm, qa
from app.main import app
from app.redact import redact

HERE = os.path.dirname(__file__)
SAMPLES = sorted(glob.glob(os.path.join(HERE, "..", "..", "samples", "json", "*.json")))
PDFS = os.path.join(HERE, "..", "..", "samples", "pdf")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def pdf_pages(sample_path):
    """Text as a PDF reader produces it (with line wraps), like pdfbox on the phone."""
    import pdfplumber
    pdf = os.path.join(PDFS, os.path.basename(sample_path).replace(".json", ".pdf"))
    with pdfplumber.open(pdf) as d:
        return [{"page": i + 1, "text": p.extract_text() or ""} for i, p in enumerate(d.pages)]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("FINEPRINT_LLM", "none")


def check(res, exp):
    ids = sorted(f["id"] for f in res["flags"])
    assert ids == sorted(exp["flags"]), ids
    assert res["verdict"]["level"] == exp["verdict"]
    if "received" in exp:
        m = res["money"]
        assert round(m["received"]) == exp["received"]
        assert abs(m["total_repay"] - exp["total_repay"]) <= 1
        assert abs(m["apr"] * 100 - exp["apr_pct"]) < 0.2, m["apr"]


@pytest.mark.parametrize("path", SAMPLES, ids=os.path.basename)
def test_sample_text(path):
    d = load(path)
    check(engine.analyze(d["pages"]), d["expected"])


@pytest.mark.parametrize("path", SAMPLES, ids=os.path.basename)
def test_sample_from_pdf(path):
    d = load(path)
    check(engine.analyze(pdf_pages(path)), d["expected"])


def test_apr_examples():
    # bank loan: 18% headline -> ~25% APR
    r = calc._irr_period(96460, [(k, 9168) for k in range(1, 13)]) * 12
    assert abs(r - 0.25) < 0.002
    m = calc.compute({"sanctioned_amount": {"value": 10000}, "net_disbursed": {"value": 8600},
                      "total_repayment": {"value": 11400}, "tenure": {"days": 60}})
    assert abs(m["apr"] - 1.9806) < 0.001


def test_redaction():
    txt, n = redact("PAN ABCDE1234F, phone +91 98765 43210, Aadhaar 2345 6789 0123, A/c No: 001234567890, loan ₹1,00,000")
    assert "ABCDE1234F" not in txt and "98765" not in txt and "6789" not in txt and "001234567890" not in txt
    assert "₹1,00,000" in txt and n == 4


def test_three_languages():
    d = load(SAMPLES[0])
    res = engine.analyze(d["pages"])
    for f in res["flags"]:
        assert set(f["title"]) == {"en", "hi", "gu"}
    assert "आपको मिलेंगे ₹8,600" in res["money_display"]["line"]["hi"]
    assert "તમને મળશે ₹8,600" in res["money_display"]["line"]["gu"]


def test_qa_offline_hinglish():
    d = load(SAMPLES[0])
    r = qa.answer(d["pages"], "Agar main 10 din late karun to kitna lagega?", "hi")
    assert r["found"] and "Late payment charge" in r["quote"]
    r = qa.answer(d["pages"], "Can they see my contacts?", "en")
    assert r["found"] and "contact list" in r["quote"]


def test_ai_values_are_verified(monkeypatch):
    """A made-up AI value (not in the document) must be dropped; real ones kept."""
    d = load(SAMPLES[0])
    fake = {
        "doc_type": "loan",
        "sanctioned_amount": {"value": 10000, "quote": "Loan Amount: ₹10,000", "page": 1},
        "net_disbursed": {"value": 9500, "quote": "Net Disbursed Amount: ₹9,500", "page": 1},   # hallucinated
        "total_repayment": {"value": 11400, "quote": "Total Repayment Amount: ₹11,400", "page": 1},
        "app_name": {"value": "QuickRupee", "quote": "App Name: QuickRupee", "page": 1},
    }
    monkeypatch.setenv("FINEPRINT_LLM", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(llm, "call_json", lambda s, u, timeout=45: fake)
    res = engine.analyze(d["pages"])
    assert res["engine"] == "ai"
    assert "net_disbursed" in res["ai_values_dropped"]
    assert round(res["money"]["received"]) == 8600   # offline value used instead


def test_ai_failure_falls_back(monkeypatch):
    d = load(SAMPLES[0])
    monkeypatch.setenv("FINEPRINT_LLM", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test")

    def boom(*a, **k):
        raise llm.LLMError("quota")
    monkeypatch.setattr(llm, "call_json", boom)
    res = engine.analyze(d["pages"])
    assert res["engine"] == "offline" and "quota" in res["engine_note"]
    assert res["verdict"]["level"] == "red"


def test_api():
    c = TestClient(app)
    assert c.get("/health").json()["ok"]
    lst = c.get("/samples").json()
    assert len(lst) == len(SAMPLES)
    s = c.get(f"/samples/{lst[0]['id']}").json()
    r = c.post("/analyze", json={"pages": s["pages"]})
    assert r.status_code == 200 and r.json()["verdict"]["level"] == "red"
    r = c.post("/ask", json={"pages": s["pages"], "question": "processing fee kitni hai?", "lang": "hi"})
    assert r.status_code == 200 and r.json()["found"]
    assert c.post("/analyze", json={"pages": [{"page": 1, "text": "hi"}]}).status_code == 422


SUGGESTED = {  # the app's suggestion chips (en / hi / gu) -> text the answer must quote
    "01_quickrupee_loan_app": [
        (["What if I pay late?", "अगर मैं देर से भरूँ तो कितना लगेगा?", "જો હું મોડું ચૂકવું તો કેટલું લાગશે?"], "Late payment"),
        (["Who is the lender?", "लोन कौन दे रहा है?", "લોન કોણ આપે છે?"], "Lending Partner"),
        (["Can they see my contacts?", "क्या वे मेरे संपर्क देख सकते हैं?", "શું તેઓ મારા સંપર્કો જોઈ શકે?"], "contact list"),
        (["Can I cancel this loan?", "क्या मैं यह लोन रद्द कर सकता हूँ?", "શું હું આ લોન રદ કરી શકું?"], None),
    ],
    "07_suraksha_health_policy": [
        (["Is there a room-rent limit?", "क्या कमरे के किराये की कोई सीमा है?", "શું રૂમ ભાડાની કોઈ મર્યાદા છે?"], "Room rent"),
        (["What is not covered?", "क्या कवर नहीं है?", "શું કવર નથી?"], "Cosmetic"),
        (["How do I make a claim?", "क्लेम कैसे करूँ?", "ક્લેમ કેવી રીતે કરું?"], "claims"),
    ],
}


@pytest.mark.parametrize("doc", list(SUGGESTED))
def test_suggestion_chips(doc):
    pages = load(os.path.join(HERE, "..", "..", "samples", "json", doc + ".json"))["pages"]
    for questions, must in SUGGESTED[doc]:
        for lang, q in zip(("en", "hi", "gu"), questions):
            r = qa.answer(pages, q, lang)
            if must is None:
                assert not r["found"], (q, r)
            else:
                assert r["found"] and must in r["quote"], (q, r)


def test_ai_vague_lender_still_flagged(monkeypatch):
    """The AI may copy 'As assigned by the Platform' as a lender name: still no real lender."""
    d = load(SAMPLES[0])
    fake = {"doc_type": "loan", "lender_name": {"value": "As assigned by the Platform from time to time", "vague": False,
            "quote": "Lending Partner: As assigned by the Platform from time to time", "page": 1}}
    monkeypatch.setenv("FINEPRINT_LLM", "gemini"); monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(llm, "call_json", lambda s, u, timeout=45: fake)
    ids = [f["id"] for f in engine.analyze(d["pages"])["flags"]]
    assert "L8" in ids and "G_lender" not in ids


def _sample(name):
    return load(os.path.join(HERE, "..", "..", "samples", "json", name + ".json"))["pages"]


def test_graph_edges_are_evidence_backed():
    r = engine.analyze(_sample("01_quickrupee_loan_app"), use_ai=False)
    g = r["graph"]
    ids = {c["id"] for c in r["clauses"]}
    assert g["edges"] and all(e["from"] in ids and e["to"] in ids for e in g["edges"])
    assert all(e["type"] in ("triggers", "amplifies", "depends_on", "conflicts_with") for e in g["edges"])
    kinds = {(e["from_kind"], e["type"], e["to_kind"]) for e in g["edges"]}
    assert ("permissions", "amplifies", "recovery") in kinds and ("default", "triggers", "late_fee") in kinds
    r5 = engine.analyze(_sample("05_vardhan_msme_equipment"), use_ai=False)
    k5 = {(e["from_kind"], e["type"], e["to_kind"]) for e in r5["graph"]["edges"]}
    assert ("fee_schedule", "conflicts_with", "other_charges") in k5 and ("stated_apr", "conflicts_with", "upfront_fee") in k5
    # the bank says it will not contact others: no recovery edge
    r2 = engine.analyze(_sample("02_sahyog_bank_personal_loan"), use_ai=False)
    assert not any(e["to_kind"] == "recovery" for e in r2["graph"]["edges"])


def test_simulator_inputs():
    s = engine.analyze(_sample("02_sahyog_bank_personal_loan"), use_ai=False)["sim"]
    assert s["late_fee"]["rule"] == {**s["late_fee"]["rule"], "kind": "flat", "value": 500.0, "per": "event"}
    assert s["penal"]["rule"]["base"] == "overdue" and s["penal"]["rule"]["per"] == "month"
    assert s["foreclosure"]["lock_in"] == 6 and s["foreclosure"]["rule"]["value"] == 0.02
    s6 = engine.analyze(_sample("06_griha_floating_rate_loan"), use_ai=False)["sim"]
    assert s6["rate_type"]["value"] == "floating" and s6["rate_type"]["reset_method"] == "tenure"
    assert s6["foreclosure"]["rule"]["value"] == 0
    s1 = engine.analyze(_sample("01_quickrupee_loan_app"), use_ai=False)["sim"]
    assert s1["foreclosure"]["allowed"] is False


def test_low_ocr_page_is_not_used_in_calculations():
    pages = [dict(p) for p in _sample("02_sahyog_bank_personal_loan")]
    pages[0]["ocr_conf"] = 55
    r = engine.analyze(pages, use_ai=False)
    t = {i["key"]: i for g in r["terms"] for i in g["items"]}
    assert t["loan_amount"]["status"] == "low" and t["emi"]["status"] == "low"
    assert r["exposure"]["apr"]["value"] is None and r["exposure"]["received"]["value"] is None


def test_schedule_reducing():
    r = engine.analyze(_sample("02_sahyog_bank_personal_loan"), use_ai=False)
    rows = r["schedule"]["rows"]
    assert r["schedule"]["method"] == "reducing" and len(rows) == 12
    assert rows[-1]["balance"] == 0 and abs(sum(x["principal"] for x in rows) - 100000) < 1


def test_api_v2():
    c = TestClient(app)
    s = c.get("/api/samples").json()
    doc = c.get(f"/api/samples/{s[0]['id']}").json()
    r = c.post("/api/analyze", json={"pages": doc["pages"], "ai": False}).json()
    assert r["terms"] and r["graph"]["edges"] and "ms" in r
    q = c.post("/api/ask", json={"pages": doc["pages"], "question": "who is the lender?", "lang": "en"}).json()
    assert q["clause"] and q["page"]
