"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { CarPicker } from "./CarPicker";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";

interface Group { brand: string; model: string; count: number; years: number[]; last_at: string; ids: number[]; in_catalog: { brand: string; model: string; modifications: number } | null }
interface Item { id: number; brand: string; model: string; year: number | null; details: string; query: string | null; email: string | null; status: string; slug: string | null; created_at: string }

const norm = (s: string) => s.split(/\s+/).filter(Boolean).join(" ").toLowerCase();

/** «Не знайшли авто?»: what visitors looked for and did not find, the most requested first. Marking a car as added
 *  with the modification's link tells everyone who asked for it. */
export function CarRequests() {
  const { toast } = useStore();
  const [data, setData] = useState<{ groups: Group[]; items: Item[] } | null>(null);
  const [picked, setPicked] = useState<Record<string, string>>({});
  const load = useCallback(() => { api<{ groups: Group[]; items: Item[] }>("/api/admin/car-requests").then(setData).catch(() => setData({ groups: [], items: [] })); }, []);
  useEffect(load, [load]);

  const decide = async (g: Group, status: "added" | "rejected") => {
    const key = g.ids[0];
    try {
      const r = await api<{ updated: number }>(`/api/admin/car-requests/${key}`, { method: "PATCH", json: { status, slug: picked[key] ?? null, all_similar: true } });
      toast(status === "added" ? `Позначено доданим, повідомлено ${r.updated}` : `Відхилено запитів: ${r.updated}`);
      load();
    } catch (e) {
      toast((e as Error).message);
    }
  };

  const total = data?.items.length ?? 0;
  return (
    <section className="stack" style={{ marginTop: 32 }} id="car-requests">
      <h3>Не знайшли авто{total ? ` (${total})` : ""}</h3>
      <p className="small muted">Авто, які відвідувачі шукали й не знайшли. Найчастіші — вгорі. Після додавання оберіть модифікацію: усі, хто питав, отримають сповіщення або лист.</p>
      {data && !data.groups.length && <p className="small muted">Нових запитів немає.</p>}
      {data?.groups.map((g) => {
        const key = g.ids[0];
        const items = data.items.filter((x) => norm(x.brand) === norm(g.brand) && norm(x.model) === norm(g.model));
        return (
          <article key={key} className="panel panel-tight stack" style={{ gap: 6 }}>
            <div className="spread">
              <span><b>{g.brand} {g.model}</b>{g.years.length > 0 && <span className="muted"> · {g.years.join(", ")}</span>}</span>
              <span className="small muted"><span className="pill info">{g.count} {g.count === 1 ? "запит" : g.count < 5 ? "запити" : "запитів"}</span> · останній {g.last_at.slice(0, 10)}</span>
            </div>
            {g.in_catalog && (
              <p className="small">У довіднику: <Link href={`/models/${encodeURIComponent(g.in_catalog.brand)}/${encodeURIComponent(g.in_catalog.model)}`}>{g.in_catalog.brand} {g.in_catalog.model}</Link>
                {g.in_catalog.modifications ? ` · модифікацій: ${g.in_catalog.modifications} (можливо, бракує конкретної версії)` : " · без характеристик"}</p>
            )}
            <details><summary className="small">Запити ({items.length})</summary>
              <ul className="small" style={{ margin: "6px 0 0" }}>{items.map((x) => (
                <li key={x.id}>{x.created_at.slice(0, 10)} · {x.brand} {x.model}{x.year ? ` ${x.year}` : ""}{x.details ? ` · ${x.details}` : ""}
                  {x.query ? <span className="muted"> · шукали «{x.query}»</span> : null}{x.email ? <span className="muted"> · {x.email}</span> : null}</li>
              ))}</ul>
            </details>
            <div className="row" style={{ alignItems: "end" }}>
              <div style={{ flex: "1 1 320px" }}><CarPicker id={`req-${key}`} value={picked[key]} onChange={(slug) => setPicked({ ...picked, [key]: slug })} placeholder="Модифікація, яку додали" /></div>
              <button className="btn-primary btn-sm" disabled={!picked[key]} onClick={() => decide(g, "added")}>Додано</button>
              <button className="btn-sm" onClick={() => decide(g, "rejected")}>Відхилити</button>
            </div>
          </article>
        );
      })}
    </section>
  );
}
