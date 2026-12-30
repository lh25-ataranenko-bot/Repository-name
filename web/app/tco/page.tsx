"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { CarPicker } from "@/components/CarPicker";
import { PrintButton } from "@/components/PrintButton";
import { Scenarios, type CreditInput } from "@/components/Scenarios";
import { api } from "@/lib/api";
import { COLORS, nf, usd, usdCents, yearsWord, convert, curSign, toUsd } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Env, TcoInputs, TcoNumbers, TcoResponse } from "@/lib/types";

const SEG: [keyof TcoNumbers, string, string][] = [
  ["depreciation", "Знецінення (P − S)", "var(--s1)"], ["F", "Пальне / енергія", "var(--s2)"], ["M", "Планове ТО", "var(--s3)"],
  ["R", "Ремонти", "var(--s4)"], ["I", "Страхування", "var(--s5)"], ["O", "Інші витрати", "var(--s6)"],
  ["C", "Відсотки за кредитом", "var(--bad)"],
];
const FIELDS: [keyof TcoInputs, string, number][] = [
  ["price", "Ціна купівлі, {c}", 100], ["cons", "Витрата на 100 км", 0.1], ["maint", "ТО, {c}/рік", 10],
  ["repair", "Ремонти, {c}/рік", 10], ["ins", "Страхування, {c}/рік", 10], ["dep_pct", "Знецінення, %/рік", 0.5],
];
const DEFAULT_ENV: Env = { petrol: 74.4, diesel: 86.8, kwh: 4.32, h2: 650, rate: 41.6, km: 15000, years: 5, other: 250 };
type Charge = { id: string; label: string; kwh: number; note: string };
type Fuel = { petrol: number; diesel: number; lpg: number | null; date: string | null; source: string; source_name: string | null; source_url: string | null;
  electricity?: { modes: Charge[]; default: string; tariff_until: string; public_date: string; public_note: string } };
const dmy = (d: string) => d.split("-").reverse().join(".");

function Tco() {
  const { compare, setCompare, toggleCompare, years, setYear, ready, currency, showPrices, fx } = useStore();
  const params = useSearchParams();
  const [env, setEnv] = useState<Env>(DEFAULT_ENV);
  // the dollar rate is always the official NBU rate (the same as in the header); it cannot be typed
  useEffect(() => { if (fx.usd_uah) setEnv((e) => (e.rate === fx.usd_uah ? e : { ...e, rate: fx.usd_uah })); }, [fx.usd_uah]);
  // average pump prices (АЗС24), unless the user typed their own
  const [fuel, setFuel] = useState<Fuel | null>(null);
  const [ownFuel, setOwnFuel] = useState({ petrol: false, diesel: false });
  const [charge, setCharge] = useState<string | null>("home"); // null: the user typed their own price
  const modes = fuel?.electricity?.modes ?? [];
  const pickCharge = (m: Charge) => { setCharge(m.id); setEnv((e) => ({ ...e, kwh: m.kwh })); };
  useEffect(() => { api<Fuel>("/api/fuel").then(setFuel).catch(() => null); }, []);
  useEffect(() => {
    if (fuel) setEnv((e) => ({ ...e, petrol: ownFuel.petrol ? e.petrol : fuel.petrol, diesel: ownFuel.diesel ? e.diesel : fuel.diesel }));
  }, [fuel, ownFuel.petrol, ownFuel.diesel]);
  const [ov, setOv] = useState<Record<string, Partial<TcoInputs>>>({});
  const [loanOn, setLoanOn] = useState(false);
  const [loanIn, setLoanIn] = useState<CreditInput>({ down_payment_pct: 30, rate_pct: 18, term_months: 60 });
  const credit = loanOn ? loanIn : null;
  const [data, setData] = useState<TcoResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const add = params.get("add");
    if (ready && add && !compare.includes(add)) setCompare([...compare.slice(0, 4), add]);
    const year = Number(params.get("year"));
    if (add && year > 0) setYear(add, year);
    const price = Number(params.get("price"));
    if (add && price > 0) setOv((o) => ({ ...o, [add]: { ...(o[add] ?? {}), price } }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready]);

  useEffect(() => {
    if (!ready || !compare.length) return setData(null);
    let stale = false; // an older, slower answer must not overwrite a newer one
    const t = setTimeout(() => {
      const overrides = Object.fromEntries(Object.entries(ov).filter(([s]) => compare.includes(s)));
      const chosen = Object.fromEntries(compare.filter((s) => years[s]).map((s) => [s, years[s]]));
      api<TcoResponse>("/api/tco", { method: "POST", json: { slugs: compare, env, overrides, years: chosen, credit } })
        .then((d) => { if (!stale) { setData(d); setError(null); } }).catch((e) => { if (!stale) setError(e.message); });
    }, 200);
    return () => { stale = true; clearTimeout(t); };
  }, [compare, env, ov, ready, years, credit]);

  // "other" is a sum: typed in the chosen currency, kept in dollars
  const envField = (k: Exclude<keyof Env, "kasko" | "rate">, label: string, step: number) => {
    const money = k === "other";
    const shown = money ? Math.round(convert(env[k], currency)) : env[k];
    return (
      <div className="field"><label htmlFor={`e-${k}`}>{label}</label>
        <input id={`e-${k}`} type="number" min={0} step={money && currency === "UAH" ? 100 : step} defaultValue={shown}
          key={money ? `${k}-${currency}` : k === "petrol" || k === "diesel" ? `${k}-${ownFuel[k] ? "own" : env[k]}` : k === "kwh" ? `kwh-${charge ?? "own"}` : k}
          onChange={(e) => {
            const v = parseFloat(e.target.value);
            if (!Number.isFinite(v) || v < 0) return;
            if (k === "petrol" || k === "diesel") setOwnFuel((o) => ({ ...o, [k]: true }));
            if (k === "kwh") setCharge(null);
            setEnv({ ...env, [k]: money ? toUsd(v, currency) : v });
          }} /></div>
    );
  };
  const picker = <div className="row"><label htmlFor="tcoAdd">Додати авто</label><CarPicker id="tcoAdd" exclude={compare} placeholder="Пошук: марка, модель, двигун" onChange={toggleCompare} /></div>;
  const yw = `${env.years} ${yearsWord(env.years)}`;
  const max = Math.max(1, ...(data?.results ?? []).map((r) => (r.result ? SEG.reduce((s, [k]) => s + Math.max(0, r.result![k] as number), 0) : 0)));
  const byName = (slug: string) => data?.results.find((r) => r.slug === slug)?.name;

  return (
    <>
      <div className="page-head art art-tools"><p className="eyebrow">Калькулятор вартості володіння</p><h1>Скільки насправді коштує авто</h1>
        <p>Розрахунок за однакових умов для всіх автомобілів зі списку порівняння. Усі припущення можна змінити.</p></div>
      <div className="formula">TCO = P + F + M + R + I + O{loanOn ? " + К" : ""} − S &nbsp;·&nbsp; F = (D × C / 100) × Q</div>
      <p className="small muted" style={{ marginTop: 6 }}>P — ціна купівлі; F — пальне; D — пробіг за період; C — витрата; Q — ціна пального; M — ТО; R — ремонти; I — страхування; O — інші витрати; S — прогнозована ціна перепродажу.</p>
      <p className="small muted">Враховано вік авто: молоде дешевшає швидше, старе — повільніше; ремонти ростуть з віком, а ТО й ремонти — з пробігом. Вік рахується від року випуску, обраного в припущеннях.</p>
      <div className="panel stack" style={{ marginTop: 18 }}>
        <div className="row" role="group" aria-label="Строк володіння"><span className="label">Строк володіння:</span>
          {[1, 3, 5, 10].map((y) => <button key={y} className="chip" aria-pressed={env.years === y} onClick={() => setEnv({ ...env, years: y })}>{y} {yearsWord(y)}</button>)}</div>
        <div className="fields">
          {envField("km", "Пробіг за рік, км", 1000)}{envField("petrol", "Бензин А-95, грн/л", 0.1)}{envField("diesel", "Дизель, грн/л", 0.1)}
          {envField("kwh", "Електроенергія, грн/кВт·год", 0.01)}{envField("h2", "Водень, грн/кг", 10)}{envField("other", `Інші витрати, ${curSign(currency)}/рік`, 10)}
        </div>
        <p className="small muted">Курс: офіційний НБУ{fx.source === "nbu" && fx.date ? ` на ${fx.date.slice(8, 10)}.${fx.date.slice(5, 7)}` : " (поки недоступний — типовий)"}, оновлюється автоматично: 1 $ = {nf(fx.usd_uah, 2)} ₴ · 1 € = {nf(fx.eur_uah, 2)} ₴</p>
        <p className="small muted">{fuel?.source === "azs24"
          ? <>Пальне: середні ціни по Україні{fuel.date ? ` на ${fuel.date.slice(8, 10)}.${fuel.date.slice(5, 7)}` : ""} (А-95 {nf(fuel.petrol, 2)} ₴, дизель {nf(fuel.diesel, 2)} ₴), оновлюються автоматично. Джерело: <a href={fuel.source_url ?? "https://azs24.com.ua/"} target="_blank" rel="noopener">АЗС24</a>. Можна вписати свою ціну.</>
          : <>Пальне: свіжі середні ціни зараз недоступні — показано останні відомі; можна вписати свою ціну.</>}</p>
        {modes.length > 0 && <>
          <div className="row" role="group" aria-label="Де заряджаєте електромобіль"><span className="label">Де заряджаєте електромобіль:</span>
            {modes.map((m) => <button key={m.id} className="chip" aria-pressed={charge === m.id} title={m.note} onClick={() => pickCharge(m)}>{m.label} · {nf(m.kwh, 2)} ₴</button>)}</div>
          <p className="small muted">Електрика (для електромобілів і гібридів, що заряджаються від розетки): {(modes.find((m) => m.id === charge)?.note) ?? "своя ціна"}. Побутовий тариф {nf(modes.find((m) => m.id === "home")?.kwh ?? 4.32, 2)} ₴ (вночі {nf(modes.find((m) => m.id === "night")?.kwh ?? 2.16, 2)} ₴) встановлений урядом до {dmy(fuel!.electricity!.tariff_until)}. Швидка зарядка — орієнтовно, {fuel!.electricity!.public_note} (дані за {fuel!.electricity!.public_date.slice(5, 7)}.{fuel!.electricity!.public_date.slice(0, 4)}). Можна вписати свою ціну.</p>
        </>}
        <p className="small muted">Інші витрати: паркування, мийка, шини, податки. Водневих заправок в Україні поки немає: ціна водню — європейська (близько €14/кг).</p>
        <div className="row" role="group" aria-label="Страхування"><span className="label">Страхування:</span>
          <button className="chip" aria-pressed={!env.kasko && !loanOn} disabled={loanOn} onClick={() => setEnv({ ...env, kasko: false })}>Лише ОСЦПВ</button>
          <button className="chip" aria-pressed={!!env.kasko || loanOn} onClick={() => setEnv({ ...env, kasko: true })}>ОСЦПВ + КАСКО</button></div>
        <p className="small muted">ОСЦПВ обов’язкова, її ціна залежить від об’єму двигуна. КАСКО — добровільне, ≈ 3 % ціни авто на рік{loanOn ? "; для авто в кредит банк його вимагає, тому воно увімкнене" : ""}.</p>
        <label className="check"><input type="checkbox" checked={loanOn} onChange={(e) => setLoanOn(e.target.checked)} /> Купую в кредит</label>
        {loanOn && (
          <div className="fields">
            <div className="field"><label htmlFor="ln-down">Перший внесок, %</label><input id="ln-down" type="number" min={0} max={95} step={5} value={loanIn.down_payment_pct} onChange={(e) => setLoanIn({ ...loanIn, down_payment_pct: Number(e.target.value) })} /></div>
            <div className="field"><label htmlFor="ln-rate">Ставка, % річних</label><input id="ln-rate" type="number" min={0} max={100} step={0.5} value={loanIn.rate_pct} onChange={(e) => setLoanIn({ ...loanIn, rate_pct: Number(e.target.value) })} /></div>
            <div className="field"><label htmlFor="ln-term">Строк, місяців</label><input id="ln-term" type="number" min={6} max={120} step={6} value={loanIn.term_months} onChange={(e) => setLoanIn({ ...loanIn, term_months: Number(e.target.value) })} /></div>
          </div>
        )}
        {loanOn && <p className="small muted">К — відсотки, сплачені, поки ви володієте авто. Якщо продаєте раніше, ніж закінчився кредит, залишок боргу гаситься з продажу.</p>}
      </div>

      {ready && !compare.length ? (
        <div className="empty" style={{ marginTop: 24 }}><b>Оберіть хоча б один автомобіль</b>{picker}</div>
      ) : (
        <>
          <section className="stack" style={{ marginTop: 26 }}>
            <div className="spread"><h2>Результат</h2><div className="row"><PrintButton />{picker}</div></div>
            {error && <p className="err">{error}</p>}
            {data?.comparison && (
              <div className="notice info">За {yw} і {nf(env.km)} км на рік найдешевше обійдеться <b>{byName(data.comparison.cheapest)}</b>. Це на <b>{usd(data.comparison.difference)}</b> менше, ніж {byName(data.comparison.most_expensive)}.</div>
            )}
            {data && data.results.length === 1 && <div className="notice info">Додайте ще одне авто, щоб побачити фінансову різницю за однакових умов.</div>}
            {data?.results.some((r) => r.estimated?.length) ? <p className="small muted">≈ Для {data.results.filter((r) => r.estimated?.length).map((r) => r.name).join(", ")} ТО й ремонти оцінені за класом авто (ціна й тип пального), бо в каталозі немає даних. Замініть їх своїми витратами в припущеннях.</p> : null}
            {!showPrices && data && (
              <div className="panel stack">
                <h3>Ціна купівлі</h3>
                <p className="small muted" style={{ marginTop: 0 }}>Ринкових цін у каталозі поки немає: введіть, за скільки купуєте кожне авто (ціну з оголошення чи пропозиції дилера). Від неї рахуються знецінення, страхування й ціна перепродажу.</p>
                <div className="fields">{data.results.map((r, i) => {
                  const v = ov[r.slug]?.price;
                  return (
                    <div className="field" key={r.slug}>
                      <label htmlFor={`price-${r.slug}`}><span className="dot" style={{ background: COLORS[i] }} /> {r.name}, {curSign(currency)}</label>
                      <input id={`price-${r.slug}`} type="number" min={0} step={100} inputMode="numeric" placeholder="Наприклад, 20000"
                        value={v != null ? Math.round(convert(v, currency)) : ""}
                        onChange={(e) => {
                          const o = { ...(ov[r.slug] ?? {}) };
                          const n = parseFloat(e.target.value);
                          if (Number.isFinite(n) && n > 0) o.price = toUsd(n, currency); else delete o.price;
                          setOv({ ...ov, [r.slug]: o });
                        }} />
                    </div>
                  );
                })}</div>
              </div>
            )}
            {!showPrices && data?.results.some((r) => !r.result && ov[r.slug]?.price == null) ? (
              <div className="notice">Введіть ціну купівлі для: {data.results.filter((r) => !r.result && ov[r.slug]?.price == null).map((r) => r.name).join(", ")}.</div>
            ) : data?.missing.length ? <div className="notice">Не вистачає даних для розрахунку: {data.missing.map(byName).join(", ")}. Заповніть порожні поля в припущеннях.</div> : null}
            <div className="panel stack">
              <div className="legend">{SEG.map(([k, l, c]) => <span key={k}><span className="dot" style={{ background: c }} />{l}</span>)}</div>
              {data?.results.map((r, i) => (
                <div className="tco-row" key={r.slug}>
                  <span className="row" style={{ gap: 6, minWidth: 0 }}><span className="dot" style={{ background: COLORS[i] }} /><span className="small" style={{ overflowWrap: "anywhere" }}>{r.name}</span></span>
                  <div className="stacked" role="img" aria-label={`Структура витрат ${r.name}`}>
                    {r.result && SEG.map(([k, l, c]) => (r.result![k] as number) > 0 && <i key={k} title={`${l}: ${usd(r.result![k] as number)}`} style={{ width: `${((r.result![k] as number) / max) * 100}%`, background: c }} />)}
                  </div>
                  <b className="num" style={{ textAlign: "right" }}>{r.result ? usd(r.result.total) : "—"}</b>
                </div>
              ))}
            </div>
            {data && (
              <div className="tbl-wrap"><table>
                <thead><tr><th>За {yw}</th>{data.results.map((r) => <th className="n" key={r.slug}>{r.name}</th>)}</tr></thead>
                <tbody>
                  {([["P — ціна купівлі", "P"], ["F — пальне / енергія", "F"], ["M — планове ТО", "M"], ["R — ремонти", "R"], ["I — страхування", "I"], ["O — інші витрати", "O"]] as [string, keyof TcoNumbers][]).map(([l, k]) => (
                    <tr key={k}><th scope="row">{l}</th>{data.results.map((r) => <td className="n" key={r.slug}>{r.result ? usd(r.result[k] as number) : "—"}</td>)}</tr>
                  ))}
                  {loanOn && <tr><th scope="row">К — відсотки за кредитом</th>{data.results.map((r) => <td className="n" key={r.slug}>{r.result ? usd(r.result.C) : "—"}</td>)}</tr>}
                  {loanOn && <tr><th scope="row" className="small">Щомісячний платіж за кредитом</th>{data.results.map((r) => <td className="n small" key={r.slug}>{r.result?.credit ? usd(r.result.credit.monthly_payment) : "—"}</td>)}</tr>}
                  <tr><th scope="row">S — ціна перепродажу</th>{data.results.map((r) => <td className="n" key={r.slug}>{r.result ? "−" + usd(r.result.S) : "—"}</td>)}</tr>
                  <tr><th scope="row"><b>TCO, разом</b></th>{data.results.map((r) => <td className="n" key={r.slug}><b>{r.result ? usd(r.result.total) : "—"}</b></td>)}</tr>
                  <tr><th scope="row">На місяць</th>{data.results.map((r) => <td className="n" key={r.slug}>{r.result ? usd(r.result.per_month) : "—"}</td>)}</tr>
                  <tr><th scope="row">На 1 км</th>{data.results.map((r) => <td className="n" key={r.slug}>{r.result ? <>{usdCents(r.result.per_km, currency)}{currency !== "UAH" && <span className="muted small"> ({nf(r.result.per_km * env.rate, 1)} грн)</span>}</> : "—"}</td>)}</tr>
                </tbody>
              </table></div>
            )}
          </section>
          {data && (
            <section className="stack" style={{ marginTop: 26 }}>
              <div className="spread"><h3>Припущення для кожного авто</h3><button className="btn-ghost" onClick={() => setOv({})}>Повернути типові значення</button></div>
              <div className="tbl-wrap"><table>
                <thead><tr><th>Параметр</th>{data.results.map((r, i) => <th key={r.slug}><span className="row" style={{ gap: 6 }}><span className="dot" style={{ background: COLORS[i] }} />{r.name}</span></th>)}</tr></thead>
                <tbody>
                  <tr><th scope="row" className="small">Рік випуску авто</th>{data.results.map((r) => (
                    <td key={r.slug}>
                      <select aria-label={`Рік випуску — ${r.name}`} value={r.year ?? ""} onChange={(e) => {
                        setYear(r.slug, e.target.value ? Number(e.target.value) : null);
                        // a new year means a new default price: drop a hand-typed one
                        if (showPrices) setOv((o) => { const x = { ...(o[r.slug] ?? {}) }; delete x.price; delete x.ins; return { ...o, [r.slug]: x }; });
                      }}>
                        <option value="">Як у каталозі ({r.year_ref})</option>
                        {r.years.map((y) => <option key={y} value={y}>{y}</option>)}
                      </select>
                      {r.age != null && <span className="small muted">вік при купівлі: {r.age} р.</span>}
                    </td>
                  ))}</tr>
                  {FIELDS.map(([k, label, step]) => {
                  // money fields are typed in the chosen currency and sent to the API in US dollars
                  const isMoney = label.includes("{c}");
                  const l = label.replace("{c}", curSign(currency));
                  const shown = (v: number | null | undefined) => (v == null ? v : isMoney ? Math.round(convert(v, currency)) : v);
                  return (
                  <tr key={k}><th scope="row" className="small">{l}</th>{data.results.map((r) => {
                    const val = shown(ov[r.slug]?.[k] ?? r.defaults[k]);
                    return (
                      <td key={r.slug} style={{ minWidth: 130 }}>
                        <input type="number" step={step} min={0} value={val ?? ""} placeholder="Немає даних" aria-label={`${l} — ${r.name}`}
                          onChange={(e) => {
                            const o = { ...(ov[r.slug] ?? {}) };
                            if (e.target.value === "") delete o[k];
                            else o[k] = isMoney ? toUsd(parseFloat(e.target.value), currency) : parseFloat(e.target.value);
                            setOv({ ...ov, [r.slug]: o });
                          }} />
                        {k === "cons" && <span className="small muted">{r.unit}{!r.consumption_real && ov[r.slug]?.cons == null ? " · паспортна" : ""}</span>}
                      </td>
                    );
                  })}</tr>
                  );
                })}</tbody>
              </table></div>
              <Scenarios cars={data.results.map((r) => ({ slug: r.slug, name: r.name }))} env={env} years={years} overrides={ov} credit={credit} />
              <p className="small muted">{showPrices ? "Рік випуску змінює ціну купівлі, страхування й ціну перепродажу. " : "Ціну купівлі вводите ви; від неї рахуються страхування й ціна перепродажу. "}Типові значення взято з каталогу; ремонти — середня оцінка для авто цієї модифікації близько 5 років, у розрахунку вона змінюється з віком і пробігом. Значення, які ви ввели самі, беруться як є.</p>
            </section>
          )}
        </>
      )}
    </>
  );
}

export default function TcoPage() {
  return <Suspense fallback={<p className="loading">Завантаження…</p>}><Tco /></Suspense>;
}
