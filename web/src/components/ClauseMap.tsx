import { Maximize2, Minus, Plus, TriangleAlert } from "lucide-react";
import { useLayoutEffect, useRef, useState } from "react";
import { tx } from "../format";
import { t } from "../i18n";
import type { GEdge, GNode } from "../types";
import { useDash } from "./bits";
import { EvidencePanel, REL_ICON } from "./Evidence";

const NW = 212, NH = 86, COL = 330, ROW = 116, LANE_HEAD = 34, PAD = 8;
const STROKE: Record<GEdge["type"], string> = { triggers: "#5b6cff", amplifies: "#f08a4b", depends_on: "#2fb08a", conflicts_with: "#e5586b" };

/** Pastel family per clause kind (fill, stroke, text). */
const FAM: Record<string, [string, string, string]> = {
  lav: ["#ECE9FF", "#8B7CFF", "#3B2FA0"], pea: ["#FFE9DC", "#FF9F6B", "#8A3C10"], min: ["#DFF6EC", "#4CC9A0", "#0F6B4F"],
  sky: ["#E0F0FF", "#5AAEF5", "#12507F"], ros: ["#FFE3EA", "#F27A96", "#8C2340"], but: ["#FFF4CF", "#E8C14A", "#7A5A00"],
};
const KIND: Record<string, keyof typeof FAM> = {
  default: "lav", stated_apr: "lav", late_fee: "pea", bounce: "pea", foreclosure: "pea", penal: "ros", recovery: "ros",
  permissions: "but", other_charges: "but", upfront_fee: "but", autodebit: "sky", fee_schedule: "sky", rate_reset: "min",
};
const fam = (kind: string) => FAM[KIND[kind] ?? "lav"];

function layout(nodes: GNode[], edges: GEdge[], laneIds: string[]) {
  const depth = new Map(nodes.map((n) => [n.id, 0]));
  for (let k = 0; k < nodes.length; k++)
    for (const e of edges) if (e.from !== e.to) depth.set(e.to, Math.max(depth.get(e.to)!, depth.get(e.from)! + 1));
  const pos = new Map<string, { x: number; y: number }>();
  const lanes: { id: string; y: number; h: number }[] = [];
  let y = 0;
  for (const lid of laneIds) {
    const ln = nodes.filter((n) => n.lane === lid);
    if (!ln.length) continue;
    const rowsAt = new Map<number, number>();
    let maxRows = 1;
    for (const n of ln) {
      const d = depth.get(n.id)!;
      const r = rowsAt.get(d) ?? 0;
      rowsAt.set(d, r + 1);
      maxRows = Math.max(maxRows, r + 1);
      pos.set(n.id, { x: PAD + d * COL, y: y + LANE_HEAD + r * ROW });
    }
    const h = LANE_HEAD + maxRows * ROW;
    lanes.push({ id: lid, y, h });
    y += h + 14;
  }
  const cols = Math.max(1, ...[...depth.values()].map((d) => d + 1));
  return { pos, lanes, width: PAD * 2 + (cols - 1) * COL + NW + 24, height: y };
}

type Pt = { x: number; y: number };

/** Each edge gets its own anchor on the node side, spread evenly, so lines and labels never stack. */
function ports(edges: GEdge[], pos: Map<string, Pt>) {
  const out = new Map<string, { a: Pt; b: Pt; side: "h" | "v" }>();
  const src = new Map<string, GEdge[]>(), dst = new Map<string, GEdge[]>();
  for (const e of edges) {
    if (!pos.get(e.from) || !pos.get(e.to) || e.from === e.to) continue;
    (src.get(e.from) ?? src.set(e.from, []).get(e.from)!).push(e);
    (dst.get(e.to) ?? dst.set(e.to, []).get(e.to)!).push(e);
  }
  const slot = (list: GEdge[], e: GEdge, key: "from" | "to") => {
    const sorted = [...list].sort((x, y) => pos.get(key === "from" ? x.to : x.from)!.y - pos.get(key === "from" ? y.to : y.from)!.y);
    return NH * (sorted.indexOf(e) + 1) / (sorted.length + 1);
  };
  for (const e of edges) {
    const a = pos.get(e.from), b = pos.get(e.to);
    if (!a || !b || e.from === e.to) continue;
    const dy1 = slot(src.get(e.from)!, e, "from"), dy2 = slot(dst.get(e.to)!, e, "to");
    if (b.x > a.x + 10) out.set(e.id, { a: { x: a.x + NW, y: a.y + dy1 }, b: { x: b.x - 3, y: b.y + dy2 }, side: "h" });
    else if (b.x < a.x - 10) out.set(e.id, { a: { x: a.x, y: a.y + dy1 }, b: { x: b.x + NW + 3, y: b.y + dy2 }, side: "h" });
    else {
      const down = b.y > a.y;
      out.set(e.id, { a: { x: a.x + NW / 2, y: down ? a.y + NH : a.y }, b: { x: b.x + NW / 2, y: down ? b.y - 3 : b.y + NH + 3 }, side: "v" });
    }
  }
  return out;
}

function curve(p: { a: Pt; b: Pt; side: "h" | "v" }) {
  const { a, b } = p;
  if (p.side === "v") return { d: `M${a.x},${a.y} L${b.x},${b.y}`, mx: a.x, my: (a.y + b.y) / 2 };
  const dx = (b.x - a.x) * 0.5;
  const d = `M${a.x},${a.y} C${a.x + dx},${a.y} ${b.x - dx},${b.y} ${b.x},${b.y}`;
  const s = 0.42, m = 1 - s;
  const mx = m ** 3 * a.x + 3 * m * m * s * (a.x + dx) + 3 * m * s * s * (b.x - dx) + s ** 3 * b.x;
  const my = m ** 3 * a.y + 3 * m * m * s * a.y + 3 * m * s * s * b.y + s ** 3 * b.y;
  return { d, mx, my };
}

const clip = (s: string, n: number) => (s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s);

export function ClauseMap() {
  const { lang, result: r, show, evidence } = useDash();
  const g = r.graph!;
  const [view, setView] = useState<"graph" | "list">(() => (window.innerWidth < 720 ? "list" : "graph"));
  const [scale, setScale] = useState(1);
  const vp = useRef<HTMLDivElement>(null);
  const L = layout(g.nodes, g.edges, g.lanes.map((l) => l.id));
  const P = ports(g.edges, L.pos);
  const byId = new Map(g.nodes.map((n) => [n.id, n]));
  const relName = (ty: GEdge["type"]) => t(`r_${ty}` as const, lang);

  const fit = () => {
    const w = vp.current?.clientWidth ?? 0;
    if (w) setScale(Math.max(0.5, Math.min(1.2, +((w - 48) / L.width).toFixed(2))));
  };
  useLayoutEffect(() => { if (view === "graph") fit(); /* eslint-disable-next-line */ }, [view, !!evidence]);

  const selEdge = evidence?.kind === "edge" ? g.edges.find((e) => e.id === evidence.edge) : null;
  const selNode = evidence?.kind === "clause" ? evidence.clause : null;
  const live = new Set<string>();
  if (selEdge) { live.add(selEdge.from); live.add(selEdge.to); }
  if (selNode) { live.add(selNode); g.edges.forEach((e) => { if (e.from === selNode) live.add(e.to); if (e.to === selNode) live.add(e.from); }); }
  const dimNode = (id: string) => live.size > 0 && !live.has(id);
  const dimEdge = (e: GEdge) => (selEdge ? e.id !== selEdge.id : selNode ? e.from !== selNode && e.to !== selNode : false);

  const head = (
    <div className="ctop">
      <div className="seg brand">
        <button type="button" aria-pressed={view === "graph"} onClick={() => setView("graph")}>{t("g_graph", lang)}</button>
        <button type="button" aria-pressed={view === "list"} onClick={() => setView("list")}>{t("g_list", lang)}</button>
      </div>
      <h1>{t("g_title2", lang)}</h1>
      {g.combined && (
        <div className="combined-card">
          <span className="ic"><TriangleAlert className="i" /></span>
          <div><b>{t("combined_cost", lang)}</b><span>{tx(g.combined, lang)}</span></div>
        </div>
      )}
    </div>
  );

  if (g.edges.length === 0) return (
    <div className="page"><h1>{t("g_title2", lang)}</h1><p className="notice">{t("g_empty", lang)}</p></div>
  );

  const nodeCard = (n: GNode) => {
    const [f, s, tc] = fam(n.kind);
    return (
      <button type="button" className="cnode" style={{ background: f, borderColor: s, color: tc }}
        onClick={() => show({ kind: "clause", clause: n.id, title: n.label })}>
        <span className="r1"><span>{n.id}</span><span>{t("ev_page", lang, { p: n.page })}</span></span>
        <b>{tx(n.label, lang)}</b>
        <span className="d">{clip(n.quote, 90)}</span>
      </button>
    );
  };

  return (
    <div className={`graph-page${evidence ? " with-panel" : ""}`}>
      <div className="canvas">
        {head}
        {view === "graph" ? (
          <>
            <div className="viewport" ref={vp}>
              <svg className="gsvg" width={L.width * scale} height={(L.height + 8) * scale} viewBox={`0 -8 ${L.width} ${L.height + 8}`}
                role="img" aria-label={t("g_title2", lang)}>
                <defs>
                  {Object.entries(STROKE).map(([k, c]) => (
                    <marker key={k} id={`ar-${k}`} viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="10" orient="auto-start-reverse">
                      <path d="M0,0 L10,5 L0,10 z" fill={c} />
                    </marker>
                  ))}
                </defs>
                {L.lanes.map((ln, i) => {
                  const lane = g.lanes.find((x) => x.id === ln.id)!;
                  return (
                    <g key={ln.id}>
                      {i > 0 && <line className="lane-r" x1={0} x2={L.width} y1={ln.y - 8} y2={ln.y - 8} />}
                      <text className="lane-t" x={PAD} y={ln.y + 16}>{tx(lane.title, lang)}</text>
                    </g>
                  );
                })}
                {g.edges.map((e, i) => {
                  const pp = P.get(e.id);
                  if (!pp) return null;
                  const c = curve(pp);
                  const I = REL_ICON[e.type];
                  const label = relName(e.type);
                  const w = label.length * (lang === "hi" ? 7.6 : 6.4) + 34;
                  const sel = selEdge?.id === e.id;
                  return (
                    <g key={e.id} className={`gedge draw rel-${e.type}${e.type === "conflicts_with" ? " dashed" : ""}${sel ? " sel" : ""}${dimEdge(e) ? " dim" : ""}`}
                      role="button" tabIndex={0} style={{ animationDelay: `${i * 60}ms` }}
                      aria-label={`${tx(byId.get(e.from)?.label, lang)} ${label} ${tx(byId.get(e.to)?.label, lang)}`}
                      onClick={() => show({ kind: "edge", edge: e.id })}
                      onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); show({ kind: "edge", edge: e.id }); } }}>
                      <path className="hit" d={c.d} />
                      <path className="vis" d={c.d} stroke={STROKE[e.type]} markerEnd={`url(#ar-${e.type})`} pathLength={e.type === "conflicts_with" ? undefined : 100} />
                      <foreignObject x={c.mx - w / 2} y={c.my - 12} width={w} height={24}>
                        <div><I />{label}</div>
                      </foreignObject>
                    </g>
                  );
                })}
                {g.nodes.map((n, i) => {
                  const p = L.pos.get(n.id)!;
                  const [f, s, tc] = fam(n.kind);
                  const sel = selNode === n.id;
                  const pw = (t("ev_page", lang, { p: n.page }).length * 6.4) + 16;
                  return (
                    <g key={n.id} transform={`translate(${p.x},${p.y})`}>
                      <g className={`gnode${sel ? " sel" : ""}${dimNode(n.id) ? " dim" : ""}`} role="button" tabIndex={0}
                        style={{ animationDelay: `${i * 60}ms` }}
                        aria-label={`${tx(n.label, lang)}, ${n.id}`}
                        onClick={() => show({ kind: "clause", clause: n.id, title: n.label })}
                        onKeyDown={(ev) => { if (ev.key === "Enter") show({ kind: "clause", clause: n.id, title: n.label }); }}>
                        <rect className="b" width={NW} height={NH} rx={14} fill={f} stroke={sel ? tc : s} />
                        <text className="cid" x={14} y={22} fill={tc}>{n.id}</text>
                        <rect x={NW - pw - 10} y={10} width={pw} height={18} rx={9} fill="#fff" opacity={0.85} />
                        <text className="pg" x={NW - 10 - pw / 2} y={23} textAnchor="middle" fill={tc}>{t("ev_page", lang, { p: n.page })}</text>
                        <text className="nl" x={14} y={48} fill={tc}>{clip(tx(n.label, lang), 22)}</text>
                        <text className="nd" x={14} y={70}>{clip(n.quote, 30)}</text>
                      </g>
                    </g>
                  );
                })}
              </svg>
            </div>
            <div className="gfloat legend-f">
              {(Object.keys(STROKE) as GEdge["type"][]).map((k) => {
                const I = REL_ICON[k];
                return <span key={k} className={`rel-${k}`}><I />{relName(k)}</span>;
              })}
            </div>
            <div className="gfloat zoom">
              <button type="button" onClick={() => setScale((s) => Math.max(0.5, +(s - 0.1).toFixed(2)))} aria-label={t("zoom_out", lang)}><Minus className="i" /></button>
              <output className="num">{Math.round(scale * 100)}%</output>
              <button type="button" onClick={() => setScale((s) => Math.min(1.6, +(s + 0.1).toFixed(2)))} aria-label={t("zoom_in", lang)}><Plus className="i" /></button>
              <button type="button" onClick={fit} aria-label={t("fit", lang)}><Maximize2 className="i" /></button>
            </div>
          </>
        ) : (
          <div className="cascade-list">
            {g.lanes.map((lane) => {
              const es = g.edges.filter((e) => byId.get(e.from)?.lane === lane.id);
              if (!es.length) return null;
              const sources = [...new Set(es.map((e) => e.from))];
              return (
                <div key={lane.id} style={{ marginBottom: 24 }}>
                  <h3 className="muted" style={{ fontSize: 13, marginBottom: 4 }}>{tx(lane.title, lang)}</h3>
                  {sources.map((sid) => (
                    <div className="cas-src" key={sid}>
                      {nodeCard(byId.get(sid)!)}
                      <div className="cas-branch">
                        {es.filter((e) => e.from === sid).map((e) => {
                          const I = REL_ICON[e.type];
                          return (
                            <div key={e.id}>
                              <div className="cas-rel">
                                <button type="button" className={`pill rel-${e.type}`} style={{ background: "#fff", borderColor: "currentColor" }}
                                  onClick={() => show({ kind: "edge", edge: e.id })}><I className="i" />{relName(e.type)}</button>
                              </div>
                              {nodeCard(byId.get(e.to)!)}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                </div>
              );
            })}
          </div>
        )}
      </div>
      <EvidencePanel />
    </div>
  );
}
