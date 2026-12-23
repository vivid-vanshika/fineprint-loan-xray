import { Lock } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { t } from "../i18n";
import type { Lang, SampleInfo } from "../types";

export function Landing({ lang, onFiles, onSample }: { lang: Lang; onFiles: (f: File[]) => void; onSample: (s: SampleInfo) => void }) {
  const [over, setOver] = useState(false);
  const [samples, setSamples] = useState<SampleInfo[]>([]);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { api.samples().then(setSamples).catch(() => setSamples([])); }, []);

  return (
    <main className="landing">
      <section className="hero">
        <div>
          <h1>{t("tagline", lang)}</h1>
          <p className="lede">{t("intro", lang)}</p>

          <div className={`drop${over ? " over" : ""}`}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => { e.preventDefault(); setOver(false); const f = [...e.dataTransfer.files]; if (f.length) onFiles(f); }}>
            <h2>{over ? t("drop_now", lang) : t("drop_title", lang)}</h2>
            <p>{t("drop_hint", lang)} <span className="u">{t("choose", lang)}</span>.</p>
            <div className="fmts"><span className="pill">PDF</span><span className="pill">JPG / PNG</span><span className="pill">{lang === "hi" ? "30 पेज तक" : "Up to 30 pages"}</span></div>
            <input ref={input} type="file" accept="application/pdf,image/*" multiple aria-label={t("drop_title", lang)}
              onChange={(e) => { const f = [...(e.target.files ?? [])]; if (f.length) onFiles(f); e.target.value = ""; }} />
          </div>
          <p className="privacy">
            <Lock className="i" />
            <span>{t("privacy", lang)}</span>
          </p>
        </div>

        <figure className="excerpt" aria-label={lang === "hi" ? "एक लोन ऐप एग्रीमेंट का हिस्सा, FinePrint के नोट्स के साथ" : "Part of a loan-app agreement with FinePrint's notes"}>
          <div className="dh"><span>QuickRupee Loan Terms and Conditions</span><span>{lang === "hi" ? "पेज 1" : "Page 1"}</span></div>
          <div className="gl" style={{ width: "62%" }} />
          <div className="row">
            <p className="line">Loan Amount: ₹10,000<br /><span className="hl">Processing Fee: ₹1,186 (deducted from disbursal)</span></p>
            <p className="note"><b className="num">{t("hero_note_1", lang)}</b>{lang === "hi" ? "₹1,186 फीस + ₹214 GST पहले ही कट जाते हैं" : "₹1,186 fee plus ₹214 GST is taken first"}</p>
          </div>
          <div className="gl" style={{ width: "48%" }} />
          <div className="row">
            <p className="line"><span className="hl d2">Late payment charge: 2% per day on the loan amount</span> until full repayment.</p>
            <p className="note risk"><b>{t("hero_note_2", lang)}</b>{lang === "hi" ? "30 दिन देर = ₹6,000 अतिरिक्त" : "30 days late adds ₹6,000"}</p>
          </div>
          <div className="gl" style={{ width: "70%" }} />
          <div className="gl" style={{ width: "55%" }} />
          <div className="row">
            <p className="line">The Borrower grants permission to <span className="hl d3">access the contact list, call logs and photo gallery</span> on the device.</p>
            <p className="note risk"><b>{t("hero_note_3", lang)}</b>{lang === "hi" ? "वसूली के समय भी इस्तेमाल हो सकता है" : "and may use them during recovery"}</p>
          </div>
        </figure>
      </section>

      {samples.length > 0 && (
        <section className="samples">
          <h2>{t("samples_title", lang)}</h2>
          <p>{t("samples_note", lang)}</p>
          <div className="slist">
            {samples.map((s) => (
              <div className="srow" key={s.id}>
                <span className="t">{s.title}</span>
                <span className="k">{s.kind === "insurance" ? t("insurance", lang) : t("loan", lang)}</span>
                <span className="p num">{s.pages} {t(s.pages === 1 ? "page" : "pages", lang)}</span>
                <span className="acts">
                  <a className="btn ghost sm" href={`/api/samples/${s.id}/pdf`} download>{t("pdf", lang)}</a>
                  <button type="button" className="btn sm" onClick={() => onSample(s)}>{t("open", lang)}</button>
                </span>
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
