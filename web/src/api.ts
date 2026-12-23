import type { Answer, Lang, Page, Result, SampleInfo } from "./types";

async function req<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const r = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: body ? { "content-type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    signal,
  });
  if (!r.ok) {
    let msg = `Server error ${r.status}`;
    try { msg = (await r.json()).detail ?? msg; } catch { /* keep */ }
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export const api = {
  health: () => req<{ ok: boolean; ai: string }>("/api/health"),
  analyze: (pages: Page[], ai: boolean, signal?: AbortSignal) => req<Result>("/api/analyze", { pages, ai }, signal),
  ask: (pages: Page[], question: string, lang: Lang) => req<Answer>("/api/ask", { pages, question, lang }),
  samples: () => req<SampleInfo[]>("/api/samples"),
  sample: (id: string) => req<{ title: string; kind: string; pages: Page[] }>(`/api/samples/${id}`),
};
