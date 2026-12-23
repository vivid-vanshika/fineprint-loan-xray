export type Lang = "en" | "hi";
export type L = { en: string; hi: string; gu?: string };
export type Status = "found" | "low" | "not_found";

export interface Page { page: number; text: string; ocr_conf?: number | null }

export interface Clause { id: string; page: number; text: string; section: string | null; primary: string | null }

export interface Term {
  key: string; label: L; value: L | null; status: Status;
  clause: string | null; page: number | null; quote: string | null; note?: L;
}
export interface TermGroup { group: string; label: L; items: Term[] }

export interface Flag {
  id: string; severity: "red" | "amber" | "info" | "green";
  title: L; detail: L | null; clause: { quote: string; page: number; id?: string } | null;
}

export interface Metric { value: number | null; display: string | null; status: Status; clause?: string | null }

export interface Exposure {
  advertised: Metric; received: Metric; total_repay: Metric; cost: Metric;
  apr: { value: number | null; display: string | null; status: Status; method: L | null };
  stated_apr: number | null; stated_rate: number | null;
  deductions: { name: string; amount: number; display: string; clause: string | null }[];
  interest_cost: number | null; assumptions: L[]; days: number | null; emi: number | null; emi_count: number | null;
}

export interface Row { month: number; day?: number; payment: number; interest: number; principal: number; balance: number }
export interface Schedule { method: "reducing" | "flat" | "single" | null; rows: Row[] }

export interface Rule { kind: "pct" | "flat"; value: number; per: "day" | "month" | "year" | "event" | null; base: "loan" | "overdue" | "principal_outstanding" | null; compounding: boolean; text: string }
export interface SimItem { status: Status; clause?: string; page?: number; quote?: string; rule?: Rule | null; allowed?: boolean; lock_in?: number; value?: string; reset_method?: "tenure" | "emi" | null }
export interface Sim { late_fee: SimItem; penal: SimItem; bounce: SimItem; foreclosure: SimItem; rate_type: SimItem; autodebit: SimItem; default: SimItem }

export interface GNode { id: string; kind: string; lane: string; label: L; page: number; quote: string }
export interface GEdge { id: string; from: string; to: string; type: "triggers" | "amplifies" | "depends_on" | "conflicts_with"; from_kind: string; to_kind: string; reason: L }
export interface Graph { nodes: GNode[]; edges: GEdge[]; lanes: { id: string; title: L }[]; combined: L | null }

export interface Result {
  doc_type: "loan" | "insurance"; engine: "ai" | "offline"; engine_model?: string | null; engine_note?: string | null;
  verdict: { level: "red" | "amber" | "green"; title: L };
  money: Record<string, any>; money_display: Record<string, any>;
  flags: Flag[]; summary: L; disclaimer: L; redactions: number;
  clauses: Clause[]; pages: number; low_ocr_pages: number[];
  terms?: TermGroup[]; exposure?: Exposure; schedule?: Schedule; sim?: Sim; graph?: Graph; ms?: number;
}

export interface Answer { found: boolean; answer: string; clause: string | null; page: number | null; quote: string | null; engine: string; section?: string }
export interface SampleInfo { id: string; title: string; kind: string; pages: number }

/** What the evidence rail is showing. */
export type Evidence =
  | { kind: "clause"; clause: string; title?: L; note?: L }
  | { kind: "edge"; edge: string }
  | null;
