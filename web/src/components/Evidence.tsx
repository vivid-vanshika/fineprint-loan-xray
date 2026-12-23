import { AlertCircle, Link2, Plus, SlidersHorizontal, X, Zap } from "lucide-react";
import { tx } from "../format";
import { t } from "../i18n";
import type { Clause, GEdge, L, Lang } from "../types";
import { Marked, useDash, type SimTab } from "./bits";

export const REL_ICON = { triggers: Zap, amplifies: Plus, depends_on: Link2, conflicts_with: AlertCircle } as const;

export function RelPill({ type, lang }: { type: GEdge["type"]; lang: Lang }) {
  const I = REL_ICON[type];
  return (
    <span className={`pill rel-${type}`} style={{ background: "#fff", borderColor: "currentColor" }}>
      <I className="i" />{t(`r_${type}` as const, lang)}
    </span>
  );
}

function Clip({ c, title, lang }: { c: Clause; title?: L; lang: Lang }) {
  return (
    <div className="qclip">
      <h3>
        <span>{c.id}{title ? ` · ${tx(title, lang)}` : ""}</span>
        <span className="pill lav num">{t("ev_page", lang, { p: c.page })}</span>
      </h3>
      <blockquote>“<Marked text={c.text} />”</blockquote>
      {c.section && <div className="sec">{c.section}</div>}
    </div>
  );
}

/** Which scenario shows the money effect of a connection. */
function simFor(e: GEdge): SimTab | null {
  const k = [e.from_kind, e.to_kind];
  if (k.includes("rate_reset")) return "rate";
  if (k.includes("foreclosure")) return "prepay";
  if (k.includes("bounce") || k.includes("autodebit")) return "miss";
  if (k.includes("late_fee") || k.includes("penal") || k.includes("default")) return "late";
  return null;
}

export function EvidencePanel({ floating }: { floating?: boolean }) {
  const { lang, evidence, clauses, result, show, go } = useDash();
  if (!evidence) return null;
  const close = () => show(null);
  let head: React.ReactNode = null, body: React.ReactNode = null, action: React.ReactNode = null;

  if (evidence.kind === "clause") {
    const c = clauses.get(evidence.clause);
    if (c) body = (
      <>
        {evidence.note && <div className="why">{tx(evidence.note, lang)}</div>}
        <Clip c={c} title={evidence.title} lang={lang} />
      </>
    );
  } else {
    const e = result.graph?.edges.find((x) => x.id === evidence.edge);
    const a = e && clauses.get(e.from), b = e && clauses.get(e.to);
    const na = result.graph?.nodes.find((n) => n.id === e?.from), nb = result.graph?.nodes.find((n) => n.id === e?.to);
    if (e && a && b) {
      head = <RelPill type={e.type} lang={lang} />;
      body = (
        <>
          <div className="why"><b>{t("why", lang)}</b>{tx(e.reason, lang)}</div>
          <Clip c={a} title={na?.label} lang={lang} />
          <Clip c={b} title={nb?.label} lang={lang} />
          <p className="small muted">{t(`r_${e.type}_long` as const, lang)}</p>
        </>
      );
      const s = simFor(e);
      if (s) action = (
        <button type="button" className="btn block" onClick={() => go("sim", { sim: s })}>
          <SlidersHorizontal className="i" />{t("simulate_this", lang)}
        </button>
      );
    }
  }

  return (
    <>
      <div className="backdrop on" onClick={close} />
      <aside className={`panel${floating ? " panel-float" : ""}`} aria-label={t("evidence", lang)}>
        <div className="ph">
          <h2>{t("evidence", lang)}</h2>
          {head}
          <button type="button" className="x" onClick={close} aria-label={t("close", lang)}><X className="i" /></button>
        </div>
        {body}
        <div className="grow" />
        {action}
      </aside>
    </>
  );
}
