"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { CarPicker } from "@/components/CarPicker";
import { PrintButton } from "@/components/PrintButton";
import { api } from "@/lib/api";
import { BODY, CURRENCIES, MIN_YEAR, fxText, nf, thisYear, type Currency } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Car } from "@/lib/types";

interface Money { uah: number; usd: number; eur: number }
interface Result {
  customs_value: Money; customs_total: Money; total: Money; age_coefficient: number | null;
  lines: (Money & { key: string; label: string; how: string })[];
}
interface Delivery { lines: (Money & { label: string; how: string })[]; total: Money; days: string }
interface Options {
  us_regions: { key: string; label: string; port: string }[];
  ports: { key: string; label: string }[];
  eu_countries: { key: string; label: string; km: number }[];
}
type Origin = "eu" | "us";

const RATE_FIELDS: [string, string, number][] = [
  ["duty_pct", "Ввізне мито, %", 10], ["vat_pct", "ПДВ, %", 20],
  ["petrol_eur_per_l", "Акциз бензин до 3 л, € за 1 л об’єму", 50], ["petrol_big_eur_per_l", "Акциз бензин понад 3 л, €", 100],
  ["diesel_eur_per_l", "Акциз дизель до 3,5 л, € за 1 л", 75], ["diesel_big_eur_per_l", "Акциз дизель понад 3,5 л, €", 150],
  ["hybrid_eur", "Акциз гібрид, € за авто", 100], ["electric_eur_per_kwh", "Акциз електро, € за 1 кВт·год", 1],
  ["subsistence_minimum_uah", "Прожитковий мінімум для збору до ПФ, грн", 3028],
];
const DELIVERY_FIELDS: [string, string, number][] = [
  ["carrier_base", "Автовоз: завантаження, $", 150], ["carrier_per_km", "Автовоз: $ за 1 км", 0.55],
  ["fuel_l_per_100km", "Перегін: витрата, л/100 км", 8], ["fuel_usd_per_l", "Перегін: пальне, $ за 1 л", 1.85],
  ["transit_plates", "Транзитні номери й страховка, $", 180], ["driver_trip", "Дорога до авто, $", 150],
];
const CURRENT_YEAR = thisYear();
const KEY: Record<Currency, keyof Money> = { USD: "usd", EUR: "eur", UAH: "uah" };
const SIGN: Record<Currency, string> = { USD: "$", EUR: "€", UAH: "₴" };
/** A sum in the chosen currency first, the other two after it. */
const fmt = (m: Money, c: Currency) => c === "UAH" ? `${nf(m.uah)} ₴` : `${SIGN[c]}${nf(m[KEY[c]])}`;
const others = (m: Money, c: Currency) => (["USD", "EUR", "UAH"] as Currency[]).filter((x) => x !== c).map((x) => fmt(m, x)).join(" · ");

function Customs() {
  const params = useSearchParams();
  const { currency: shown, fx } = useStore();
  const [slug, setSlug] = useState(params.get("slug") ?? "");
  const [origin, setOrigin] = useState<Origin>(params.get("from") === "eu" ? "eu" : "us");
  const [form, setForm] = useState({
    price: 12000, currency: "USD" as Currency, production_year: 2018, fuel: "petrol", cc: 2000, battery_kwh: 64,
    eu_origin: false, eur_uah: 48.3, usd_uah: 41.6, include_pension: true,
  });
  const [route, setRoute] = useState({ body: "sedan", region: "northeast", port: "klaipeda", country: "germany", mode: "carrier" });
  const [manual, setManual] = useState<number | null>(null); // delivery typed by hand, in the price currency
  const [rates, setRates] = useState<Record<string, number>>(Object.fromEntries(RATE_FIELDS.map(([k, , v]) => [k, v])));
  const [drates, setDrates] = useState<Record<string, number>>(Object.fromEntries(DELIVERY_FIELDS.map(([k, , v]) => [k, v])));
  const [opts, setOpts] = useState<Options | null>(null);
  const [delivery, setDelivery] = useState<Delivery | null>(null);
  const [data, setData] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { api<Options>("/api/delivery/options").then(setOpts).catch(() => null); }, []);
  // exchange rates from the site settings (the same as in the header); editable below
  useEffect(() => { setForm((f) => ({ ...f, usd_uah: fx.usd_uah, eur_uah: fx.eur_uah })); }, [fx.usd_uah, fx.eur_uah]);
  // a car bought in Europe is usually priced in euros, a US one in dollars
  useEffect(() => { setForm((f) => ({ ...f, currency: f.currency === "UAH" ? "UAH" : origin === "eu" ? "EUR" : "USD", eu_origin: origin === "eu" && f.eu_origin })); }, [origin]);

  // Prefill from a catalogue modification: fuel, engine volume, battery, production year, body.
  useEffect(() => {
    if (!slug) return;
    api<Car>(`/api/cars/${slug}`).then((c) => {
      const y = Number(params.get("year"));
      setForm((f) => ({
        ...f, fuel: c.fuel, cc: c.displacement ?? f.cc, battery_kwh: c.battery ?? f.battery_kwh,
        production_year: y && c.years?.includes(y) ? y : c.year_ref ?? f.production_year,
      }));
      setRoute((r) => ({ ...r, body: c.body }));
      if (c.market === "us") setOrigin("us");
      else if (c.market === "eu") setOrigin("eu");
    }).catch(() => null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug]);

  useEffect(() => {
    let stale = false;
    const t = setTimeout(() => {
      api<Delivery>("/api/delivery", { method: "POST", json: { origin, ...route, fuel: form.fuel, usd_uah: form.usd_uah, eur_uah: form.eur_uah, rates: drates } })
        .then((d) => { if (!stale) setDelivery(d); }).catch((e) => { if (!stale) setError(e.message); });
    }, 200);
    return () => { stale = true; clearTimeout(t); };
  }, [origin, route, form.fuel, form.usd_uah, form.eur_uah, drates]);

  const deliveryInPriceCur = manual ?? (delivery ? delivery.total[KEY[form.currency]] : 0);

  useEffect(() => {
    let stale = false; // an older, slower answer must not overwrite a newer one
    const t = setTimeout(() => {
      const body = { ...form, delivery: deliveryInPriceCur, eu_origin: origin === "eu" && form.eu_origin,
        cc: form.fuel === "petrol" || form.fuel === "diesel" ? form.cc : null,
        battery_kwh: form.fuel === "electric" ? form.battery_kwh : null, rates };
      api<Result>("/api/customs", { method: "POST", json: body }).then((d) => { if (!stale) { setData(d); setError(null); } }).catch((e) => { if (!stale) setError(e.message); });
    }, 250);
    return () => { stale = true; clearTimeout(t); };
  }, [form, rates, deliveryInPriceCur, origin]);

  const num = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: Number(e.target.value) });
  const cur = SIGN[form.currency];
  const sel = (id: string, label: string, value: string, onChange: (v: string) => void, items: [string, string][]) => (
    <div className="field"><label htmlFor={id}>{label}</label><select id={id} value={value} onChange={(e) => onChange(e.target.value)}>{items.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></div>
  );
  const total = data && delivery ? data.total : null;

  return (
    <>
      <div className="page-head"><p className="eyebrow">Розмитнення і доставка</p><h1>Скільки коштує пригнати авто</h1>
        <p>Орієнтовний розрахунок для легкового авто з Європи чи США: доставка до кордону, мито, акциз, ПДВ і збір до Пенсійного фонду при першій реєстрації. Суми — у доларах, євро й гривнях.</p></div>

      <div className="origin-switch" role="group" aria-label="Звідки їде авто">
        <button type="button" aria-pressed={origin === "us"} onClick={() => { setOrigin("us"); setManual(null); }}>
          <b>З Америки</b><span>аукціони США, морем через порт</span></button>
        <button type="button" aria-pressed={origin === "eu"} onClick={() => { setOrigin("eu"); setManual(null); }}>
          <b>З Європи</b><span>автовозом або своїм ходом</span></button>
      </div>

      <div className="split split-result">
        <form className="stack" onSubmit={(e) => e.preventDefault()}>
          <section className="panel stack">
            <h3>1. Авто</h3>
            <div className="field"><label htmlFor="cu-car">Модифікація з каталогу (необов’язково)</label>
              <CarPicker id="cu-car" value={slug} onChange={setSlug} placeholder="Пошук: марка, модель, двигун" /></div>
            <div className="fields">
              <div className="field"><label htmlFor="cu-price">Ціна авто</label><input id="cu-price" type="number" min={1} step={100} value={form.price} onChange={num("price")} /></div>
              {sel("cu-cur", "Валюта ціни", form.currency, (v) => { setForm({ ...form, currency: v as Currency }); setManual(null); }, CURRENCIES.map(([k, s, l]) => [k, `${l} (${s})`]))}
              <div className="field"><label htmlFor="cu-year">Рік випуску</label><input id="cu-year" type="number" min={MIN_YEAR} max={CURRENT_YEAR} value={form.production_year} onChange={num("production_year")} /></div>
              {sel("cu-fuel", "Двигун", form.fuel, (v) => setForm({ ...form, fuel: v }), [["petrol", "Бензин"], ["diesel", "Дизель"], ["hybrid", "Гібрид"], ["electric", "Електро"], ["hydrogen", "Водень"]])}
              {(form.fuel === "petrol" || form.fuel === "diesel") && <div className="field"><label htmlFor="cu-cc">Об’єм двигуна, см³</label><input id="cu-cc" type="number" min={500} max={9000} step={1} value={form.cc} onChange={num("cc")} /></div>}
              {form.fuel === "electric" && <div className="field"><label htmlFor="cu-kwh">Ємність батареї, кВт·год</label><input id="cu-kwh" type="number" min={1} max={250} step={0.1} value={form.battery_kwh} onChange={num("battery_kwh")} /></div>}
              {sel("cu-body", "Кузов", route.body, (v) => setRoute({ ...route, body: v }), Object.entries(BODY))}
            </div>
          </section>

          <section className="panel stack">
            <h3>2. Доставка {origin === "us" ? "зі США" : "з Європи"}</h3>
            {origin === "us" ? (
              <div className="fields">
                {sel("dl-region", "Де стоїть авто (аукціон)", route.region, (v) => { setRoute({ ...route, region: v }); setManual(null); }, (opts?.us_regions ?? []).map((r) => [r.key, r.label]))}
                {sel("dl-port", "Порт прибуття", route.port, (v) => { setRoute({ ...route, port: v }); setManual(null); }, (opts?.ports ?? []).map((p) => [p.key, p.label]))}
              </div>
            ) : (
              <div className="fields">
                {sel("dl-country", "Країна купівлі", route.country, (v) => { setRoute({ ...route, country: v }); setManual(null); }, (opts?.eu_countries ?? []).map((c) => [c.key, `${c.label} · ≈${nf(c.km)} км до кордону`]))}
                {sel("dl-mode", "Як везти", route.mode, (v) => { setRoute({ ...route, mode: v }); setManual(null); }, [["carrier", "Автовозом"], ["drive", "Своїм ходом (перегін)"]])}
              </div>
            )}
            {delivery && (
              <div className="tbl-wrap"><table>
                <tbody>
                  {delivery.lines.map((l) => <tr key={l.label}><td>{l.label}<div className="small muted">{fxText(l.how, shown)}</div></td><td className="n">{fmt(l, shown)}</td></tr>)}
                  <tr><td><b>Доставка до кордону</b><div className="small muted">орієнтовно {delivery.days}</div></td><td className="n"><b>{fmt(delivery.total, shown)}</b></td></tr>
                </tbody>
              </table></div>
            )}
            <div className="field"><label htmlFor="cu-del">Доставка в митній вартості, {cur}</label>
              <input id="cu-del" type="number" min={0} step={50} value={deliveryInPriceCur} onChange={(e) => setManual(Number(e.target.value))} />
              <span className="small muted">{manual == null ? "Підставлено з розрахунку вище. Впишіть свою суму, якщо маєте рахунок перевізника." : <button type="button" className="btn-ghost btn-sm" onClick={() => setManual(null)}>Повернути розрахунок</button>}</span></div>
            <details>
              <summary>Тарифи доставки (змініть, якщо знаєте точніші)</summary>
              <div className="fields" style={{ marginTop: 10 }}>
                {DELIVERY_FIELDS.map(([k, l]) => (
                  <div className="field" key={k}><label htmlFor={`dr-${k}`}>{l}</label>
                    <input id={`dr-${k}`} type="number" min={0} step="any" value={drates[k]} onChange={(e) => setDrates({ ...drates, [k]: Number(e.target.value) })} /></div>
                ))}
              </div>
              <p className="small muted">Морський фрахт, портові збори й автовоз від порту — типові ціни перевізників для легкового авто в контейнері; для пікапа, мінівена й великого кросовера фрахт більший.</p>
            </details>
          </section>

          <section className="panel stack">
            <h3>3. Розмитнення</h3>
            <div className="fields">
              <div className="field"><label htmlFor="cu-eur">Курс євро, грн</label><input id="cu-eur" type="number" min={1} step={0.1} value={form.eur_uah} onChange={num("eur_uah")} /></div>
              <div className="field"><label htmlFor="cu-usd">Курс долара, грн</label><input id="cu-usd" type="number" min={1} step={0.1} value={form.usd_uah} onChange={num("usd_uah")} /></div>
            </div>
            {origin === "eu" && <label className="check"><input type="checkbox" checked={form.eu_origin} onChange={(e) => setForm({ ...form, eu_origin: e.target.checked })} /> Авто виготовлене в ЄС і є сертифікат EUR.1 (мито 0 %)</label>}
            {origin === "us" && <p className="small muted">Авто зі США сплачує ввізне мито 10 %, навіть якщо зібране в Європі: пільга діє лише з сертифікатом EUR.1 при ввезенні з ЄС.</p>}
            <label className="check"><input type="checkbox" checked={form.include_pension} onChange={(e) => setForm({ ...form, include_pension: e.target.checked })} /> Враховувати збір до Пенсійного фонду</label>
            <details>
              <summary>Ставки (змініть, якщо законодавство оновилося)</summary>
              <div className="fields" style={{ marginTop: 10 }}>
                {RATE_FIELDS.map(([k, l]) => (
                  <div className="field" key={k}><label htmlFor={`cr-${k}`}>{l}</label>
                    <input id={`cr-${k}`} type="number" min={0} step="any" value={rates[k]} onChange={(e) => setRates({ ...rates, [k]: Number(e.target.value) })} /></div>
                ))}
              </div>
              <button type="button" className="btn-ghost btn-sm" onClick={() => setRates(Object.fromEntries(RATE_FIELDS.map(([k, , v]) => [k, v])))}>Повернути типові ставки</button>
            </details>
          </section>
        </form>

        <section className="stack result-col" style={{ minWidth: 0 }}>
          {error && <div className="notice">{error}</div>}
          {data && total && (
            <>
              <div className="stats">
                <div className="stat"><span className="label">Доставка до кордону</span><span className="big-num">{fmt(manual == null && delivery ? delivery.total : convertManual(manual, form), shown)}</span></div>
                <div className="stat"><span className="label">Розмитнення</span><span className="big-num">{fmt(data.customs_total, shown)}</span><span className="small muted">≈ {others(data.customs_total, shown)}</span></div>
                <div className="stat stat-main"><span className="label">Разом: авто, доставка й розмитнення</span><span className="big-num">{fmt(total, shown)}</span><span className="small muted">≈ {others(total, shown)}</span></div>
              </div>
              <div className="tbl-wrap"><table>
                <thead><tr><th>Платіж</th><th>Як рахується</th><th className="n">$</th><th className="n">€</th><th className="n">₴</th></tr></thead>
                <tbody>
                  <tr><td>Митна вартість (ціна + доставка)</td><td className="small muted">за курсом {form.currency === "UAH" ? "—" : `${form.currency === "EUR" ? form.eur_uah : form.usd_uah} грн`}</td><td className="n">{nf(data.customs_value.usd)}</td><td className="n">{nf(data.customs_value.eur)}</td><td className="n">{nf(data.customs_value.uah)}</td></tr>
                  {data.lines.map((l) => (
                    <tr key={l.key}><td>{l.label}</td><td className="small muted">{fxText(l.how, shown)}</td><td className="n">{nf(l.usd)}</td><td className="n">{nf(l.eur)}</td><td className="n">{nf(l.uah)}</td></tr>
                  ))}
                  <tr><td><b>Разом до сплати при розмитненні</b></td><td /><td className="n"><b>{nf(data.customs_total.usd)}</b></td><td className="n"><b>{nf(data.customs_total.eur)}</b></td><td className="n"><b>{nf(data.customs_total.uah)}</b></td></tr>
                  <tr><td><b>Разом з авто й доставкою</b></td><td /><td className="n"><b>{nf(total.usd)}</b></td><td className="n"><b>{nf(total.eur)}</b></td><td className="n"><b>{nf(total.uah)}</b></td></tr>
                </tbody>
              </table></div>
              <PrintButton />
              <div className="notice">Розрахунок орієнтовний. Ставки, пільги для електромобілів, правила походження й тарифи перевізників змінюються: перед купівлею звірте їх з Державною митною службою, митним брокером і перевізником. Не враховано аукціонні збори, послуги брокера, сертифікацію, страхування та реєстрацію в сервісному центрі МВС.</div>
            </>
          )}
        </section>
      </div>
    </>
  );
}

/** The delivery typed by hand (in the price currency) in all three currencies. */
function convertManual(manual: number | null, f: { currency: Currency; usd_uah: number; eur_uah: number }): Money {
  const uah = (manual ?? 0) * (f.currency === "UAH" ? 1 : f.currency === "EUR" ? f.eur_uah : f.usd_uah);
  return { uah: Math.round(uah), usd: Math.round(uah / f.usd_uah), eur: Math.round(uah / f.eur_uah) };
}

export default function CustomsPage() {
  return <Suspense fallback={<p className="loading">Завантаження…</p>}><Customs /></Suspense>;
}
