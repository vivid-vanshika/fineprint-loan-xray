import { Check, FileCheck2, FileText, Info, ShieldCheck, Sparkles, TriangleAlert } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "./api";
import { LangSwitch, Logo } from "./components/bits";
import { Dashboard, type AiState } from "./components/Dashboard";
import { Landing } from "./components/Landing";
import { t, type Key } from "./i18n";
import type { Lang, Page, Result, SampleInfo } from "./types";

type View =
  | { kind: "landing" }
  | { kind: "analysing"; name: string; files: number; step: number; frac: number; detail?: string }
  | { kind: "error"; msg: string }
  | { kind: "dash" };

const STEPS: Key[] = ["st_read", "st_mask", "st_extract", "st_verify", "st_calc"];
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

function savedLang(): Lang {
  try { return localStorage.getItem("fp-lang") === "hi" ? "hi" : "en"; } catch { return "en"; }
}

/** Count terms whose value or status the AI pass changed. */
function changes(a: Result, b: Result): number {
  const flat = (r: Result) => new Map((r.terms ?? []).flatMap((g) => g.items).map((i) => [i.key, `${i.status}|${i.value?.en ?? ""}`]));
  const A = flat(a), B = flat(b);
  let n = 0;
  for (const [k, v] of B) if (A.get(k) !== v) n++;
  return n;
}

export function App() {
  const [lang, setLang] = useState<Lang>(savedLang);
  const [view, setView] = useState<View>({ kind: "landing" });
  const [doc, setDoc] = useState<{ title: string; pages: Page[] } | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [ai, setAi] = useState<AiState>({ kind: "off" });
  const aiAvailable = useRef(false);
  const run = useRef(0);
  const retry = useRef<() => void>(() => {});

  useEffect(() => { api.health().then((h) => { aiAvailable.current = h.ai !== "offline"; }).catch(() => {}); }, []);
  useEffect(() => {
    document.documentElement.lang = lang;
    document.body.classList.toggle("hi", lang === "hi");
    try { localStorage.setItem("fp-lang", lang); } catch { /* private mode */ }
  }, [lang]);

  /** Rules result first (milliseconds), then the AI pass upgrades it in the background. */
  async function analyse(title: string, pages: Page[], showSteps: boolean) {
    const id = ++run.current;
    let first: Result;
    try {
      if (showSteps) setView((v) => (v.kind === "analysing" ? { ...v, step: 1, frac: 1 } : v));
      first = await api.analyze(pages, false);
    } catch {
      setView({ kind: "error", msg: t("err_server", lang) });
      return;
    }
    if (id !== run.current) return;
    if (showSteps) {
      // the server did masking, extraction, verification and maths in one call; tick them off briefly
      for (let s = 2; s <= 5; s++) { setView((v) => (v.kind === "analysing" ? { ...v, step: s } : v)); await wait(110); }
      if (id !== run.current) return;
    }
    setDoc({ title, pages });
    setResult(first);
    setView({ kind: "dash" });
    if (!aiAvailable.current) { setAi({ kind: "off" }); return; }
    setAi({ kind: "running" });
    try {
      const second = await api.analyze(pages, true);
      if (id !== run.current) return;
      if (second.engine === "ai") {
        setAi({ kind: "done", changed: changes(first, second) });
        setResult(second);
      } else setAi({ kind: "failed" });
    } catch {
      if (id === run.current) setAi({ kind: "failed" });
    }
  }

  async function onFiles(files: File[]) {
    retry.current = () => onFiles(files);
    const name = files[0].name;
    setView({ kind: "analysing", name, files: files.length, step: 0, frac: 0.03 });
    let pages: Page[];
    try {
      const { readFiles } = await import("./reader");
      pages = await readFiles(files, (step, i, n) =>
        setView((v) => (v.kind === "analysing"
          ? { ...v, frac: i / n, detail: t(step === "ocr" ? "ocr_page" : "reading_page", lang, { i, n }) } : v)));
    } catch {
      setView({ kind: "error", msg: t("err_read", lang) });
      return;
    }
    if (pages.reduce((s, p) => s + p.text.trim().length, 0) < 40) {
      setView({ kind: "error", msg: t("err_read", lang) });
      return;
    }
    setView((v) => (v.kind === "analysing" ? { ...v, detail: `${pages.length} ${t(pages.length === 1 ? "page" : "pages", lang)}` } : v));
    const base = name.replace(/\.[^.]+$/, "");
    await analyse(files.length > 1 ? `${base} +${files.length - 1}` : base, pages, true);
  }

  async function onSample(s: SampleInfo) {
    retry.current = () => onSample(s);
    try {
      const d = await api.sample(s.id);
      await analyse(d.title, d.pages, false);
    } catch {
      setView({ kind: "error", msg: t("err_server", lang) });
    }
  }

  const home = () => { run.current++; setView({ kind: "landing" }); setResult(null); setDoc(null); setAi({ kind: "off" }); };

  if (view.kind === "dash" && result && doc) {
    return <Dashboard key={doc.title + doc.pages.length} lang={lang} setLang={setLang} title={doc.title} pages={doc.pages} result={result} ai={ai} onNew={home} />;
  }

  return (
    <>
      <header className="l-top">
        <div style={{ display: "flex", alignItems: "center", gap: 14, minWidth: 0 }}>
          <button type="button" className="brand" onClick={home} aria-label={t("home", lang)}><Logo />FinePrint</button>
          {view.kind === "analysing" && (
            <span className="muted small hide-sm" style={{ display: "inline-flex", gap: 6, alignItems: "center", borderLeft: "1px solid var(--border)", paddingLeft: 14, minWidth: 0 }}>
              <FileText className="i" /><span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{view.name}</span>
            </span>
          )}
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <LangSwitch lang={lang} set={setLang} long={view.kind === "landing"} />
          {view.kind !== "landing" && <span className="pill hide-sm"><Info className="i" />{t("not_advice", lang)}</span>}
        </div>
      </header>

      {view.kind === "landing" && <Landing lang={lang} onFiles={onFiles} onSample={onSample} />}

      {view.kind === "analysing" && (
        <div className="an-wrap">
          <div className="card an" role="status">
            <div className="orb"><FileCheck2 /></div>
            <h1>{t("an_title", lang)}</h1>
            <p className="sub">{view.detail ?? (view.files > 1 ? t("n_files", lang, { n: view.files }) : view.name)}</p>
            <div className="steps">
              {STEPS.map((k, i) => {
                const st = i < view.step ? "done" : i === view.step ? "now" : "wait";
                return (
                  <div key={k} className={`step ${st}`}>
                    <span className="si">{st === "done" ? <Check /> : st === "now" ? <Sparkles /> : i + 1}</span>
                    <span className="sn">{t(k, lang)}</span>
                    <span className="st">{t(st === "done" ? "st_done" : st === "now" ? "st_now" : "st_wait", lang)}</span>
                    {st === "now" && i === 0 && <span className="bar"><i style={{ width: `${Math.max(6, Math.round(view.frac * 100))}%` }} /></span>}
                  </div>
                );
              })}
            </div>
            <p className="notice"><ShieldCheck className="i" />{t("only_verified", lang)}</p>
          </div>
        </div>
      )}

      {view.kind === "error" && (
        <div className="an-wrap">
          <div className="card an err" role="alert">
            <div className="orb" style={{ color: "var(--risk)", boxShadow: "0 0 0 6px var(--risk-bg)", animation: "none" }}><TriangleAlert /></div>
            <p>{view.msg}</p>
            <div style={{ display: "flex", gap: 8, justifyContent: "center" }}>
              <button type="button" className="btn" onClick={() => retry.current()}>{t("try_again", lang)}</button>
              <button type="button" className="btn ghost" onClick={home}>{t("new_doc", lang)}</button>
            </div>
          </div>
        </div>
      )}

      <footer className="foot">{t("foot", lang)}</footer>
    </>
  );
}
