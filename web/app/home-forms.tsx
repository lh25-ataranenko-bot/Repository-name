"use client";

import { BudgetField } from "@/components/BudgetField";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ModelYearFields, type ModelYear } from "@/components/ModelYearFields";
import { GearFields, type Gear } from "@/components/GearFields";
import { BODY, DRIVE, PRESETS, PRESET_FILTERS, nf, plural, usd } from "@/lib/format";
import { FuelFields, type Fuel } from "@/components/FuelFields";
import { optList, useOptions } from "@/lib/options";
import { useStore } from "@/lib/store";
import { ResetFilters } from "@/components/ResetFilters";
import Link from "next/link";
import type { Meta, RatingResponse } from "@/lib/types";

interface Parsed { filters: Record<string, string | number>; preset: string | null; tags: string[] }

export function SmartSearch() {
  const router = useRouter();
  const [q, setQ] = useState("");
  const { showPrices, market } = useStore();
  const [p, setP] = useState<Parsed | null>(null);
  const [presets, setPresets] = useState<Meta["presets"] | null>(null);
  const [top, setTop] = useState<RatingResponse["ranked"] | null>(null);
  useEffect(() => { api<Meta>("/api/meta").then((m) => setPresets(m.presets)).catch(() => null); }, []);
  // the three best matches show right under the search, before going to the full ranking
  useEffect(() => {
    if (!p?.tags.length || !presets) { setTop(null); return; }
    let stale = false;
    const w = (presets[p.preset ?? "balanced"] ?? presets.balanced).w;
    const filters = { ...p.filters, max_price: showPrices ? p.filters.max_price ?? null : null, market };
    api<RatingResponse>("/api/rating", { method: "POST", json: { weights: w, filters } })
      .then((d) => { if (!stale) setTop(d.ranked.slice(0, 3)); }).catch(() => { if (!stale) setTop(null); });
    return () => { stale = true; };
  }, [p, presets, showPrices, market]);
  useEffect(() => {
    const t = setTimeout(() => api<Parsed>("/api/search/parse", { method: "POST", json: { q } }).then(setP).catch(() => setP(null)), 250);
    return () => clearTimeout(t);
  }, [q]);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const r = await api<Parsed>("/api/search/parse", { method: "POST", json: { q } });
    const params = new URLSearchParams(Object.entries(r.filters).map(([k, v]) => [k, String(v)]));
    params.set("preset", r.preset ?? "balanced");
    if (r.tags.length) params.set("tags", r.tags.join("|"));
    router.push(`/rating?${params}`);
  };
  return (
    <form className="smart" onSubmit={submit}>
      <label htmlFor="smartQ">Опишіть, яке авто шукаєте</label>
      <div className="smart-row">
        <input id="smartQ" value={q} onChange={(e) => setQ(e.target.value)} autoComplete="off" maxLength={500} placeholder="Напр. кросовер з автоматом для сім'ї" />
        <button className="btn-primary" type="submit">Підібрати</button>
      </div>
      <div className="chips">
        {p?.tags.length ? <><span className="label">Розпізнано:</span>{p.tags.map((t) => <span className="chip on" key={t}>{t}</span>)}</>
          : <span className="small muted">{q.trim() ? "Поки нічого не розпізнано" : "Напишіть кількома словами: кузов, паливо, коробку, марку чи для чого авто"}</span>}
      </div>
      {top && (top.length
        ? <div className="smart-top" aria-live="polite">
            <p className="small muted">Найкраще підходять:</p>
            <ol>
              {top.map((r, i) => (
                <li key={r.car.slug}><Link href={`/cars/${r.car.slug}`}>
                  <span className={`st-pos p${i + 1}`}>{i + 1}</span>
                  <span className="st-name"><b>{r.car.brand} {r.car.model}</b> <span className="muted">{r.car.name}</span></span>
                  {r.score != null && <span className="st-score">{Math.round(r.score)}</span>}
                </Link></li>
              ))}
            </ol>
            <button type="submit" className="btn-ghost btn-sm">Увесь рейтинг за цим запитом</button>
          </div>
        : <p className="small muted">За цим описом авто не знайшлося — спробуйте м’якші умови.</p>)}
      <p className="small muted">{showPrices
        ? <>Пошук розпізнає бюджет, паливо, КПП, привід, кузов, кількість людей і призначення авто. Приклади: «дизель до 20000$ повний привід», «сім'я, 7 людей», «економне авто для міста до 16 тис».</>
        : <>Пошук розпізнає паливо, КПП, привід, кузов, марку, кількість людей і призначення авто. Приклади: «дизель повний привід», «сім'я, 7 людей», «тойота гібрид».</>} Маєте складніше запитання? <a href="/assistant">Запитайте AI-помічника</a>.</p>
    </form>
  );
}

const QUICK = "autowise.quickpick";

export function QuickPick() {
  const router = useRouter();
  const [budget, setBudget] = useState(25000);
  const [body, setBody] = useState("any");
  const [fuelF, setFuelF] = useState<Fuel>({ fuel: "any", hybrid_type: "" });
  const fuel = fuelF.fuel;
  const [drive, setDrive] = useState("any");
  const [gear, setGear] = useState<Gear>({ trans: "any", trans_type: "" });
  const [preset, setPreset] = useState("family");
  const [clearance, setClearance] = useState("");
  const [my, setMy] = useState<ModelYear>({ brand: "", model: "", year_from: "", year_to: "" });
  const [count, setCount] = useState<number | null>(null);
  const { market, showPrices } = useStore();
  // the choices are remembered, so leaving the page and coming back keeps them; the bin clears them
  const [loaded, setLoaded] = useState(false);
  useEffect(() => {
    try {
      const v = JSON.parse(localStorage.getItem(QUICK) || "null");
      if (v) {
        if (typeof v.budget === "number") setBudget(v.budget);
        if (v.body) setBody(v.body); if (v.fuelF) setFuelF(v.fuelF); if (v.drive) setDrive(v.drive);
        if (v.gear) setGear(v.gear); if (v.preset) setPreset(v.preset); if (typeof v.clearance === "string") setClearance(v.clearance);
        if (v.my) setMy(v.my);
      }
    } catch { /* storage off or old data */ }
    setLoaded(true);
  }, []);
  useEffect(() => {
    if (!loaded) return;
    try { localStorage.setItem(QUICK, JSON.stringify({ budget, body, fuelF, drive, gear, preset, clearance, my })); } catch { /* storage off */ }
  }, [loaded, budget, body, fuelF, drive, gear, preset, clearance, my]);
  const reset = () => {
    setBudget(25000); setBody("any"); setFuelF({ fuel: "any", hybrid_type: "" }); setDrive("any");
    setGear({ trans: "any", trans_type: "" }); setPreset("family"); setClearance(""); setMy({ brand: "", model: "", year_from: "", year_to: "" });
  };
  const dirty = budget !== 25000 || body !== "any" || fuelF.fuel !== "any" || drive !== "any" || gear.trans !== "any" || preset !== "family" || !!clearance || Object.values(my).some(Boolean);
  const params = () => {
    const p = new URLSearchParams({ trans: gear.trans });
    if (gear.trans_type) p.set("trans_type", gear.trans_type);
    if (showPrices) p.set("max_price", String(budget));
    if (body !== "any") p.set("body", body);
    if (fuel !== "any") p.set("fuel", fuel);
    if (fuelF.hybrid_type) p.set("hybrid_type", fuelF.hybrid_type);
    if (drive !== "any") p.set("drive", drive);
    if (clearance) p.set("min_clearance", clearance);
    Object.entries(my).forEach(([k, v]) => v && p.set(k, v));
    return p;
  };
  useEffect(() => {
    const p = params();
    if (market !== "all") p.set("market", market);
    api<{ count: number }>(`/api/cars?${p}`).then((r) => setCount(r.count)).catch(() => setCount(null));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [budget, body, fuelF, drive, gear, clearance, my, market, showPrices]);
  const opts = useOptions({ ...my, body, fuel, hybrid_type: fuelF.hybrid_type, drive, ...gear });
  const choosePurpose = (k: string) => {
    const was = PRESET_FILTERS[preset], now = PRESET_FILTERS[k];
    setPreset(k);
    // "Бездоріжжя" turns on all-wheel drive and 180 mm+ clearance; leaving it turns them off again
    if (now) { if (now.drive) setDrive(now.drive); setClearance(now.min_clearance ? String(now.min_clearance) : ""); }
    else if (was) { if (was.drive && drive === was.drive) setDrive("any"); setClearance(""); }
  };
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const p = params();
    p.set("body", body); p.set("fuel", fuel); p.set("drive", drive); p.set("preset", preset);
    router.push(`/rating?${p}`);
  };
  return (
    <form className="quick" onSubmit={submit}>
      <div className="spread"><h3>Швидкий підбір</h3>{dirty && <ResetFilters onClick={reset} iconOnly />}</div>
      {showPrices && <BudgetField id="qBudget" label="Бюджет" value={budget} onChange={setBudget} />}
      <div className="fields">
        <ModelYearFields idPrefix="q" value={my} onChange={setMy} />
        <div className="field"><label htmlFor="qBody">Кузов</label><select id="qBody" value={body} onChange={(e) => setBody(e.target.value)}><option value="any">Будь-який</option>{optList(Object.entries(BODY), opts?.bodies, body).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
        <FuelFields idPrefix="q" opts={opts} value={fuelF} onChange={setFuelF} />
        <div className="field"><label htmlFor="qDrive">Привід</label><select id="qDrive" value={drive} onChange={(e) => setDrive(e.target.value)}><option value="any">Будь-який</option>{optList(Object.entries(DRIVE), opts?.drives, drive).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
        <GearFields idPrefix="q" opts={opts} value={gear} onChange={setGear} />
        <div className="field"><label htmlFor="qPurpose">Призначення</label><select id="qPurpose" value={preset} onChange={(e) => choosePurpose(e.target.value)}>{Object.entries(PRESETS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
      </div>
      {clearance && <p className="small muted">Для бездоріжжя: повний привід і кліренс від {clearance} мм (авто без даних про кліренс не відкидаються). <button type="button" className="link-btn" onClick={() => setClearance("")}>Прибрати умову кліренсу</button></p>}
      <p className="small muted">{count == null ? " " : count ? `Підходить: ${nf(count)} ${plural(count, "модифікація", "модифікації", "модифікацій")}` : `Жодна модифікація не проходить ці умови. ${showPrices ? "Збільште бюджет або послабте фільтри." : "Послабте фільтри."}`}</p>
      <button className="btn-primary" type="submit">Показати рейтинг варіантів</button>
    </form>
  );
}
