// Copies the OCR engine and English language data into public/ so photo and scanned-PDF
// reading works with no internet connection (nothing is fetched from a CDN).
import { cpSync, mkdirSync, readdirSync } from "node:fs";
const out = "public/tess";
mkdirSync(`${out}/core`, { recursive: true });
mkdirSync(`${out}/lang`, { recursive: true });
cpSync("node_modules/tesseract.js/dist/worker.min.js", `${out}/worker.min.js`);
for (const f of readdirSync("node_modules/tesseract.js-core")) {
  if (/^tesseract-core.*\.(wasm|js)$/.test(f) && f.includes("lstm")) cpSync(`node_modules/tesseract.js-core/${f}`, `${out}/core/${f}`);
}
cpSync("node_modules/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz", `${out}/lang/eng.traineddata.gz`);
console.log("OCR assets copied");
