"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CarCard } from "@/components/CarCard";
import { api } from "@/lib/api";
import { BODY, DRIVE, FUEL, curSign, toUsd } from "@/lib/format";
import { useStore } from "@/lib/store";
import { MissingCar } from "@/components/MissingCar";
import { ModelYearFields } from "@/components/ModelYearFields";
import { GearFields } from "@/components/GearFields";
import type { Car } from "@/lib/types";

const PAGE = 48;
const INIT = { q: "", brand: "", model: "", year_from: "", year_to: "", body: "any", fuel: "any", trans: "any", trans_type: "", drive: "any", max_price: "", in_production: "", sort: "reliability" };

export default function Catalog() {
  const [f, setF] = useState(INIT);
  const [data, setData] = useState<{ total: number; count: number; items: Car[] } | null>(null);
  const [more, setMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { market, setMarket, currency, showPrices } = useStore();
  // The budget is typed in the chosen currency; the API filters in US dollars.
  const query = (offset = 0) => {
    const p = new URLSearchParams();
    Object.entries(f).forEach(([k, v]) => v && v !== "any" && (showPrices || k !== "max_price")
      && p.set(k, k === "max_price" ? String(Math.round(toUsd(Number(v), currency))) : v));
    if (f.year_from && f.year_from === f.year_to) p.set("year", f.year_from); // one year: prices for a car of that year
    if (market !== "all") p.set("market", market);
    p.set("limit", String(PAGE));
    if (offset) p.set("offset", String(offset));
    return p;
  };

  useEffect(() => {
    const p = query();
    let stale = false; // an older, slower answer must not overwrite a newer one
    const t = setTimeout(() => api<typeof data>(`/api/cars?${p}`).then((d) => { if (!stale) { setData(d); setError(null); } }).catch((e) => { if (!stale) setError(e.message); }), 150);
    return () => { stale = true; clearTimeout(t); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [f, market, currency]);

  const loadMore = async () => {
    if (!data) return;
    setMore(true);
    const p = query(data.items.length);
    try {
      const next = await api<NonNullable<typeof data>>(`/api/cars?${p}`);
      setData({ ...next, items: [...data.items, ...next.items] });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setMore(false);
    }
  };

  const set = (k: keyof typeof INIT) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const sel = (id: string, label: string, k: keyof typeof INIT, opts: [string, string][]) => (
    <div className="field"><label htmlFor={id}>{label}</label><select id={id} value={f[k]} onChange={set(k)}>{opts.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></div>
  );

  return (
    <>
      <div className="page-head">
        <p className="eyebrow">Каталог · {data?.total ?? "…"} модифікацій{market !== "all" && ` · ринок: ${market === "eu" ? "Європа" : "Америка"}`}</p>
        <h1>Каталог автомобілів</h1>
        <p>Марка → модель → покоління → модифікація. Різні двигуни й коробки однієї моделі показані окремо, бо можуть суттєво відрізнятися за витратами й надійністю.</p>
      </div>
      <div className="side-layout">
        <aside className="panel stack">
          <div className="field"><label htmlFor="f-q">Пошук</label><input id="f-q" placeholder="Модель, покоління, код двигуна" value={f.q} onChange={set("q")} /></div>
          <ModelYearFields idPrefix="f" value={{ brand: f.brand, model: f.model, year_from: f.year_from, year_to: f.year_to }} onChange={(v) => setF({ ...f, ...v })} />
          {f.brand && f.model && <Link className="btn btn-sm" href={`/models/${encodeURIComponent(f.brand)}/${encodeURIComponent(f.model)}`}>Сторінка моделі {f.model}: усі покоління</Link>}
          {(f.year_from || f.year_to) && <p className="small muted">{f.year_from && f.year_from === f.year_to
            ? `Показано модифікації, що випускалися у ${f.year_from} році${showPrices ? ", з оцінкою ціни саме для цього року" : ""}.`
            : `Показано модифікації, що випускалися ${f.year_from && f.year_to ? `у ${f.year_from}–${f.year_to} роках` : f.year_from ? `у ${f.year_from} році або пізніше` : `у ${f.year_to} році або раніше`} (хоча б частину цього часу).`}</p>}
          {sel("f-body", "Кузов", "body", [["any", "Будь-який"], ...Object.entries(BODY)])}
          {sel("f-fuel", "Паливо", "fuel", [["any", "Будь-яке"], ...Object.entries(FUEL)])}
          <GearFields idPrefix="f" value={{ trans: f.trans, trans_type: f.trans_type }} onChange={(v) => setF({ ...f, ...v })} />
          {sel("f-drive", "Привід", "drive", [["any", "Будь-який"], ...Object.entries(DRIVE)])}
          {showPrices && <div className="field"><label htmlFor="f-max">Максимальна ціна, {curSign(currency)}</label><input id="f-max" type="number" min={0} step={500} placeholder="Без обмеження" value={f.max_price} onChange={set("max_price")} /></div>}
          <label className="check"><input type="checkbox" checked={f.in_production === "true"} onChange={(e) => setF({ ...f, in_production: e.target.checked ? "true" : "" })} /> Лише ті, що випускаються зараз</label>
          <button className="btn-ghost" onClick={() => setF(INIT)}>Скинути фільтри</button>
          <MissingCar compact prefill={{ brand: f.brand, model: f.model, year: f.year_from || f.year_to, query: f.q }} />
        </aside>
        <section className="stack" style={{ minWidth: 0 }}>
          {market !== "all" && (
            <div className="notice info row">
              <span>Показано авто й модифікації {market === "eu" ? "європейського та українського ринку" : "ринку США"}, зокрема ті, що продаються на обох ринках.</span>
              <button type="button" className="btn-ghost btn-sm" onClick={() => setMarket("all")}>Показати всі</button>
            </div>
          )}
          <div className="spread">
            <p className="muted">{data ? `Знайдено: ${data.count} з ${data.total}` : "Завантаження…"}</p>
            <div className="row">
              <label htmlFor="f-sort">Сортувати</label>
              <select id="f-sort" value={f.sort} onChange={set("sort")} style={{ width: "auto" }}>
                {(showPrices
                  ? [["reliability", "Надійність"], ["price", "Ціна: спершу дешевші"], ["hp", "Потужність"], ["acc", "Розгін 0–100"], ["cost", "Вартість 100 км"], ["tco", "Вартість володіння 5 р."]]
                  : [["reliability", "Надійність"], ["hp", "Потужність"], ["acc", "Розгін 0–100"], ["cost", "Вартість 100 км"], ["tco", "Утримання на рік"]]).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
            </div>
          </div>
          {error && <p className="err">{error}</p>}
          <div className="cards">
            {data?.items.map((c) => <CarCard key={c.slug} car={c} />)}
            {data && !data.items.length && (
              <div className="empty" style={{ gridColumn: "1/-1" }}><b>Нічого не знайдено</b><span>Послабте фільтри або збільште максимальну ціну.</span><button onClick={() => setF(INIT)}>Скинути фільтри</button>
                <MissingCar key={`${f.brand}|${f.model}|${f.year_from}|${f.year_to}|${f.q}`} prefill={{ brand: f.brand, model: f.model, year: f.year_from || f.year_to, query: f.q }} /></div>
            )}
          </div>
          {data && data.items.length < data.count && (
            <div className="row" style={{ justifyContent: "center" }}>
              <button onClick={loadMore} disabled={more}>{more ? "Завантаження…" : `Показати ще (показано ${data.items.length} з ${data.count})`}</button>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
