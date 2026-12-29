import Link from "next/link";
import { Arrow } from "@/components/Arrow";
import { nf } from "@/lib/format";
import { CarCard } from "@/components/CarCard";
import { api } from "@/lib/api";
import type { Car } from "@/lib/types";
import { brandHref, type BrandRow } from "./models/page";
import { QuickPick, SmartSearch } from "./home-forms";
import { RecentCars } from "@/components/RecentCars";

// Makes most common on Ukrainian roads, shown as a row of emblems.
const MAKES = ["Toyota", "Volkswagen", "Skoda", "Renault", "Hyundai", "Kia", "BMW", "Mercedes-Benz", "Audi", "Nissan", "Ford", "Mazda"];
const TOOLS_HOME: [string, string, string][] = [
  ["/compare", "Порівняння", "До 5 модифікацій поруч: характеристики, витрати, надійність"],
  ["/tco", "Вартість володіння", "Пальне, ТО, ремонти, страховка й втрата вартості за роки"],
  ["/customs", "Розмитнення і доставка", "Мито, акциз, ПДВ і доставка з Європи чи США"],
  ["/auction", "Аукціони США і VIN", "Copart та IAAI: скільки ставити і що це за авто за VIN"],
  ["/check", "Аналіз оголошення", "Чи справедлива ціна і на що дивитися при огляді"],
  ["/assistant", "AI-помічник", "Запитання своїми словами — відповідь за даними каталогу"],
];

const POPULAR = ["toyota-rav4-xa50-hybrid", "skoda-octavia-a8-15tsi", "bmw-f30-320d-xdrive", "mazda-cx5-kf-25awd"];

export default async function Home() {
  // Most viewed in the last 30 days; the editorial picks fill the row while there is little data.
  const viewed = await api<{ slug: string; views: number }[]>("/api/popular?days=30&limit=4").catch(() => []);
  const slugs = [...new Set([...viewed.filter((v) => v.views >= 3).map((v) => v.slug), ...POPULAR])].slice(0, 4);
  const cars = (await Promise.all(slugs.map((s) => api<Car>(`/api/cars/${s}`).catch(() => null)))).filter(Boolean) as Car[];
  const brands = await api<BrandRow[]>("/api/brands").catch(() => [] as BrandRow[]);
  const meta = await api<{ year_min: number; year_max: number }>("/api/meta").catch(() => null);
  const sum = (k: "models" | "modifications") => brands.reduce((a, b) => a + (b[k] || 0), 0);
  const makes = MAKES.map((m) => brands.find((b) => b.brand === m)).filter((b): b is BrandRow => !!b && !!b.logo);
  return (
    <>
      <section className="hero">
        <div>
          <h1>Оберіть авто за фактами, а не за враженнями</h1>
          <p className="lead">Порівнюйте конкретні версії з точним двигуном, коробкою передач і роками випуску. Рахуйте повну вартість володіння та дізнавайтеся, які вузли саме цієї модифікації ламаються найчастіше.</p>
          {brands.length > 0 && (
            <dl className="home-stats">
              <div><dt>марок</dt><dd>{nf(brands.length)}</dd></div>
              <div><dt>моделей</dt><dd>{nf(sum("models"))}</dd></div>
              <div><dt>модифікацій</dt><dd>{nf(sum("modifications"))}</dd></div>
              {meta && <div><dt>роки випуску</dt><dd>{meta.year_min}–{meta.year_max}</dd></div>}
            </dl>
          )}
          <SmartSearch />
        </div>
        <QuickPick />
      </section>

      <section className="stack" style={{ marginTop: 44 }}>
        <div className="spread"><h2>Популярне зараз</h2><Link className="more-link" href="/catalog">Весь каталог <Arrow /></Link></div>
        <div className="cards">{cars.map((c) => <CarCard key={c.slug} car={c} />)}</div>
      </section>

      <RecentCars />

      {makes.length > 0 && (
        <section className="stack" style={{ marginTop: 44 }}>
          <div className="spread"><h2>Популярні марки</h2><Link className="more-link" href="/models">Усі {nf(brands.length)} марок <Arrow /></Link></div>
          <div className="make-row">
            {makes.map((b) => (
              <Link key={b.brand} className="make" href={brandHref(b.brand)} title={`${b.brand}: ${nf(b.models)} моделей`}>
                <span className="make-chip"><img src={b.logo!} alt="" loading="lazy" /></span>
                <span>{b.brand}</span>
              </Link>
            ))}
          </div>
        </section>
      )}

      <section className="stack" style={{ marginTop: 44 }}>
        <h2>Інструменти</h2>
        <div className="tool-grid">
          {TOOLS_HOME.map(([href, t, d]) => <Link key={href} className="tool-card" href={href}><b>{t}</b><span className="small muted">{d}</span></Link>)}
        </div>
      </section>

      <section className="stack" style={{ marginTop: 44 }}>
        <h2>Як проходить підбір</h2>
        <ol className="steps">
          {[
            ["Задайте умови", "Бюджет, кузов, паливо, коробка, привід і призначення."],
            ["Отримайте список", "Модифікації, відсортовані за вашими пріоритетами."],
            ["Додайте 2–5 версій", "Порівняння конкретних двигунів і років."],
            ["Перегляньте різницю", "Таблиця, графіки, переваги й недоліки."],
            ["Порахуйте витрати", "Ваш пробіг, ціна пального, строк володіння."],
            ["Збережіть рішення", "У кабінеті або перейдіть до перевірки оголошення."],
          ].map(([t, d]) => <li key={t}><b>{t}</b><span className="small muted">{d}</span></li>)}
        </ol>
      </section>

      <section style={{ marginTop: 44 }} className="principles">
        <div><h4>«Немає даних» замість здогадок</h4><p className="small muted">Якщо характеристики немає, ми не підставляємо значення іншої модифікації.</p></div>
        <div><h4>Паспорт окремо від реальності</h4><p className="small muted">Паспортна й реальна витрата позначені окремо і не змішуються.</p></div>
        <div><h4>Видимі припущення</h4><p className="small muted">Кожну цифру в калькуляторі можна змінити, а формула показана повністю.</p></div>
        <div><h4>Джерело і дата</h4><p className="small muted">Кожна модифікація має джерело, дату оновлення і статус перевірки.</p></div>
      </section>
    </>
  );
}
