import { CalendarClock, Info, ShieldCheck, TriangleAlert, Users, Wallet } from "lucide-react";
import type { ComponentType } from "react";
import { tx } from "../format";
import { t } from "../i18n";
import type { L } from "../types";
import { Ev, StatusChip, useDash } from "./bits";

/** Each topic gets its own colour, icon and one-line explanation, so sections are easy to tell apart. */
const META: Record<string, { tone: string; icon: ComponentType<{ className?: string }>; d: L }> = {
  parties: { tone: "lav", icon: Users, d: { en: "Who you are borrowing from, and through which app.", hi: "आप किससे और किस ऐप के ज़रिए उधार ले रहे हैं।" } },
  money: { tone: "min", icon: Wallet, d: { en: "What you borrow, what is cut upfront, and what you pay back.", hi: "आप कितना उधार लेते हैं, पहले कितना कटता है, और कितना लौटाते हैं।" } },
  pricing: { tone: "sky", icon: CalendarClock, d: { en: "How interest is charged and when you repay.", hi: "ब्याज कैसे लगता है और भुगतान कब करना है।" } },
  charges: { tone: "pea", icon: TriangleAlert, d: { en: "What it costs if you pay late, miss a payment or close early.", hi: "देर से भरने, किस्त चूकने या जल्दी बंद करने पर कितना लगता है।" } },
  rights: { tone: "but", icon: ShieldCheck, d: { en: "What you let them do, and the protections you get.", hi: "आप उन्हें क्या करने देते हैं, और आपको क्या सुरक्षा मिलती है।" } },
};

export function Terms() {
  const { lang, result: r } = useDash();
  const groups = r.terms ?? [];
  const all = groups.flatMap((g) => g.items);
  const n = (s: string, items = all) => items.filter((x) => x.status === s).length;
  const jump = (id: string) => document.getElementById(`tg-${id}`)?.scrollIntoView({ behavior: "smooth", block: "start" });

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>{t("t_title", lang)}</h1>
          <p className="sub">{t("t_lede", lang)}</p>
        </div>
        <div className="tcount num">
          <span className="pill ok">{n("found")} {t("s_found", lang)}</span>
          {n("low") > 0 && <span className="pill warn">{n("low")} {t("s_low", lang)}</span>}
          <span className="pill">{n("not_found")} {t("s_not_found", lang)}</span>
        </div>
      </div>

      <nav className="tjump" aria-label={t("t_title", lang)}>
        {groups.map((g) => {
          const m = META[g.group];
          const I = m?.icon ?? Info;
          return (
            <button key={g.group} type="button" className={`tj tone-${m?.tone ?? "lav"}`} onClick={() => jump(g.group)}>
              <I className="i" />{tx(g.label, lang)}<span className="num">{g.items.length}</span>
            </button>
          );
        })}
      </nav>

      <div className="tcards">
        {groups.map((g) => {
          const m = META[g.group];
          const I = m?.icon ?? Info;
          const missing = n("not_found", g.items), low = n("low", g.items);
          return (
            <section key={g.group} id={`tg-${g.group}`} className={`card tcard tone-${m?.tone ?? "lav"}`} aria-labelledby={`tgh-${g.group}`}>
              <header className="tch">
                <span className="tic"><I /></span>
                <div className="tct">
                  <h2 id={`tgh-${g.group}`}>{tx(g.label, lang)}</h2>
                  {m && <p>{tx(m.d, lang)}</p>}
                </div>
                <div className="tcc num">
                  <span className="pill ok">{n("found", g.items)} {t("s_found", lang)}</span>
                  {low > 0 && <span className="pill warn">{low} {t("s_low", lang)}</span>}
                  {missing > 0 && <span className="pill">{missing} {t("s_not_found", lang)}</span>}
                </div>
              </header>
              <div className="tbody">
                <div className="trow th"><span>{t("col_term", lang)}</span><span>{t("col_value", lang)}</span><span>{t("col_status", lang)}</span><span>{t("col_source", lang)}</span></div>
                {g.items.map((it) => (
                  <div className={`trow s-${it.status}`} key={it.key}>
                    <span className="tl">{tx(it.label, lang)}</span>
                    <span className={`tv num${it.value ? "" : " none"}`}>
                      {it.value ? tx(it.value, lang) : t("not_in_doc", lang)}
                      {it.note && <span className="tn">{tx(it.note, lang)}</span>}
                    </span>
                    <span><StatusChip s={it.status} lang={lang} good={it.key !== "contact_access"} /></span>
                    <span><Ev id={it.clause} title={it.label} /></span>
                  </div>
                ))}
              </div>
            </section>
          );
        })}
      </div>
      <p className="notice"><Info className="i" />{t("not_violation", lang)}</p>
    </div>
  );
}
