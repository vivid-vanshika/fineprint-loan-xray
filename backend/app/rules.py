"""Red-flag rules. Each rule reads the extraction + money facts and returns flags.

Thresholds marked * are FinePrint's own consumer-warning choices, not legal limits.
"""
import re

from .i18n import t, join, fmt_inr, fmt_pct, M
from . import dla

APR_AMBER = 0.36      # *
APR_RED = 1.00        # *
DEDUCTION_AMBER = 0.05  # *
APR_MISMATCH = 0.02   # 2 percentage points
HEADLINE_GAP = 0.03   # 3 points between headline rate and APR -> info


def _clause(x):
    if not x or not x.get("quote"):
        return None
    return {"quote": x["quote"], "page": x.get("page", 1)}


def flag(fid, sev, title, detail=None, clause=None):
    return {"id": fid, "severity": sev, "title": title, "detail": detail, "clause": clause}


def loan_rules(e, money):
    F = []
    apr = money.get("apr")
    received, repay = money.get("received"), money.get("total_repay")
    first_fee = (e.get("deductions") or [None])[0]

    if apr is not None:
        if apr > APR_RED:
            F.append(flag("L2", "red", t("L2_t", apr=fmt_pct(apr)),
                          t("L2_d", repay=fmt_inr(repay), received=fmt_inr(received)),
                          _clause(e.get("total_repayment") or e.get("interest"))))
        elif apr > APR_AMBER:
            F.append(flag("L1", "amber", t("L1_t", apr=fmt_pct(apr)), t("L1_d", apr=fmt_pct(apr)),
                          _clause(e.get("interest") or e.get("emi"))))
        stated = money.get("stated_apr")
        if stated is not None and abs(stated - apr) > APR_MISMATCH:
            F.append(flag("L5", "red", t("L5_t", stated=fmt_pct(stated), apr=fmt_pct(apr)), t("L5_d"),
                          _clause(e.get("stated_apr"))))
        rate = money.get("stated_rate")
        if rate is not None and apr - rate > HEADLINE_GAP and apr <= APR_RED:
            F.append(flag("L0", "info", t("L0_t", apr=fmt_pct(apr), stated=fmt_pct(rate)), t("L0_d"),
                          _clause(e.get("interest"))))

    pct = money.get("deductions_pct")
    if pct is not None and pct > DEDUCTION_AMBER:
        F.append(flag("L3", "amber", t("L3_t", amount=fmt_inr(money["deductions_total"])),
                      t("L3_d", pct=fmt_pct(pct), received=fmt_inr(received)),
                      _clause(first_fee or e.get("net_disbursed"))))

    if not e.get("kfs") and not e.get("stated_apr"):
        F.append(flag("L4", "amber", t("L4_t"), t("L4_d")))
    elif e.get("kfs"):
        F.append(flag("G_kfs", "green", t("G_kfs"), None, _clause(e.get("kfs"))))

    perms = [p for p in (e.get("permissions") or []) if p["name"] in ("contacts", "call_logs", "sms", "files")]
    if perms:
        names = join([M["perm_" + p["name"]] for p in perms])
        F.append(flag("L6", "red", t("L6_t", perms=names), t("L6_d"), _clause(perms[0])))

    app = (e.get("app_name") or {}).get("value")
    if app:
        status = dla.lookup(app, (e.get("lender_name") or {}).get("value"))
        if status == "not_found":
            F.append(flag("L7", "red", t("L7_t", name=app), t("L7_d"), _clause(e.get("app_name"))))
        elif status == "found":
            F.append(flag("G_dla", "green", t("G_dla", name=app), None, _clause(e.get("app_name"))))

    lender = e.get("lender_name")
    vague_rx = r"(as assigned|from time to time|one or more|partners?\b|to be (?:decided|assigned)|platform)"
    if not lender or not lender.get("value") or lender.get("vague") or re.search(vague_rx, str(lender.get("value")), re.I):
        F.append(flag("L8", "red", t("L8_t"), t("L8_d"), _clause(lender)))
    else:
        F.append(flag("G_lender", "green", t("G_lender", name=lender["value"]), None, _clause(lender)))

    for v in (e.get("vague_charges") or [])[:1]:
        F.append(flag("L9", "amber", t("L9_t"), t("L9_d"), _clause(v)))

    ad = e.get("autodebit")
    due = money.get("emi") or money.get("total_repay")
    if ad and ad.get("max_amount") and due and ad["max_amount"] > due * 1.05:
        F.append(flag("L10", "amber", t("L10_t", max=fmt_inr(ad["max_amount"])),
                      t("L10_d", max=fmt_inr(ad["max_amount"]), due=fmt_inr(due)), _clause(ad)))

    co = e.get("cooling_off")
    if co:
        if co.get("days"):
            F.append(flag("G_cool", "green", t("G_cool", days=int(co["days"]), s="" if int(co["days"]) == 1 else "s"), None, _clause(co)))
    elif app or e.get("permissions") or (money.get("days") or 999) <= 120:
        # digital / short-term loans should carry an exit window
        F.append(flag("L11", "amber", t("L11_t"), t("L11_d")))

    pen = e.get("penal")
    if pen and (pen.get("on_full_loan") or pen.get("compounding")):
        F.append(flag("L12", "amber", t("L12_t"), t("L12_d"), _clause(pen)))
    return F


def _period(months):
    if months and months % 12 == 0:
        return {lang: M["years"][lang].format(n=int(months // 12)) for lang in M["years"]}
    return {lang: M["months"][lang].format(n=int(months)) for lang in M["months"]}


def insurance_rules(e):
    F = []
    si = (e.get("sum_insured") or {}).get("value")
    ped = e.get("ped_wait")
    if ped and ped.get("months"):
        sev = "red" if ped["months"] >= 36 else "amber"
        F.append(flag("I1", sev, t("I1_t", period=_period(ped["months"])), t("I1_d"), _clause(ped)))
    rr = e.get("room_rent")
    if rr and (rr.get("pct") or rr.get("amount")):
        if rr.get("pct"):
            pct = rr["pct"]
            cap = {lang: M["pct_of_si"][lang].format(pct=f"{pct:g}") for lang in M["pct_of_si"]}
            if si:
                amt = fmt_inr(si * pct / 100)
                cap = {lang: cap[lang] + f" ({amt})" for lang in cap}
        else:
            cap = {lang: M["per_day"][lang].format(amount=fmt_inr(rr["amount"])) for lang in M["per_day"]}
        F.append(flag("I2", "amber", t("I2_t", cap=cap), t("I2_d"), _clause(rr)))
    cp = e.get("copay")
    if cp and cp.get("pct"):
        F.append(flag("I3", "red" if cp["pct"] >= 20 else "amber", t("I3_t", pct=f"{cp['pct']:g}"),
                      t("I3_d", example=fmt_inr(100000 * cp["pct"] / 100)), _clause(cp)))
    for s in (e.get("sublimits") or [])[:4]:
        F.append(flag("I4", "amber", t("I4_t", name=s["name"], amount=fmt_inr(s["amount"])), t("I4_d"), _clause(s)))
    ex = e.get("exclusions") or []
    if ex:
        detail = {lang: "; ".join(x["text"] for x in ex[:6]) for lang in ("en", "hi", "gu")}
        F.append(flag("I5", "amber", t("I5_t", n=len(ex)), detail, _clause(ex[0])))
    if e.get("cis"):
        F.append(flag("G_cis", "green", t("G_cis"), None, _clause(e["cis"])))
    else:
        F.append(flag("I6", "amber", t("I6_t"), t("I6_d")))
    return F


ORDER = {"red": 0, "amber": 1, "info": 2, "green": 3}


def verdict(flags):
    sev = {f["severity"] for f in flags}
    if "red" in sev:
        return {"level": "red", "title": t("verdict_red")}
    if "amber" in sev:
        return {"level": "amber", "title": t("verdict_amber")}
    return {"level": "green", "title": t("verdict_green")}


def sort_flags(flags):
    return sorted(flags, key=lambda f: ORDER[f["severity"]])
