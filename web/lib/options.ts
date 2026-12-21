"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";

/** What exists for the chosen make, model and years: number of modifications for each fuel, gearbox, drive… */
export interface Options {
  count: number;
  fuels: Record<string, number>; hybrid_types: Record<string, number>;
  trans: Record<string, number>; trans_types: Record<string, number>;
  drives: Record<string, number>; bodies: Record<string, number>;
}
export interface OptionFilters {
  brand?: string; model?: string; year_from?: string; year_to?: string;
  body?: string; fuel?: string; hybrid_type?: string; trans?: string; trans_type?: string; drive?: string;
}

/**
 * Loads /api/catalog/options for the form's current choices. With a make or model chosen the lists then offer only
 * what that model was really made with (only the kinds of automatic and hybrid it had); without them, everything.
 */
export function useOptions(f: OptionFilters): Options | null {
  const { market } = useStore();
  const [o, setO] = useState<Options | null>(null);
  const p = new URLSearchParams();
  Object.entries(f).forEach(([k, v]) => { if (v && v !== "any" && !(k.startsWith("year") && !/^\d{4}$/.test(v))) p.set(k, v); });
  if (f.year_from && f.year_from === f.year_to) p.set("year", f.year_from);
  if (market !== "all") p.set("market", market);
  const qs = p.toString();
  useEffect(() => {
    let stale = false;
    const t = setTimeout(() => api<Options>(`/api/catalog/options?${qs}`).then((r) => { if (!stale) setO(r); }).catch(() => null), 120);
    return () => { stale = true; clearTimeout(t); };
  }, [qs]);
  return o;
}

/**
 * Keeps the entries that exist (count > 0). The current choice always stays, marked when it no longer fits,
 * so a choice made before the model is never silently lost. Before the counts arrive everything is shown.
 */
export function optList(all: [string, string][], counts: Record<string, number> | undefined, current: string): [string, string][] {
  if (!counts) return all;
  return all.filter(([k]) => (counts[k] ?? 0) > 0 || k === current)
    .map(([k, v]) => [k, (counts[k] ?? 0) > 0 ? v : `${v} — немає для вибраного`]);
}
