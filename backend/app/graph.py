"""Clause Impact Graph.

Edges are built by fixed rules, never guessed: an edge exists only when BOTH clauses were
found and verified in this document. Four relationship types only:
triggers, amplifies, depends_on, conflicts_with."""
import re

from . import clauses as cl
from .i18n import fmt_pct

NODE_LABEL = {
    "default": ("Missed payment", "भुगतान चूक"),
    "late_fee": ("Late-payment fee", "लेट पेमेंट फीस"),
    "penal": ("Penal interest", "पेनल ब्याज"),
    "bounce": ("Bounce charge", "बाउंस चार्ज"),
    "autodebit": ("Auto-debit mandate", "ऑटो-डेबिट मैंडेट"),
    "recovery": ("Recovery action", "वसूली कार्रवाई"),
    "permissions": ("Phone data access", "फ़ोन डेटा एक्सेस"),
    "foreclosure": ("Foreclosure / prepayment", "फ़ोरक्लोज़र / प्रीपेमेंट"),
    "rate_reset": ("Floating-rate reset", "फ्लोटिंग दर बदलाव"),
    "interest": ("Interest rate", "ब्याज दर"),
    "fee_schedule": ("Fee schedule / KFS", "शुल्क सूची / KFS"),
    "other_charges": ("Unspecified charges", "अनिर्दिष्ट शुल्क"),
    "stated_apr": ("Stated APR", "बताया गया APR"),
    "upfront_fee": ("Upfront fee", "पहले कटने वाली फीस"),
}

LANE = {
    "default": "cascade", "late_fee": "cascade", "penal": "cascade", "bounce": "cascade", "autodebit": "cascade",
    "recovery": "data", "permissions": "data",
    "foreclosure": "early", "rate_reset": "early", "interest": "early",
    "fee_schedule": "disclosure", "other_charges": "disclosure", "stated_apr": "disclosure", "upfront_fee": "disclosure",
}

LANES = [
    {"id": "cascade", "title": {"en": "Missed-payment cascade", "hi": "भुगतान चूकने का असर"}},
    {"id": "data", "title": {"en": "Your data and recovery", "hi": "आपका डेटा और वसूली"}},
    {"id": "early", "title": {"en": "Early repayment and rate changes", "hi": "जल्दी चुकाना और दर बदलाव"}},
    {"id": "disclosure", "title": {"en": "Disclosure consistency", "hi": "जानकारी में मेल"}},
]


def _r(en, hi):
    return {"en": en, "hi": hi}


def build(cls, sim, money_, flags):
    picks = {}

    def node(kind, avoid=()):
        if kind in picks:
            return picks[kind]
        c = cl.find(cls, kind, avoid=avoid)
        picks[kind] = c
        return c

    edges = []

    def edge(a_kind, b_kind, rel, reason, a_avoid=(), b_avoid=()):
        a, b = node(a_kind, a_avoid), node(b_kind, b_avoid)
        if not a or not b or a["id"] == b["id"]:
            return
        edges.append({"id": f"{a['id']}-{b['id']}", "from": a["id"], "to": b["id"], "type": rel,
                      "from_kind": a_kind, "to_kind": b_kind, "reason": reason})

    edge("default", "late_fee", "triggers",
         _r("The first clause says a missed payment is a default; the second charges a fee once a payment is overdue.",
            "पहली शर्त भुगतान चूकने को डिफ़ॉल्ट मानती है; दूसरी शर्त बकाया होने पर फीस लगाती है।"))
    if node("late_fee"):
        edge("late_fee", "penal", "amplifies",
             _r("For the same delay, penal interest is added on top of the late fee.",
                "उसी देरी पर लेट फीस के ऊपर पेनल ब्याज भी जुड़ता है।"))
    else:
        edge("default", "penal", "triggers",
             _r("A missed payment makes the borrower liable for the penal charge.",
                "भुगतान चूकने पर पेनल शुल्क लागू हो जाता है।"))
    edge("default", "bounce", "triggers",
         _r("When a payment is missed, the auto-debit attempt fails and the bounce charge applies.",
            "भुगतान चूकने पर ऑटो-डेबिट फेल होता है और बाउंस चार्ज लगता है।"))
    edge("bounce", "autodebit", "depends_on",
         _r("The bounce charge only applies because repayment is collected through this auto-debit mandate.",
            "बाउंस चार्ज इसलिए लगता है क्योंकि भुगतान इस ऑटो-डेबिट मैंडेट से लिया जाता है।"),
         a_avoid=(), b_avoid=("bounce",))
    rec = node("recovery")
    if rec and not re.search(r"will not contact|shall not contact", rec["text"], re.I):
        edge("default", "recovery", "triggers",
             _r("Default lets the lender or its agents start the recovery steps described here.",
                "डिफ़ॉल्ट होने पर लेंडर या उसके एजेंट यहाँ बताई गई वसूली शुरू कर सकते हैं।"))
        edge("permissions", "recovery", "amplifies",
             _r("The app can read your contacts, and recovery may involve reaching people you know.",
                "ऐप आपके संपर्क पढ़ सकता है, और वसूली में आपके जानने वालों से संपर्क हो सकता है।"))

    rt = sim.get("rate_type", {})
    if rt.get("value") == "floating":
        edge("rate_reset", "foreclosure", "depends_on",
             _r("Prepaying is how you can exit if the floating rate rises; the prepayment terms decide what that costs.",
                "फ्लोटिंग दर बढ़ने पर प्रीपेमेंट से बाहर निकल सकते हैं; उसकी लागत प्रीपेमेंट शर्तों से तय होती है।"))

    edge("fee_schedule", "other_charges", "conflicts_with",
         _r("One clause says all charges are listed; the other allows further charges that are not specified. Ask for exact amounts in writing.",
            "एक शर्त कहती है सभी शुल्क बताए गए हैं; दूसरी बिना बताए और शुल्क की अनुमति देती है। सटीक राशि लिखित में माँगें।"),
         a_avoid=("other_charges",))
    if any(f["id"] == "L5" for f in flags) and money_.get("apr") is not None:
        edge("stated_apr", "upfront_fee", "conflicts_with",
             _r(f"The stated APR ({fmt_pct(money_.get('stated_apr'), 1)}) does not account for this fee; with it, the computed APR is {fmt_pct(money_['apr'], 1)}.",
                f"बताया गया APR ({fmt_pct(money_.get('stated_apr'), 1)}) इस फीस को नहीं गिनता; इसे जोड़ने पर APR {fmt_pct(money_['apr'], 1)} आता है।"))

    used = {e["from"] for e in edges} | {e["to"] for e in edges}
    nodes = []
    for kind, c in picks.items():
        if c and c["id"] in used and not any(n["id"] == c["id"] for n in nodes):
            nodes.append({"id": c["id"], "kind": kind, "lane": LANE.get(kind, "cascade"),
                          "label": _r(*NODE_LABEL.get(kind, (kind, kind))), "page": c["page"], "quote": c["text"]})
    # combined effect for the missed-payment cascade
    combined = None
    casc = [n for n in nodes if n["lane"] == "cascade" and n["kind"] in ("late_fee", "penal", "bounce")]
    if casc:
        names_en = ", ".join(NODE_LABEL[n["kind"]][0].lower() for n in casc)
        names_hi = ", ".join(NODE_LABEL[n["kind"]][1] for n in casc)
        combined = _r(f"One missed payment may lead to: {names_en}. See the Scenarios tab for the rupee amounts.",
                      f"एक भुगतान चूकने पर लग सकता है: {names_hi}। रुपये में राशि Scenarios टैब में देखें।")
    lanes = [l for l in LANES if any(n["lane"] == l["id"] for n in nodes)]
    return {"nodes": nodes, "edges": edges, "lanes": lanes, "combined": combined}
