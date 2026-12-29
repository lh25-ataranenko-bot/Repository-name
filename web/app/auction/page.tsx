"use client";

import { useEffect, useState } from "react";
import { Eyebrow } from "@/components/Eyebrow";
import { CarPicker } from "@/components/CarPicker";
import { VinLookup } from "@/components/VinLookup";
import { api } from "@/lib/api";
import { CURRENCIES, fxRates, span, usd } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { AuctionResult, Car, Landed, VinCandidate } from "@/lib/types";

type Options = { damage: { key: string; label: string }[]; states: string[]; ports: { key: string; label: string }[] };
const num = (s: string) => (s.trim() === "" ? null : Math.max(0, Number(s) || 0));

export default function AuctionPage() {
  const { currency, showPrices } = useStore();
  const [opts, setOpts] = useState<Options | null>(null);
  const [auction, setAuction] = useState<"copart" | "iaai">("copart");
  const [lot, setLot] = useState("");
  const [vinRaw, setVinRaw] = useState("");
  const [vin, setVin] = useState<string | null>(null);
  const [car, setCar] = useState<VinCandidate | null>(null);
  const [year, setYear] = useState<number | null>(null);
  const [state, setState] = useState("NJ");
  const [port, setPort] = useState("klaipeda");
  const [damage, setDamage] = useState("front");
  const [runDrive, setRunDrive] = useState(true);
  const [cleanTitle, setCleanTitle] = useState(false);
  const [odo, setOdo] = useState("");
  const [retail, setRetail] = useState("");
  const [bid, setBid] = useState("");
  const [market, setMarket] = useState("");
  const [ex, setEx] = useState({ broker: "400", certification: "250", registration: "150", margin_pct: "10" });
  const [res, setRes] = useState<AuctionResult | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => { api<Options>("/api/auction/options").then(setOpts).catch(() => setOpts(null)); }, []);

  useEffect(() => {
    if (!car) return setRes(null);
    const fx = fxRates();
    const body = {
      slug: car.slug, year: year ?? undefined, auction, lot: lot.trim() || undefined, vin: vin ?? undefined, state, port, damage,
      run_drive: runDrive, clean_title: cleanTitle, odometer_mi: num(odo) ?? undefined, retail_value: num(retail) || undefined,
      bid: num(bid) ?? undefined, market_price: num(market) || undefined, broker: num(ex.broker) ?? 0, certification: num(ex.certification) ?? 0,
      registration: num(ex.registration) ?? 0, margin_pct: Math.min(60, num(ex.margin_pct) ?? 0), usd_uah: fx.usd_uah, eur_uah: fx.eur_uah,
    };
    let stale = false;
    const t = setTimeout(() => {
      api<AuctionResult>("/api/auction", { method: "POST", json: body })
        .then((r) => { if (!stale) { setRes(r); setErr(null); } })
        .catch((e) => { if (!stale) setErr(e.message); });
    }, 250);
    return () => { stale = true; clearTimeout(t); };
  }, [car, year, auction, lot, vin, state, port, damage, runDrive, cleanTitle, odo, retail, bid, market, ex, currency]);

  const pickFromVin = (c: VinCandidate, y: number | null, v: string) => { setCar(c); setVin(v); setYear(y ?? c.year_ref); };
  const pickFromCatalog = (slug: string) => api<Car>(`/api/cars/${slug}`).then((c) => { setCar(c as unknown as VinCandidate); setVin(null); setYear(c.year_ref); });
  const others = (v: number) => CURRENCIES.filter(([c]) => c !== currency).map(([c]) => usd(v, c)).join(" · ");
  const sc: Landed | null = res ? res.current ?? res.example : null;

  return (
    <>
      <div className="page-head art art-tools">
        <Eyebrow label="Аукціони США" stats={[["Copart", ""], ["IAAI", " "]]} />
        <h1>Скільки ставити на аукціоні і скільки авто коштуватиме в Україні</h1>
        <p>Введіть VIN і дані з картки лоту: порахуємо очікувану ціну виграшу, рекомендовану максимальну ставку, доставку, розмитнення і повну вартість авто в Україні без ремонту.</p>
      </div>
      <div className="split" style={{ gridTemplateColumns: "minmax(0,.95fr) minmax(0,1.05fr)" }}>
        <div className="panel stack">
          <div className="origin-switch" role="group" aria-label="Аукціон">
            {(["copart", "iaai"] as const).map((a) => (
              <button key={a} type="button" aria-pressed={auction === a} onClick={() => setAuction(a)}>
                <b>{a === "copart" ? "Copart" : "IAAI"}</b><span className="small muted">{a === "copart" ? "copart.com" : "iaai.com"}</span></button>
            ))}
          </div>
          <h3>1. Авто</h3>
          <VinLookup id="auVin" label="VIN з картки лоту" value={vinRaw} onValue={setVinRaw} autoPick actionLabel="Рахувати"
            onPick={(c, r) => pickFromVin(c, r.decoded?.year ?? null, r.vin)} />
          <div className="fields">
            <div className="field"><label htmlFor="auLot">Номер лоту (необов’язково)</label>
              <input id="auLot" inputMode="numeric" maxLength={20} value={lot} onChange={(e) => setLot(e.target.value.replace(/[^0-9A-Za-z-]/g, ""))} placeholder="напр. 45123456" /></div>
            <div className="field"><label htmlFor="auPick">або оберіть з каталогу</label>
              <CarPicker id="auPick" value={car?.slug} onChange={pickFromCatalog} placeholder="Марка, модель, двигун" /></div>
          </div>
          <p className="small muted">Аукціони не віддають дані лотів стороннім сайтам, тож за номером лоту ми даємо пряме посилання, а пошкодження, штат і ставку перепишіть з картки лоту.</p>
          {car && (
            <div className="notice info"><b>{car.brand} {car.model} {car.generation}</b> · {car.name} · {span(car.year_from, car.year_to)}</div>
          )}
          <h3 className="cu-sec">2. Дані лоту</h3>
          <div className="fields">
            <div className="field"><label htmlFor="auYear">Рік випуску</label>
              <input id="auYear" type="number" min={1990} max={2100} value={year ?? ""} onChange={(e) => setYear(e.target.value ? Number(e.target.value) : null)} /></div>
            <div className="field"><label htmlFor="auState">Штат майданчика</label>
              <select id="auState" value={state} onChange={(e) => setState(e.target.value)}>{(opts?.states ?? ["NJ"]).map((s) => <option key={s}>{s}</option>)}</select></div>
            <div className="field"><label htmlFor="auDmg">Основне пошкодження</label>
              <select id="auDmg" value={damage} onChange={(e) => setDamage(e.target.value)}>{(opts?.damage ?? []).map((d) => <option key={d.key} value={d.key}>{d.label}</option>)}</select></div>
            <div className="field"><label htmlFor="auOdo">Пробіг, миль</label>
              <input id="auOdo" type="number" min={0} value={odo} onChange={(e) => setOdo(e.target.value)} placeholder="з картки лоту" /></div>
            <div className="field"><label htmlFor="auRetail">Est. Retail Value / ACV, $</label>
              <input id="auRetail" type="number" min={0} value={retail} onChange={(e) => setRetail(e.target.value)} placeholder="якщо вказано" /></div>
            <div className="field"><label htmlFor="auBid">Поточна ставка, $</label>
              <input id="auBid" type="number" min={0} step={25} value={bid} onChange={(e) => setBid(e.target.value)} placeholder="необов’язково" /></div>
            <div className="field"><label htmlFor="auMarket">Ринкова ціна в Україні, $</label>
              <input id="auMarket" type="number" min={0} step={100} value={market} onChange={(e) => setMarket(e.target.value)}
                placeholder={showPrices ? "оцінимо самі" : "такого ж авто з оголошень"} aria-describedby="auMarketHint" />
              <span id="auMarketHint" className="small muted">{showPrices ? "Необов’язково: замінить нашу оцінку." : "Потрібна для рекомендованої ставки: ціна такого ж авто в доброму стані."}</span></div>
            <div className="field"><label htmlFor="auPort">Порт прибуття</label>
              <select id="auPort" value={port} onChange={(e) => setPort(e.target.value)}>{(opts?.ports ?? []).map((p) => <option key={p.key} value={p.key}>{p.label}</option>)}</select></div>
          </div>
          <label className="check"><input type="checkbox" checked={runDrive} onChange={(e) => setRunDrive(e.target.checked)} /> Заводиться і їде (Run and Drive)</label>
          <label className="check"><input type="checkbox" checked={cleanTitle} onChange={(e) => setCleanTitle(e.target.checked)} /> Чистий титул (Clean title), не Salvage</label>
          <details><summary>Брокер, оформлення в Україні і запас</summary><div className="fields" style={{ marginTop: 10 }}>
            {([["broker", "Послуги брокера, $"], ["certification", "Сертифікація, $"], ["registration", "Реєстрація і номери, $"], ["margin_pct", "Запас від ринкової ціни, %"]] as const).map(([k, l]) => (
              <div className="field" key={k}><label htmlFor={"au-" + k}>{l}</label>
                <input id={"au-" + k} type="number" min={0} value={ex[k]} onChange={(e) => setEx({ ...ex, [k]: e.target.value })} /></div>
            ))}
          </div></details>
        </div>
        <section className="stack result-col" style={{ minWidth: 0 }} aria-live="polite">
          {!car && <div className="empty"><b>Визначте авто за VIN або оберіть його з каталогу</b><span>Після цього з’явиться розрахунок.</span></div>}
          {err && <p className="err">{err}</p>}
          {car && res && (
            <>
              <div className="stats">
                {res.winning && <div className="stat"><span className="label">Очікувана ціна виграшу</span>
                  <span className="big-num">{usd(res.winning.low)} – {usd(res.winning.high)}</span>
                  <span className="small muted">{res.winning.damage}; ціна в США без пошкоджень ≈ {usd(res.winning.us_value)}</span></div>}
                {res.recommended && <div className="stat"><span className="label">Рекомендована макс. ставка</span>
                  <span className="big-num">{res.recommended.bid > 0 ? usd(res.recommended.bid) : "—"}</span>
                  <span className="small muted">без ремонту, із запасом {ex.margin_pct || 0} % від ринку</span></div>}
                {res.market && <div className="stat"><span className="label">Ринкова ціна в Україні</span>
                  <span className="big-num">{usd(res.market.value)}</span>
                  <span className="small muted">у доброму стані, без ремонту · {usd(res.market.low)} – {usd(res.market.high)}</span></div>}
                {sc && <div className="stat"><span className="label">Разом в Україні{res.current ? " за вашою ставкою" : " за рекомендованою ставкою"}</span>
                  <span className="big-num">{usd(sc.total)}</span>
                  <span className="small muted">з доставкою й розмитненням, без ремонту · {others(sc.total)}</span></div>}
              </div>
              {res.winning && <p className="small muted">Якщо виграти за {usd(res.winning.low)} — авто в Україні обійдеться ≈ {usd(res.winning.total_low)}, за {usd(res.winning.high)} — ≈ {usd(res.winning.total_high)} (без ремонту).</p>}
              {res.verdict && <div className={res.verdict.tone === "bad" ? "notice" : "notice info"}>{res.verdict.kind === "over"
                ? `Поточна ставка вища за рекомендовану: без ремонту авто обійдеться приблизно в ${usd(res.verdict.amount)}.`
                : `Є запас: можна піднімати ставку ще приблизно на ${usd(res.verdict.amount)}.`}</div>}
              {res.warnings.map((w) => <div className="notice" key={w}>{w}</div>)}
              {sc && (
                <div className="tbl-wrap"><table>
                  <thead><tr><th>Витрата</th><th>Деталі</th><th className="n">{CURRENCIES.find(([c]) => c === currency)?.[1]}</th></tr></thead>
                  <tbody>
                    <tr><td>Ставка на аукціоні</td><td className="small muted">{res.current ? "ваша ставка" : "рекомендована"}</td><td className="n">{usd(sc.bid)}</td></tr>
                    {sc.fee_lines.map((l) => <tr key={l.label}><td>{l.label}</td><td className="small muted">{res.auction}</td><td className="n">{usd(l.usd)}</td></tr>)}
                    {sc.delivery_lines.map((l) => <tr key={l.label}><td>{l.label}</td><td className="small muted">{l.how}</td><td className="n">{usd(l.usd)}</td></tr>)}
                    {sc.customs_lines.map((l) => <tr key={l.key}><td>{l.label}</td><td className="small muted">{l.how}</td><td className="n">{usd(l.usd)}</td></tr>)}
                    <tr><td>Брокер, сертифікація, реєстрація</td><td className="small muted">можна змінити зліва</td><td className="n">{usd(sc.other)}</td></tr>
                    <tr><td><b>Разом в Україні без ремонту</b></td><td className="small muted">доставка {sc.delivery_days}</td><td className="n"><b>{usd(sc.total)}</b></td></tr>
                  </tbody></table></div>
              )}
              {res.links.length > 0 && <div className="lot-links">{res.links.map((l) => <a key={l.url} href={l.url} target="_blank" rel="noopener noreferrer">{l.label} ↗</a>)}</div>}
              {res.notes.map((n) => <p className="small muted" key={n}>{n}</p>)}
              <div className="notice">{res.disclaimer}</div>
            </>
          )}
        </section>
      </div>
    </>
  );
}
