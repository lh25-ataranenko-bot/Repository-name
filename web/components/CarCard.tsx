"use client";

import { CompareLabel } from "./CompareLabel";
import Link from "next/link";
import { BODY, DRIVE, FUEL, MARKET_OF, amountUnit, isEV, usd, nf, plural, years } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Car } from "@/lib/types";
import { CarArt } from "./CarArt";

export const ND = <span className="nd">Немає даних</span>;

/** `onAll`: in the grouped catalogue, shows every version of this generation. */
export function CarCard({ car: c, onAll }: { car: Car; onAll?: () => void }) {
  const { compare, toggleCompare, favs, toggleFav } = useStore();
  const inCmp = compare.includes(c.slug);
  const fav = favs.includes(c.slug);
  const real = c.cons_real != null;
  const cons = c.cons_real ?? c.cons_pass;
  return (
    <article className="car">
      <div className="spread">
        <div className="car-id">
          <span className="car-id-row">
            {c.brand_logo && <span className="car-id-logo" aria-hidden="true">
              <img className={c.brand_logo_dark ? "art-on-light" : undefined} src={c.brand_logo} alt="" loading="lazy" />
              {c.brand_logo_dark && <img className="art-on-dark" src={c.brand_logo_dark} alt="" loading="lazy" />}
            </span>}
            <b className="car-id-brand">{c.brand}</b>
            <span className="car-id-model">{c.model}</span>
          </span>
          <span className="car-id-sub">
            <span className="car-id-gen" title="Покоління">{c.generation}</span>
            {c.market && <span className={`mkt mkt-${c.market}`}>{MARKET_OF[c.market]}</span>}
          </span>
        </div>
        <button className="icon-btn" aria-pressed={fav} aria-label="Обране" onClick={() => toggleFav(c.slug)}>{fav ? "★" : "☆"}</button>
      </div>
      {c.photo
        ? <img className="car-photo" src={c.photo.url} alt={`${c.brand} ${c.model} ${c.generation}`} loading="lazy" width={c.photo.width} height={c.photo.height} />
        : <CarArt body={c.body} brand={c.brand} model={c.model} logo={c.brand_logo} logoDark={c.brand_logo_dark} />}
      <div>
        <h3>{c.name}</h3>
        <p className="sub">{years(c)} · {FUEL[c.fuel]} · {BODY[c.body]} · {DRIVE[c.drive]} привід</p>
      </div>
      <dl className="kv">
        <div><dt>Потужність</dt><dd>{c.hp != null ? `${nf(c.hp)} к.с.` : ND}</dd></div>
        <div><dt>0–100 км/год</dt><dd>{c.acc != null ? `${nf(c.acc, 1)} с` : ND}</dd></div>
        <div><dt>{real || cons == null ? "Витрата (реальна)" : "Витрата (паспорт)"}</dt><dd>{cons != null ? `${nf(cons, 1)} ${amountUnit(c)}` : ND}</dd></div>
        <div><dt>Надійність</dt><dd>{c.reliability != null ? `${c.reliability}/100` : ND}</dd></div>
      </dl>
      <div />
      {c.price == null && c.price_for_year == null ? (
        // prices hidden: the yearly running costs are the money figure that does not depend on the car's price
        <div className="car-foot"><span className="price">{c.running_per_year != null ? usd(c.running_per_year) : ND}</span><span className="small muted">утримання на рік, 15 000 км</span></div>
      ) : c.for_year ? (
        <div className="car-foot"><span className="price">{c.price_for_year != null ? usd(c.price_for_year) : ND}</span><span className="small muted">оцінка для {c.for_year} р.</span></div>
      ) : (
        <div className="car-foot"><span className="price">{c.price != null ? usd(c.price) : ND}</span><span className="small muted">ціна, {c.year_ref ?? "—"} р.</span></div>
      )}
      {onAll && c.group_count && c.group_count > 1 && (() => {
        const n = c.group_count - 1, others = c.group_others ?? [];
        return <p className="group-line small">Ще {n} {plural(n, "версія", "версії", "версій")}: {others.join(", ")}{n > others.length ? "…" : ""}{" "}
          <button type="button" className="link-btn" onClick={onAll}>Усі {c.group_count}</button></p>;
      })()}
      <div className="car-actions">
        <Link className="btn" href={c.for_year ? `/cars/${c.slug}?year=${c.for_year}` : `/cars/${c.slug}`}>Детальніше</Link>
        {/* short labels: two buttons share a narrow card, a longer one would wrap onto two lines */}
        <button className={inCmp ? "btn-primary" : ""} aria-pressed={inCmp} title={inCmp ? "Прибрати з порівняння" : undefined}
          onClick={() => toggleCompare(c.slug)}><CompareLabel on={inCmp} short /></button>
      </div>
    </article>
  );
}
