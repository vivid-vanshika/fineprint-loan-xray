import type { L, Lang } from "./types";

/** Indian digit grouping: 110016 -> ₹1,10,016 */
export function inr(n: number | null | undefined, opts: { sign?: boolean } = {}): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  const neg = n < 0;
  const s = Math.round(Math.abs(n)).toString();
  let out = s;
  if (s.length > 3) {
    let head = s.slice(0, -3);
    const tail = s.slice(-3);
    const parts: string[] = [];
    while (head.length > 2) { parts.unshift(head.slice(-2)); head = head.slice(0, -2); }
    if (head) parts.unshift(head);
    out = parts.join(",") + "," + tail;
  }
  const sign = neg ? "−" : opts.sign ? "+" : "";
  return `${sign}₹${out}`;
}

/** Short axis labels: ₹1.1L, ₹25K */
export function inrShort(n: number): string {
  const a = Math.abs(n);
  if (a >= 1e7) return `₹${+(n / 1e7).toFixed(1)}Cr`;
  if (a >= 1e5) return `₹${+(n / 1e5).toFixed(1)}L`;
  if (a >= 1e3) return `₹${+(n / 1e3).toFixed(a >= 1e4 ? 0 : 1)}K`;
  return `₹${Math.round(n)}`;
}

export function pct(x: number | null | undefined, digits?: number): string {
  if (x === null || x === undefined) return "—";
  const v = x * 100;
  const d = digits ?? (v >= 100 ? 0 : 1);
  return `${+v.toFixed(d)}%`;
}

export const tx = (l: L | null | undefined, lang: Lang) => (l ? (lang === "hi" ? l.hi || l.en : l.en) : "");
