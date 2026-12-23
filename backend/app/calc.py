"""Cost calculator. All numbers shown to the user come from here, never from the AI.

APR = the yearly rate that makes the repayments equal to the money actually received
(an IRR on the real cash flows), the same idea as the APR computation sheet in an
RBI Key Facts Statement.
"""
GST = 0.18


def _irr_period(received, payments):
    """payments: list of (period_index, amount). Returns rate per period (bisection)."""
    if not received or received <= 0 or not payments:
        return None
    total = sum(a for _, a in payments)
    if total <= received:
        return 0.0
    lo, hi = 0.0, 1.0
    while sum(a / (1 + hi) ** k for k, a in payments) > received and hi < 1e6:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        pv = sum(a / (1 + mid) ** k for k, a in payments)
        if pv > received:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def flat_emi(principal, annual_rate, months):
    return principal * (1 + annual_rate * months / 12) / months


def reducing_emi(principal, annual_rate, months):
    r = annual_rate / 12
    if r == 0:
        return principal / months
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def compute(e: dict) -> dict:
    """Returns money facts for a loan extraction. Missing pieces are derived when possible."""
    out = {"advertised_amount": None, "received": None, "deductions_total": None, "deductions_pct": None,
           "total_repay": None, "total_cost": None, "days": None, "emi": None, "emi_count": None,
           "apr": None, "stated_apr": None, "stated_rate": None, "method": None, "derived": []}

    sanc = (e.get("sanctioned_amount") or {}).get("value")
    net = (e.get("net_disbursed") or {}).get("value")
    out["advertised_amount"] = sanc
    deds = e.get("deductions") or []
    ded_sum = sum(d["amount"] for d in deds) if deds else None

    if net is None and sanc is not None:
        net = sanc - (ded_sum or 0)
        if ded_sum:
            out["derived"].append("received = loan amount - upfront fees")
    if sanc is not None and net is not None:
        out["deductions_total"] = round(sanc - net, 2)
        out["deductions_pct"] = (sanc - net) / sanc if sanc else None
    out["received"] = net

    if e.get("stated_apr"):
        out["stated_apr"] = e["stated_apr"]["value"]
    interest = e.get("interest")
    if interest:
        out["stated_rate"] = interest["value"]

    tenure = e.get("tenure") or {}
    emi = e.get("emi") or {}
    emi_amt, emi_n = emi.get("amount"), emi.get("count")
    if emi_amt and not emi_n and tenure.get("months"):
        emi_n = int(round(tenure["months"]))
    total = (e.get("total_repayment") or {}).get("value")

    # derive an EMI if we only know the rate and tenure
    if not emi_amt and interest and tenure.get("months") and sanc and tenure["months"] >= 2 and not total:
        n = int(round(tenure["months"]))
        emi_amt = flat_emi(sanc, interest["value"], n) if interest.get("flat") else reducing_emi(sanc, interest["value"], n)
        emi_n = n
        out["derived"].append("EMI computed from rate and tenure")

    if emi_amt and emi_n and emi_n >= 2:
        out["emi"], out["emi_count"] = round(emi_amt, 2), emi_n
        out["total_repay"] = round(emi_amt * emi_n, 2)
        out["days"] = int(round(emi_n * 30.4))
        if net:
            r = _irr_period(net, [(k, emi_amt) for k in range(1, emi_n + 1)])
            out["apr"] = r * 12 if r is not None else None
            out["method"] = "emi_irr"
    else:
        days = tenure.get("days")
        if total is None and interest and sanc and days:
            # simple interest for short single-repayment loans
            rate_per_day = interest["value"] / 365 if not interest.get("period") == "month" else interest["raw"] * 12 / 365
            if interest.get("period") == "month":
                total = sanc * (1 + interest["raw"] * days / 30)
            elif interest.get("period") == "day":
                total = sanc * (1 + interest["raw"] * days)
            else:
                total = sanc * (1 + rate_per_day * days)
            out["derived"].append("total repayment computed from rate and tenure")
        if total is not None:
            out["total_repay"] = round(total, 2)
            out["days"] = int(days) if days else None
            if net and days:
                out["apr"] = (total - net) / net * (365 / days)
                out["method"] = "single_simple"

    if out["total_repay"] is not None and net is not None:
        out["total_cost"] = round(out["total_repay"] - net, 2)
    return out


def schedule(e, m):
    """Repayment schedule for charts: month, payment, interest, principal, balance.
    Reducing-balance EMI loans get an exact split; flat-rate and single-repayment loans
    get the simple split their terms imply (marked by `method`)."""
    sanc = (e.get("sanctioned_amount") or {}).get("value")
    it = e.get("interest") or {}
    rows, method = [], None
    if m.get("emi") and m.get("emi_count") and sanc:
        n, emi = m["emi_count"], m["emi"]
        if it.get("flat"):
            method = "flat"
            interest_each = (emi * n - sanc) / n
            bal = sanc
            for k in range(1, n + 1):
                p = emi - interest_each
                bal = max(0.0, bal - p)
                rows.append({"month": k, "payment": round(emi, 2), "interest": round(interest_each, 2), "principal": round(p, 2), "balance": round(bal, 2)})
        else:
            method = "reducing"
            r = (it.get("value") or 0) / 12
            if not r:
                # rate not stated: back out the monthly rate from EMI and principal
                lo, hi = 0.0, 1.0
                for _ in range(100):
                    mid = (lo + hi) / 2
                    pv = sum(emi / (1 + mid) ** k for k in range(1, n + 1))
                    lo, hi = (mid, hi) if pv > sanc else (lo, mid)
                r = lo
            bal = sanc
            for k in range(1, n + 1):
                i = bal * r
                p = min(bal, emi - i) if k < n else bal
                bal = max(0.0, bal - p)
                rows.append({"month": k, "payment": round(i + p, 2), "interest": round(i, 2), "principal": round(p, 2), "balance": round(bal, 2)})
    elif m.get("total_repay") and sanc:
        method = "single"
        rows.append({"month": 1, "day": m.get("days"), "payment": m["total_repay"], "interest": round(m["total_repay"] - sanc, 2),
                     "principal": sanc, "balance": 0})
    return {"method": method, "rows": rows}
