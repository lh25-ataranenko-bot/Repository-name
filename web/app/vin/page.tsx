"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { VinLookup } from "@/components/VinLookup";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { VinHistory, VinResult } from "@/lib/types";

const PART_NAME: Record<string, string> = { wmi: "Виробник", vds: "Опис авто", check: "Контроль", year: "Рік", plant: "Завод", serial: "Серійний номер" };
const EXAMPLES: [string, string][] = [["Tesla Model 3 (США)", "5YJ3E1EA2KF317000"], ["Honda Accord (США)", "1HGCM82633A004352"], ["VW Golf (Європа)", "WVWZZZ1KZ6W000001"]];
const stars = (n: number | null) => (n ? "★".repeat(n) + "☆".repeat(5 - n) : "—");

/** Everything the VIN and open sources say about a car: the decoding, NHTSA's equipment list and the model's US record. */
function VinReport() {
  const p = useSearchParams();
  const router = useRouter();
  const { compare, toggleCompare } = useStore();
  const start = (p.get("v") ?? "").replace(/[\s-]/g, "").toUpperCase().slice(0, 20);
  const [raw, setRaw] = useState(start);
  const [res, setRes] = useState<VinResult | null>(null);
  const [hist, setHist] = useState<VinHistory | null>(null);
  const [histBusy, setHistBusy] = useState(false);

  // the model's US record: by the names NHTSA itself uses when it knows the VIN, else by the catalogue's
  const make = res?.decoded?.brand || res?.online?.make || null;
  const model = res?.online?.model || res?.decoded?.model || null;
  const year = res?.decoded?.year || res?.online?.year || null;
  useEffect(() => {
    setHist(null);
    if (!make || !model || !year) return;
    let stale = false;
    setHistBusy(true);
    api<VinHistory>(`/api/vin-history?${new URLSearchParams({ make, model, year: String(year) })}`)
      .then((h) => { if (!stale) setHist(h); })
      .catch(() => { if (!stale) setHist(null); })
      .finally(() => { if (!stale) setHistBusy(false); });
    return () => { stale = true; };
  }, [make, model, year]);

  const onResult = (r: VinResult | null) => {
    setRes(r);
    if (r?.vin && r.vin !== start) router.replace(`/vin?v=${r.vin}`, { scroll: false });
  };
  const d = res?.decoded;
  const groups = res?.online?.details ?? [];

  return (
    <>
      <div className="page-head art art-tools">
        <p className="eyebrow">Перевірка VIN</p>
        <h1>Що можна дізнатися з VIN</h1>
        <p>Розшифруємо всі 17 символів, підтягнемо комплектацію з бази NHTSA (США), відкличні кампанії, скарги власників і краш-тести моделі за цей рік, а також підберемо модифікацію з каталогу.</p>
      </div>
      <section className="panel stack">
        <VinLookup id="vin-q" value={raw} onValue={setRaw} initial={start || undefined} full onResult={onResult}
          exclude={compare} actionLabel="+ До порівняння" onPick={(c) => toggleCompare(c.slug)} />
        {!res && (
          <p className="small muted">Приклади:{" "}
            {EXAMPLES.map(([label, v], i) => <span key={v}>{i ? " · " : ""}<button type="button" className="linkish" onClick={() => setRaw(v)}>{label}</button></span>)}
          </p>
        )}
      </section>

      {res?.valid && res.parts && (
        <>
          <section className="panel stack vin-report" aria-labelledby="vinParts">
            <h2 id="vinParts">Символ за символом</h2>
            <div className="vin-strip" role="img" aria-label={`VIN ${res.vin} за частинами`}>
              {res.vin.split("").map((ch, i) => {
                const part = i < 3 ? "wmi" : i < 8 ? "vds" : i === 8 ? "check" : i === 9 ? "year" : i === 10 ? "plant" : "serial";
                return <span key={i} className={`vc p-${part}`}><b>{ch}</b><i>{i + 1}</i></span>;
              })}
            </div>
            <div className="vin-legend small">{Object.entries(PART_NAME).map(([k, l]) => <span key={k}><i className={`p-${k}`} />{l}</span>)}</div>
            <table className="vin-parts">
              <tbody>
                {[...res.parts.map((x) => ({ ...x, maker: false })),
                  ...(res.descriptor?.lines ?? []).map((l) => ({ pos: l.pos, code: l.code, what: l.what[0].toUpperCase() + l.what.slice(1), text: l.text, maker: true }))]
                  .map((x, i) => ({ ...x, i, at: parseInt(x.pos, 10) + (x.maker ? 0.5 : 0) }))
                  .sort((a, b) => a.at - b.at || a.i - b.i)
                  .map((x) => (
                    <tr key={x.pos + x.what + x.i}><td className="mono">{x.pos}<br /><b>{x.code}</b></td>
                      <td><b>{x.what}</b>{x.maker && " (таблиці виробника)"}<br /><span className="muted" lang={x.maker ? "en" : undefined}>{x.text}</span></td></tr>
                  ))}
              </tbody>
            </table>
          </section>

          <section className="panel stack vin-report" aria-labelledby="vinEquip">
            <h2 id="vinEquip">Комплектація і системи безпеки</h2>
            {groups.length ? (
              <>
                <p className="small muted">За базою NHTSA vPIC (США). Для частини полів виробник подає «стандартно / опція» для всієї серії, а не для цього авто.</p>
                <div className="vin-groups">
                  {groups.map((g) => (
                    <div key={g.group} className="vin-group">
                      <h3>{g.group}</h3>
                      <dl>{g.rows.map((r, i) => <div key={i}>{r.label && <dt>{r.label}</dt>}<dd>{r.value}</dd></div>)}</dl>
                    </div>
                  ))}
                </div>
              </>
            ) : (
              <p className="small muted">NHTSA не має детальних даних для цього VIN. Так зазвичай буває з авто для Європи та Азії: база заповнюється для машин, що продавались у Північній Америці. Модель і двигун ми розшифрували з самого VIN (див. вище).</p>
            )}
          </section>

          {make && model && year && (
            <section className="panel stack vin-report" aria-labelledby="vinHist" aria-busy={histBusy}>
              <h2 id="vinHist">{make} {model} {year} у США: відклики, скарги, краш-тести</h2>
              <p className="small muted">Дані NHTSA для моделі й року, а не для цього конкретного авто. Європейська версія може відрізнятися. Чи виконаний ремонт за відкликом саме на цій машині, перевіряють за VIN на <a href="https://www.nhtsa.gov/recalls" target="_blank" rel="noopener noreferrer">nhtsa.gov/recalls</a> або в дилера.</p>
              {histBusy && <p className="loading">Запитую NHTSA…</p>}
              {!histBusy && hist && !hist.reachable && <div className="notice">NHTSA зараз не відповідає. Спробуйте пізніше — розшифровка вище від цього не залежить.</div>}
              {hist?.reachable && (
                <div className="vin-hist">
                  <div className="vin-stat"><b>{hist.recalls?.length ?? "—"}</b><span>відкличних кампаній</span></div>
                  <div className="vin-stat"><b>{hist.complaints?.count ?? "—"}</b><span>скарг власників</span></div>
                  {hist.complaints && hist.complaints.count > 0 && (
                    <div className="vin-stat"><b>{hist.complaints.crashes} / {hist.complaints.fires}</b><span>з них ДТП / пожеж</span></div>
                  )}
                  {hist.ratings[0] && <div className="vin-stat"><b className="stars" aria-label={`${hist.ratings[0].overall ?? 0} з 5`}>{stars(hist.ratings[0].overall)}</b><span>загальна оцінка NHTSA</span></div>}
                </div>
              )}
              {hist?.ratings && hist.ratings.length > 0 && (
                <table className="small vin-rate">
                  <thead><tr><th scope="col">Версія</th><th scope="col">Загалом</th><th scope="col">Фронтальний удар</th><th scope="col">Бічний удар</th><th scope="col">Перекидання</th></tr></thead>
                  <tbody>{hist.ratings.map((r, i) => (
                    <tr key={i}><td lang="en">{r.vehicle}</td><td className="stars">{stars(r.overall)}</td><td className="stars">{stars(r.front)}</td><td className="stars">{stars(r.side)}</td>
                      <td className="stars">{stars(r.rollover)}{r.rollover_risk != null ? <span className="muted"> · ризик {(r.rollover_risk * 100).toFixed(1).replace(".", ",")} %</span> : null}</td></tr>
                  ))}</tbody>
                </table>
              )}
              {hist?.complaints && hist.complaints.top.length > 0 && (
                <div className="stack" style={{ gap: 6 }}>
                  <h3>На що найчастіше скаржаться</h3>
                  <div className="vin-bars">{hist.complaints.top.map((t) => (
                    <div key={t.component}><span>{t.component}</span><i style={{ width: `${Math.max(4, (t.count / hist.complaints!.top[0].count) * 100)}%` }} /><b>{t.count}</b></div>
                  ))}</div>
                </div>
              )}
              {hist?.recalls && hist.recalls.length > 0 && (
                <div className="stack" style={{ gap: 6 }}>
                  <h3>Відкличні кампанії</h3>
                  <ul className="vin-recalls">
                    {hist.recalls.map((x) => (
                      <li key={x.campaign}>
                        <details>
                          <summary><span className="mono small">{x.date ?? ""}</span> <b>{x.component || "інше"}</b>
                            {x.ota && <span className="pill plain">оновлення по повітрю</span>}
                            {(x.park_it || x.park_outside) && <span className="pill bad">{x.park_it ? "не їздити до ремонту" : "паркувати надворі"}</span>}
                            <span className="muted small"> · кампанія {x.campaign}</span></summary>
                          <div className="small stack" style={{ gap: 6, marginTop: 6 }} lang="en">
                            {x.summary && <p><b lang="uk">Що сталося: </b>{x.summary}</p>}
                            {x.consequence && <p><b lang="uk">Чим загрожує: </b>{x.consequence}</p>}
                            {x.remedy && <p><b lang="uk">Як виправляють: </b>{x.remedy}</p>}
                          </div>
                        </details>
                      </li>
                    ))}
                  </ul>
                  <p className="small muted">Тексти кампаній — мовою оригіналу (англійською), як їх публікує NHTSA.</p>
                </div>
              )}
              {hist?.reachable && hist.recalls?.length === 0 && <p className="small">Відкличних кампаній для цієї моделі й року NHTSA не має.</p>}
            </section>
          )}

          <section className="panel stack vin-report" aria-labelledby="vinNot">
            <h2 id="vinNot">Чого VIN не скаже</h2>
            <ul className="reasons" style={{ margin: 0 }}>
              <li className="minus">Пробіг, ДТП, кількість власників, викрадення та застави в самому VIN не записані. Їх зберігають платні сервіси історії авто та державні реєстри.</li>
              <li className="note">В Україні перевірити реєстрацію й розшук можна в сервісах МВС (ГСЦ МВС, «Дія»), для авто зі США — у звітах історії за VIN.</li>
              <li className="note">Комплектацію вище NHTSA дає для всієї серії. Реальне оснащення конкретної машини звіряйте з наклейкою на стійці дверей і документами.</li>
              {d && <li className="note">Витрати, надійність і типові несправності — на <Link href={`/models/${encodeURIComponent(d.brand)}${d.model ? `/${encodeURIComponent(d.model)}` : ""}`}>сторінці {d.brand}{d.model ? ` ${d.model}` : ""}</Link> і в картках модифікацій вище.</li>}
            </ul>
          </section>
        </>
      )}
    </>
  );
}

export default function VinPage() {
  return <Suspense fallback={<p className="loading">Завантаження…</p>}><VinReport /></Suspense>;
}
