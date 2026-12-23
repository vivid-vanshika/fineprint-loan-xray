import { FileText } from "lucide-react";
import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { t } from "../i18n";
import type { Clause, Evidence, L, Lang, Result, Status } from "../types";

export type Tab = "overview" | "terms" | "graph" | "sim" | "ask" | "findings";
export type SimTab = "late" | "miss" | "prepay" | "rate";

export interface Ctx {
  lang: Lang;
  result: Result;
  clauses: Map<string, Clause>;
  evidence: Evidence;
  show: (e: Evidence) => void;
  go: (tab: Tab, opts?: { sim?: SimTab; node?: string }) => void;
  simTab: SimTab;
  setSimTab: (s: SimTab) => void;
}
export const DashCtx = createContext<Ctx>(null as unknown as Ctx);
export const useDash = () => useContext(DashCtx);

/** Evidence pill, "p. 2 · C04". Opens the exact clause in the evidence panel. */
export function Ev({ id, title, note, tone }: { id: string | null | undefined; title?: L; note?: L; tone?: "ok" | "lav" | "risk" }) {
  const { lang, clauses, show, evidence } = useDash();
  if (!id) return null;
  const c = clauses.get(id);
  if (!c) return null;
  const on = evidence?.kind === "clause" && evidence.clause === id;
  return (
    <button type="button" className={`ev num${tone ? " t-" + tone : ""}`} aria-pressed={on}
      onClick={() => show({ kind: "clause", clause: id, title, note })}
      aria-label={t("clause_on_page", lang, { c: id, p: c.page })}>
      {t("ev_page", lang, { p: c.page })} · {id}
    </button>
  );
}

export function StatusChip({ s, lang, good = true }: { s: Status; lang: Lang; good?: boolean }) {
  const tone = s === "low" ? "warn" : (s === "found") === good ? "ok" : "risk";
  const icon = s === "found" ? "✓" : s === "low" ? "!" : "–";
  return (
    <span className={`pill ${tone}`}>
      <b aria-hidden="true" style={{ fontWeight: 600 }}>{icon}</b>
      {t(s === "found" ? "s_found" : s === "low" ? "s_low" : "s_not_found", lang)}
    </span>
  );
}

export function Logo({ size = 36 }: { size?: number }) {
  return (
    <span className="logo" style={{ width: size, height: size, borderRadius: size * 0.31 }} aria-hidden="true">
      <FileText />
    </span>
  );
}

export function LangSwitch({ lang, set, long }: { lang: Lang; set: (l: Lang) => void; long?: boolean }) {
  return (
    <div className="langs" role="group" aria-label="Language">
      <button type="button" aria-pressed={lang === "en"} onClick={() => set("en")}>{long ? "English" : "EN"}</button>
      <button type="button" aria-pressed={lang === "hi"} onClick={() => set("hi")} lang="hi">{long ? "हिंदी" : "हिं"}</button>
    </div>
  );
}

/** Counts a figure up from 0 once, over ~900ms; shows the final value at once if motion is reduced. */
export function useCountUp(target: number | null, ms = 900) {
  const [v, setV] = useState(target ?? 0);
  const first = useRef(true);
  useEffect(() => {
    if (target == null) return;
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (reduce || !first.current) { setV(target); return; }
    first.current = false;
    let raf = 0;
    const t0 = performance.now();
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / ms);
      setV(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target, ms]);
  return v;
}

/** Highlights money, percentages and durations inside a quoted clause. */
export function Marked({ text }: { text: string }) {
  const rx = /(₹\s?[\d,]+(?:\.\d+)?|Rs\.?\s?[\d,]+|\d+(?:\.\d+)?\s?%(?:\s?(?:per|p\.a\.|a)\s?\w+)?|\d+\s(?:calendar\s)?(?:days?|months?|EMIs?))/gi;
  const out: ReactNode[] = [];
  let last = 0, m: RegExpExecArray | null, k = 0;
  while ((m = rx.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index));
    out.push(<mark key={k++}>{m[0]}</mark>);
    last = m.index + m[0].length;
  }
  out.push(text.slice(last));
  return <>{out}</>;
}
