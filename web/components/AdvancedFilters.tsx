"use client";

import { useState } from "react";

/** The «Розширений пошук» fields (all optional): kept as strings, as typed. */
export const ADV_KEYS = ["hp_from", "hp_to", "disp_from", "disp_to", "torque_from", "acc_to", "max_cons", "range_from", "min_clearance", "trunk_from", "length_to", "ncap_from"] as const;
export type AdvKey = (typeof ADV_KEYS)[number];
export type Adv = Record<AdvKey, string>;
export const ADV_EMPTY: Adv = Object.fromEntries(ADV_KEYS.map((k) => [k, ""])) as Adv;
/** numbers for the API: empty fields are left out */
export const advNums = (a: Partial<Adv>) =>
  Object.fromEntries(ADV_KEYS.filter((k) => a[k]).map((k) => [k, Number(String(a[k]).replace(",", "."))]).filter(([, v]) => Number.isFinite(v) && (v as number) > 0));
export const advCount = (a: Partial<Adv>) => ADV_KEYS.filter((k) => a[k]).length;

/** chips above the results, one per condition, each removable */
export function advChips(a: Partial<Adv>): [string, Partial<Adv>][] {
  const out: [string, Partial<Adv>][] = [];
  const span = (lo?: string, hi?: string, u = "") => (lo && hi ? `${lo}–${hi}${u}` : lo ? `від ${lo}${u}` : `до ${hi}${u}`);
  if (a.hp_from || a.hp_to) out.push([span(a.hp_from, a.hp_to, " к.с."), { hp_from: "", hp_to: "" }]);
  if (a.disp_from || a.disp_to) out.push([span(a.disp_from, a.disp_to, " л"), { disp_from: "", disp_to: "" }]);
  if (a.torque_from) out.push([`момент від ${a.torque_from} Н·м`, { torque_from: "" }]);
  if (a.acc_to) out.push([`0–100 до ${a.acc_to} с`, { acc_to: "" }]);
  if (a.max_cons) out.push([`витрата до ${a.max_cons} на 100 км`, { max_cons: "" }]);
  if (a.range_from) out.push([`запас ходу від ${a.range_from} км`, { range_from: "" }]);
  if (a.min_clearance) out.push([`кліренс від ${a.min_clearance} мм`, { min_clearance: "" }]);
  if (a.trunk_from) out.push([`багажник від ${a.trunk_from} л`, { trunk_from: "" }]);
  if (a.length_to) out.push([`довжина до ${a.length_to} мм`, { length_to: "" }]);
  if (a.ncap_from) out.push([`Euro NCAP від ${a.ncap_from}★`, { ncap_from: "" }]);
  return out;
}

const num = (id: string, label: string, k: AdvKey, a: Adv, set: (p: Partial<Adv>) => void, o: { step?: number; ph?: string; hint?: string; dec?: boolean } = {}) => (
  <div className="field" key={k}>
    <label htmlFor={id}>{label}</label>
    <input id={id} type="number" inputMode={o.dec ? "decimal" : "numeric"} min={0} step={o.step ?? 1} placeholder={o.ph ?? "Без обмеження"} value={a[k]} onChange={(e) => set({ [k]: e.target.value })} />
    {o.hint && <span className="small muted">{o.hint}</span>}
  </div>
);
const pair = (id: string, label: string, lo: AdvKey, hi: AdvKey, a: Adv, set: (p: Partial<Adv>) => void, step: number, dec = false) => (
  <fieldset className="field range-field" key={lo}><legend>{label}</legend>
    <div className="range-pair">
      <input id={`${id}-from`} type="number" inputMode={dec ? "decimal" : "numeric"} min={0} step={step} placeholder="від" aria-label={`${label} від`} value={a[lo]} onChange={(e) => set({ [lo]: e.target.value })} />
      <span aria-hidden="true">–</span>
      <input id={`${id}-to`} type="number" inputMode={dec ? "decimal" : "numeric"} min={0} step={step} placeholder="до" aria-label={`${label} до`} value={a[hi]} onChange={(e) => set({ [hi]: e.target.value })} />
    </div>
  </fieldset>
);

/** «Розширений пошук»: technical limits behind one button, so the main filters stay short. */
export function AdvancedFilters({ idPrefix, value, onChange }: { idPrefix: string; value: Adv; onChange: (p: Partial<Adv>) => void }) {
  const n = advCount(value);
  const [open, setOpen] = useState(n > 0);
  const id = (s: string) => `${idPrefix}-${s}`;
  return (
    <div className={`adv${open ? " open" : ""}`}>
      <button type="button" className="adv-toggle" aria-expanded={open} aria-controls={id("adv")} onClick={() => setOpen(!open)}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0" /><circle cx="16" cy="6" r="2" /><circle cx="10" cy="12" r="2" /><circle cx="18" cy="18" r="2" /></svg>
        <span>Розширений пошук</span>{n > 0 && <span className="badge">{n}</span>}
        <svg className="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>
      </button>
      {open && (
        <div className="adv-body stack" id={id("adv")}>
          {pair(id("hp"), "Потужність, к.с.", "hp_from", "hp_to", value, onChange, 10)}
          {pair(id("disp"), "Об’єм двигуна, л", "disp_from", "disp_to", value, onChange, 0.1, true)}
          {num(id("torque"), "Крутний момент від, Н·м", "torque_from", value, onChange, { step: 10 })}
          {num(id("acc"), "Розгін 0–100 до, с", "acc_to", value, onChange, { step: 0.5, dec: true })}
          {num(id("cons"), "Витрата до, на 100 км", "max_cons", value, onChange, { step: 0.5, dec: true, ph: "л або кВт·год", hint: "Реальна витрата, якщо відома, інакше паспортна. Для електромобілів — кВт·год." })}
          {num(id("range"), "Запас ходу від, км", "range_from", value, onChange, { step: 50, hint: "Розрахунок: бак або батарея ÷ витрата. Для плагін-гібридів — лише на пальному." })}
          {num(id("clr"), "Кліренс від, мм", "min_clearance", value, onChange, { step: 5 })}
          {num(id("trunk"), "Багажник від, л", "trunk_from", value, onChange, { step: 10 })}
          {num(id("len"), "Довжина до, мм", "length_to", value, onChange, { step: 50, hint: "Зручно для паркування в місті: до 4300 мм — компактні." })}
          <div className="field"><label htmlFor={id("ncap")}>Безпека Euro NCAP</label>
            <select id={id("ncap")} value={value.ncap_from} onChange={(e) => onChange({ ncap_from: e.target.value })}>
              <option value="">Будь-яка</option><option value="3">від 3★</option><option value="4">від 4★</option><option value="5">5★</option>
            </select><span className="small muted">Авто без краш-тесту відсіються.</span></div>
          {n > 0 && <button type="button" className="btn-reset" onClick={() => onChange({ ...ADV_EMPTY })}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3" /></svg><span>Скинути розширений пошук</span></button>}
        </div>
      )}
    </div>
  );
}
