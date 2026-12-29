"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { Facets } from "@/lib/types";
import { NameCombo } from "./NameCombo";

export interface ModelYear { brand: string; model: string; year_from: string; year_to: string }

let cached: Promise<Facets> | null = null;
const loadFacets = () => (cached ??= api<Facets>("/api/catalog/facets").catch((e) => { cached = null; throw e; }));

/**
 * Brand → model → production years from–to. Brand and model can be picked from the full list (▾) or typed
 * in any spelling ("тойота", "камри", "octvia"). The brand box lists only makes; a model chosen without a brand also sets the brand.
 */
export function ModelYearFields({ value, onChange, idPrefix }: { value: ModelYear; onChange: (v: ModelYear) => void; idPrefix: string }) {
  const [facets, setFacets] = useState<Facets | null>(null);
  useEffect(() => { loadFacets().then(setFacets).catch(() => null); }, []);
  const years = facets?.year_min && facets.year_max
    ? Array.from({ length: facets.year_max - facets.year_min + 1 }, (_, i) => facets.year_max! - i) : [];

  return (
    <>
      <NameCombo id={`${idPrefix}-brand`} label="Марка" value={value.brand} placeholder="Усі марки, напр. Тойота"
        params={{}} brandsOnly onClear={() => onChange({ ...value, brand: "", model: "" })}
        onPick={(s) => onChange({ ...value, brand: s.brand, model: value.brand === s.brand ? value.model : "" })} />
      <NameCombo id={`${idPrefix}-model`} label="Модель" value={value.model}
        placeholder={value.brand ? `Усі моделі ${value.brand}` : "Усі моделі, напр. Камрі"}
        params={value.brand ? { brand: value.brand } : {}} filter={(s) => s.type === "model"}
        onClear={() => onChange({ ...value, model: "" })}
        onPick={(s) => onChange({ ...value, brand: s.brand, model: s.model ?? "" })} />
      <YearInput id={`${idPrefix}-yfrom`} label="Рік випуску від" years={years} value={value.year_from} min={facets?.year_min} max={facets?.year_max}
        onChange={(v) => onChange({ ...value, year_from: v, year_to: v && value.year_to && +value.year_to < +v ? v : value.year_to })} />
      <YearInput id={`${idPrefix}-yto`} label="Рік випуску до" years={years} value={value.year_to} min={facets?.year_min} max={facets?.year_max}
        onChange={(v) => onChange({ ...value, year_to: v, year_from: v && value.year_from && +value.year_from > +v ? v : value.year_from })} />
    </>
  );
}

/**
 * A year that can be typed by hand or picked from a compact grid under the field (our own list: the browser's
 * datalist opens as a screen-tall column on Windows and cannot be styled).
 * The form gets it once four digits are typed and the year is inside the catalogue's range; an empty field means "any".
 */
function YearInput({ id, label, years, value, min, max, onChange }: {
  id: string; label: string; years: number[]; value: string; min?: number | null; max?: number | null; onChange: (v: string) => void;
}) {
  const [text, setText] = useState(value);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => setText(value), [value]);
  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);
  const bad = text !== "" && (!/^\d{4}$/.test(text) || (min != null && +text < min) || (max != null && +text > max));
  // while typing, the grid narrows to the years that start with the digits typed so far
  const shown = text && !/^\d{4}$/.test(text) ? years.filter((y) => String(y).startsWith(text)) : years;
  const edit = (v: string) => {
    v = v.replace(/\D/g, "").slice(0, 4);
    setText(v); setOpen(true); setActive(-1);
    if (v === "") onChange("");
    else if (/^\d{4}$/.test(v) && (min == null || +v >= min) && (max == null || +v <= max)) onChange(v);
  };
  const pick = (y: number) => { setText(String(y)); onChange(String(y)); setOpen(false); };
  const COLS = 4;
  const key = (e: React.KeyboardEvent) => {
    const n = shown.length;
    if (e.key === "Escape") { if (open) { e.preventDefault(); setOpen(false); } return; }
    if (e.key === "Enter" && open && active >= 0 && active < n) { e.preventDefault(); pick(shown[active]); return; }
    const step = { ArrowDown: COLS, ArrowUp: -COLS, ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (step == null || !n || ((e.key === "ArrowLeft" || e.key === "ArrowRight") && !open)) return;
    e.preventDefault();
    if (!open) { setOpen(true); setActive(Math.max(0, shown.indexOf(+value))); return; }
    setActive((a) => Math.min(n - 1, Math.max(0, a < 0 ? 0 : a + step)));
  };
  useEffect(() => { if (open && active >= 0) document.getElementById(`${id}-y${active}`)?.scrollIntoView({ block: "nearest" }); }, [open, active, id]);
  return (
    <div className="field"><label htmlFor={id}>{label}</label>
      <div className="picker year-picker" ref={box}>
        <input id={id} role="combobox" aria-expanded={open} aria-controls={`${id}-list`} aria-autocomplete="list"
          aria-activedescendant={open && active >= 0 ? `${id}-y${active}` : undefined}
          inputMode="numeric" autoComplete="off" placeholder="Будь-який рік" value={text}
          aria-invalid={bad || undefined} aria-describedby={bad ? `${id}-err` : undefined}
          onFocus={() => setOpen(true)} onClick={() => setOpen(true)} onKeyDown={key}
          onChange={(e) => edit(e.target.value)} onBlur={() => { if (bad) setText(value); }} />
        {text && <button type="button" className="combo-clear" aria-label={`Очистити: ${label}`} onClick={() => { setText(""); onChange(""); }}>×</button>}
        <button type="button" className="combo-caret" tabIndex={-1} aria-label={`Показати роки: ${label}`} aria-expanded={open}
          onMouseDown={(e) => e.preventDefault()} onClick={() => { setOpen(!open); document.getElementById(id)?.focus(); }}>▾</button>
        {open && years.length > 0 && (
          <div className="year-grid" id={`${id}-list`} role="listbox" aria-label={label}>
            {shown.map((y, i) => (
              <button type="button" tabIndex={-1} key={y} id={`${id}-y${i}`} role="option" aria-selected={String(y) === value}
                className={`${String(y) === value ? "sel" : ""}${i === active ? " on" : ""}`}
                onMouseDown={(e) => e.preventDefault()} onClick={() => pick(y)}>{y}</button>
            ))}
            {!shown.length && <span className="small muted" style={{ gridColumn: "1/-1", padding: 6 }}>Немає такого року в каталозі</span>}
          </div>
        )}
      </div>
      {bad && <span id={`${id}-err`} className="small" style={{ color: "var(--bad)" }}>{min && max ? `Рік від ${min} до ${max}` : "Введіть рік чотирма цифрами"}</span>}
    </div>
  );
}
