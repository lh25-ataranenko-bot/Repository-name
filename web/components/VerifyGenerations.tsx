"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { STATUS, nf } from "@/lib/format";
import { useStore } from "@/lib/store";

type Val = string | number | null;
interface Row { slug: string; name: string; status: string; years: string; values: Record<string, Val>; flags: string[] }
interface Gen {
  brand: string; model: string; generation: string; top: boolean; views: number; years: string; verified: number; total: number;
  ncap: { stars: number; year: number; source: string | null }[]; sources: string[]; rows: Row[];
}
interface Queue {
  popular_generations: number; popular_generations_verified: number; popular_rows: number; popular_rows_verified: number;
  columns: { key: string; label: string }[]; items: Gen[];
}

const sourceLabel = (s: string) => (s.startsWith("https://www.euroncap.com") ? "euroncap.com" : s.replace(/^github\.com\//, "набір даних "));

/** The verify queue by generation: an editor checks every version of a popular generation at once. */
export function VerifyGenerations() {
  const { toast } = useStore();
  const [q, setQ] = useState<Queue | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [picked, setPicked] = useState<Set<string>>(new Set());
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => { api<Queue>("/api/admin/verify-generations?limit=20").then(setQ).catch(() => null); }, []);
  useEffect(load, [load]);
  if (!q) return null;

  const key = (g: Gen) => `${g.brand}|${g.model}|${g.generation}`;
  const expand = (g: Gen) => {
    setOpen(key(g));
    setPicked(new Set(g.rows.filter((r) => r.status !== "verified").map((r) => r.slug)));
  };
  const toggle = (slug: string) => setPicked((p) => { const n = new Set(p); if (n.has(slug)) n.delete(slug); else n.add(slug); return n; });
  const confirm = async (g: Gen) => {
    if (!picked.size) return;
    setBusy(true);
    try {
      const r = await api<{ verified: number }>("/api/admin/cars/review", { method: "POST", json: { slugs: [...picked] } });
      toast(`${g.brand} ${g.model} ${g.generation}: перевірено ${r.verified}`);
      setOpen(null);
      load();
    } catch (e) {
      toast((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="stack" style={{ marginTop: 32 }}>
      <h3>Перевірка поколінь</h3>
      <p className="small muted">
        Популярні в Україні покоління: перевірено {nf(q.popular_generations_verified)} з {nf(q.popular_generations)}
        {" "}({nf(q.popular_rows_verified)} з {nf(q.popular_rows)} модифікацій). Звірте значення з каталогом чи прес-релізом виробника,
        оцінку — з euroncap.com. Позначені значення перевірте насамперед; помилки виправте в редакторі, тоді підтвердьте відмічені версії.
      </p>
      <div className="bar" aria-label="Частка перевірених популярних поколінь">
        <i style={{ width: `${(q.popular_generations_verified / Math.max(1, q.popular_generations)) * 100}%` }} />
      </div>
      {q.items.length === 0 ? <p className="small muted">Усі популярні покоління перевірено.</p> : q.items.map((g) => {
        const flagged = g.rows.reduce((n, r) => n + (r.status !== "verified" && r.flags.length ? 1 : 0), 0);
        return (
          <div className="panel panel-tight stack" style={{ gap: 8 }} key={key(g)}>
            <div className="spread">
              <span><b>{g.brand} {g.model}</b> <span className="muted">{g.generation}, {g.years}</span></span>
              <span className="row">
                {g.top && <span className="pill good">Топ ринку</span>}
                <span className="pill plain">перевірено {g.verified} з {g.total}</span>
                {flagged > 0 && <span className="pill warn">позначок: {flagged}</span>}
                {g.views > 0 && <span className="small muted">переглядів: {nf(g.views)}</span>}
              </span>
            </div>
            {open === key(g) ? (
              <>
                <p className="small">
                  Euro NCAP: {g.ncap.length ? g.ncap.map((n, i) => (
                    <span key={i}>{i > 0 && "; "}{n.stars}★ ({n.year}){" "}
                      {n.source ? (n.source.startsWith("https://")
                        ? <a href={n.source} target="_blank" rel="noopener noreferrer">{sourceLabel(n.source)}</a>
                        : <span className="muted">{sourceLabel(n.source)}</span>)
                        : <span className="pill warn">довідково — звірте з euroncap.com</span>}
                    </span>)) : <span className="muted">немає оцінки</span>}
                </p>
                <div className="tbl-wrap"><table>
                  <thead><tr><th /><th>Версія</th><th>Роки</th>{q.columns.map((c) => <th key={c.key}>{c.label}</th>)}<th /></tr></thead>
                  <tbody>{g.rows.map((r) => (
                    <tr key={r.slug}>
                      <td>{r.status === "verified" ? <span className="pill good">✓</span>
                        : <input type="checkbox" aria-label={`Підтвердити ${r.name}`} checked={picked.has(r.slug)} onChange={() => toggle(r.slug)} />}</td>
                      <td>
                        <b>{r.name}</b>
                        {r.flags.length > 0 && <div className="small" style={{ color: "var(--warn)" }}>{r.flags.join(" · ")}</div>}
                      </td>
                      <td className="n">{r.years}</td>
                      {q.columns.map((c) => <td className="n" key={c.key}>{r.values[c.key] ?? <span className="muted">—</span>}</td>)}
                      <td><Link className="btn btn-sm btn-ghost" href={`/admin/cars/${r.slug}`}>Редагувати</Link></td>
                    </tr>
                  ))}</tbody>
                </table></div>
                {g.sources.length > 0 && <p className="small muted">Джерела характеристик у каталозі: {g.sources.join("; ")}</p>}
                <div className="row">
                  <button className="btn btn-sm btn-primary" disabled={busy || !picked.size} onClick={() => confirm(g)}>
                    Підтвердити відмічені ({picked.size})
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={() => setOpen(null)}>Згорнути</button>
                </div>
              </>
            ) : (
              <div className="row"><button className="btn btn-sm" onClick={() => expand(g)}>Відкрити покоління</button></div>
            )}
          </div>
        );
      })}
      <p className="small muted">Статус «{STATUS.verified?.[0] ?? "Перевірено"}» ставить лише редактор; автоматично він не з’являється.</p>
    </section>
  );
}
