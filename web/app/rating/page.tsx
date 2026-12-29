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
import { ADV_EMPTY, ADV_KEYS, AdvancedFilters, advNums, type Adv } from "@/components/AdvancedFilters";
/** every advanced field sent as null unless set, so an emptied field stops filtering */
const ADV_NULL = Object.fromEntries(ADV_KEYS.map((k) => [k, null]));
import { MissingCar } from "@/components/MissingCar";
import type { CategoryKey, Meta, RatingResponse } from "@/lib/types";

/** phones show the best ten first and the rest of the list as you scroll; wider screens show it all */
const RANK_STEP = 10;
/** the first three places are framed gold, silver and bronze */
const tierOf = (i: number) => ["gold", "silver", "bronze"][i] ?? "";
const DEFAULT_F = { max_price: 25000, brand: "", model: "", year_from: "", year_to: "", trans: "any", trans_type: "", drive: "any", fuel: "any", hybrid_type: "", body: "any", ...ADV_EMPTY };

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
    trans: p.get("trans") ?? "any", trans_type: p.get("trans_type") ?? "",
    ...(Object.fromEntries(ADV_KEYS.map((k) => [k, p.get(k) ?? ""])) as Adv),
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
      trans_type: f.trans_type || null, hybrid_type: f.hybrid_type || null, ...ADV_NULL, ...advNums(f),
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
  const reset = () => { setF({ ...DEFAULT_F }); if (presets) { setPreset("family"); setW({ ...(presets.family ?? presets.balanced).w }); } };
  // one make and model chosen: the list is that model's versions, no medals for the best of them
  const oneModel = !!(f.brand && f.model);
  const sel = (id: keyof typeof f, label: string, opts: [string, string][]) => (
    <div className="field"><label htmlFor={`rt-${id}`}>{label}</label>
      <select id={`rt-${id}`} value={f[id]} onChange={(e) => setF({ ...f, [id]: e.target.value })}>{opts.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
  );

  const [why, setWhy] = useState<string | null>(null); // the card whose score is explained
  /** the score broken down: each category's mark, its weight and how many of the final points it brings */
  const explain = (c: RatingResponse["ranked"][number]["car"]) => {
    if (!w) return null;
    const used = CATS.filter(([k]) => w[k] > 0 && c.scores[k] != null);
    const wsum = used.reduce((n, [k]) => n + w[k], 0);
    const skipped = CATS.filter(([k]) => w[k] > 0 && c.scores[k] == null).map(([, l]) => l.toLowerCase());
    const off = CATS.filter(([k]) => w[k] === 0).map(([, l]) => l.toLowerCase());
    const rows = used.map(([k, l]) => ({ k, l, s: c.scores[k] as number, wk: w[k], pts: wsum ? (w[k] * (c.scores[k] as number)) / wsum : 0 }))
      .sort((a, b) => b.pts - a.pts);
    return (
      <div className="why-box" id={`why-${c.slug}`}>
        <table className="why-table">
          <thead><tr><th>Категорія</th><th className="num">Оцінка</th><th className="num">Вага</th><th>Внесок у бал</th></tr></thead>
          <tbody>{rows.map((x) => (
            <tr key={x.k}><td>{x.l}</td><td className="num">{x.s}</td><td className="num">{x.wk}</td>
              <td><span className="why-bar"><i style={{ width: `${Math.min(100, x.pts * 2.5)}%` }} /></span> <b className="num">{x.pts.toFixed(1)}</b></td></tr>
          ))}</tbody>
          <tfoot><tr><td colSpan={3}>Разом</td><td><b className="num">{rows.reduce((n, x) => n + x.pts, 0).toFixed(0)}</b> з 100</td></tr></tfoot>
        </table>
        <p className="small muted">Бал — середня оцінка категорій, зважена вашими пріоритетами: категорія з вагою 10 важить удвічі більше, ніж з вагою 5.
          {skipped.length > 0 && <> Не враховано через брак даних: {skipped.join(", ")}.</>}
          {off.length > 0 && <> Вимкнено (вага 0): {off.join(", ")}.</>}</p>
      </div>
    );
  };

  const card = (r: RatingResponse["ranked"][number], i: number) => {
              const c = r.car;
              return (
                <article key={c.slug} className={`rank-item ${oneModel ? "" : tierOf(i)}`}>
                  {!oneModel && i === 0 && <span className="best-badge">Найкращий вибір</span>}
                  <BrandMark logo={c.brand_logo} logoDark={c.brand_logo_dark} />
                  <span className="pos">{i + 1}</span>
                  <div style={{ minWidth: 0 }}>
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
                      {r.score != null && <button type="button" className="btn-sm btn-ghost why-btn" aria-expanded={why === c.slug} aria-controls={`why-${c.slug}`}
                        onClick={() => setWhy(why === c.slug ? null : c.slug)}>{why === c.slug ? "Сховати пояснення" : "Пояснити оцінку"}</button>}
                    </div>
                    {why === c.slug && explain(c)}
                  </div>
                  <div className="score-dial">{r.score != null ? <Dial score={r.score} /> : "—"}<span className="small muted">бал з 100</span>
                    {(() => { const lead = data?.ranked[0]?.score; const gap = i > 0 && lead != null && r.score != null ? Math.round(lead) - Math.round(r.score) : null;
                      return gap != null && <span className={`gap-first${gap === 0 ? " even" : ""}`} title="Різниця з першим місцем">{gap === 0 ? "як у 1-го" : `−${gap} від 1-го`}</span>; })()}</div>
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
            <ResetFilters iconOnly label="Скинути умови" onClick={reset} /></div>
          {showPrices && <BudgetField id="rt-max" label="Максимальна ціна" value={f.max_price} onChange={(v) => setF({ ...f, max_price: v })} />}
          <ModelYearFields idPrefix="rt" value={{ brand: f.brand, model: f.model, year_from: f.year_from, year_to: f.year_to }} onChange={(v) => setF({ ...f, ...v })} />
          <GearFields idPrefix="rt" opts={opts} value={{ trans: f.trans, trans_type: f.trans_type }} onChange={(v) => setF({ ...f, ...v })} />
          {sel("drive", "Привід", [["any", "Будь-який"], ...optList(Object.entries(DRIVE), opts?.drives, f.drive)])}
          <FuelFields idPrefix="rt" opts={opts} value={{ fuel: f.fuel, hybrid_type: f.hybrid_type }} onChange={(v) => setF({ ...f, ...v })} />
          {sel("body", "Кузов", [["any", "Будь-який"], ...optList(Object.entries(BODY), opts?.bodies, f.body)])}
          <AdvancedFilters idPrefix="rt" value={Object.fromEntries(ADV_KEYS.map((k) => [k, f[k]])) as Adv} onChange={(pp) => setF({ ...f, ...pp })} />
          <ResetFilters label="Скинути умови" onClick={reset} />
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
            {(data?.ranked.slice(0, shown) ?? []).map((r, i) => card(r, i))}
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
