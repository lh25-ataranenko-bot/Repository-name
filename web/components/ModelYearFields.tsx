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
      <div className="field"><label htmlFor={`${idPrefix}-yfrom`}>Рік випуску від</label>
        <select id={`${idPrefix}-yfrom`} value={value.year_from}
          onChange={(e) => { const v = e.target.value; onChange({ ...value, year_from: v, year_to: v && value.year_to && +value.year_to < +v ? v : value.year_to }); }}>
          <option value="">Будь-який</option>
          {years.map((y) => <option key={y} value={y}>{y}</option>)}
        </select></div>
      <div className="field"><label htmlFor={`${idPrefix}-yto`}>Рік випуску до</label>
        <select id={`${idPrefix}-yto`} value={value.year_to}
          onChange={(e) => { const v = e.target.value; onChange({ ...value, year_to: v, year_from: v && value.year_from && +value.year_from > +v ? v : value.year_from }); }}>
          <option value="">Будь-який</option>
          {years.map((y) => <option key={y} value={y}>{y}</option>)}
        </select></div>
    </>
  );
}
