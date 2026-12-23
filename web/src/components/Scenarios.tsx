import { CircleAlert, CircleCheck, CircleHelp, Clock, Minus, Percent, Plus, Sigma } from "lucide-react";
import { useMemo, useState, type ReactNode } from "react";
import { LineChart, Sized } from "../charts/Charts";
import { inr, inrShort, pct, tx } from "../format";
import { t, type Key } from "../i18n";
import { ctxOf, late, lateCurve, NOT_STATED, prepay, rateChange, type Outcome } from "../sim";
import type { L } from "../types";
import { Ev, useDash, type SimTab } from "./bits";

type C = ReturnType<typeof ctxOf>;
const CARDS: [SimTab, Key, Key, string, typeof Clock][] = [
  ["late", "sc_late2", "d_late", "sc-pea", Clock],
  ["miss", "sc_miss2", "d_miss", "sc-ros", CircleAlert],
  ["prepay", "sc_prepay2", "d_prepay", "sc-min", CircleCheck],
  ["rate", "sc_rate2", "d_rate", "sc-sky", Percent],
];

export function Scenarios() {
  const { lang, result: r, simTab, setSimTab } = useDash();
  const c = useMemo(() => ctxOf(r), [r]);
  const body = simTab === "late" ? <Late c={c} /> : simTab === "miss" ? <Miss c={c} /> : simTab === "prepay" ? <Prepay c={c} /> : <Rate c={c} />;
  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>{t("sim_title2", lang)}</h1>
          <p className="sub">{t("sim_sub", lang)}</p>
        </div>
        <span className="formula-pill"><Sigma className="i" />{t("by_formula", lang)}</span>
      </div>
      <div className="sim">
        <div className="scol">
          <div className="col-h">{t("choose_sc", lang)}</div>
          <div className="scards" role="radiogroup" aria-label={t("choose_sc", lang)}>
            {CARDS.map(([k, title, desc, cls, I]) => (
              <button key={k} type="button" className={`scard ${cls}`} aria-pressed={simTab === k} onClick={() => setSimTab(k)}>
                <b>{t(title, lang)}</b><I /><span>{t(desc, lang)}</span>
              </button>
            ))}
          </div>
        </div>
        {body}
      </div>
    </div>
  );
}

/* ---------- shared pieces ---------- */

function Frame({ controls, applied, result, chart }: { controls: ReactNode; applied?: (string | undefined | null)[]; result: ReactNode; chart?: ReactNode }) {
  const { lang } = useDash();
  const ids = [...new Set((applied ?? []).filter((x): x is string => !!x))];
  return (
    <>
      <div className="card">
        <h2 style={{ marginBottom: 20 }}>{t("adjust", lang)}</h2>
        {controls}
        {ids.length > 0 && (
          <div className="applied">
            <div className="k">{t("applied", lang)}</div>
            <div className="chips">{ids.map((id) => <Ev key={id} id={id} />)}</div>
          </div>
        )}
      </div>
      <div>{result}</div>
      {chart && <div className="card sim-chart" style={{ gridColumn: "1 / -1" }}>{chart}</div>}
    </>
  );
}

function Cant({ missing, reason, clause }: { missing: L[]; reason?: L; clause?: string }) {
  const { lang } = useDash();
  return (
    <div className="cant" style={{ marginTop: 0 }}>
      <div className="h"><CircleHelp />{reason ? tx(reason, lang) : tx(NOT_STATED, lang)}</div>
      {missing.length > 0 && (
        <>
          <p>{t("missing", lang)}</p>
          <div className="chips">{missing.map((m, i) => <span key={i}>{tx(m, lang)}</span>)}</div>
        </>
      )}
      {clause && <div style={{ marginTop: 12, marginLeft: 30 }}><Ev id={clause} /></div>}
    </div>
  );
}

function Slider({ label, value, min, max, step = 1, set, fmt, ends }: {
  label: string; value: number; min: number; max: number; step?: number; set: (v: number) => void; fmt: (v: number) => string; ends?: [string, string, string?];
}) {
  const p = max > min ? ((value - min) / (max - min)) * 100 : 0;
  return (
    <div className="ctrl">
      <label>{label}<output className="num">{fmt(value)}</output></label>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => set(+e.target.value)} aria-label={label}
        style={{ ["--p" as string]: `${p}%` }} />
      {ends && <div className="scale num"><span>{ends[0]}</span>{ends[2] && <span>{ends[2]}</span>}<span>{ends[1]}</span></div>}
    </div>
  );
}

function Stepper({ value, min, max, set, label }: { value: number; min: number; max: number; set: (v: number) => void; label: string }) {
  const { lang } = useDash();
  return (
    <div className="ctrl">
      <label>{label}</label>
      <div className="stepper">
        <button type="button" disabled={value <= min} onClick={() => set(value - 1)} aria-label="−"><Minus className="i" /></button>
        <output className="num">{t("month_of", lang, { m: value, n: max })}</output>
        <button type="button" disabled={value >= max} onClick={() => set(value + 1)} aria-label="+"><Plus className="i" /></button>
      </div>
    </div>
  );
}

function Bars({ a, b, aLabel, bLabel, bColor = "var(--risk)" }: { a: number; b: number; aLabel: string; bLabel: string; bColor?: string }) {
  const max = Math.max(a, b, 1);
  return (
    <div className="bars">
      <div className="bl"><b>{aLabel}</b><span className="num">{inr(a)}</span></div>
      <div className="track"><i style={{ width: `${(a / max) * 100}%`, background: "var(--ok)" }} /></div>
      <div className="bl"><b style={{ color: bColor === "var(--risk)" ? "var(--risk-ink)" : undefined }}>{bLabel}</b><span className="num">{inr(b)}</span></div>
      <div className="track"><i style={{ width: `${(b / max) * 100}%`, background: bColor }} /></div>
    </div>
  );
}

function Breakdown({ o, totalLabel }: { o: Extract<Outcome, { ok: true }>; totalLabel: string }) {
  const { lang } = useDash();
  return (
    <>
      <div className="lines">
        {o.lines.map((li, i) => (
          <div className="li" key={i}>
            <span className="lab">{tx(li.label, lang)} <Ev id={li.clause} title={li.label} /></span>
            <span className="a num">{inr(li.amount)}</span>
          </div>
        ))}
        <div className="li tot"><span className="lab">{totalLabel}</span><span className="a num">{inr(o.total)}</span></div>
      </div>
      {o.notIncluded.length > 0 && <p className="small muted" style={{ marginTop: 8 }}>{t("not_included", lang)} {o.notIncluded.map((x) => tx(x, lang)).join(", ")}</p>}
      <details className="how"><summary>{t("assumptions", lang)}</summary><ul>{o.assumptions.map((a, i) => <li key={i}>{tx(a, lang)}</li>)}</ul></details>
    </>
  );
}

function useBase() {
  const { result: r } = useDash();
  const ex = r.exposure!;
  return ex.total_repay.status === "found" || ex.total_repay.value != null ? ex.total_repay.value : null;
}

/* ---------- scenarios ---------- */

function Late({ c }: { c: C }) {
  const { lang } = useDash();
  const [days, setDays] = useState(15);
  const [m, setM] = useState(Math.min(3, c.n ?? 1));
  const o = late(c, days, m);
  const curve = useMemo(() => lateCurve(c, m, 90), [c, m]);
  const base = useBase() ?? c.due ?? 0;
  const controls = (
    <>
      <Slider label={t("days_late", lang)} value={days} min={1} max={90} set={setDays} fmt={(v) => t("days", lang, { n: v })}
        ends={[lang === "hi" ? "1 दिन" : "1 day", t("days", lang, { n: 90 }), t("days", lang, { n: 45 })]} />
      {!c.single && c.n && <Stepper label={t("instalment", lang)} value={m} min={1} max={c.n} set={setM} />}
    </>
  );
  if (!o.ok) return <Frame controls={controls} result={<Cant missing={o.missing} reason={o.reason} />} />;
  return (
    <Frame controls={controls} applied={o.lines.map((l) => l.clause)}
      result={
        <div className="card res">
          <div className="k">{t("proj_total", lang)}</div>
          <div className="headline num">{t("goes_from", lang, { a: inr(base), b: inr(base + o.total) })}</div>
          <Bars a={base} b={base + o.total} aLabel={t("on_time", lang)} bLabel={t("with_late", lang)} />
          <Breakdown o={o} totalLabel={t("extra_cost", lang)} />
        </div>
      }
      chart={<><h3>{t("extra_over_days", lang)}</h3><Sized>{(w) => <LineChart w={w} pts={curve} markX={days} xFmt={(v) => `${v}`} yFmt={inrShort} xTitle={t("days_late", lang)} />}</Sized></>}
    />
  );
}

function Miss({ c }: { c: C }) {
  const { lang } = useDash();
  const [m, setM] = useState(Math.min(3, c.n ?? 1));
  const o = late(c, 30, m);
  const base = useBase() ?? c.due ?? 0;
  const controls = (
    <>
      {!c.single && c.n && <Stepper label={t("instalment", lang)} value={m} min={1} max={c.n} set={setM} />}
      <p className="small muted">{t("miss_lede", lang)}</p>
    </>
  );
  if (!o.ok) return <Frame controls={controls} result={<Cant missing={o.missing} />} />;
  return (
    <Frame controls={controls} applied={o.lines.map((l) => l.clause)}
      result={
        <div className="card res">
          <div className="k">{t("proj_total", lang)}</div>
          <div className="headline num">{t("goes_from", lang, { a: inr(base), b: inr(base + o.total) })}</div>
          <Bars a={base} b={base + o.total} aLabel={t("on_time", lang)} bLabel={t("with_late", lang)} />
          <Breakdown o={o} totalLabel={t("extra_cost", lang)} />
          <p className="notice">{t("still_owe", lang, { what: t(c.single ? "the_repayment" : "the_emi", lang), amt: inr(c.due ?? 0) })}</p>
        </div>
      }
    />
  );
}

function Prepay({ c }: { c: C }) {
  const { lang } = useDash();
  const lock = c.sim?.foreclosure.lock_in ?? 0;
  const [m, setM] = useState(Math.max(lock, Math.round((c.n ?? 12) / 2), 1));
  const o = prepay(c, m);
  if (!o.ok) return <Frame controls={<p className="muted">{t("d_prepay", lang)}</p>} result={<Cant missing={o.missing} reason={o.reason} clause={o.clause} />} />;
  const bal = c.rows.map((row) => ({ x: row.month, y: row.balance }));
  const controls = (
    <>
      <Slider label={t("after_month", lang)} value={o.month} min={Math.max(1, lock)} max={(c.n ?? 2) - 1} set={setM} fmt={(v) => `${v}`}
        ends={[`${Math.max(1, lock)}`, `${(c.n ?? 2) - 1}`]} />
      {lock > 0 && <p className="small muted" style={{ marginTop: -8 }}>{t("pre_lock", lang, { n: lock })}</p>}
    </>
  );
  return (
    <Frame controls={controls} applied={[o.clause]}
      result={
        <div className="card res">
          <div className="k">{t("close_now", lang, { m: o.month })}</div>
          <div className="headline num">{t("pre_head", lang, { a: inr(o.payNow), b: inr(o.remaining) })}</div>
          <Bars a={o.payNow} b={o.remaining} aLabel={t("pre_now", lang)} bLabel={t("keep_paying", lang)} bColor="var(--violet)" />
          <div className="lines">
            <div className="li"><span className="lab">{t("pre_outstanding", lang)}</span><span className="a num">{inr(o.outstanding)}</span></div>
            <div className="li"><span className="lab">{t("pre_fee", lang)} <Ev id={o.clause} /></span><span className="a num">{inr(o.fee)}</span></div>
            <div className={`li tot${o.saving > 0 ? " save" : ""}`}><span className="lab">{t("pre_save", lang)}</span><span className="a num">{inr(o.saving)}</span></div>
          </div>
          <details className="how"><summary>{t("assumptions", lang)}</summary><ul>{o.assumptions.map((a, i) => <li key={i}>{tx(a, lang)}</li>)}</ul></details>
        </div>
      }
      chart={<><h3>{t("balance", lang)}</h3><Sized>{(w) => <LineChart w={w} pts={bal} markX={o.month} xFmt={(v) => `${v}`} yFmt={inrShort} xTitle={lang === "hi" ? "महीना" : "Month"} color="#4353EA" height={220} />}</Sized></>}
    />
  );
}

function Rate({ c }: { c: C }) {
  const { lang } = useDash();
  const [delta, setDelta] = useState(0.01);
  const [from, setFrom] = useState(12);
  const o = rateChange(c, delta, from);
  const curve = useMemo(() => {
    if (!o.ok) return [];
    const pts = [];
    for (let d = -0.02; d <= 0.0301; d += 0.0025) {
      const x = rateChange(c, d, o.from);
      if (x.ok) pts.push({ x: +(x.newRate * 100).toFixed(2), y: x.newEmi });
    }
    return pts;
  }, [c, o.ok, o.ok ? o.from : 0]);
  if (!o.ok) return <Frame controls={<p className="muted">{t("d_rate", lang)}</p>} result={<Cant missing={o.missing} reason={o.reason} clause={o.clause} />} />;
  const sign = (v: number) => `${v > 0 ? "+" : ""}${+(v * 100).toFixed(2)}%`;
  const controls = (
    <>
      <Slider label={t("rate_by", lang)} value={delta} min={-0.02} max={0.03} step={0.0025} set={setDelta} fmt={(v) => `${sign(v)} → ${pct(o.oldRate + v, 2)}`}
        ends={["−2%", "+3%", "0"]} />
      <Slider label={t("from_month", lang)} value={o.from} min={1} max={(c.n ?? 2) - 1} set={setFrom} fmt={(v) => `${v}`} ends={["1", `${(c.n ?? 2) - 1}`]} />
    </>
  );
  return (
    <Frame controls={controls} applied={[o.clause]}
      result={
        <div className="card res">
          <div className="k">{t("rate_now", lang)}: <span className="num">{pct(o.oldRate, 2)}</span></div>
          <div className="headline num">{t("rate_head", lang, { r: pct(o.newRate, 2) })}</div>
          <div className="opts">
            <div className={`opt${o.method === "emi" ? " agreed" : ""}`}>
              <div className="k">{t("if_emi", lang)}</div>
              <div className="v num">{inr(o.newEmi)}</div>
              <div className="small muted num">{lang === "hi" ? `पहले ${inr(o.oldEmi)}` : `was ${inr(o.oldEmi)}`}</div>
              <div className="small num" style={{ marginTop: 6 }}>{t("extra_total", lang)}: <b>{inr(o.extraIfEmi, { sign: true })}</b></div>
              {o.method === "emi" && <div className="tag">{t("agreement_says", lang)}</div>}
            </div>
            <div className={`opt${o.method === "tenure" ? " agreed" : ""}`}>
              <div className="k">{t("if_tenure", lang)}</div>
              {o.newMonths === null ? <p className="small" style={{ color: "var(--risk-ink)", marginTop: 4 }}>{t("never_repays", lang)}</p> : (<>
                <div className="v num">{t("months", lang, { n: o.newMonths })}</div>
                <div className="small muted num">{lang === "hi" ? `पहले ${o.months} महीने` : `was ${o.months} months`}</div>
                <div className="small num" style={{ marginTop: 6 }}>{t("extra_total", lang)}: <b>{inr(o.extraIfTenure ?? 0, { sign: true })}</b></div>
              </>)}
              {o.method === "tenure" && <div className="tag">{t("agreement_says", lang)} <Ev id={o.clause} /></div>}
            </div>
          </div>
        </div>
      }
      chart={<><h3>{t("emi_vs_rate", lang)}</h3><Sized>{(w) => <LineChart w={w} fromZero={false} pts={curve} markX={+((o.newRate) * 100).toFixed(2)} xFmt={(v) => `${v}%`} yFmt={(v) => inr(v)} xTitle={t("new_rate", lang)} color="#4353EA"
        refY={{ y: o.oldEmi, label: lang === "hi" ? `अभी की EMI ${inr(o.oldEmi)}` : `Current EMI ${inr(o.oldEmi)}` }} />}</Sized></>}
    />
  );
}
