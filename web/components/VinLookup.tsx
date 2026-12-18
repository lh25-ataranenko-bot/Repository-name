"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { FUEL, span, usd } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { VinCandidate, VinResult } from "@/lib/types";

const VIN_RE = /^[A-HJ-NPR-Z0-9]{17}$/;
export const looksLikeVin = (s: string) => VIN_RE.test(s.replace(/[\s-]/g, "").toUpperCase());

/** Type a VIN: the car is decoded and matched to catalogue modifications; pick one (or take the sure match at once). */
export function VinLookup({ id, label = "VIN", onPick, autoPick = false, value, onValue, exclude = [], actionLabel = "Обрати" }: {
  id: string; label?: string; onPick: (c: VinCandidate, r: VinResult) => void; autoPick?: boolean;
  value?: string; onValue?: (v: string) => void; exclude?: string[]; actionLabel?: string;
}) {
  useStore(); // prices follow the chosen currency
  const [own, setOwn] = useState("");
  const raw = value ?? own;
  const setRaw = onValue ?? setOwn;
  const [res, setRes] = useState<VinResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const look = async (extra: Record<string, string> = {}) => {
    const v = raw.replace(/[\s-]/g, "").toUpperCase();
    if (!v) return;
    setBusy(true); setErr(null);
    try {
      const qs = new URLSearchParams(extra).toString();
      const r = await api<VinResult>(`/api/vin/${encodeURIComponent(v)}${qs ? "?" + qs : ""}`);
      setRes(r);
      const best = r.best && r.candidates.find((c) => c.slug === r.best);
      if (autoPick && best && !exclude.includes(best.slug)) { onPick(best, r); setRes({ ...r, candidates: [] }); setRaw(""); }
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const d = res?.decoded;

  return (
    <div className="stack vin-box">
      <form className="row" style={{ alignItems: "end" }} onSubmit={(e) => { e.preventDefault(); look(); }}>
        <div className="field" style={{ flex: "1 1 240px" }}>
          <label htmlFor={id}>{label}</label>
          <input id={id} value={raw} maxLength={20} autoComplete="off" spellCheck={false} placeholder="17 символів, напр. WVWZZZ1KZ6W000001"
            style={{ fontFamily: "var(--f-mono)", textTransform: "uppercase" }} onChange={(e) => setRaw(e.target.value)} />
        </div>
        <button type="submit" className="btn-primary" disabled={busy || !raw.trim()}>{busy ? "Визначаю…" : "Визначити авто"}</button>
      </form>
      {err && <p className="err">{err}</p>}
      {res && !res.valid && <div className="notice">{res.errors.join(" ")}</div>}
      {res?.valid && (
        <div className="stack" style={{ gap: 8 }} aria-live="polite">
          <p className="small">
            {d ? <><b>{d.brand}{d.model ? ` ${d.model}` : ""}</b>{d.year ? `, ${d.year} модельний рік` : ""}{d.generation ? ` · ${d.generation}` : ""}</>
              : <b>{res.brands.join(" / ") || "Виробник невідомий"}</b>}
            {res.country ? ` · зібрано: ${res.country}` : ""}
            {res.online?.trim ? ` · ${res.online.trim}` : ""}
            {d?.displacement ? ` · ${(d.displacement / 1000).toFixed(1)} л` : ""}{d?.fuel ? ` · ${FUEL[d.fuel] ?? d.fuel}` : ""}
            <span className="muted"> · {res.source === "nhtsa" ? "дані NHTSA (США)" : "розшифровано з VIN"}</span>
          </p>
          {res.notes.length > 0 && <p className="small muted">{res.notes.join(" ")}</p>}
          {res.choose_brand.length > 0 && (
            <div className="field"><label htmlFor={id + "-b"}>Цей код використовують кілька марок — оберіть</label>
              <select id={id + "-b"} defaultValue="" onChange={(e) => e.target.value && look({ brand: e.target.value })}>
                <option value="">Марка…</option>{res.choose_brand.map((b) => <option key={b}>{b}</option>)}</select></div>
          )}
          {res.choose_model.length > 0 && (
            <div className="field"><label htmlFor={id + "-m"}>VIN не каже модель — оберіть {d?.brand}{d?.year ? ` ${d.year} року` : ""}</label>
              <select id={id + "-m"} defaultValue="" onChange={(e) => e.target.value && look({ model: e.target.value, ...(d?.brand ? { brand: d.brand } : {}) })}>
                <option value="">Модель…</option>{res.choose_model.map((m) => <option key={m}>{m}</option>)}</select></div>
          )}
          {d && !res.choose_model.length && !res.candidates.length && <p className="small muted">У каталозі немає модифікацій, що підходять під цей VIN.</p>}
          {res.candidates.length > 0 && (
            <>
              <p className="small muted">{res.best ? "Найімовірніша модифікація — перша. " : "Кілька версій підходять однаково — оберіть свою за двигуном і коробкою. "}</p>
              <ul className="vin-list">
                {res.candidates.map((c) => (
                  <li key={c.slug}>
                    <span><b>{c.brand} {c.model} {c.generation}</b> · {c.name}
                      <span className="small muted"> · {span(c.year_from, c.year_to)}{c.price != null ? ` · ${usd(c.price)}` : ""}{c.slug === res.best ? " · збіг за VIN" : ""}</span></span>
                    <button type="button" className="btn-sm" disabled={exclude.includes(c.slug)} onClick={() => onPick(c, res)}>
                      {exclude.includes(c.slug) ? "Уже обрано" : actionLabel}</button>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </div>
  );
}
