"use client";

import { CompareLabel } from "@/components/CompareLabel";
import { BudgetField } from "@/components/BudgetField";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { Dial } from "@/components/ScoreBars";
import { BrandMark } from "@/components/BrandMark";
import { api } from "@/lib/api";
import { BODY, DRIVE, FUEL, PRESETS, PRESET_FILTERS, catsFor, fxText, usd, years as yearsOf, nf } from "@/lib/format";
import { useStore } from "@/lib/store";
import { ModelYearFields } from "@/components/ModelYearFields";
import { GearFields } from "@/components/GearFields";
import { FuelFields } from "@/components/FuelFields";
import { optList, useOptions } from "@/lib/options";
import { ResetFilters } from "@/components/ResetFilters";
import { MissingCar } from "@/components/MissingCar";
import type { CategoryKey, Meta, RatingResponse } from "@/lib/types";

/** phones show the best ten first and the rest of the list as you scroll; wider screens show it all */
const RANK_STEP = 10;
/** gold for the best pick, silver for the rest of the top three, bronze for the rest of the top ten */
const tierOf = (i: number) => (i === 0 ? "top1" : i < 3 ? "top3" : i < 10 ? "top10" : "");
const DEFAULT_F = { max_price: 25000, brand: "", model: "", year_from: "", year_to: "", trans: "any", trans_type: "", min_clearance: "", drive: "any", fuel: "any", hybrid_type: "", body: "any" };

const firstPart = () => (typeof window !== "undefined" && window.matchMedia("(max-width: 600px)").matches ? RANK_STEP : Infinity);

function Rating() {
  const p = useSearchParams();
  const { compare, toggleCompare, market, showPrices, currency } = useStore();
  const CATS = catsFor(showPrices);
  const [presets, setPresets] = useState<Meta["presets"] | null>(null);
  const [preset, setPreset] = useState(p.get("preset") ?? "family");
  const [w, setW] = useState<Record<CategoryKey, number> | null>(null);
  const [f, setF] = useState({
    max_price: Number(p.get("max_price") ?? 25000), brand: p.get("brand") ?? "", model: p.get("model") ?? "",
    year_from: p.get("year_from") ?? p.get("year") ?? "", year_to: p.get("year_to") ?? p.get("year") ?? "",
    trans: p.get("trans") ?? "any", trans_type: p.get("trans_type") ?? "", min_clearance: p.get("min_clearance") ?? "",
    drive: p.get("drive") ?? "any", fuel: p.get("fuel") ?? "any", hybrid_type: p.get("hybrid_type") ?? "", body: p.get("body") ?? "any",
  });
  const opts = useOptions(f);
  const tags = p.get("tags")?.split("|") ?? [];
  const [data, setData] = useState<RatingResponse | null>(null);
  const [shown, setShown] = useState(Infinity);
  const sentinel = useRef<HTMLDivElement>(null);
  useEffect(() => setShown(firstPart()), [data]); // a new ranking starts again from the top ten
  // the next ten appear as the end of the list comes near
  useEffect(() => {
    const el = sentinel.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver((es) => { if (es[0].isIntersecting) setShown((n) => n + RANK_STEP); }, { rootMargin: "800px 0px" });
    io.observe(el);
    return () => io.disconnect();
  });

  useEffect(() => {
    api<Meta>("/api/meta").then((m) => {
      setPresets(m.presets);
      setW({ ...(m.presets[preset] ?? m.presets.balanced).w });
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (!w) return;
    const n = (v: string) => (v ? Number(v) : null);
    const filters = {
      ...f, max_price: showPrices ? f.max_price : null, brand: f.brand || null, model: f.model || null, market,
      year_from: n(f.year_from), year_to: n(f.year_to), year: f.year_from && f.year_from === f.year_to ? Number(f.year_from) : null,
      trans_type: f.trans_type || null, hybrid_type: f.hybrid_type || null, min_clearance: n(f.min_clearance),
    };
    const t = setTimeout(() => api<RatingResponse>("/api/rating", { method: "POST", json: { weights: w, filters } }).then(setData), 150);
    return () => clearTimeout(t);
  }, [w, f, market, showPrices]);

  const choose = (k: string) => {
    setPreset(k);
    if (presets) setW({ ...presets[k].w });
    const pf = PRESET_FILTERS[k]; // "Бездоріжжя": all-wheel drive and 180 mm+ clearance, editable in the form
    if (pf) setF((cur) => ({ ...cur, drive: pf.drive ?? cur.drive, min_clearance: pf.min_clearance ? String(pf.min_clearance) : cur.min_clearance }));
  };
  const dirty = (Object.keys(DEFAULT_F) as (keyof typeof f)[]).some((k) => (k === "max_price" ? showPrices && f.max_price !== DEFAULT_F.max_price : f[k] !== DEFAULT_F[k]));
  const reset = () => setF({ ...DEFAULT_F });
  // one make and model chosen: the list is that model's versions, no medals for the best of them
  const oneModel = !!(f.brand && f.model);
  const sel = (id: keyof typeof f, label: string, opts: [string, string][]) => (
    <div className="field"><label htmlFor={`rt-${id}`}>{label}</label>
      <select id={`rt-${id}`} value={f[id]} onChange={(e) => setF({ ...f, [id]: e.target.value })}>{opts.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
  );

  const card = (r: RatingResponse["ranked"][number], i: number) => {
              const c = r.car;
              return (
                <article key={c.slug} className={`rank-item ${oneModel ? "" : tierOf(i)}`}>
                  <BrandMark logo={c.brand_logo} logoDark={c.brand_logo_dark} />
                  <span className="pos">{i + 1}</span>
                  <div style={{ minWidth: 0 }}>
                    {!oneModel && i === 0 && <span className="best-badge">Найкращий вибір</span>}
                    <p className="crumb">{c.brand} › {c.model} › {c.generation}</p>
                    <h3>{c.brand} {c.model} {c.name}</h3>
                    <p className="small muted">{yearsOf(c)} · {FUEL[c.fuel]} · {c.transmission}{!showPrices ? "" : c.for_year ? ` · ${usd(c.price_for_year)} за авто ${c.for_year} р.` : ` · ${usd(c.price)}`}</p>
                    <div className="mini">{CATS.map(([k, l]) => (
                      <div key={k} title={`${l}: ${c.scores[k] ?? "немає даних"}`}><span>{l}</span><div className="bar"><i style={{ width: `${c.scores[k] ?? 0}%`, opacity: w && w[k] === 0 ? 0.35 : 1 }} /></div></div>
                    ))}</div>
                    <ul className="reasons">{r.reasons.map((x) => <li key={x.text} className={x.kind === "plus" ? "" : x.kind}>{fxText(x.text, currency)}</li>)}</ul>
                    <div className="row" style={{ marginTop: 10 }}>
                      <Link className="btn btn-sm" href={`/cars/${c.slug}`}>Детальніше</Link>
                      <button className={`btn-sm ${compare.includes(c.slug) ? "btn-primary" : ""}`} onClick={() => toggleCompare(c.slug)}><CompareLabel on={compare.includes(c.slug)} /></button>
                    </div>
                  </div>
                  <div className="score-dial">{r.score != null ? <Dial score={r.score} /> : "—"}<span className="small muted">бал з 100</span></div>
                </article>
              );
  };

  return (
    <>
      <div className="page-head art art-rating"><p className="eyebrow">Рейтинги та рекомендації</p><h1>Рейтинг під ваші пріоритети</h1>
        <p>Обов’язкові умови працюють як фільтри: {showPrices ? "висока оцінка комфорту не компенсує перевищення бюджету" : "авто з іншою коробкою, приводом чи паливом не потрапить у список, хоч би який мало бал"}. Решта рахується зваженою сумою Score = Σ(wᵢ × sᵢ) / Σwᵢ.</p></div>
      {tags.length > 0 && <div className="chips" style={{ marginBottom: 16 }}><span className="label">З вашого запиту:</span>{tags.map((t) => <span className="chip on" key={t}>{t}</span>)}</div>}
      <div className="side-layout">
        <aside className="panel stack">
          <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}><h3>Обов’язкові умови</h3>
            {dirty && <ResetFilters iconOnly label="Скинути умови" onClick={reset} />}</div>
          {showPrices && <BudgetField id="rt-max" label="Максимальна ціна" value={f.max_price} onChange={(v) => setF({ ...f, max_price: v })} />}
          <ModelYearFields idPrefix="rt" value={{ brand: f.brand, model: f.model, year_from: f.year_from, year_to: f.year_to }} onChange={(v) => setF({ ...f, ...v })} />
          <GearFields idPrefix="rt" opts={opts} value={{ trans: f.trans, trans_type: f.trans_type }} onChange={(v) => setF({ ...f, ...v })} />
          {sel("drive", "Привід", [["any", "Будь-який"], ...optList(Object.entries(DRIVE), opts?.drives, f.drive)])}
          <FuelFields idPrefix="rt" opts={opts} value={{ fuel: f.fuel, hybrid_type: f.hybrid_type }} onChange={(v) => setF({ ...f, ...v })} />
          {sel("body", "Кузов", [["any", "Будь-який"], ...optList(Object.entries(BODY), opts?.bodies, f.body)])}
          <div className="field"><label htmlFor="rt-clr">Кліренс від, мм</label>
            <input id="rt-clr" type="number" min={0} max={400} step={10} placeholder="Без обмеження" value={f.min_clearance}
              onChange={(e) => setF({ ...f, min_clearance: e.target.value })} /></div>
          {dirty && <ResetFilters label="Скинути умови" onClick={reset} />}
          <MissingCar compact prefill={{ brand: f.brand, model: f.model, year: f.year_from || f.year_to }} />
          <hr />
          <h3>Пріоритети</h3>
          <div className="chips">{Object.entries(PRESETS).map(([k, n]) => <button key={k} className="chip" aria-pressed={preset === k} onClick={() => choose(k)}>{n}</button>)}</div>
          {w && <div className="stack" style={{ gap: 10 }}>{CATS.map(([k, l]) => (
            <div className="weight" key={k}>
              <label htmlFor={`w-${k}`}><span>{l}</span><output>{w[k]}</output></label>
              <input type="range" id={`w-${k}`} min={0} max={10} step={1} value={w[k]} onChange={(e) => { setPreset("custom"); setW({ ...w, [k]: +e.target.value }); }} />
            </div>
          ))}</div>}
        </aside>
        <section className="stack" style={{ minWidth: 0 }}>
          <p className="muted">{data ? `Підходить: ${data.matched} з ${data.matched + data.excluded_total}${data.matched > data.ranked.length ? `, показано найкращі ${nf(data.ranked.length)}` : ""}. Пріоритет: ${(PRESETS[preset] ?? "власні ваги").toLowerCase()}.` : "Рахуємо рейтинг…"}</p>
          <div className="rank">
            {(() => {
              const list = data?.ranked.slice(0, shown) ?? [];
              if (oneModel || list.length < 4) return list.map(card);
              // nested frames: the top ten holds the top three, which opens with the best pick
              return <>
                <section className="tier tier-10" aria-label="Топ-10">
                  <p className="rank-tier bronze"><span>Топ-10</span></p>
                  <section className="tier tier-3" aria-label="Топ-3">
                    <p className="rank-tier silver"><span>Топ-3</span></p>
                    {list.slice(0, 3).map((r, i) => card(r, i))}
                  </section>
                  {list.slice(3, 10).map((r, i) => card(r, i + 3))}
                </section>
                {list.slice(10).map((r, i) => card(r, i + 10))}
              </>;
            })()}
            {data && !data.ranked.length && <div className="empty"><b>Жодне авто не проходить обов’язкові умови</b><span>{showPrices ? "Збільште бюджет або змініть" : "Змініть"} коробку, привід чи паливо.</span>
              <div className="row" style={{ justifyContent: "center" }}><ResetFilters label="Скинути умови" onClick={reset} />
                <MissingCar compact prefill={{ brand: f.brand, model: f.model, year: f.year_from || f.year_to }} /></div></div>}
          </div>
          {data && shown < data.ranked.length && (
            <div className="list-more" ref={sentinel}><span className="small muted" aria-live="polite">Показано {shown} з {data.ranked.length}</span>
              {typeof IntersectionObserver === "undefined" && <button onClick={() => setShown((n) => n + RANK_STEP)}>Показати ще</button>}</div>
          )}
          {data && data.excluded.length > 0 && (
            <details><summary>Не пройшли обов’язкові умови ({nf(data.excluded_total)}{data.excluded_total > data.excluded.length ? `, показано ${nf(data.excluded.length)}` : ""})</summary>
              <div className="tbl-wrap" style={{ marginTop: 10 }}><table>
                <thead><tr><th>Модифікація</th><th>Причина</th></tr></thead>
                <tbody>{data.excluded.map((x) => <tr key={x.slug}><td>{x.name}</td><td className="small">{x.reasons.map((y) => fxText(y, currency)).join("; ")}</td></tr>)}</tbody>
              </table></div>
            </details>
          )}
        </section>
      </div>
    </>
  );
}

export default function RatingPage() {
  return <Suspense fallback={<p className="loading">Завантаження…</p>}><Rating /></Suspense>;
}
