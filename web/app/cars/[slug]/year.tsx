"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { usd } from "@/lib/format";
import { useStore } from "@/lib/store";

/** Production-year picker: the estimated market price follows the chosen year. */
export function YearPicker({ slug, years, prices, year, refYear, showPrices = true }: {
  slug: string; years: number[]; prices: Record<string, number | null>; year: number | null; refYear: number | null; showPrices?: boolean;
}) {
  useStore(); // re-render prices when the currency changes
  const router = useRouter();
  if (!years.length) return null;
  const chosen = year ?? refYear ?? years[years.length - 1];
  const price = prices[String(chosen)];
  const go = (y: string | number) => router.replace(`/cars/${slug}?year=${y}`, { scroll: false });
  if (!showPrices) return (
    <section className="panel stack">
      <div className="spread">
        <h3>Рік випуску</h3>
        <div className="row">
          <label htmlFor="car-year">Рік</label>
          <select id="car-year" value={chosen} style={{ width: "auto" }} onChange={(e) => go(e.target.value)}>
            {years.map((y) => <option key={y} value={y}>{y}</option>)}
          </select>
        </div>
      </div>
      <p className="small muted">Ринкові ціни поки не показуємо: ціни нових авто вводять в оману щодо вживаних. Вартість володіння порахуйте зі своєю ціною.</p>
      <div className="row">
        <Link className="btn" href={`/tco?add=${slug}&year=${chosen}`}>Витрати на авто {chosen} року</Link>
        <Link className="btn" href={`/check?slug=${slug}&year=${chosen}`}>Перевірити оголошення {chosen} року</Link>
        <Link className="btn" href={`/customs?slug=${slug}&year=${chosen}`}>Розмитнення авто {chosen} року</Link>
      </div>
    </section>
  );
  const max = Math.max(...years.map((y) => prices[String(y)] ?? 0), 1);
  return (
    <section className="panel stack">
      <div className="spread">
        <h3>Ціна за роком випуску</h3>
        <div className="row">
          <label htmlFor="car-year">Рік</label>
          <select id="car-year" value={chosen} style={{ width: "auto" }}
            onChange={(e) => router.replace(`/cars/${slug}?year=${e.target.value}`, { scroll: false })}>
            {years.map((y) => <option key={y} value={y}>{y}</option>)}
          </select>
        </div>
      </div>
      <div className="year-bars" role="group" aria-label="Оцінка ринкової ціни за роками випуску">
        {years.map((y) => {
          const p = prices[String(y)];
          return (
            <button key={y} className={`year-bar${y === chosen ? " on" : ""}`} title={`${y}: ${usd(p)}`}
              aria-label={`${y} рік: ${usd(p)}`} aria-pressed={y === chosen}
              onClick={() => router.replace(`/cars/${slug}?year=${y}`, { scroll: false })}>
              <span className="year-fill" style={{ height: `${p ? Math.max(8, (p / max) * 100) : 0}%` }} />
              <span className="small">{y}</span>
            </button>
          );
        })}
      </div>
      <p>Орієнтовна ринкова ціна авто {chosen} року: <b className="num">{usd(price)}</b>
        <span className="small muted"> — розраховано від ціни {refYear} р. зі знеціненням за рік.</span></p>
      <div className="row">
        <Link className="btn" href={`/tco?add=${slug}&year=${chosen}`}>Витрати на авто {chosen} року</Link>
        <Link className="btn" href={`/check?slug=${slug}&year=${chosen}`}>Перевірити оголошення {chosen} року</Link>
        <Link className="btn" href={`/customs?slug=${slug}&year=${chosen}`}>Розмитнення авто {chosen} року</Link>
      </div>
    </section>
  );
}
