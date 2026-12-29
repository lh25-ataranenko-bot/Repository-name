"use client";

import Link from "next/link";
import { Arrow } from "./Arrow";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { BODY, DRIVE, FUEL, span, usd } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { VinCandidate, VinDescriptor, VinResult } from "@/lib/types";
import { copyText, readVins, writeVins, type SavedVin } from "@/lib/vins";

const SOURCE: Record<string, string> = { nhtsa: "дані NHTSA (США)", vin_tables: "розшифровано з VIN за таблицями виробника", vin: "розшифровано з VIN" };
const VIN_RE = /^[A-HJ-NPR-Z0-9]{17}$/;
export const looksLikeVin = (s: string) => VIN_RE.test(s.replace(/[\s-]/g, "").toUpperCase());

/** Type a VIN: the car is decoded and matched to catalogue modifications; pick one (or take the sure match at once). */
export function VinLookup({ id, label = "VIN", onPick, autoPick = false, value, onValue, exclude = [], actionLabel = "Обрати",
  onResult, initial, full = false }: {
  id: string; label?: string; onPick: (c: VinCandidate, r: VinResult) => void; autoPick?: boolean;
  value?: string; onValue?: (v: string) => void; exclude?: string[]; actionLabel?: string;
  /** every answer (the full report page builds on it); initial: a VIN to look up at once; full: this is the report page */
  onResult?: (r: VinResult | null) => void; initial?: string; full?: boolean;
}) {
  useStore(); // prices follow the chosen currency
  const [own, setOwn] = useState("");
  const raw = value ?? own;
  const setRaw = onValue ?? setOwn;
  const [res, setRes] = useState<VinResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [picked, setPicked] = useState<VinCandidate | null>(null); // the sure match, already taken
  const [saved, setSaved] = useState<SavedVin[]>([]);
  useEffect(() => setSaved(readVins()), []);
  const keep = (list: SavedVin[]) => { setSaved(list); writeVins(list); };
  const [copied, setCopied] = useState<string | null>(null);
  const copyVin = async () => {
    const ok = await copyText(raw.replace(/[\s-]/g, "").toUpperCase());
    setCopied(ok ? "VIN скопійовано" : "Не вдалося скопіювати");
    setTimeout(() => setCopied(null), 1800);
  };
  const clear = () => { setRaw(""); setRes(null); setErr(null); setPicked(null); onResult?.(null); };

  const look = async (extra: Record<string, string> = {}, given?: string) => {
    const v = (given ?? raw).replace(/[\s-]/g, "").toUpperCase();
    if (!v) return;
    setBusy(true); setErr(null);
    try {
      const qs = new URLSearchParams(extra).toString();
      const r = await api<VinResult>(`/api/vin/${encodeURIComponent(v)}${qs ? "?" + qs : ""}`);
      setRes(r);
      onResult?.(r);
      const best = r.best && r.candidates.find((c) => c.slug === r.best);
      setPicked(null);
      if (autoPick && best && !exclude.includes(best.slug)) { onPick(best, r); setPicked(best); setRes({ ...r, candidates: [] }); }
    } catch (e) {
      setErr((e as Error).message);
      onResult?.(null);
    } finally {
      setBusy(false);
    }
  };
  const d = res?.decoded;
  const shownVin = res?.vin ?? "";
  const isSaved = !!shownVin && saved.some((x) => x.vin === shownVin);
  const toggleSave = () => {
    if (!res?.valid) return;
    if (isSaved) return keep(saved.filter((x) => x.vin !== shownVin));
    const title = d ? `${d.brand}${d.model ? ` ${d.model}` : ""}${d.year ? `, ${d.year}` : ""}` : res.brands.join(" / ") || "Авто";
    keep([{ vin: shownVin, title, at: new Date().toISOString() }, ...saved.filter((x) => x.vin !== shownVin)].slice(0, 12));
  };
  // a VIN handed in (from the address) is looked up once, as soon as it is in the field
  const ran = useRef<string | null>(null);
  useEffect(() => {
    if (initial && ran.current !== initial && raw.replace(/[\s-]/g, "").toUpperCase() === initial.toUpperCase()) { ran.current = initial; look(); }
  });

  return (
    <div className="stack vin-box">
      <form className="row" style={{ alignItems: "end" }} onSubmit={(e) => { e.preventDefault(); look(); }}>
        <div className="field" style={{ flex: "1 1 240px" }}>
          <label htmlFor={id}>{label}</label>
          <div className={`vin-input${looksLikeVin(raw) ? " has-copy" : ""}`}>
            <input id={id} value={raw} maxLength={20} autoComplete="off" spellCheck={false} placeholder="17 символів, напр. WVWZZZ1KZ6W000001"
              style={{ fontFamily: "var(--f-mono)", textTransform: "uppercase" }} onChange={(e) => setRaw(e.target.value)} />
            {looksLikeVin(raw) && (
              <button type="button" className="vin-copy" onClick={copyVin} aria-label="Скопіювати VIN" title="Скопіювати VIN">
                <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3" /></svg>
              </button>
            )}
            {raw && <button type="button" className="vin-clear" onClick={clear} aria-label="Стерти VIN" title="Стерти VIN">×</button>}
            {copied && <span className="vin-copied" role="status">{copied}</span>}
          </div>
        </div>
        <button type="submit" className="btn-primary" disabled={busy || !raw.trim()}>{busy ? "Визначаю…" : "Визначити авто"}</button>
        {res?.valid && (
          <button type="button" className={`btn-save${isSaved ? " on" : ""}`} onClick={toggleSave} aria-pressed={isSaved}
            title={isSaved ? "Прибрати зі збережених" : "Зберегти цей VIN, щоб не вводити знову"}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1z" /></svg>
            <span>{isSaved ? "Збережено" : "Зберегти"}</span></button>
        )}

      </form>
      {saved.length > 0 && (
        <div className="vin-saved" aria-label="Збережені VIN">
          <span className="small muted">Збережені:</span>
          {saved.map((x) => (
            <span className="vin-chip" key={x.vin}>
              <button type="button" onClick={() => { setRaw(x.vin); look({}, x.vin); }} title={`Визначити ${x.vin}`}>
                <b>{x.title}</b> <span className="mono">{x.vin}</span></button>
              <button type="button" className="x" onClick={() => keep(saved.filter((y) => y.vin !== x.vin))} aria-label={`Прибрати ${x.vin} зі збережених`}>×</button>
            </span>
          ))}
        </div>
      )}
      {err && <p className="err">{err}</p>}
      {res && !res.valid && <div className="notice">{res.errors.join(" ")}</div>}
      {((res && !res.valid) || err) && <VinHelp raw={raw} onFix={(v) => { setRaw(v); look({}, v); }} />}
      {res?.valid && (
        <div className="stack" style={{ gap: 8 }} aria-live="polite">
          <p className="small">
            {d ? <><b>{d.brand}{d.model ? ` ${d.model}` : ""}</b>{d.year ? `, ${d.year} модельний рік` : ""}{d.generation ? ` · ${d.generation}` : ""}</>
              : <b>{res.brands.join(" / ") || "Виробник невідомий"}</b>}
            {res.country ? ` · зібрано: ${res.country}` : ""}
            {res.online?.trim ? ` · ${res.online.trim}` : ""}
            {d?.displacement ? ` · ${(d.displacement / 1000).toFixed(1)} л` : ""}{d?.hp ? ` · ${d.hp} к.с.` : ""}
            {d?.fuel ? ` · ${FUEL[d.fuel] ?? d.fuel}` : ""}{d?.body ? ` · ${BODY[d.body] ?? d.body}` : ""}{d?.drive ? ` · ${DRIVE[d.drive]} привід` : ""}
            <span className="muted"> · {SOURCE[res.source] ?? "розшифровано з VIN"}</span>
          </p>
          {!full && <VinDetails res={res} />}
          {!full && <div className="vin-cta"><Link className="more-link" href={`/vin?v=${res.vin}`}>Повний звіт за цим VIN <Arrow /></Link>
            <span className="small muted">комплектація, відкличні кампанії, скарги, краш-тести</span></div>}
          {res.notes.length > 0 && <p className="small muted">{res.notes.join(" ")}</p>}
          {res.choose_brand.length > 0 && (
            <div className="field"><label htmlFor={id + "-b"}>Цей код використовують кілька марок — оберіть</label>
              <select id={id + "-b"} defaultValue="" onChange={(e) => e.target.value && look({ brand: e.target.value })}>
                <option value="">Марка…</option>{res.choose_brand.map((b) => <option key={b}>{b}</option>)}</select></div>
          )}
          {(res.model_options?.length ?? 0) > 1 && (
            <div className="stack" style={{ gap: 6 }}>
              <p className="small">За кодом у VIN це одна з моделей — уточніть:</p>
              <div className="row" style={{ gap: 6 }}>
                {res.model_options!.map((m) => (
                  <button key={m} type="button" className="btn-sm" onClick={() => look({ model: m, ...(d?.brand ? { brand: d.brand } : {}) })}>{d?.brand} {m}</button>
                ))}
              </div>
            </div>
          )}
          {res.choose_model.length > 0 && !(res.model_options?.length) && (
            <div className="field"><label htmlFor={id + "-m"}>VIN не каже модель — оберіть {d?.brand}{d?.year ? ` ${d.year} року` : ""}</label>
              <select id={id + "-m"} defaultValue="" onChange={(e) => e.target.value && look({ model: e.target.value, ...(d?.brand ? { brand: d.brand } : {}) })}>
                <option value="">Модель…</option>{res.choose_model.map((m) => <option key={m}>{m}</option>)}</select></div>
          )}
          {picked && <p className="notice ok small">✓ Точний збіг за VIN: <b>{picked.brand} {picked.model} {picked.generation} · {picked.name}</b> — уже {actionLabel.replace(/^\+\s*/, "").toLowerCase().startsWith("до порівняння") ? "в порівнянні" : "обрано"}.</p>}
          {d && !picked && !res.choose_model.length && !res.candidates.length && <p className="small muted">У каталозі немає модифікацій, що підходять під цей VIN.</p>}
          {res.candidates.length > 0 && (
            <>
              {res.best
                ? <p className="small"><b>Ваша версія за VIN</b> <span className="muted">· дані NHTSA про комплектацію, привід і двигун збіглися з однією модифікацією каталогу</span></p>
                : <div className="notice info small">Один VIN — це одне конкретне авто. Але {res.north_american ? "у цьому VIN" : "у європейських VIN"} виробник
                  не завжди записує двигун і комплектацію{res.north_american ? "" : " (на їхньому місці часто стоїть «ZZZ»)"}, тож
                  з самого номера не видно, яка саме це версія. Звірте об’єм і потужність двигуна з техпаспортом і оберіть свою.</div>}
              <ul className="vin-list">
                {(res.best ? res.candidates.filter((c) => c.slug === res.best) : res.candidates).map((c) => (
                  <li key={c.slug}>
                    <span><Link href={`/cars/${c.slug}`}><b>{c.brand} {c.model} {c.generation}</b> · {c.name}</Link>
                      <span className="small muted"> · {span(c.year_from, c.year_to)}{c.price != null ? ` · ${usd(c.price)}` : ""}{c.slug === res.best ? " · збіг за VIN" : ""}</span></span>
                    <button type="button" className="btn-sm" disabled={exclude.includes(c.slug)} onClick={() => onPick(c, res)}>
                      {exclude.includes(c.slug) ? "Уже обрано" : actionLabel}</button>
                  </li>
                ))}
              </ul>
              {res.best && res.candidates.length > 1 && (
                <details className="vin-others">
                  <summary className="small">Інші версії {d?.brand} {d?.model} ({res.candidates.length - 1})</summary>
                  <ul className="vin-list">
                    {res.candidates.filter((c) => c.slug !== res.best).map((c) => (
                      <li key={c.slug}>
                        <span><Link href={`/cars/${c.slug}`}><b>{c.brand} {c.model} {c.generation}</b> · {c.name}</Link>
                          <span className="small muted"> · {span(c.year_from, c.year_to)}</span></span>
                        <button type="button" className="btn-sm" disabled={exclude.includes(c.slug)} onClick={() => onPick(c, res)}>
                          {exclude.includes(c.slug) ? "Уже обрано" : actionLabel}</button>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}

const engineText = (e: { cc?: number; hp?: number; fuel?: string }) =>
  [e.cc ? `${(e.cc / 1000).toFixed(1)} л` : "", e.hp ? `${e.hp} к.с.` : "", e.fuel ? FUEL[e.fuel] ?? e.fuel : ""].filter(Boolean).join(", ");

/** Position by position: what the VIN itself says (maker, year, the descriptor tables). */
function VinDetails({ res }: { res: VinResult }) {
  const x: VinDescriptor | null | undefined = res.descriptor;
  const v = res.vin;
  return (
    <details className="vin-details">
      <summary className="vin-sum">Що каже VIN, символ за символом</summary>
      <table className="small">
        <tbody>
          <tr><td className="mono">1–3 · {v.slice(0, 3)}</td><td>Виробник: {res.brands.join(" / ") || "невідомий"}{res.country ? `, ${res.country}` : ""}</td></tr>
          {x?.lines.map((l, i) => (
            <tr key={i}><td className="mono">{l.pos} · {l.code}</td><td>{l.what}: <span className="muted" lang="en">{l.text}</span></td></tr>
          ))}
          {x && x.models.length > 0 && (
            <tr><td className="mono">модель</td><td>{x.models.map((m) => `${m.brand} ${m.model}${m.generation ? ` (${m.generation})` : ""}${m.years ? `, ${m.years[0]}–${m.years[1] ?? "н.ч."}` : ""}`).join("; ")}</td></tr>
          )}
          {x?.engine && <tr><td className="mono">двигун</td><td>{engineText(x.engine)}</td></tr>}
          {x && x.engines.length > 1 && <tr><td className="mono">двигун</td><td>один із: {x.engines.slice(0, 4).map(engineText).join("; ")}</td></tr>}
          <tr><td className="mono">9 · {v[8]}</td><td>Контрольний символ: {res.check_digit_ok ? "збігається" : res.north_american ? "не збігається" : "не перевіряється (не США)"}</td></tr>
          <tr><td className="mono">10 · {v[9]}</td><td>{res.model_year ? `Модельний рік ${res.model_year}` : "Рік у цьому VIN не закодовано"}</td></tr>
          <tr><td className="mono">11–17</td><td>Завод і серійний номер: {v.slice(10)}</td></tr>
        </tbody>
      </table>
      {!x?.lines.length && !x?.models.length && <p className="small muted">Для цього виробника таблиць кодів моделі в нас немає: модель оберіть зі списку.</p>}
    </details>
  );
}

/** When a VIN is not recognised: where to find it on the car and in the papers, and the usual typing slips. */
function VinHelp({ raw, onFix }: { raw: string; onFix: (v: string) => void }) {
  const v = raw.replace(/[\s-]/g, "").toUpperCase();
  // I, O and Q never appear in a VIN: they are almost always 1, 0 and 0 typed as letters
  const fixed = v.replace(/O|Q/g, "0").replace(/I/g, "1");
  const odd = [...new Set(v.match(/[^A-HJ-NPR-Z0-9]/g) ?? [])];
  return (
    <div className="vin-help" role="note">
      <b>Як знайти й перевірити VIN</b>
      <ul>
        <li>Символів має бути рівно 17, зараз: <b className={v.length === 17 ? "" : "bad"}>{v.length}</b>.</li>
        {odd.length > 0 && <li>У VIN не буває літер I, O, Q та інших знаків — схоже на {odd.map((c) => `«${c}»`).join(", ")}.
          {fixed !== v && fixed.length === 17 && <> <button type="button" className="btn-sm" onClick={() => onFix(fixed)}>Виправити на {fixed}</button></>}</li>}
        <li><b>У документах:</b> свідоцтво про реєстрацію (техпаспорт), рядок «E» або «VIN»; поліс ОСЦПВ; договір купівлі.</li>
        <li><b>На авто:</b> під лобовим склом зліва (видно ззовні), на стійці водійських дверей, на кузові під капотом.</li>
        <li>VIN в оголошенні має збігатися з VIN на авто і в документах — якщо ні, це привід насторожитися.</li>
      </ul>
    </div>
  );
}
