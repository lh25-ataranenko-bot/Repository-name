import { Hint } from "@/components/Hint";
import { Eyebrow } from "@/components/Eyebrow";
import type { HintInfo } from "@/lib/types";
import type { Metadata } from "next";
import Link from "next/link";
import { MissingCar } from "@/components/MissingCar";
import { api } from "@/lib/api";
import { BODY, span, usd, nf, plural } from "@/lib/format";
import { Money } from "@/components/Money";
import { BrandMark } from "@/components/BrandMark";
import { ModelSearch } from "@/components/ModelSearch";

export const metadata: Metadata = { title: "Марки", description: "Усі марки й моделі автомобілів, що випускалися з 1990 року: роки випуску, покоління, модифікації й ціни." };
export const dynamic = "force-dynamic";

export interface ModelRow {
  brand: string; model: string; generations: number; modifications: number;
  year_from: number | null; year_to: number | null; in_production?: boolean; price_min: number | null; price_max: number | null;
  bodies: string[]; fuels: string[]; hint?: HintInfo | null;
  alias?: string | null; years_note?: string | null; wikidata?: string | null; country?: string | null;
}
export interface BrandRow { brand: string; country: string | null; alias: string | null; models: number; models_in_production: number; models_with_specs: number; modifications: number; logo?: string | null; logo_dark?: string | null; hint?: HintInfo | null }
export const modelHref = (brand: string, model: string) => `/models/${encodeURIComponent(brand)}/${encodeURIComponent(model)}`;
export const brandHref = (brand: string) => `/models/${encodeURIComponent(brand)}`;

/** One model in a list: years, body and either prices from the catalogue or a note that specs are not added yet. */
export function ModelTile({ r, withBrand = false }: { r: ModelRow; withBrand?: boolean }) {
  return (
    <div className="tile-wrap"><Link className="model-tile" href={modelHref(r.brand, r.model)}>
      <b>{withBrand ? `${r.brand} ${r.model}` : r.model}</b>
      {r.alias && <span className="small muted">також: {r.alias}</span>}
      <span className="small muted">{span(r.year_from, r.year_to, r.in_production)}{r.bodies.length ? ` · ${r.bodies.map((x) => BODY[x] ?? x).join(", ")}` : ""}</span>
      {r.modifications
        ? <span className="small"><span className="num">{r.price_min === r.price_max ? <Money v={r.price_min} /> : <><Money v={r.price_min} /> – <Money v={r.price_max} /></>}</span> · модифікацій: {nf(r.modifications)}</span>
        : <span className="small muted">Характеристики ще не додані</span>}
    </Link>{r.hint && <Hint className="hint-icon" info={r.hint}><span className="sr-only">Про модель {r.model}</span></Hint>}</div>
  );
}

type Hit = { type: "brand" | "model"; brand: string; model?: string; score: number };

/**
 * What a person typed, in any spelling: «тойота прадо», «тойота 200», «хайлюкс», «octavia».
 * The name index (the same one as the pickers) finds brands and models; the closest ones are shown first,
 * a brand on its own lists that brand's models, and plain text matches follow.
 */
async function searchModels(q: string, specs: boolean): Promise<ModelRow[]> {
  const [rows, hits] = await Promise.all([
    api<ModelRow[]>(`/api/models${specs ? "?with_specs=true" : ""}`),
    api<Hit[]>(`/api/suggest?q=${encodeURIComponent(q)}&limit=30`).catch(() => [] as Hit[]),
  ]);
  const top = hits[0]?.score ?? 0;
  const close = hits.filter((h) => h.score >= top - 12 && h.score >= 50);
  const byKey = new Map(rows.map((r) => [`${r.brand}|${r.model}`, r]));
  const out: ModelRow[] = [];
  const seen = new Set<string>();
  const add = (r?: ModelRow) => { if (r && !seen.has(`${r.brand}|${r.model}`)) { seen.add(`${r.brand}|${r.model}`); out.push(r); } };
  close.filter((h) => h.type === "model").forEach((h) => add(byKey.get(`${h.brand}|${h.model}`)));
  if (!out.length) close.filter((h) => h.type === "brand").forEach((h) => rows.filter((r) => r.brand === h.brand).forEach(add));
  const low = q.toLowerCase();
  rows.filter((r) => `${r.brand} ${r.model} ${r.alias ?? ""}`.toLowerCase().includes(low)).forEach(add);
  return out.slice(0, 120);
}


export default async function Models({ searchParams }: { searchParams: Promise<{ q?: string; specs?: string; country?: string }> }) {
  const { q = "", specs, country = "" } = await searchParams;
  const brands = await api<BrandRow[]>("/api/brands");
  // countries with their number of makes, the biggest first: a row of chips above the makes
  const countries = Object.entries(brands.reduce<Record<string, number>>((m, b) => { if (b.country) m[b.country] = (m[b.country] ?? 0) + 1; return m; }, {}))
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], "uk"));
  const shownBrands = country ? brands.filter((b) => b.country === country) : brands;
  const query = q.trim();
  const found = query ? await searchModels(query, !!specs) : null;
  const totalModels = brands.reduce((n, b) => n + b.models, 0);
  const withSpecs = brands.reduce((n, b) => n + b.models_with_specs, 0);
  return (
    <>
      <div className="page-head art art-brands"><Eyebrow label="Довідник" stats={[[nf(brands.length), "марок"], [nf(totalModels), "моделей"]]} /><h1>Марки</h1>
        <p>Оберіть марку, щоб побачити всі її моделі й покоління. Усі моделі, що випускалися з 1990 року. Для {nf(withSpecs)} моделей у каталозі вже є модифікації з характеристиками, цінами й надійністю;
          для решти показано роки випуску й тип кузова, характеристики додаються поступово.</p></div>
      <ModelSearch q={q} specs={!!specs} country={country} />
      {found ? (
        <section className="stack">
          <div className="spread"><h2>Знайдено: {nf(found.length)}{found.length === 120 ? "+" : ""}</h2><Link href="/models">Усі марки</Link></div>
          {found.length ? <div className="model-grid">{found.map((r) => <ModelTile key={r.brand + r.model} r={r} withBrand />)}</div>
            : <p className="muted">Нічого не знайдено. Спробуйте коротший запит або іншу назву моделі.</p>}
          <MissingCar prefill={{ query: q }} label={found.length ? "Немає потрібної моделі? Повідомте нам" : "Не знайшли авто? Повідомте нам"} />
        </section>
      ) : (
        <section className="stack">
        <nav className="chips country-chips" aria-label="Країна марки">
          <Link className="chip" href="/models" aria-current={!country ? "true" : undefined}>Усі країни <span className="muted">{nf(brands.length)}</span></Link>
          {countries.map(([c, n]) => (
            <Link key={c} className="chip" href={`/models?country=${encodeURIComponent(c)}`} aria-current={country === c ? "true" : undefined}>{c} <span className="muted">{n}</span></Link>
          ))}
        </nav>
        {country && <p className="muted">{country}: {nf(shownBrands.length)} {plural(shownBrands.length, "марка", "марки", "марок")}. Країна — де марку засновано або де її головний офіс.</p>}
        <div className="brand-grid">
          {shownBrands.map((b) => (
            <div key={b.brand} className="tile-wrap"><Link className="model-tile brand-tile" href={brandHref(b.brand)}>
              <BrandMark logo={b.logo} logoDark={b.logo_dark} />
              <b>{b.brand}</b>
              <span className="small muted">{b.country ?? "—"}{b.alias ? ` · також ${b.alias}` : ""}</span>
              <span className="small">моделей: {nf(b.models)} · випускаються: {nf(b.models_in_production)}</span>
              <span className="small muted">з характеристиками: {nf(b.models_with_specs)}</span>
            </Link>{b.hint && <Hint className="hint-icon" info={b.hint}><span className="sr-only">Про марку {b.brand}</span></Hint>}</div>
          ))}
        </div>
        </section>
      )}
    </>
  );
}
