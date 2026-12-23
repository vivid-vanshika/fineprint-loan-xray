/**
 * Scenario maths. Every input comes from a verified clause (status "found"); anything missing
 * or low-confidence stops the calculation instead of being guessed.
 */
import type { L, Result, Row, Rule, SimItem } from "./types";

export interface Line { label: L; amount: number; clause?: string; detail?: L }
export type Outcome =
  | { ok: true; lines: Line[]; total: number; assumptions: L[]; notIncluded: L[] }
  | { ok: false; missing: L[]; reason?: L; clause?: string };

const l = (en: string, hi: string): L => ({ en, hi });

const NAMES: Record<string, L> = {
  late_fee: l("Late-payment fee", "लेट पेमेंट फीस"),
  penal: l("Penal interest / charges", "पेनल ब्याज / शुल्क"),
  bounce: l("Bounce charge (one failed auto-debit)", "बाउंस चार्ज (एक बार ऑटो-डेबिट फेल)"),
  due: l("Amount due", "देय राशि"),
  emi: l("EMI amount", "EMI राशि"),
  foreclosure: l("Foreclosure terms", "फ़ोरक्लोज़र शर्तें"),
  schedule: l("Interest rate and repayment schedule", "ब्याज दर और भुगतान शेड्यूल"),
  rate_type: l("Floating-rate terms", "फ्लोटिंग दर की शर्तें"),
};

export const NOT_STATED = l("Not stated, so this scenario can't be calculated reliably.",
  "दस्तावेज़ में नहीं लिखा है, इसलिए यह स्थिति भरोसे से नहीं गिनी जा सकती।");

export interface Ctx {
  loan: number | null; due: number | null; single: boolean; emi: number | null; n: number | null;
  rows: Row[];
  method: string | null; sim: Result["sim"]; rate: number | null;
}

export function ctxOf(r: Result): Ctx {
  const ex = r.exposure!;
  const single = r.schedule?.method === "single";
  const it = r.money?.stated_rate ?? null;
  return {
    loan: ex.advertised.status === "found" ? ex.advertised.value : null,
    due: single ? (ex.total_repay.status === "found" ? ex.total_repay.value : null) : (ex.emi ?? null),
    single, emi: ex.emi, n: ex.emi_count,
    rows: r.schedule?.rows ?? [], method: r.schedule?.method ?? null, sim: r.sim, rate: it,
  };
}

const ok = (s?: SimItem) => !!s && s.status === "found" && !!s.rule;

function base(rule: Rule, c: Ctx, month: number): number | null {
  if (rule.kind === "flat") return 0;
  if (rule.base === "loan") return c.loan;
  if (rule.base === "overdue") return c.due;
  if (rule.base === "principal_outstanding") {
    if (c.single) return c.loan;
    const row = c.rows[Math.max(0, month - 2)];
    return month <= 1 ? c.loan : row ? row.balance : null;
  }
  return null;
}

function apply(rule: Rule, b: number, days: number): number {
  if (days <= 0) return 0;
  const months = Math.ceil(days / 30);
  const v = rule.value;
  if (rule.kind === "flat") {
    if (rule.per === "day") return v * days;
    if (rule.per === "month") return v * months;
    if (rule.per === "year") return (v * days) / 365;
    return v;
  }
  if (rule.per === "day") return b * v * days;
  if (rule.per === "month") return rule.compounding ? b * (Math.pow(1 + v, months) - 1) : b * v * months;
  if (rule.per === "year") return (b * v * days) / 365;
  return b * v;
}

/** Pay `days` late on instalment number `month` (1 for single-repayment loans). */
export function late(c: Ctx, days: number, month = 1): Outcome {
  const s = c.sim!;
  const missing: L[] = [];
  if (c.due === null) missing.push(c.single ? NAMES.due : NAMES.emi);
  if (!ok(s.late_fee) && !ok(s.penal)) missing.push(l("Late fee or penal charge rule", "लेट फीस या पेनल शुल्क का नियम"));
  if (missing.length) return { ok: false, missing };
  const lines: Line[] = [];
  const notIncluded: L[] = [];
  for (const k of ["late_fee", "penal"] as const) {
    const it = s[k];
    if (ok(it)) {
      const b = base(it.rule!, c, month);
      if (b === null) { notIncluded.push(NAMES[k]); continue; }
      lines.push({ label: NAMES[k], amount: apply(it.rule!, b, days), clause: it.clause, detail: { en: it.rule!.text, hi: it.rule!.text } });
    } else if (it.status === "low") {
      notIncluded.push(NAMES[k]);
    }
  }
  if (ok(s.bounce) && s.autodebit.status === "found" && days > 0) {
    lines.push({ label: NAMES.bounce, amount: s.bounce.rule!.value, clause: s.bounce.clause });
  }
  const assumptions: L[] = [
    l("Charges per month are counted for every started month of delay.", "मासिक शुल्क देरी के हर शुरू हुए महीने के लिए गिना गया है।"),
    l("GST on charges is added only where the agreement includes it in the amount.", "शुल्क पर GST तभी जोड़ा गया है जहाँ एग्रीमेंट ने राशि में शामिल किया है।"),
  ];
  if (ok(s.bounce)) assumptions.push(l("One failed auto-debit attempt; lenders may retry and charge again.", "एक बार ऑटो-डेबिट फेल माना गया है; लेंडर दोबारा कोशिश कर फिर शुल्क ले सकते हैं।"));
  return { ok: true, lines, total: lines.reduce((a, x) => a + x.amount, 0), assumptions, notIncluded };
}

export function lateCurve(c: Ctx, month = 1, maxDays = 90): { x: number; y: number }[] {
  const pts: { x: number; y: number }[] = [];
  for (let d = 0; d <= maxDays; d++) {
    const o = late(c, d, month);
    pts.push({ x: d, y: o.ok ? o.total : 0 });
  }
  return pts;
}

export type Prepay =
  | { ok: true; month: number; outstanding: number; fee: number; payNow: number; remaining: number; saving: number; lockIn: number; clause?: string; assumptions: L[] }
  | { ok: false; missing: L[]; reason?: L; clause?: string };

export function prepay(c: Ctx, month: number): Prepay {
  const fc = c.sim!.foreclosure;
  if (fc.status === "found" && fc.allowed === false) {
    return { ok: false, missing: [], clause: fc.clause,
      reason: l("The agreement does not allow early repayment.", "एग्रीमेंट में जल्दी चुकाने की अनुमति नहीं है।") };
  }
  const missing: L[] = [];
  if (fc.status !== "found") missing.push(NAMES.foreclosure);
  if (c.method !== "reducing" || !c.emi || !c.n) missing.push(NAMES.schedule);
  if (c.method === "flat") {
    return { ok: false, missing: [], reason: l(
      "This is a flat-rate loan and the agreement doesn't state how much principal is outstanding after each EMI, so the prepayment amount can't be calculated reliably.",
      "यह फ़्लैट-रेट लोन है और एग्रीमेंट नहीं बताता कि हर EMI के बाद कितना मूलधन बाकी है, इसलिए प्रीपेमेंट राशि भरोसे से नहीं गिनी जा सकती।") };
  }
  if (missing.length) return { ok: false, missing };
  const lockIn = fc.lock_in ?? 0;
  const m = Math.max(month, lockIn, 1);
  const row = c.rows[m - 1];
  const outstanding = row.balance;
  const r = fc.rule!;
  const fee = r.kind === "flat" ? r.value : outstanding * r.value;
  const remaining = c.emi! * (c.n! - m);
  const payNow = outstanding + fee;
  return {
    ok: true, month: m, outstanding, fee, payNow, remaining, saving: remaining - payNow, lockIn, clause: fc.clause,
    assumptions: [
      l("You prepay on an EMI date, right after paying that EMI, so no extra interest has built up.", "आप EMI वाले दिन, उस EMI के तुरंत बाद चुकाते हैं, इसलिए कोई अतिरिक्त ब्याज नहीं बना।"),
      l("Outstanding principal is calculated from the stated rate and EMI (reducing balance).", "बकाया मूलधन बताई गई दर और EMI से निकाला गया है (रिड्यूसिंग बैलेंस)।"),
    ],
  };
}

export type RateChange =
  | { ok: true; from: number; balance: number; months: number; oldRate: number; newRate: number; oldEmi: number; newEmi: number;
      newMonths: number | null; extraIfEmi: number; extraIfTenure: number | null; method: "tenure" | "emi" | null; clause?: string }
  | { ok: false; missing: L[]; reason?: L; clause?: string };

function emiFor(p: number, annual: number, n: number) {
  const r = annual / 12;
  return r === 0 ? p / n : (p * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1);
}

export function rateChange(c: Ctx, delta: number, from: number): RateChange {
  const rt = c.sim!.rate_type;
  if (rt.status === "found" && rt.value === "fixed") {
    return { ok: false, missing: [], clause: rt.clause,
      reason: l("This loan has a fixed rate, so a rate change doesn't apply.", "इस लोन की दर फ़िक्स्ड है, इसलिए दर बदलने की स्थिति लागू नहीं होती।") };
  }
  const missing: L[] = [];
  if (rt.status !== "found") missing.push(NAMES.rate_type);
  if (c.method !== "reducing" || !c.rate || !c.emi || !c.n) missing.push(NAMES.schedule);
  if (missing.length) return { ok: false, missing };
  const f = Math.min(Math.max(from, 1), c.n! - 1);
  const balance = c.rows[f - 1].balance;
  const months = c.n! - f;
  const newRate = Math.max(0, c.rate! + delta);
  const newEmi = emiFor(balance, newRate, months);
  const i = newRate / 12;
  let newMonths: number | null = null;
  if (i === 0) newMonths = balance / c.emi!;
  else if (c.emi! > balance * i) newMonths = -Math.log(1 - (balance * i) / c.emi!) / Math.log(1 + i);
  return {
    ok: true, from: f, balance, months, oldRate: c.rate!, newRate, oldEmi: c.emi!, newEmi,
    newMonths: newMonths === null ? null : Math.ceil(newMonths),
    extraIfEmi: (newEmi - c.emi!) * months,
    extraIfTenure: newMonths === null ? null : (Math.ceil(newMonths) - months) * c.emi!,
    method: rt.reset_method ?? null, clause: rt.clause,
  };
}
