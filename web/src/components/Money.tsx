import { AlertCircle, Calculator, GitFork, Info, Percent, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { AprScale, RepaymentChart, Sized, Waterfall, WaterfallLegend } from "../charts/Charts";
import { inr, pct, tx } from "../format";
import { t, type Key } from "../i18n";
import type { Flag, Metric, Term } from "../types";
import { Ev, StatusChip, useCountUp, useDash } from "./bits";

function Money({ v }: { v: number }) {
  const s = inr(v);
  return <><span className="r">₹</span>{s.replace(/^[−+]?₹/, "")}</>;
}

function MetricCard({ k, m, sub, cls, tone, delay }: { k: Key; m: Metric; sub: string; cls: string; tone?: "ok" | "lav" | "risk"; delay: number }) {
  const { lang } = useDash();
  const v = useCountUp(m.value, 900 + delay);
  const label = { en: t(k, "en"), hi: t(k, "hi") };
  return (
    <div className={`card metric ${cls}`}>
      <div className="mh">
        <span>{t(k, lang)}</span>
        {m.clause ? <Ev id={m.clause} title={label} tone={tone} /> : m.value != null && <span className="pill"><Calculator className="i" />{t("calculated", lang)}</span>}
      </div>
      {m.value == null
        ? <div className="mv na">{m.status === "low" ? t("s_low", lang) : t("not_in_doc", lang)}</div>
        : <div className="mv num" aria-label={m.display ?? undefined}><Money v={v} /></div>}
      <div className="ms">{sub}</div>
    </div>
  );
}

const IMPACT: Record<Flag["severity"], [Key, string, typeof AlertCircle] | null> = {
  red: ["imp_high", "risk", AlertCircle],
  amber: ["imp_watch", "warn", TriangleAlert],
  info: ["imp_info", "info", Info],
  green: null,
};

export function Overview() {
  const { lang, result: r, go } = useDash();
  const ex = r.exposure!;
  const terms = (r.terms ?? []).flatMap((g) => g.items);
  const term = (k: string) => terms.find((x) => x.key === k);
  const found = terms.filter((x) => x.status === "found").length;

  const fees = ex.advertised.value != null && ex.received.value != null ? ex.advertised.value - ex.received.value : null;
  const interest = ex.cost.value != null && fees != null ? ex.cost.value - fees : null;
  const repaySub = ex.emi_count
    ? (lang === "hi" ? `${inr(ex.emi)} की ${ex.emi_count} EMI` : `${ex.emi_count} monthly EMIs of ${inr(ex.emi)}`)
    : ex.days ? t("m_over", lang, { d: t("days", lang, { n: ex.days }) }) : "";
  const sub = [
    ex.emi_count ? t("ov_sub_n", lang, { n: ex.emi_count }) : ex.days ? t("ov_sub_d", lang, { n: ex.days }) : null,
    t("ov_sub_tail", lang, { n: found }),
  ].filter(Boolean).join(" · ");

  const apr = ex.apr.value;
  const lvl = apr == null ? "" : apr > 1 ? "risk" : apr > 0.36 ? "warn" : "";
  const rate = ex.stated_rate;
  const method = r.money?.method === "single_simple" ? "method_simple" : "method_irr";
  const aprLine = apr == null ? "" : rate == null ? t("apr_lede", lang)
    : Math.abs(apr - rate) < 0.02 ? t("apr_close", lang, { r: pct(rate) }) : t("apr_vs", lang, { r: pct(rate), a: pct(apr) });
  const rows = r.schedule?.rows ?? [];

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>{t("ov_title", lang)}</h1>
          <p className="sub">{sub}</p>
        </div>
        {r.graph && r.graph.edges.length > 0 && (
          <button type="button" className="btn" onClick={() => go("graph")}><GitFork className="i" />{t("explore_graph", lang)}</button>
        )}
      </div>

      <div className="metrics">
        <MetricCard k="m_advertised" m={ex.advertised} cls="m-adv" delay={0}
          sub={t("sanctioned", lang)} />
        <MetricCard k="m_received" m={ex.received} cls="m-rec" tone="ok" delay={60}
          sub={fees ? t("after_ded", lang, { amt: inr(fees) }) : ""} />
        <MetricCard k="m_repay" m={ex.total_repay} cls="m-rep" tone="lav" delay={120} sub={repaySub} />
        <MetricCard k="m_cost" m={ex.cost} cls={`m-cost${ex.cost.value ? " pulse" : ""}`} tone="risk" delay={180}
          sub={fees != null && interest != null ? t("cost_split", lang, { f: inr(fees), i: inr(interest) }) : t("interest", lang)} />
      </div>

      {apr != null && (
        <div className="card apr-strip">
          <span className={`ic ${lvl}`}><Percent className="i" /></span>
          <div>
            <div className="tt">
              <b className="num">{pct(apr)} {t("apr_eff", lang)}</b>
              <span className="pill"><Info className="i" />{t(method, lang)}</span>
            </div>
            <p className="d">{aprLine}</p>
          </div>
          <span className="end"><Ev id={term("interest")?.clause ?? term("stated_apr")?.clause} title={{ en: "Interest rate", hi: "ब्याज दर" }} /></span>
        </div>
      )}

      <div className="two">
        <ExposureCard />
        <Checks terms={[term("kfs"), term("lender"), term("stated_apr"), term("cooling_off"), term("contact_access")]} />
      </div>

      <div className="charts">
        <div className="card">
          <h2>{t("m_title", lang)}</h2>
          <p className="sub">{t("wf_sub", lang)}</p>
          <Sized>{(w) => <Waterfall ex={ex} lang={lang} w={w} />}</Sized>
          <WaterfallLegend lang={lang} />
        </div>
        {apr != null && (
          <div className="card">
            <h2>{t("apr_title", lang)}</h2>
            <p className="sub">{t("apr_lede", lang)}</p>
            <Sized>{(w) => <AprScale apr={apr} rate={ex.stated_rate} stated={ex.stated_apr} lang={lang} w={w} />}</Sized>
            <p className="small muted" style={{ marginTop: 8 }}>{t("apr_bands_note", lang)}</p>
            <details className="how">
              <summary>{t("apr_how", lang)}</summary>
              <ul>
                {ex.apr.method && <li>{tx(ex.apr.method, lang)}</li>}
                {ex.assumptions.map((a, i) => <li key={i}>{tx(a, lang)}</li>)}
              </ul>
            </details>
          </div>
        )}
        {rows.length > 0 && (
          <div className="card">
            <h2>{t("sched_title", lang)}</h2>
            <p className="sub">{t(r.schedule!.method === "flat" ? "sched_lede_flat" : r.schedule!.method === "single" ? "sched_lede_single" : "sched_lede_reducing", lang)}</p>
            <Sized>{(w) => <RepaymentChart rows={rows} method={r.schedule!.method!} lang={lang} w={w} />}</Sized>
            {r.schedule!.method !== "single" && (
              <div className="legend">
                <span><i style={{ background: "#4353EA" }} />{t("principal", lang)}</span>
                <span><i style={{ background: "#8B7CFF" }} />{t("interest", lang)}</span>
                <span><i className="line" />{t("balance", lang)}</span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function ExposureCard() {
  const { lang, result: r } = useDash();
  const [all, setAll] = useState(false);
  const order = { red: 0, amber: 1, info: 2, green: 3 };
  const fs = r.flags.filter((f) => f.severity !== "green").sort((a, b) => order[a.severity] - order[b.severity]);
  const shown = all ? fs : fs.slice(0, 5);
  return (
    <div className="card">
      <div className="card-head">
        <h2>{t("exposure", lang)}</h2>
        <span className="count num">{t("items_flagged", lang, { n: fs.length })}</span>
      </div>
      {fs.length === 0 ? <p className="muted">{t("no_findings", lang)}</p> : (
        <div className="rowlist">
          {shown.map((f) => <FlagRow key={f.id + f.title.en} f={f} />)}
        </div>
      )}
      {fs.length > 5 && (
        <button type="button" className="link more" onClick={() => setAll(!all)}>
          {all ? t("show_less", lang) : t("show_all", lang, { n: fs.length })}
        </button>
      )}
      <p className="notice"><Info className="i" />{t("not_violation", lang)}</p>
    </div>
  );
}

function FlagRow({ f }: { f: Flag }) {
  const { lang } = useDash();
  const imp = IMPACT[f.severity];
  return (
    <div>
      <div className="tx">
        <b>{tx(f.title, lang)}</b>
        {f.detail && <span>{tx(f.detail, lang)}</span>}
      </div>
      <div className="tags">
        {imp && (() => { const [k, tone, I] = imp; return <span className={`pill ${tone}`}><I className="i" />{t(k, lang)}</span>; })()}
        <Ev id={f.clause?.id} title={f.title} note={f.detail ?? undefined} />
      </div>
    </div>
  );
}

function Checks({ terms }: { terms: (Term | undefined)[] }) {
  const { lang } = useDash();
  const list = terms.filter((x): x is Term => !!x);
  return (
    <div className="card">
      <div className="card-head">
        <h2>{t("doc_checks", lang)}</h2>
        <span className="count num">{t("checks_n", lang, { n: list.length })}</span>
      </div>
      <div className="rowlist">
        {list.map((it) => (
          <div key={it.key}>
            <div className="tx">
              <b>{tx(it.label, lang)}</b>
              <span>{it.value ? tx(it.value, lang) : t("not_in_doc", lang)}</span>
            </div>
            <div className="tags">
              <StatusChip s={it.status} lang={lang} good={it.key !== "contact_access"} />
              <Ev id={it.clause} title={it.label} />
            </div>
          </div>
        ))}
      </div>
      <p className="notice"><Info className="i" />{t("nf_means", lang)}</p>
    </div>
  );
}

/** Insurance and other documents: the flag list on its own. */
export function Findings({ flags }: { flags: Flag[] }) {
  const { lang } = useDash();
  const order = { red: 0, amber: 1, info: 2, green: 3 };
  const fs = [...flags].sort((a, b) => order[a.severity] - order[b.severity]);
  return (
    <div className="card">
      <div className="card-head"><h2>{t("findings", lang)}</h2><span className="count num">{t("items_flagged", lang, { n: fs.length })}</span></div>
      <div className="rowlist">{fs.map((f) => <FlagRow key={f.id + f.title.en} f={f} />)}</div>
      <p className="notice"><Info className="i" />{t("not_violation", lang)}</p>
    </div>
  );
}
