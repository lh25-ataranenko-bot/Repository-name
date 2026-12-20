import Link from "next/link";
import { api } from "@/lib/api";
import { FUEL, nf, usd, years } from "@/lib/format";
import type { Car } from "@/lib/types";
import { Money } from "./Money";

type Item = Pick<Car, "slug" | "brand" | "model" | "generation" | "name" | "year_from" | "year_to" | "in_production" | "fuel" | "hp" | "reliability" | "price" | "tco_5y" | "running_per_year"> & {
  diff: { price: number | null; tco_5y: number | null; running_per_year?: number | null; reliability: number | null; hp: number | null };
};

/** Signed difference; for money a lower value is better, for reliability and power a higher one. */
function Delta({ v, money, unit = "", higherIsBetter = false }: { v: number | null; money?: boolean; unit?: string; higherIsBetter?: boolean }) {
  if (v == null || Math.abs(v) < 0.5) return <span className="small muted">так само</span>;
  const good = higherIsBetter ? v > 0 : v < 0;
  const text = <>{v > 0 ? "+" : "−"}{money ? <Money v={Math.abs(v)} /> : nf(Math.abs(v)) + unit}</>;
  return <span className={`small ${good ? "good-text" : "bad-text"}`}>{text}</span>;
}

/** Alternatives of the same class and price from other models (server component). */
export async function Similar({ slug, showPrices = true }: { slug: string; showPrices?: boolean }) {
  let data: { items: Item[] } | null = null;
  try {
    data = await api<{ items: Item[] }>(`/api/cars/${encodeURIComponent(slug)}/similar`);
  } catch {
    return null; // the rest of the page is still useful without this block
  }
  if (!data.items.length) return null;
  return (
    <section className="stack" aria-labelledby="similar-h">
      <h3 id="similar-h">{showPrices ? "Схожі авто за класом і ціною" : "Схожі авто за класом"}</h3>
      <p className="small muted">{showPrices
        ? "Інші моделі того ж типу кузова з ціною в межах ±30 %."
        : "Інші моделі того ж типу кузова, схожі за розміром, потужністю й роками випуску."} Різниця — відносно цього авто: зелене вигідніше.</p>
      <div className="tbl-wrap"><table className="tbl-stack">
        <thead><tr><th>Модифікація</th>{showPrices ? <><th className="n">Ціна</th><th className="n">Володіння 5 р.</th></> : <th className="n">Утримання на рік</th>}<th className="n">Надійність</th><th className="n">Потужність</th><th /></tr></thead>
        <tbody>{data.items.map((c) => (
          <tr key={c.slug}>
            <td><Link href={`/cars/${c.slug}`}><b>{c.brand} {c.model}</b> {c.name}</Link><div className="small muted">{c.generation} · {years(c)} · {FUEL[c.fuel]}</div></td>
            {showPrices ? <>
              <td className="n" data-label="Ціна"><Money v={c.price} /><div><Delta v={c.diff.price} money /></div></td>
              <td className="n" data-label="Володіння 5 р."><Money v={c.tco_5y} /><div><Delta v={c.diff.tco_5y} money /></div></td>
            </> : <td className="n" data-label="Утримання на рік"><Money v={c.running_per_year ?? null} /><div><Delta v={c.diff.running_per_year ?? null} money /></div></td>}
            <td className="n" data-label="Надійність">{c.reliability ?? "—"}<div><Delta v={c.diff.reliability} higherIsBetter /></div></td>
            <td className="n" data-label="Потужність">{c.hp != null ? `${nf(c.hp)} к.с.` : "—"}<div><Delta v={c.diff.hp} unit=" к.с." higherIsBetter /></div></td>
            <td className="stack-action"><Link className="btn btn-sm" href={`/compare?add=${slug},${c.slug}`}>Порівняти</Link></td>
          </tr>
        ))}</tbody>
      </table></div>
    </section>
  );
}
