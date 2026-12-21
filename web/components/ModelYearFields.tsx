"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Facets } from "@/lib/types";
import { NameCombo } from "./NameCombo";

export interface ModelYear { brand: string; model: string; year_from: string; year_to: string }

let cached: Promise<Facets> | null = null;
const loadFacets = () => (cached ??= api<Facets>("/api/catalog/facets").catch((e) => { cached = null; throw e; }));

/**
 * Brand → model → production years from–to. Brand and model can be picked from the full list (▾) or typed
 * in any spelling ("тойота", "камри", "octvia"); a model chosen without a brand also sets the brand.
 */
export function ModelYearFields({ value, onChange, idPrefix }: { value: ModelYear; onChange: (v: ModelYear) => void; idPrefix: string }) {
  const [facets, setFacets] = useState<Facets | null>(null);
  useEffect(() => { loadFacets().then(setFacets).catch(() => null); }, []);
  const years = facets?.year_min && facets.year_max
    ? Array.from({ length: facets.year_max - facets.year_min + 1 }, (_, i) => facets.year_max! - i) : [];

  return (
    <>
      <NameCombo id={`${idPrefix}-brand`} label="Марка" value={value.brand} placeholder="Усі марки, напр. Тойота"
        params={{}} onClear={() => onChange({ ...value, brand: "", model: "" })}
        onPick={(s) => onChange({ ...value, brand: s.brand, model: s.type === "model" ? s.model ?? "" : "" })} />
      <NameCombo id={`${idPrefix}-model`} label="Модель" value={value.model}
        placeholder={value.brand ? `Усі моделі ${value.brand}` : "Усі моделі, напр. Камрі"}
        params={value.brand ? { brand: value.brand } : {}} filter={(s) => s.type === "model"}
        onClear={() => onChange({ ...value, model: "" })}
        onPick={(s) => onChange({ ...value, brand: s.brand, model: s.model ?? "" })} />
      <datalist id={`${idPrefix}-years`}>{years.map((y) => <option key={y} value={y} />)}</datalist>
      <YearInput id={`${idPrefix}-yfrom`} label="Рік випуску від" list={`${idPrefix}-years`} value={value.year_from} min={facets?.year_min} max={facets?.year_max}
        onChange={(v) => onChange({ ...value, year_from: v, year_to: v && value.year_to && +value.year_to < +v ? v : value.year_to })} />
      <YearInput id={`${idPrefix}-yto`} label="Рік випуску до" list={`${idPrefix}-years`} value={value.year_to} min={facets?.year_min} max={facets?.year_max}
        onChange={(v) => onChange({ ...value, year_to: v, year_from: v && value.year_from && +value.year_from > +v ? v : value.year_from })} />
    </>
  );
}

/**
 * A year that can be typed by hand or picked from the list (the browser shows the list on focus or ▾).
 * The form gets it once four digits are typed and the year is inside the catalogue's range; an empty field means "any".
 */
function YearInput({ id, label, list, value, min, max, onChange }: {
  id: string; label: string; list: string; value: string; min?: number | null; max?: number | null; onChange: (v: string) => void;
}) {
  const [text, setText] = useState(value);
  useEffect(() => setText(value), [value]);
  const bad = text !== "" && (!/^\d{4}$/.test(text) || (min != null && +text < min) || (max != null && +text > max));
  const edit = (v: string) => {
    v = v.replace(/\D/g, "").slice(0, 4);
    setText(v);
    if (v === "") onChange("");
    else if (/^\d{4}$/.test(v) && (min == null || +v >= min) && (max == null || +v <= max)) onChange(v);
  };
  return (
    <div className="field"><label htmlFor={id}>{label}</label>
      <input id={id} list={list} inputMode="numeric" autoComplete="off" placeholder="Будь-який, напр. 2015" value={text}
        aria-invalid={bad || undefined} aria-describedby={bad ? `${id}-err` : undefined}
        onChange={(e) => edit(e.target.value)} onBlur={() => { if (bad) setText(value); }} />
      {bad && <span id={`${id}-err`} className="small" style={{ color: "var(--bad)" }}>{min && max ? `Рік від ${min} до ${max}` : "Введіть рік чотирма цифрами"}</span>}
    </div>
  );
}
