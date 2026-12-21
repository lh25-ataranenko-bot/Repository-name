"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { STATUS, nf } from "@/lib/format";
import { useStore } from "@/lib/store";

interface Check { key: string; label: string; value: string | number | null }
interface Item { slug: string; name: string; generation: string; status: string; source: string | null; top: boolean; views: number; checklist: Check[] }
interface Queue { total: number; verified: number; top_total: number; top_verified: number; items: Item[] }

/** What editors should verify next: the market's most common models and the most viewed pages first. */
export function VerifyQueue() {
  const { toast } = useStore();
  const [q, setQ] = useState<Queue | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const load = useCallback(() => { api<Queue>("/api/admin/verify-queue?limit=30").then(setQ).catch(() => null); }, []);
  useEffect(load, [load]);
  if (!q) return null;

  const confirm = async (it: Item) => {
    try {
      await api(`/api/admin/cars/${it.slug}/review`, { method: "POST" });
      toast(`${it.name}: позначено як перевірене`);
      setOpen(null);
      load();
    } catch (e) {
      toast((e as Error).message);
    }
  };

  return (
    <section className="stack" style={{ marginTop: 32 }}>
      <h3>Черга перевірки даних</h3>
      <p className="small muted">
        Перевірено вручну: {nf(q.verified)} з {nf(q.total)} модифікацій; з найпоширеніших в Україні моделей — {nf(q.top_verified)} з {nf(q.top_total)}.
        Звірте кожне значення з офіційним джерелом виробника (каталог, прес-реліз, техпаспорт) і Euro NCAP, виправте розбіжності в редакторі, тоді підтвердьте.
      </p>
      <div className="bar" aria-label="Частка перевірених серед топ-моделей"><i style={{ width: `${(q.top_verified / Math.max(1, q.top_total)) * 100}%` }} /></div>
      {q.items.length === 0 ? <p className="small muted">Усе перевірено.</p> : q.items.map((it) => (
        <div className="panel panel-tight stack" style={{ gap: 6 }} key={it.slug}>
          <div className="spread">
            <span><b>{it.name}</b> <span className="muted small">{it.generation}</span></span>
            <span className="row">
              {it.top && <span className="pill good">Топ ринку</span>}
              <span className={`pill ${STATUS[it.status]?.[1] ?? ""}`}>{STATUS[it.status]?.[0] ?? it.status}</span>
              {it.views > 0 && <span className="small muted">переглядів: {nf(it.views)}</span>}
            </span>
          </div>
          {open === it.slug ? (
            <>
              <div className="tbl-wrap"><table>
                <tbody>{it.checklist.map((c) => (
                  <tr key={c.key}><td>{c.label}</td><td className="n">{c.value ?? <span className="muted">немає</span>}</td></tr>
                ))}</tbody>
              </table></div>
              {it.source && <p className="small muted">Джерело в каталозі: {it.source}</p>}
              <div className="row">
                <button className="btn btn-sm btn-primary" onClick={() => confirm(it)}>Підтвердити</button>
                <Link className="btn btn-sm" href={`/admin/cars/${it.slug}`}>Редагувати</Link>
                <button className="btn btn-sm btn-ghost" onClick={() => setOpen(null)}>Згорнути</button>
              </div>
            </>
          ) : (
            <div className="row"><button className="btn btn-sm" onClick={() => setOpen(it.slug)}>Відкрити чек-лист</button></div>
          )}
        </div>
      ))}
    </section>
  );
}
