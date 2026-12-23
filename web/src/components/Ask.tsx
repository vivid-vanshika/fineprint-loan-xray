import { ArrowUpRight, Minus, MessageSquare, Send } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";
import type { Answer, Page } from "../types";
import { Marked, useDash } from "./bits";

interface QA { id: number; q: string; a?: Answer; err?: boolean }

export function Ask({ pages }: { pages: Page[] }) {
  const { lang, result: r, show, go, clauses } = useDash();
  const [q, setQ] = useState("");
  const [items, setItems] = useState<QA[]>([]);
  const seq = useRef(0);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [items]);

  const ask = async (question: string) => {
    const text = question.trim();
    if (text.length < 2) return;
    const id = ++seq.current;
    setQ("");
    setItems((x) => [...x, { id, q: text }]);
    try {
      const a = await api.ask(pages, text, lang);
      setItems((x) => x.map((it) => (it.id === id ? { ...it, a } : it)));
    } catch {
      setItems((x) => x.map((it) => (it.id === id ? { ...it, err: true } : it)));
    }
  };
  const chips = r.doc_type === "insurance" ? [] : (["q1", "q2", "q3", "q4", "q5"] as const);
  const inGraph = (id: string | null) => !!id && !!r.graph?.nodes.some((n) => n.id === id);

  return (
    <div className="page">
      <div className="ask">
        <div style={{ marginBottom: 24 }}>
          <h1>{t("ask_title2", lang)}</h1>
          <p className="sub" style={{ marginTop: 4 }}>{t("ask_sub", lang)}</p>
        </div>
        <div className="thread" aria-live="polite">
          {items.length === 0 && (
            <div className="empty-ask"><div className="ic"><MessageSquare className="i" /></div>{t("ask_empty", lang)}</div>
          )}
          {items.map((it) => (
            <div key={it.id} style={{ display: "contents" }}>
              <div className="bubble">{it.q}</div>
              {!it.a && !it.err && (
                <div className="card answer"><span className="muted small" style={{ display: "inline-flex", gap: 8, alignItems: "center" }}><span className="spin" style={{ color: "var(--primary)" }} />{t("thinking", lang)}</span></div>
              )}
              {it.err && <div className="card answer" style={{ color: "var(--risk-ink)" }}>{t("err_server", lang)}</div>}
              {it.a && !it.a.found && (
                <div className="card answer none">
                  <span className="ic"><Minus className="i" /></span>
                  <div><b>{t("doc_silent", lang)}</b><span>{t("doc_silent_sub", lang)}</span></div>
                  <span className="pill risk">{t("s_not_found", lang)}</span>
                </div>
              )}
              {it.a && it.a.found && (
                <div className="card answer">
                  <p>{it.a.answer}</p>
                  {it.a.quote && (
                    <div className="q">
                      <div className="qh">
                        <span>{t("quoted", lang)}{it.a.clause ? ` · ${it.a.clause}` : ""}</span>
                        {it.a.page != null && <span className="pill lav num">{t("ev_page", lang, { p: it.a.page })}</span>}
                      </div>
                      <p>“<Marked text={it.a.quote} />”</p>
                      {it.a.clause && clauses.has(it.a.clause) && (
                        <div className="qf" style={{ gap: 16 }}>
                          <button type="button" className="link small" onClick={() => show({ kind: "clause", clause: it.a!.clause! })}>{t("show_ev", lang)}</button>
                          {inGraph(it.a.clause) && (
                            <button type="button" className="link small" onClick={() => go("graph", { node: it.a!.clause! })}>{t("open_graph", lang)}<ArrowUpRight className="i" /></button>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
          <div ref={end} className="endmark" />
        </div>
        <div className="composer">
          {chips.length > 0 && (
            <div className="chips">{chips.map((k) => <button type="button" key={k} onClick={() => ask(t(k, lang))}>{t(k, lang)}</button>)}</div>
          )}
          <form onSubmit={(e) => { e.preventDefault(); ask(q); }}>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("ask_ph2", lang)} aria-label={t("ask_ph2", lang)} />
            <button className="btn" type="submit">{t("ask_send", lang)}<Send className="i" /></button>
          </form>
        </div>
      </div>
    </div>
  );
}
