import { FilePlus2, FileText, GitFork, Info, LayoutGrid, ListChecks, MessageSquare, SlidersHorizontal, TriangleAlert } from "lucide-react";
import { useEffect, useMemo, useState, type ComponentType } from "react";
import { tx } from "../format";
import { t, type Key } from "../i18n";
import type { Evidence, Lang, Page, Result } from "../types";
import { Ask } from "./Ask";
import { DashCtx, LangSwitch, Logo, type SimTab, type Tab } from "./bits";
import { ClauseMap } from "./ClauseMap";
import { EvidencePanel } from "./Evidence";
import { Findings, Overview } from "./Money";
import { Scenarios } from "./Scenarios";
import { Terms } from "./Terms";

export type AiState = { kind: "running" | "done" | "off" | "failed"; changed?: number };

const NAV: Record<Tab, [ComponentType<{ className?: string }>, Key]> = {
  overview: [LayoutGrid, "nav_overview"],
  terms: [ListChecks, "nav_terms"],
  graph: [GitFork, "nav_graph"],
  sim: [SlidersHorizontal, "nav_simulator"],
  ask: [MessageSquare, "nav_ask"],
  findings: [TriangleAlert, "findings"],
};

export function Dashboard({ lang, setLang, title, pages, result, ai, onNew }: {
  lang: Lang; setLang: (l: Lang) => void; title: string; pages: Page[]; result: Result; ai: AiState; onNew: () => void;
}) {
  const isLoan = result.doc_type === "loan" && !!result.exposure;
  const [tab, setTab] = useState<Tab>(isLoan ? "overview" : "findings");
  const [simTab, setSimTab] = useState<SimTab>("late");
  const [evidence, setEvidence] = useState<Evidence>(null);
  const clauses = useMemo(() => new Map(result.clauses.map((c) => [c.id, c])), [result]);
  useEffect(() => { window.scrollTo({ top: 0 }); }, [tab]);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setEvidence(null); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);

  const go = (to: Tab, opts: { sim?: SimTab; node?: string } = {}) => {
    if (opts.sim) setSimTab(opts.sim);
    setEvidence(opts.node ? { kind: "clause", clause: opts.node } : null);
    setTab(to);
  };
  const tabs: Tab[] = isLoan ? ["overview", "terms", "graph", "sim", "ask"] : ["findings", "ask"];
  const reds = result.flags.filter((f) => f.severity === "red").length;
  const tone = result.verdict.level === "red" ? "risk" : result.verdict.level === "amber" ? "warn" : "ok";

  return (
    <DashCtx.Provider value={{ lang, result, clauses, evidence, show: setEvidence, go, simTab, setSimTab }}>
      <div className="shell">
        <nav className="rail-nav" aria-label="Sections">
          <button type="button" className="logo-btn" onClick={onNew} aria-label={t("home", lang)}><Logo /></button>
          {tabs.map((k) => {
            const [I, key] = NAV[k];
            return (
              <button key={k} type="button" className="nb" aria-current={tab === k ? "page" : undefined} aria-label={t(key, lang)} onClick={() => go(k)}>
                <I />
                <span className="tip">{t(key, lang)}</span>
                {k === "overview" && reds > 0 && tab !== "overview" && <span className="dot num">{reds}</span>}
              </button>
            );
          })}
          <span className="spacer" />
          <button type="button" className="nb" onClick={onNew} aria-label={t("nav_new", lang)}>
            <FilePlus2 /><span className="tip">{t("nav_new", lang)}</span>
          </button>
        </nav>

        <div style={{ minWidth: 0, display: "flex", flexDirection: "column" }}>
          <header className="topbar">
            <div className="doc">
              <FileText className="i" />
              <span className="n">{title}</span>
              <span className={`pill ${tone} hide-sm`}>{tx(result.verdict.title, lang)}</span>
            </div>
            <div className="right">
              <span className="pill hide-sm" aria-live="polite">
                {ai.kind === "running" && <><span className="spin" style={{ color: "var(--primary)" }} />{t("ai_checking", lang)}</>}
                {ai.kind === "done" && (ai.changed ? t("ai_changed", lang, { n: ai.changed }) : t("ai_done", lang))}
                {ai.kind === "off" && t("ai_off", lang)}
                {ai.kind === "failed" && t("ai_failed", lang)}
              </span>
              <LangSwitch lang={lang} set={setLang} />
              <span className="pill hide-sm"><Info className="i" />{t("not_advice", lang)}</span>
            </div>
          </header>

          {result.low_ocr_pages.length > 0 && (
            <p className="notice warn" style={{ margin: "16px clamp(16px,4vw,56px) 0" }}>
              <TriangleAlert className="i" />{t("low_ocr", lang, { p: result.low_ocr_pages.join(", ") })}
            </p>
          )}

          <main style={{ flex: 1 }} key={tab}>
            {tab === "overview" && <Overview />}
            {tab === "terms" && <Terms />}
            {tab === "graph" && <ClauseMap />}
            {tab === "sim" && <Scenarios />}
            {tab === "ask" && <Ask pages={pages} />}
            {tab === "findings" && (
              <div className="page">
                <div className="page-head"><div><h1>{t("findings", lang)}</h1><p className="sub">{t("ins_note", lang)}</p></div></div>
                <Findings flags={result.flags} />
              </div>
            )}
          </main>
          <footer className="foot">{t("foot", lang)}</footer>
        </div>
      </div>
      {tab !== "graph" && <EvidencePanel floating />}
    </DashCtx.Provider>
  );
}
