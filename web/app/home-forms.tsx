"use client";

import { BudgetField } from "@/components/BudgetField";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ModelYearFields, type ModelYear } from "@/components/ModelYearFields";
import { GearFields, type Gear } from "@/components/GearFields";
import { BODY, DRIVE, FUEL, PRESETS, PRESET_FILTERS, usd } from "@/lib/format";
import { useStore } from "@/lib/store";

interface Parsed { filters: Record<string, string | number>; preset: string | null; tags: string[] }

export function SmartSearch() {
  const router = useRouter();
  const [q, setQ] = useState("");
  const { showPrices } = useStore();
  const [p, setP] = useState<Parsed | null>(null);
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
      <p className="small muted">{showPrices
        ? <>Пошук розпізнає бюджет, паливо, КПП, привід, кузов і призначення авто. Приклади: «дизель до 20000$ повний привід», «економне авто для міста до 16 тис».</>
        : <>Пошук розпізнає паливо, КПП, привід, кузов, марку й призначення авто. Приклади: «дизель повний привід», «економне авто для міста», «тойота гібрид».</>} Маєте складніше запитання? <a href="/assistant">Запитайте AI-помічника</a>.</p>
    </form>
  );
}

export function QuickPick() {
  const router = useRouter();
  const [budget, setBudget] = useState(25000);
  const [body, setBody] = useState("any");
  const [fuel, setFuel] = useState("any");
  const [drive, setDrive] = useState("any");
  const [gear, setGear] = useState<Gear>({ trans: "any", trans_type: "" });
  const [preset, setPreset] = useState("family");
  const [clearance, setClearance] = useState("");
  const [my, setMy] = useState<ModelYear>({ brand: "", model: "", year_from: "", year_to: "" });
  const [count, setCount] = useState<number | null>(null);
  const { market, showPrices } = useStore();
  const params = () => {
    const p = new URLSearchParams({ trans: gear.trans });
    if (gear.trans_type) p.set("trans_type", gear.trans_type);
    if (showPrices) p.set("max_price", String(budget));
    if (body !== "any") p.set("body", body);
    if (fuel !== "any") p.set("fuel", fuel);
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
  }, [budget, body, fuel, drive, gear, clearance, my, market, showPrices]);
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
      <div className="spread"><h3>Швидкий підбір</h3></div>
      {showPrices && <BudgetField id="qBudget" label="Бюджет" value={budget} onChange={setBudget} />}
      <div className="fields">
        <ModelYearFields idPrefix="q" value={my} onChange={setMy} />
        <div className="field"><label htmlFor="qBody">Кузов</label><select id="qBody" value={body} onChange={(e) => setBody(e.target.value)}><option value="any">Будь-який</option>{Object.entries(BODY).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
        <div className="field"><label htmlFor="qFuel">Паливо</label><select id="qFuel" value={fuel} onChange={(e) => setFuel(e.target.value)}><option value="any">Будь-яке</option>{Object.entries(FUEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
        <div className="field"><label htmlFor="qDrive">Привід</label><select id="qDrive" value={drive} onChange={(e) => setDrive(e.target.value)}><option value="any">Будь-який</option>{Object.entries(DRIVE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
        <GearFields idPrefix="q" value={gear} onChange={setGear} />
        <div className="field"><label htmlFor="qPurpose">Призначення</label><select id="qPurpose" value={preset} onChange={(e) => choosePurpose(e.target.value)}>{Object.entries(PRESETS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></div>
      </div>
      {clearance && <p className="small muted">Для бездоріжжя: повний привід і кліренс від {clearance} мм (авто без даних про кліренс не відкидаються). <button type="button" className="link-btn" onClick={() => setClearance("")}>Прибрати умову кліренсу</button></p>}
      <p className="small muted">{count == null ? " " : count ? `Підходить модифікацій: ${count}` : `Жодна модифікація не проходить ці умови. ${showPrices ? "Збільште бюджет або послабте фільтри." : "Послабте фільтри."}`}</p>
      <button className="btn-primary" type="submit">Показати рейтинг варіантів</button>
    </form>
  );
}
