/**
 * Reads a PDF or photo into page text, entirely in the browser. The file itself is never uploaded.
 *  - Digital PDF  -> pdf.js text, rebuilt into lines by position
 *  - Scanned PDF / photo -> OCR (tesseract, bundled locally: works without internet)
 * OCR pages carry a confidence score; the server marks values from weak pages as low confidence.
 */
import * as pdfjs from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import type { Page } from "./types";

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;

export type Progress = (step: "read" | "ocr", done: number, total: number) => void;
const MAX_PAGES = 30;

export async function readFiles(files: File[], onProgress: Progress = () => {}): Promise<Page[]> {
  const pages: Page[] = [];
  for (const f of files) {
    const isPdf = f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf");
    const got = isPdf ? await readPdf(f, onProgress) : [await ocrImage(await loadImage(f), onProgress, 1, 1)];
    for (const p of got) pages.push({ ...p, page: pages.length + 1 });
  }
  return pages;
}

async function readPdf(file: File, onProgress: Progress): Promise<Page[]> {
  const doc = await pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()) }).promise;
  const n = Math.min(doc.numPages, MAX_PAGES);
  const out: Page[] = [];
  for (let i = 1; i <= n; i++) {
    onProgress("read", i, n);
    const page = await doc.getPage(i);
    const tc = await page.getTextContent();
    out.push({ page: i, text: linesFromItems(tc.items as any[]) });
  }
  const chars = out.reduce((s, p) => s + p.text.trim().length, 0);
  if (chars >= 80 * n || chars >= 400) return out;
  // Too little text: it's a scan. Render each page and OCR it.
  const scanned: Page[] = [];
  for (let i = 1; i <= n; i++) {
    const page = await doc.getPage(i);
    const vp = page.getViewport({ scale: 2 });
    const canvas = document.createElement("canvas");
    canvas.width = vp.width; canvas.height = vp.height;
    await page.render({ canvas, canvasContext: canvas.getContext("2d")!, viewport: vp } as any).promise;
    scanned.push(await ocrImage(canvas, onProgress, i, n));
  }
  return scanned;
}

/** pdf.js gives text fragments with positions; group them into lines top-to-bottom, left-to-right. */
function linesFromItems(items: { str: string; transform: number[]; width: number }[]): string {
  const rows: { y: number; parts: { x: number; s: string; w: number }[] }[] = [];
  for (const it of items) {
    if (!it.str || !it.str.trim()) continue;
    const x = it.transform[4], y = it.transform[5];
    let row = rows.find((r) => Math.abs(r.y - y) < 3);
    if (!row) { row = { y, parts: [] }; rows.push(row); }
    row.parts.push({ x, s: it.str, w: it.width });
  }
  rows.sort((a, b) => b.y - a.y);
  return rows
    .map((r) => {
      r.parts.sort((a, b) => a.x - b.x);
      let line = "", end = -Infinity;
      for (const p of r.parts) {
        line += line && p.x - end > 1.5 && !line.endsWith(" ") && !p.s.startsWith(" ") ? " " + p.s : p.s;
        end = p.x + p.w;
      }
      return line.trim();
    })
    .join("\n");
}

function loadImage(file: File): Promise<HTMLCanvasElement> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      // phone photos are huge; 2400px on the long side is plenty for OCR and much faster
      const scale = Math.min(1, 2400 / Math.max(img.width, img.height));
      const c = document.createElement("canvas");
      c.width = Math.round(img.width * scale); c.height = Math.round(img.height * scale);
      c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      resolve(c);
    };
    img.onerror = () => reject(new Error("This image could not be opened."));
    img.src = url;
  });
}

let workerP: Promise<any> | null = null;
async function ocrWorker() {
  if (!workerP) {
    workerP = import("tesseract.js").then(({ createWorker }) =>
      createWorker("eng", 1, {
        workerPath: "/tess/worker.min.js",
        corePath: "/tess/core",
        langPath: "/tess/lang",
        gzip: true,
        workerBlobURL: false,
      }),
    );
  }
  return workerP;
}

async function ocrImage(canvas: HTMLCanvasElement, onProgress: Progress, i: number, n: number): Promise<Page> {
  onProgress("ocr", i, n);
  const w = await ocrWorker();
  const { data } = await w.recognize(canvas);
  return { page: i, text: data.text || "", ocr_conf: Math.round(data.confidence ?? 0) };
}
