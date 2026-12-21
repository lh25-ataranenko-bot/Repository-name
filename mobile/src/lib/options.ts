import { useEffect, useState } from "react";
import { api } from "./api";
import { useStore } from "./store";

/** What exists for the chosen make, model and years: number of modifications for each fuel, gearbox, drive… */
export interface Options {
  count: number;
  fuels: Record<string, number>; hybrid_types: Record<string, number>;
  trans: Record<string, number>; trans_types: Record<string, number>;
  drives: Record<string, number>; bodies: Record<string, number>;
}

/** With a make or model chosen, the lists offer only what that model was made with; without them, everything. */
export function useOptions(f: Record<string, string | number | null | undefined>): Options | null {
  const { market } = useStore();
  const [o, setO] = useState<Options | null>(null);
  const p = new URLSearchParams();
  Object.entries(f).forEach(([k, v]) => { if (v != null && v !== "" && v !== "any") p.set(k, String(v)); });
  if (f.year_from && f.year_from === f.year_to) p.set("year", String(f.year_from));
  if (market !== "all") p.set("market", market);
  const qs = p.toString();
  useEffect(() => {
    let stale = false;
    const t = setTimeout(() => api<Options>(`/api/catalog/options?${qs}`).then((r) => { if (!stale) setO(r); }).catch(() => null), 120);
    return () => { stale = true; clearTimeout(t); };
  }, [qs]);
  return o;
}

/** Keeps the entries that exist; the current choice always stays (marked when it no longer fits). */
export function optList(all: [string, string][], counts: Record<string, number> | undefined, current: string): [string, string][] {
  if (!counts) return all;
  return all.filter(([k]) => (counts[k] ?? 0) > 0 || k === current)
    .map(([k, v]) => [k, (counts[k] ?? 0) > 0 ? v : `${v} (немає)`]);
}
