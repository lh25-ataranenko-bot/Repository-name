"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { Suspense, useEffect, useRef, useState } from "react";
import { CarCard } from "@/components/CarCard";
import { api } from "@/lib/api";
import { AUTO_TYPES, BODY, DRIVE, FUEL, HYBRID_TYPES, curSign, nf, plural, toUsd } from "@/lib/format";
import { useStore } from "@/lib/store";
import { MissingCar } from "@/components/MissingCar";
import { ResetFilters } from "@/components/ResetFilters";
import { ModelYearFields } from "@/components/ModelYearFields";
import { GearFields } from "@/components/GearFields";
import { FuelFields } from "@/components/FuelFields";
import { optList, useOptions } from "@/lib/options";
import type { Car } from "@/lib/types";

const PAGE = 48;
const SAVED = "autowise.catalog";
/** phones get a smaller first part, so the page opens light; the rest loads as you scroll */
const pageSize = () => (typeof window !== "undefined" && window.matchMedia("(max-width: 600px)").matches ? 12 : PAGE);
const INIT = {
  q: "", brand: "", model: "", year_from: "", year_to: "", body: "any", fuel: "any", hybrid_type: "", trans: "any", trans_type: "", drive: "any",
  max_price: "", in_production: "", sort: "recommended", group: "1", hp_from: "", hp_to: "", max_cons: "", disp_from: "", disp_to: "", view: "grid",
};
type F = typeof INIT;
type Data = { total: number; count: number; versions?: number; items: Car[] };

/** Filters live in the address, so a reload, the Back button or a shared link keep them. */
const fromParams = (sp: URLSearchParams): F => {
  const f = { ...INIT };
  (Object.keys(INIT) as (keyof F)[]).forEach((k) => { const v = sp.get(k); if (v != null) f[k] = v; });
  return f;
};
const toParams = (f: F) => {
  const p = new URLSearchParams();
  (Object.keys(INIT) as (keyof F)[]).forEach((k) => { if (f[k] !== INIT[k]) p.set(k, f[k]); });
  return p;
};

export default function CatalogPage() {
  return <Suspense fallback={null}><Catalog /></Suspense>;
}

function Catalog() {
  const sp = useSearchParams();
  const router = useRouter();
  const path = usePathname();
  const [f, setF] = useState<F>(() => fromParams(new URLSearchParams(sp.toString())));
  const [data, setData] = useState<Data | null>(null);
  const [more, setMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false); // the filter panel on phones
  const [hint, setHint] = useState(false); // what «Рекомендовані» means
  const { market, setMarket, currency, showPrices, setCompare, toast } = useStore();
  // list view: tick several cars and compare them in one go
  const [picked, setPicked] = useState<string[]>([]);
  const togglePick = (slug: string) => setPicked((cur) => {
    if (cur.includes(slug)) return cur.filter((x) => x !== slug);
    if (cur.length >= 5) { toast("Порівнювати можна до 5 авто"); return cur; }
    return [...cur, slug];
  });
  const compareNow = () => { setCompare(picked); router.push("/compare"); };
  const sentinel = useRef<HTMLDivElement>(null);

  // The budget is typed in the chosen currency; the API filters in US dollars.
  const query = (offset = 0) => {
    const p = new URLSearchParams();
    Object.entries(f).forEach(([k, v]) => {
      if (!v || v === "any" || k === "group" || k === "view" || (k === "max_price" && !showPrices)) return;
      p.set(k, k === "max_price" ? String(Math.round(toUsd(Number(v), currency))) : v);
    });
    if (f.group === "1") p.set("group", "true");
    if (f.year_from && f.year_from === f.year_to) p.set("year", f.year_from); // one year: prices for a car of that year
    if (market !== "all") p.set("market", market);
    p.set("limit", String(pageSize()));
    if (offset) p.set("offset", String(offset));
    return p;
  };

  // the filters are remembered: opening «Каталог» from the menu brings back the last ones (the bin clears them)
  useEffect(() => {
    if (sp.toString()) return;
    try { const saved = localStorage.getItem(SAVED); if (saved) setF(fromParams(new URLSearchParams(saved))); } catch { /* storage off */ }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const qs = toParams(f).toString();
    try { localStorage.setItem(SAVED, qs); } catch { /* storage off */ }
    if (qs !== sp.toString()) router.replace(qs ? `${path}?${qs}` : path, { scroll: false });
    const p = query();
    let stale = false; // an older, slower answer must not overwrite a newer one
    const t = setTimeout(() => api<Data>(`/api/cars?${p}`).then((d) => { if (!stale) { setData(d); setError(null); } }).catch((e) => { if (!stale) setError(e.message); }), 150);
    return () => { stale = true; clearTimeout(t); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [f, market, currency]);

  const loadMore = async () => {
    if (!data || more || data.items.length >= data.count) return;
    setMore(true);
    try {
      const next = await api<Data>(`/api/cars?${query(data.items.length)}`);
      setData((cur) => cur && { ...next, items: [...cur.items, ...next.items] });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setMore(false);
    }
  };
  // the next page loads by itself as the end of the list comes into view (a button only where the browser cannot tell)
  useEffect(() => {
    const el = sentinel.current;
    if (!el || typeof IntersectionObserver === "undefined") return;
    const io = new IntersectionObserver((es) => { if (es[0].isIntersecting) loadMore(); }, { rootMargin: "800px 0px" });
    io.observe(el);
    return () => io.disconnect();
  });

  const set = (k: keyof F) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const sel = (id: string, label: string, k: keyof F, opts: [string, string][]) => (
    <div className="field"><label htmlFor={id}>{label}</label><select id={id} value={f[k]} onChange={set(k)}>{opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
  );

  // the chosen conditions above the results, each removable on its own
  const chips: [string, Partial<F>][] = [];
  if (f.q) chips.push([`«${f.q}»`, { q: "" }]);
  if (f.brand) chips.push([f.brand, { brand: "", model: "" }]);
  if (f.model) chips.push([f.model, { model: "" }]);
  if (f.year_from || f.year_to) chips.push([f.year_from && f.year_to ? (f.year_from === f.year_to ? `${f.year_from} р.` : `${f.year_from}–${f.year_to}`) : f.year_from ? `від ${f.year_from} р.` : `до ${f.year_to} р.`, { year_from: "", year_to: "" }]);
  if (f.body !== "any") chips.push([BODY[f.body] ?? f.body, { body: "any" }]);
  if (f.fuel !== "any") chips.push([FUEL[f.fuel] ?? f.fuel, { fuel: "any", hybrid_type: "" }]);
  if (f.hybrid_type) chips.push([(HYBRID_TYPES[f.hybrid_type] ?? f.hybrid_type).replace(/ \(.*\)$/, ""), { hybrid_type: "" }]);
  if (f.trans !== "any") chips.push([f.trans === "manual" ? "Механіка" : "Автомат", { trans: "any", trans_type: "" }]);
  if (f.trans_type) chips.push([(AUTO_TYPES[f.trans_type] ?? f.trans_type).replace(/ \(.*\)$/, ""), { trans_type: "" }]);
  if (f.drive !== "any") chips.push([`${DRIVE[f.drive] ?? f.drive} привід`, { drive: "any" }]);
  if (showPrices && f.max_price) chips.push([`до ${curSign(currency)}${nf(Number(f.max_price))}`, { max_price: "" }]);
  if (f.hp_from || f.hp_to) chips.push([f.hp_from && f.hp_to ? `${f.hp_from}–${f.hp_to} к.с.` : f.hp_from ? `від ${f.hp_from} к.с.` : `до ${f.hp_to} к.с.`, { hp_from: "", hp_to: "" }]);
  if (f.disp_from || f.disp_to) chips.push([f.disp_from && f.disp_to ? `${f.disp_from}–${f.disp_to} л` : f.disp_from ? `від ${f.disp_from} л` : `до ${f.disp_to} л`, { disp_from: "", disp_to: "" }]);
  if (f.max_cons) chips.push([`витрата до ${f.max_cons} на 100 км`, { max_cons: "" }]);
  if (f.in_production) chips.push(["Випускаються зараз", { in_production: "" }]);
  const opts = useOptions(f);
  const reset = () => setF({ ...INIT, sort: f.sort, group: f.group, view: f.view });

  const grouped = f.group === "1";
  const found = data ? (grouped
    ? `Знайдено: ${nf(data.versions ?? data.count)} ${plural(data.versions ?? data.count, "модифікація", "модифікації", "модифікацій")} у ${nf(data.count)} ${plural(data.count, "поколінні", "поколіннях", "поколіннях")}`
    : `Знайдено: ${nf(data.count)} з ${nf(data.total)}`) : "Завантаження…";

  return (
    <>
      <div className="page-head art art-catalog">
        <h1>Каталог автомобілів</h1>
      </div>
      <div className="side-layout">
        <aside id="cat-filters" className={`panel stack filters${open ? " open" : ""}`}>
          <div className="field"><label htmlFor="f-q">Пошук</label><input id="f-q" placeholder="Модель, покоління, код двигуна" value={f.q} onChange={set("q")} /></div>
          <ModelYearFields idPrefix="f" value={{ brand: f.brand, model: f.model, year_from: f.year_from, year_to: f.year_to }} onChange={(v) => setF({ ...f, ...v })} />
          {f.brand && f.model && <Link className="btn btn-sm" href={`/models/${encodeURIComponent(f.brand)}/${encodeURIComponent(f.model)}`}>Сторінка моделі {f.model}: усі покоління</Link>}
          {(f.year_from || f.year_to) && <p className="small muted">{f.year_from && f.year_from === f.year_to
            ? `Показано модифікації, що випускалися у ${f.year_from} році${showPrices ? ", з оцінкою ціни саме для цього року" : ""}.`
            : `Показано модифікації, що випускалися ${f.year_from && f.year_to ? `у ${f.year_from}–${f.year_to} роках` : f.year_from ? `у ${f.year_from} році або пізніше` : `у ${f.year_to} році або раніше`} (хоча б частину цього часу).`}</p>}
          {sel("f-body", "Кузов", "body", [["any", "Будь-який"], ...optList(Object.entries(BODY), opts?.bodies, f.body)])}
          <FuelFields idPrefix="f" opts={opts} value={{ fuel: f.fuel, hybrid_type: f.hybrid_type }} onChange={(v) => setF({ ...f, ...v })} />
          <GearFields idPrefix="f" opts={opts} value={{ trans: f.trans, trans_type: f.trans_type }} onChange={(v) => setF({ ...f, ...v })} />
          {sel("f-drive", "Привід", "drive", [["any", "Будь-який"], ...optList(Object.entries(DRIVE), opts?.drives, f.drive)])}
          <fieldset className="field range-field"><legend>Потужність, к.с.</legend>
            <div className="range-pair">
              <input id="f-hp-from" type="number" inputMode="numeric" min={0} step={10} placeholder="від" aria-label="Потужність від, к.с." value={f.hp_from} onChange={set("hp_from")} />
              <span aria-hidden="true">–</span>
              <input id="f-hp-to" type="number" inputMode="numeric" min={0} step={10} placeholder="до" aria-label="Потужність до, к.с." value={f.hp_to} onChange={set("hp_to")} />
            </div>
          </fieldset>
          <fieldset className="field range-field"><legend>Об’єм двигуна, л</legend>
            <div className="range-pair">
              <input id="f-disp-from" type="number" inputMode="decimal" min={0} max={10} step={0.1} placeholder="від" aria-label="Об’єм двигуна від, л" value={f.disp_from} onChange={set("disp_from")} />
              <span aria-hidden="true">–</span>
              <input id="f-disp-to" type="number" inputMode="decimal" min={0} max={10} step={0.1} placeholder="до" aria-label="Об’єм двигуна до, л" value={f.disp_to} onChange={set("disp_to")} />
            </div>
          </fieldset>
          <div className="field"><label htmlFor="f-cons">Витрата до, на 100 км</label>
            <input id="f-cons" type="number" inputMode="decimal" min={0} step={0.5} placeholder="л або кВт·год" value={f.max_cons} onChange={set("max_cons")} />
            <span className="small muted">Реальна витрата, якщо відома, інакше паспортна. Для електромобілів — кВт·год.</span></div>
          {showPrices && <div className="field"><label htmlFor="f-max">Максимальна ціна, {curSign(currency)}</label><input id="f-max" type="number" min={0} step={500} placeholder="Без обмеження" value={f.max_price} onChange={set("max_price")} /></div>}
          <label className="check"><input type="checkbox" checked={f.in_production === "true"} onChange={(e) => setF({ ...f, in_production: e.target.checked ? "true" : "" })} /> Лише ті, що випускаються зараз</label>
          <ResetFilters onClick={reset} />
          <button type="button" className="btn-primary filters-done" onClick={() => { setOpen(false); window.scrollTo({ top: 0 }); }}>
            {data ? `Показати ${nf(data.count)} ${grouped ? plural(data.count, "покоління", "покоління", "поколінь") : plural(data.count, "модифікацію", "модифікації", "модифікацій")}` : "Показати"}</button>
          <MissingCar compact prefill={{ brand: f.brand, model: f.model, year: f.year_from || f.year_to, query: f.q }} />
        </aside>
        <section className="stack" style={{ minWidth: 0 }}>
          {market !== "all" && (
            <div className="notice info row">
              <span>Показано авто й модифікації {market === "eu" ? "європейського та українського ринку" : "ринку США"}, зокрема ті, що продаються на обох ринках.</span>
              <button type="button" className="btn-ghost btn-sm" onClick={() => setMarket("all")}>Показати всі</button>
            </div>
          )}
          {chips.length > 0 && (
            <div className="chips active-filters">
              {chips.map(([l, patch]) => (
                <button key={l} type="button" className="chip on" aria-label={`Прибрати умову: ${l}`} onClick={() => setF({ ...f, ...patch })}>{l} <span aria-hidden="true">×</span></button>
              ))}
              <ResetFilters onClick={reset} label="Скинути все" />
            </div>
          )}
          <div className="spread cat-bar">
            <p className="muted cat-found">{found}</p>
            <div className="row cat-tools">
              <button type="button" className="filters-toggle" aria-expanded={open} aria-controls="cat-filters" onClick={() => setOpen(!open)}>
                {open ? "Сховати фільтри" : "Фільтри"}{chips.length > 0 && <span className="badge">{chips.length}</span>}
              </button>
              <div className="view-seg" role="group" aria-label="Вигляд списку">
                <button type="button" aria-pressed={f.view !== "list"} title="Плитка" aria-label="Плитка" onClick={() => setF({ ...f, view: "grid" })}>
                  <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="7" height="7" rx="1.5" /><rect x="13" y="4" width="7" height="7" rx="1.5" /><rect x="4" y="13" width="7" height="7" rx="1.5" /><rect x="13" y="13" width="7" height="7" rx="1.5" /></svg></button>
                <button type="button" aria-pressed={f.view === "list"} title="Список" aria-label="Список" onClick={() => setF({ ...f, view: "list" })}>
                  <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5" width="16" height="4" rx="1.5" /><rect x="4" y="11" width="16" height="4" rx="1.5" /><rect x="4" y="17" width="16" height="3" rx="1.5" /></svg></button>
              </div>
              <label className="check small"><input type="checkbox" checked={grouped} onChange={(e) => setF({ ...f, group: e.target.checked ? "1" : "0" })} /> <span className="grp-long">Групувати за поколінням</span><span className="grp-short">Групувати</span></label>
              <label htmlFor="f-sort" className="sort-label">Сортувати</label>
              <select id="f-sort" value={f.sort} onChange={set("sort")} style={{ width: "auto" }}>
                {([["recommended", "Рекомендовані"], ["reliability", "Надійність"], ["newest", "Новіші спершу"], ...(showPrices ? [["price", "Ціна: спершу дешевші"]] : []),
                  ["cost", "Економічність (вартість 100 км)"], ["hp", "Потужність"], ["acc", "Розгін 0–100"], ["tco", showPrices ? "Вартість володіння" : "Утримання на рік"]] as [string, string][])
                  .map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              {f.sort === "recommended" && <button type="button" className="info-btn" aria-expanded={hint} aria-controls="sort-hint" aria-label="Що означає «Рекомендовані»" onClick={() => setHint(!hint)}>i</button>}
            </div>
          </div>
          {f.sort === "recommended" && hint && <p id="sort-hint" className="small muted" style={{ marginTop: -8 }}>Рекомендовані: за надійністю, але з різних марок і моделей, щоб перший екран не займала одна марка.</p>}
          {error && <p className="err">{error}</p>}
          <div className={`cards compact${f.view === "list" ? " list" : ""}`}>
            {data?.items.map((c) => {
              const card = <CarCard key={c.slug} car={c}
                onAll={grouped && (c.group_count ?? 1) > 1 ? () => setF({ ...INIT, sort: f.sort, brand: c.brand, model: c.model, q: c.generation, group: "0" }) : undefined} />;
              if (f.view !== "list") return card;
              const on = picked.includes(c.slug);
              return (
                <div key={c.slug} className={`pick-wrap${on ? " on" : ""}`}>
                  <label className="pick-box" title={on ? "Прибрати з вибраних" : "Вибрати для порівняння"}>
                    <input type="checkbox" checked={on} onChange={() => togglePick(c.slug)} aria-label={`Вибрати для порівняння: ${c.brand} ${c.model} ${c.name}`} />
                    <span aria-hidden="true" />
                  </label>
                  {card}
                </div>
              );
            })}
            {data && !data.items.length && (
              <div className="empty" style={{ gridColumn: "1/-1" }}><b>Нічого не знайдено</b><span>Послабте фільтри{showPrices ? " або збільште максимальну ціну" : ""}.</span><ResetFilters onClick={reset} />
                <MissingCar key={`${f.brand}|${f.model}|${f.year_from}|${f.year_to}|${f.q}`} prefill={{ brand: f.brand, model: f.model, year: f.year_from || f.year_to, query: f.q }} /></div>
            )}
          </div>
          {f.view === "list" && picked.length > 0 && (
            <div className="pick-bar" role="region" aria-label="Вибрані для порівняння">
              <span>Вибрано: <b>{picked.length}</b> з 5</span>
              <button type="button" className="btn-ghost btn-sm" onClick={() => setPicked([])}>Скасувати</button>
              <button type="button" className="btn-primary" disabled={picked.length < 2} onClick={compareNow}>{picked.length < 2 ? "Виберіть ще одне" : `Порівняти вибрані (${picked.length})`}</button>
            </div>
          )}
          {data && data.items.length < data.count && (
            <div className="list-more" ref={sentinel}>
              {typeof IntersectionObserver === "undefined"
                ? <button onClick={loadMore} disabled={more}>{more ? "Завантаження…" : `Показати ще (показано ${nf(data.items.length)} з ${nf(data.count)})`}</button>
                : <span className="small muted" aria-live="polite">{more ? "Завантаження…" : `Показано ${nf(data.items.length)} з ${nf(data.count)}`}</span>}
            </div>
          )}
        </section>
      </div>
    </>
  );
}
