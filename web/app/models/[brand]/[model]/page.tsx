import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ModelGenerations } from "@/components/ModelGenerations";
import { MissingCar } from "@/components/MissingCar";
import { api, ApiError } from "@/lib/api";
import { BODY, FUEL, span, nf } from "@/lib/format";
import type { Car, HintInfo } from "@/lib/types";
import { Hint } from "@/components/Hint";
import { brandHref, modelHref, type ModelRow } from "../../page";
import { Money } from "@/components/Money";

interface ModelPage extends ModelRow {
  generations_list: { generation: string; year_from: number; year_to: number; in_production?: boolean; modifications: Car[]; hint?: HintInfo | null }[];
  brand_hint?: HintInfo | null;
  most_reliable: string | null;
  cheapest_to_own: string | null;
  other_models: string[];
}

type Gen = ModelPage["generations_list"][number];
const nums = (g: Gen, f: (c: Car) => number | null | undefined) => g.modifications.map(f).filter((v): v is number => v != null);
const fuels = (g: Gen) => new Set(g.modifications.map((c) => c.fuel));
const FUEL_GAIN: Record<string, string> = { hybrid: "з’явився гібрид", electric: "з’явилась електроверсія", diesel: "з’явився дизель", lpg: "з’явилось ГБО" };
const FUEL_LOSS: Record<string, string> = { diesel: "без дизеля", petrol: "без бензинових версій", hybrid: "без гібрида" };

/** What a generation changed against the one before it, from the versions in the catalogue: power, economy, fuels, gearbox, reliability. */
function changes(prev: Gen, cur: Gen): string[] {
  const out: string[] = [];
  const hp0 = nums(prev, (c) => c.hp), hp1 = nums(cur, (c) => c.hp);
  if (hp0.length && hp1.length) {
    const a = Math.max(...hp0), b = Math.max(...hp1);
    if (b - a >= 10) out.push(`потужніше: до ${b} к.с. (було ${a})`);
    else if (a - b >= 10) out.push(`слабше: до ${b} к.с. (було ${a})`);
  }
  const fp = fuels(prev), fc = fuels(cur);
  fc.forEach((f) => { if (!fp.has(f) && FUEL_GAIN[f]) out.push(FUEL_GAIN[f]); });
  fp.forEach((f) => { if (!fc.has(f) && FUEL_LOSS[f] && fc.size) out.push(FUEL_LOSS[f]); });
  // plug-in hybrids' official figures count the battery, so only cars that burn fuel all the time are compared
  const ice = (c: Car) => (c.fuel === "electric" || c.hybrid_type === "phev" || c.hybrid_type === "erev" ? null : c.cons_real ?? c.cons_pass);
  const l0 = nums(prev, ice), l1 = nums(cur, ice);
  if (l0.length && l1.length) {
    const a = Math.min(...l0), b = Math.min(...l1);
    if (a - b >= 0.3) out.push(`економніше: від ${b.toFixed(1)} л (було ${a.toFixed(1)})`);
    else if (b - a >= 0.3) out.push(`більша витрата: від ${b.toFixed(1)} л (було ${a.toFixed(1)})`);
  }
  const man0 = prev.modifications.some((c) => c.trans_type === "manual"), man1 = cur.modifications.some((c) => c.trans_type === "manual");
  if (man0 && !man1 && cur.modifications.length) out.push("лише автомат");
  const r0 = nums(prev, (c) => c.reliability), r1 = nums(cur, (c) => c.reliability);
  if (r0.length && r1.length) {
    const a = r0.reduce((x, y) => x + y, 0) / r0.length, b = r1.reduce((x, y) => x + y, 0) / r1.length;
    if (b - a >= 3) out.push(`надійніше в середньому (${Math.round(b)}/100 проти ${Math.round(a)})`);
    else if (a - b >= 3) out.push(`менш надійне в середньому (${Math.round(b)}/100 проти ${Math.round(a)})`);
  }
  return out;
}

async function load(brand: string, model: string): Promise<ModelPage> {
  try {
    return await api<ModelPage>(`/api/models/${encodeURIComponent(brand)}/${encodeURIComponent(model)}`);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
}

type Params = Promise<{ brand: string; model: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const { brand, model } = await params;
  const b = decodeURIComponent(brand), m = decodeURIComponent(model);
  return { title: `${b} ${m}: покоління й модифікації`, description: `Усі покоління ${b} ${m}: роки випуску, двигуни, ціни, надійність.` };
}

export default async function Model({ params }: { params: Params }) {
  const { brand, model } = await params;
  const d = await load(decodeURIComponent(brand), decodeURIComponent(model));
  const all = d.generations_list.flatMap((g) => g.modifications);
  const pick = (slug: string | null) => all.find((c) => c.slug === slug);
  const reliable = pick(d.most_reliable), cheap = pick(d.cheapest_to_own);
  const total = Math.max(1, (d.year_to ?? 0) - (d.year_from ?? 0) + 1);

  return (
    <div className="stack-lg">
      <div className="page-head art art-brands" style={{ marginBottom: 0 }}>
        <p className="crumb"><Link href="/models">Марки</Link> › <Link href={brandHref(d.brand)}>{d.brand}</Link>{d.brand_hint && <Hint className="hint-icon-inline" info={d.brand_hint}><span className="sr-only">Про марку {d.brand}</span></Hint>} › {d.model}</p>
        <h1><Hint info={d.hint}>{d.brand} {d.model}</Hint></h1>
        <p>{span(d.year_from, d.year_to, d.in_production)}{d.years_note ? ` (${d.years_note})` : ""}
          {d.alias ? ` · також відома як ${d.alias}` : ""}
          {d.modifications ? <> · поколінь у каталозі: {nf(d.generations)} · модифікацій: {nf(d.modifications)} · {[...new Set(all.map((c) => FUEL[c.fuel]))].join(", ")}</>
            : d.bodies.length ? ` · ${d.bodies.map((x) => BODY[x] ?? x).join(", ")}` : ""}</p>
        {d.wikidata && <p className="small muted">Назву й роки звірено з <a href={`https://www.wikidata.org/wiki/${d.wikidata}`} rel="noopener" target="_blank">Wikidata ({d.wikidata})</a>.</p>}
      </div>
      {!d.modifications && (
        <div className="notice info stack">
          <b>Характеристики цієї моделі ще не додані</b>
          <span>У довіднику є роки випуску й тип кузова. Двигуни, витрата, надійність і ціни з’являться, коли редактори додадуть модифікації.
            Поки що можна переглянути інші моделі {d.brand} або схожі авто в каталозі.</span>
          <div className="row"><Link className="btn btn-sm" href={brandHref(d.brand)}>Усі моделі {d.brand}</Link><Link className="btn btn-sm" href="/catalog">Каталог з характеристиками</Link></div>
          <MissingCar prefill={{ brand: d.brand, model: d.model }} label={`Попросити додати характеристики ${d.model}`} />
        </div>
      )}

      {d.modifications > 0 && <>
      <div className="stats">
        {d.price_min != null && <div className="stat"><span className="label">Ціни</span><span className="big-num">{d.price_min === d.price_max ? <Money v={d.price_min} /> : <><Money v={d.price_min} /> – <Money v={d.price_max} /></>}</span><span className="small muted">за роком, до якого належить ціна</span></div>}
        {reliable && <div className="stat"><span className="label">Найнадійніша версія</span><Link href={`/cars/${reliable.slug}`}><b>{reliable.generation} · {reliable.name}</b></Link><span className="small muted">надійність {reliable.reliability}/100</span></div>}
        {cheap && <div className="stat"><span className="label">Найдешевша у володінні</span><Link href={`/cars/${cheap.slug}`}><b>{cheap.generation} · {cheap.name}</b></Link><span className="small muted">{cheap.tco_5y != null ? <><Money v={cheap.tco_5y} /> за 5 років</> : <><Money v={cheap.running_per_year} /> на рік</>}</span></div>}
      </div>

      <section className="panel stack">
        <h3>Покоління на шкалі років</h3>
        <div className="timeline" role="list">
          {d.generations_list.map((g, gi) => {
            const prev = gi > 0 ? d.generations_list[gi - 1] : null;
            const diff = prev && prev.modifications.length && g.modifications.length ? changes(prev, g) : [];
            return (
            <div key={g.generation} className="tl-row" role="listitem">
              <a className="small" href={`#gen-${g.generation.replace(/\W+/g, "-")}`}><b>{g.generation}</b></a>
              <div className="tl-track">
                <span className="tl-bar" style={{ left: `${((g.year_from - (d.year_from ?? 0)) / total) * 100}%`, width: `${((g.year_to - g.year_from + 1) / total) * 100}%` }}>
                  {span(g.year_from, g.year_to, g.in_production)}
                </span>
              </div>
              {diff.length > 0 && <p className="tl-diff"><span className="muted">Порівняно з {prev!.generation}:</span> {diff.map((t) => <span key={t} className="tl-chip">{t}</span>)}</p>}
            </div>
            );
          })}
          <div className="tl-row"><span /><div className="tl-axis"><span>{d.year_from}</span><span>{d.in_production ? "досі" : d.year_to}</span></div></div>
        </div>
      </section>

      <ModelGenerations brand={d.brand} model={d.model} generations={d.generations_list} />
      </>}

      {d.other_models.length > 0 && (
        <section className="stack"><h3>Інші моделі {d.brand}</h3>
          <div className="chips">{d.other_models.map((m) => <Link key={m} className="chip" href={modelHref(d.brand, m)}>{m}</Link>)}</div>
        </section>
      )}
      {d.modifications > 0 && <div className="row"><span className="small muted">Немає потрібної версії {d.model}?</span><MissingCar compact prefill={{ brand: d.brand, model: d.model }} label="Повідомте нам" /></div>}
      <p className="small muted">Дані каталогу демонстраційні.</p>
    </div>
  );
}
