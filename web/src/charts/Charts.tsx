import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { inr, inrShort, pct } from "../format";
import { t } from "../i18n";
import type { Exposure, Lang, Row } from "../types";

const C = { ink: "#12172B", ink2: "#5C6485", muted: "#5C6485", rule: "#E4E7F2", soft: "#F0F2FA", risk: "#E5586B", riskBg: "#FFE3EA",
  check: "#9B6E21", checkBg: "#FFF4CF", ok: "#1FA58A", okBg: "#DFF6EC", interest: "#8B7CFF", hl: "#FFF4CF", principal: "#4353EA", primary: "#4353EA" };

/** Renders a chart at the real pixel width of its container, so text stays legible on phones. */
export function Sized({ children, min = 300 }: { children: (w: number) => ReactNode; min?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [w, setW] = useState(0);
  useLayoutEffect(() => {
    const el = ref.current!;
    setW(el.clientWidth);
    const ro = new ResizeObserver(([e]) => setW(Math.round(e.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return <div ref={ref} style={{ width: "100%" }}>{w > 0 && children(Math.max(min, w))}</div>;
}

function niceTicks(max: number, n = 4) {
  const raw = max / n, p = Math.pow(10, Math.floor(Math.log10(raw)));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * p).find((x) => x >= raw)!;
  const top = Math.ceil(max / step) * step;
  const ticks: number[] = [];
  for (let v = 0; v <= top + 1e-9; v += step) ticks.push(v);
  return { top, ticks };
}

function niceMax(v: number) {
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  for (const m of [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= v) return m * p;
  return 10 * p;
}

/* ------------------------------------------------------------------ Waterfall */
export function Waterfall({ ex, lang, w = 720 }: { ex: Exposure; lang: Lang; w?: number }) {
  const adv = ex.advertised.value, rec = ex.received.value, rep = ex.total_repay.value;
  if (adv == null || rec == null || rep == null) return null;
  const fees = adv - rec, interest = rep - adv;
  const W = w, H = w < 520 ? 260 : 300, L = w < 520 ? 48 : 64, R = 8, T = 28, B = w < 520 ? 34 : 46;
  const { top: max, ticks } = niceTicks(Math.max(adv, rep) * 1.06);
  const narrow = w < 520;
  const y = (v: number) => T + (H - T - B) * (1 - v / max);
  const cols = 4, slot = (W - L - R) / cols, bw = Math.min(92, slot * 0.56);
  const x = (i: number) => L + slot * i + (slot - bw) / 2;
  const bar = (i: number, from: number, to: number, fill: string, extra: Record<string, string> = {}) => (
    <rect x={x(i)} width={bw} y={y(Math.max(from, to))} height={Math.max(1, Math.abs(y(from) - y(to)))} fill={fill} {...extra} />
  );
  const lab = (i: number, v: number, text: string, color = C.ink) => (
    <text x={x(i) + bw / 2} y={y(v) - 8} textAnchor="middle" fontSize={narrow ? 12 : 14} fontWeight="600" fill={color}>{text}</text>
  );
  const cap = (i: number, lines: string[]) => (narrow ? lines.slice(0, 1) : lines).map((s, k) => (
    <text key={k} x={x(i) + bw / 2} y={H - B + 20 + k * 15} textAnchor="middle" fontSize={k ? 11.5 : narrow ? 11.5 : 13} fill={k ? C.muted : C.ink2} fontWeight={k ? 400 : 500}>{s}</text>
  ));
  const conn = (i: number, v: number) => <line x1={x(i) + bw} x2={x(i + 1)} y1={y(v)} y2={y(v)} stroke={C.muted} strokeDasharray="3 3" />;
  return (
    <svg className="chart num" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label={`${t("m_advertised", lang)} ${inr(adv)}, ${t("m_received", lang)} ${inr(rec)}, ${t("m_repay", lang)} ${inr(rep)}`}>
      <defs>
        <pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="6" height="6" fill={C.riskBg} /><line x1="0" y1="0" x2="0" y2="6" stroke={C.risk} strokeWidth="2" />
        </pattern>
      </defs>
      {ticks.map((v) => (
        <g key={v}>
          <line className="grid" x1={L} x2={W - R} y1={y(v)} y2={y(v)} />
          <text x={L - 10} y={y(v) + 4} textAnchor="end" fontSize="11.5">{inrShort(v)}</text>
        </g>
      ))}
      {bar(0, 0, adv, "#A9B2D6")}
      {lab(0, adv, inr(adv))}
      {cap(0, [t("m_advertised", lang)])}
      {conn(0, adv)}
      {bar(1, rec, adv, "url(#hatch)")}
      {lab(1, adv, inr(-fees), C.risk)}
      {cap(1, [narrow ? (lang === "hi" ? "फीस" : "Fees") : t("m_fees", lang), lang === "hi" ? "कभी नहीं मिली" : "never reaches you"])}
      {conn(1, rec)}
      {bar(2, 0, rec, C.primary)}
      {lab(2, rec, inr(rec))}
      {cap(2, [t("m_received", lang)])}
      {bar(3, 0, adv, "url(#hatch)")}
      {interest > 0 && bar(3, adv, rep, C.interest)}
      {bar(3, 0, rec, C.primary)}
      {lab(3, rep, inr(rep))}
      {cap(3, [t("m_repay", lang), lang === "hi" ? "फीस भी वापस चुकाते हैं" : "you repay the fees too"])}
      <line className="axis" x1={L} x2={W - R} y1={y(0)} y2={y(0)} />
    </svg>
  );
}

export function WaterfallLegend({ lang }: { lang: Lang }) {
  return (
    <div className="legend">
      <span><i style={{ background: C.primary }} />{lang === "hi" ? "पैसा जो आपको मिलता है" : "Money you actually get"}</span>
      <span><i style={{ background: `repeating-linear-gradient(45deg, ${C.riskBg} 0 3px, ${C.risk} 3px 5px)` }} />{t("m_fees", lang)}</span>
      <span><i style={{ background: C.interest }} />{t("m_interest", lang)}</span>
    </div>
  );
}

/* ------------------------------------------------------------------ APR scale */
export function AprScale({ apr, rate, stated, lang, w = 720 }: { apr: number; rate: number | null; stated: number | null; lang: Lang; w?: number }) {
  const W = w, H = 124, L = 12, R = 12, axisY = 62;
  const top = Math.min(3, Math.max(1.2, apr * 1.15));
  const sx = (v: number) => L + (W - L - R) * Math.sqrt(Math.min(v, top) / top);
  const ticks = (w < 520 ? [0, 0.36, 1, 2, 3] : [0, 0.12, 0.24, 0.36, 0.6, 1, 2, 3]).filter((v) => v <= top);
  const lvl = apr > 1 ? C.risk : apr > 0.36 ? C.check : C.ok;
  return (
    <svg className="chart num" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`APR ${pct(apr)}`}>
      <rect x={sx(0)} y={axisY - 10} width={sx(0.36) - sx(0)} height={20} fill={C.okBg} />
      <rect x={sx(0.36)} y={axisY - 10} width={sx(Math.min(1, top)) - sx(0.36)} height={20} fill={C.checkBg} />
      {top > 1 && <rect x={sx(1)} y={axisY - 10} width={sx(top) - sx(1)} height={20} fill={C.riskBg} />}
      {ticks.map((v) => (
        <g key={v}>
          <line x1={sx(v)} x2={sx(v)} y1={axisY + 10} y2={axisY + 15} stroke={C.muted} />
          <text x={sx(v)} y={axisY + 29} textAnchor="middle" fontSize="11.5">{pct(v, 0)}</text>
        </g>
      ))}
      {rate != null && Math.abs(rate - apr) > 0.005 && (
        <g>
          <line x1={sx(rate)} x2={sx(rate)} y1={axisY - 16} y2={axisY + 10} stroke={C.ink2} strokeWidth="2" strokeDasharray="3 2" />
          <text x={sx(rate)} y={H - 2} textAnchor={sx(rate) < 120 ? "start" : "middle"} fontSize="12" fill={C.ink2}>
            {t("apr_headline", lang)}: {pct(rate)}
          </text>
        </g>
      )}
      {stated != null && Math.abs(stated - apr) > 0.005 && Math.abs(stated - (rate ?? -1)) > 0.005 && (
        <g>
          <line x1={sx(stated)} x2={sx(stated)} y1={axisY - 16} y2={axisY + 10} stroke={C.check} strokeWidth="2" />
          <text x={sx(stated)} y={axisY - 22} textAnchor="end" fontSize="12" fill={C.check}>{t("apr_stated", lang)} {pct(stated)}</text>
        </g>
      )}
      <circle cx={sx(apr)} cy={axisY} r="8" fill={lvl} stroke="#fff" strokeWidth="2.5" />
      <text x={sx(apr)} y={18} textAnchor={sx(apr) > W - 90 ? "end" : "middle"} fontSize="14" fontWeight="700" fill={lvl}>APR {pct(apr)}</text>
      <line x1={sx(apr)} x2={sx(apr)} y1={24} y2={axisY - 9} stroke={lvl} strokeWidth="1.5" />
    </svg>
  );
}

/* ------------------------------------------------------------------ repayment schedule */
export function RepaymentChart({ rows, method, lang, w = 720 }: { rows: Row[]; method: string; lang: Lang; w?: number }) {
  if (!rows.length) return null;
  if (method === "single") {
    const r = rows[0];
    const W = w, H = 120, L = 10, R = 10;
    const max = r.payment;
    const sx = (v: number) => L + (W - L - R) * (v / max);
    return (
      <svg className="chart num" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${inr(r.payment)}`}>
        <text x={L} y={22} fontSize="13" fontWeight="600" fill={C.ink}>{lang === "hi" ? `दिन ${r.day ?? ""}: एक बार में ${inr(r.payment)}` : `Day ${r.day ?? ""}: ${inr(r.payment)} in one payment`}</text>
        <rect x={sx(0)} y={36} width={sx(r.principal) - sx(0)} height={34} fill={C.principal} />
        <rect x={sx(r.principal)} y={36} width={sx(r.payment) - sx(r.principal)} height={34} fill={C.interest} />
        <text x={sx(r.principal / 2)} y={58} textAnchor="middle" fontSize="13" fill="#fff" fontWeight="600">{w < 520 ? inr(r.principal) : `${t("principal", lang)} ${inr(r.principal)}`}</text>
        <text x={sx(r.principal + r.interest / 2)} y={58} textAnchor="middle" fontSize="13" fill={C.ink} fontWeight="600">{inr(r.interest)}</text>
        <text x={L} y={96} fontSize="12" fill={C.muted}>{lang === "hi" ? "मूलधन वही है जो लोन राशि थी, भले ही आपको कम मिला" : "Principal is the full loan amount, even though you received less"}</text>
      </svg>
    );
  }
  const W = w, H = 260, L = w < 520 ? 44 : 58, R = w < 520 ? 44 : 58, T = 16, B = 34;
  const maxPay = niceMax(Math.max(...rows.map((r) => r.payment)) * 1.1);
  const maxBal = niceMax(Math.max(rows[0].balance + rows[0].principal, ...rows.map((r) => r.balance)));
  const slot = (W - L - R) / rows.length, bw = Math.max(2, slot * 0.7);
  const x = (i: number) => L + slot * i + (slot - bw) / 2;
  const yp = (v: number) => T + (H - T - B) * (1 - v / maxPay);
  const yb = (v: number) => T + (H - T - B) * (1 - v / maxBal);
  const step = rows.length > 24 ? 6 : rows.length > 12 ? 3 : w < 520 ? 2 : 1;
  const balPath = rows.map((r, i) => `${i ? "L" : "M"}${x(i) + bw / 2},${yb(r.balance)}`).join(" ");
  const start = `M${x(0) + bw / 2},${yb(rows[0].balance + rows[0].principal)} `;
  return (
    <svg className="chart num" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={t("sched_title", lang)}>
      {[0, 0.5, 1].map((f) => (
        <g key={f}>
          <line className="grid" x1={L} x2={W - R} y1={yp(f * maxPay)} y2={yp(f * maxPay)} />
          <text x={L - 8} y={yp(f * maxPay) + 4} textAnchor="end" fontSize="11">{inrShort(f * maxPay)}</text>
          <text x={W - R + 8} y={yb(f * maxBal) + 4} fontSize="11" fill={C.risk}>{inrShort(f * maxBal)}</text>
        </g>
      ))}
      {rows.map((r, i) => (
        <g key={r.month}>
          <rect x={x(i)} width={bw} y={yp(r.principal)} height={yp(0) - yp(r.principal)} fill={C.principal}>
            <title>{`${t("month_n", lang, { n: r.month })}: ${t("principal", lang)} ${inr(r.principal)}, ${t("interest", lang)} ${inr(r.interest)}, ${t("balance", lang)} ${inr(r.balance)}`}</title>
          </rect>
          <rect x={x(i)} width={bw} y={yp(r.principal + r.interest)} height={yp(r.principal) - yp(r.principal + r.interest)} fill={C.interest} />
          {(i % step === 0 || i === rows.length - 1) && <text x={x(i) + bw / 2} y={H - B + 16} textAnchor="middle" fontSize="11">{r.month}</text>}
        </g>
      ))}
      <path d={start + balPath.replace(/^M/, "L")} fill="none" stroke={C.risk} strokeWidth="2" />
      <line className="axis" x1={L} x2={W - R} y1={yp(0)} y2={yp(0)} />
      <text x={(W) / 2} y={H - 2} textAnchor="middle" fontSize="11.5" fill={C.muted}>{lang === "hi" ? "महीना" : "Month"}</text>
    </svg>
  );
}

/* ------------------------------------------------------------------ generic line chart */
export function LineChart({ pts, markX, xFmt, yFmt, xTitle, color = C.risk, height = 220, refY, w = 720, fromZero = true }: {
  pts: { x: number; y: number }[]; markX?: number; xFmt: (v: number) => string; yFmt: (v: number) => string;
  xTitle: string; color?: string; height?: number; refY?: { y: number; label: string }; w?: number; fromZero?: boolean;
}) {
  if (pts.length < 2) return null;
  const W = w, H = height, L = 60, R = 18, T = 22, B = 38;
  const xs = pts.map((p) => p.x), ys = pts.map((p) => p.y);
  const x0 = Math.min(...xs), x1 = Math.max(...xs);
  const lo = Math.min(...ys, refY?.y ?? Infinity), hi = Math.max(1, ...ys, refY?.y ?? 0);
  const ymin = fromZero ? Math.min(0, lo) : Math.max(0, lo - (hi - lo) * 0.15);
  const ymax = fromZero ? niceMax(hi * 1.08) : hi + (hi - lo) * 0.15;
  const sx = (v: number) => L + (W - L - R) * ((v - x0) / (x1 - x0 || 1));
  const sy = (v: number) => T + (H - T - B) * (1 - (v - ymin) / (ymax - ymin || 1));
  const d = pts.map((p, i) => `${i ? "L" : "M"}${sx(p.x)},${sy(p.y)}`).join(" ");
  const area = `${d} L${sx(x1)},${sy(ymin)} L${sx(x0)},${sy(ymin)} Z`;
  const mk = markX !== undefined ? pts.reduce((a, p) => (Math.abs(p.x - markX) < Math.abs(a.x - markX) ? p : a), pts[0]) : null;
  const xt = (w < 520 ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1]).map((f) => x0 + f * (x1 - x0));
  return (
    <svg className="chart num" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={xTitle}>
      {[0, 0.5, 1].map((f) => {
        const v = ymin + f * (ymax - ymin);
        return (<g key={f}><line className="grid" x1={L} x2={W - R} y1={sy(v)} y2={sy(v)} /><text x={L - 8} y={sy(v) + 4} textAnchor="end" fontSize="11">{yFmt(v)}</text></g>);
      })}
      <path d={area} fill={color} opacity="0.08" />
      <path d={d} fill="none" stroke={color} strokeWidth="2.25" />
      {refY && (<g><line x1={L} x2={W - R} y1={sy(refY.y)} y2={sy(refY.y)} stroke={C.ink2} strokeDasharray="4 3" /><text x={W - R} y={sy(refY.y) - 6} textAnchor="end" fontSize="11.5" fill={C.ink2}>{refY.label}</text></g>)}
      {xt.map((v) => <text key={v} x={sx(v)} y={H - B + 18} textAnchor={v === x0 ? "start" : v === x1 ? "end" : "middle"} fontSize="11">{xFmt(Math.round(v * 100) / 100)}</text>)}
      <text x={(L + W - R) / 2} y={H - 3} textAnchor="middle" fontSize="11.5" fill={C.muted}>{xTitle}</text>
      <line className="axis" x1={L} x2={W - R} y1={sy(ymin)} y2={sy(ymin)} />
      {mk && (
        <g>
          <line x1={sx(mk.x)} x2={sx(mk.x)} y1={sy(mk.y)} y2={sy(ymin)} stroke={C.ink} strokeDasharray="2 3" />
          <circle cx={sx(mk.x)} cy={sy(mk.y)} r="5.5" fill={C.ink} stroke="#fff" strokeWidth="2" />
          <text x={sx(mk.x)} y={sy(mk.y) - 12} textAnchor={sx(mk.x) > W - 80 ? "end" : sx(mk.x) < L + 40 ? "start" : "middle"} fontSize="13" fontWeight="700" fill={C.ink}>{yFmt(mk.y)}</text>
        </g>
      )}
    </svg>
  );
}

/* ------------------------------------------------------------------ two-bar comparison */
export function CompareBars({ a, b, aLabel, bLabel, lang, w = 720 }: { a: number; b: number; aLabel: string; bLabel: string; lang: Lang; w?: number }) {
  const W = w, H = 120, L = w < 520 ? 112 : 150, R = 82;
  const max = Math.max(a, b);
  const sx = (v: number) => L + (W - L - R) * (v / max);
  const row = (yy: number, v: number, label: string, fill: string) => (
    <g>
      <text x={L - 12} y={yy + 21} textAnchor="end" fontSize="13" fill={C.ink2}>{label}</text>
      <rect x={L} y={yy} width={sx(v) - L} height={32} fill={fill} />
      <text x={sx(v) + 8} y={yy + 21} fontSize="13.5" fontWeight="600" fill={C.ink}>{inr(v)}</text>
    </g>
  );
  return (
    <svg className="chart num" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${aLabel} ${inr(a)}, ${bLabel} ${inr(b)}`}>
      {row(10, a, aLabel, C.ink2)}
      {row(62, b, bLabel, C.ok)}
    </svg>
  );
}
