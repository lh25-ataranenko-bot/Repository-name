"use client";

import { CompareLabel } from "./CompareLabel";
import Link from "next/link";
import { BODY, DRIVE, FUEL, MARKET_OF, amountUnit, isEV, usd, nf, plural, years } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Car } from "@/lib/types";
import { CarArt } from "./CarArt";
import { Hint } from "./Hint";

/** a missing figure: a quiet dash, so it does not shout louder than the real numbers next to it */
export const ND = <span className="nd" title="Немає даних"><span aria-hidden="true">—</span><span className="sr-only">Немає даних</span></span>;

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
            <Hint className="car-id-brand" slug={c.slug} kind="brand">{c.brand}</Hint>
            <Hint className="car-id-model" slug={c.slug} kind="model">{c.model}</Hint>
          </span>
          <span className="car-id-sub">
            <Hint className="car-id-gen" slug={c.slug} kind="generation">{c.generation}</Hint>
            {c.market && <span className={`mkt mkt-${c.market}`}>{MARKET_OF[c.market]}</span>}
          </span>
        </div>
        <button className="icon-btn fav-btn" aria-pressed={fav} aria-label="Обране" title={fav ? "Прибрати з обраного" : "В обране"} onClick={() => toggleFav(c.slug)}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z" /></svg></button>
      </div>
      {c.photo
        ? <img className="car-photo" src={c.photo.url} alt={`${c.brand} ${c.model} ${c.generation}`} loading="lazy" width={c.photo.width} height={c.photo.height} />
        : <CarArt body={c.body} brand={c.brand} model={c.model} logo={c.brand_logo} logoDark={c.brand_logo_dark} car={c.car_art} />}
      <div>
        <h3><Link className="card-link" href={c.for_year ? `/cars/${c.slug}?year=${c.for_year}` : `/cars/${c.slug}`}>{c.name}</Link></h3>
        <p className="sub">{years(c)} · {FUEL[c.fuel]} · {BODY[c.body]} · {DRIVE[c.drive]} привід</p>
      </div>
      <dl className="kv">
        <div><dt>Потужність</dt><dd>{c.hp != null ? `${nf(c.hp)} к.с.` : ND}</dd></div>
        <div><dt>0–100 км/год</dt><dd>{c.acc != null ? `${nf(c.acc, 1)} с` : ND}</dd></div>
        <div><dt>Витрата<span className="dt-note">{real || cons == null ? " (реальна)" : " (паспорт)"}</span></dt><dd>{cons != null ? `${nf(cons, 1)} ${amountUnit(c)}` : ND}</dd></div>
        <div><dt>Надійність</dt><dd>{c.reliability != null ? `${c.reliability}/100` : ND}</dd></div>
      </dl>
      <div />
      {c.price == null && c.price_for_year == null ? (
        // prices hidden: the yearly running costs are the money figure that does not depend on the car's price
        <div className="car-foot run" title="Пальне чи електрика, ТО, ремонти, ОСЦПВ та інші витрати за рік при 15 000 км — типовому річному пробігу легкового авто. Пальне — за середніми цінами по Україні (джерело: АЗС24), електрика — за побутовим тарифом (зарядка вдома). Свій пробіг і ціни можна задати в калькуляторі вартості володіння.">
          <span className="small muted">Утримання за рік <span className="run-km">· 15 тис. км</span></span>
          <span className="price">{c.running_per_year != null ? usd(c.running_per_year) : ND}</span>
        </div>
      ) : c.for_year ? (
        <div className="car-foot"><span className="price">{c.price_for_year != null ? usd(c.price_for_year) : ND}</span><span className="small muted">оцінка для {c.for_year} р.</span></div>
      ) : (
        <div className="car-foot"><span className="price">{c.price != null ? usd(c.price) : ND}</span><span className="small muted">ціна, {c.year_ref ?? "—"} р.</span></div>
      )}
      {onAll && c.group_count && c.group_count > 1 && (() => {
        const n = c.group_count - 1, more = (c.group_more ?? []).slice(0, 3), rest = n - more.length;
        // a few other versions as links, then «+N» that opens the whole generation
        return <div className="group-line">
          <span className="small muted">Ще {n} {plural(n, "версія", "версії", "версій")}:</span>
          {more.map((m) => <Link key={m.slug} className="ver-chip" href={`/cars/${m.slug}`} title={m.name}>{m.name}</Link>)}
          <button type="button" className="ver-chip ver-all" onClick={onAll} title={`Усі ${c.group_count} версії цього покоління`}>{rest > 0 ? `+${rest}` : "Усі"}</button>
        </div>;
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
