import type { Metadata } from "next";
import Link from "next/link";
import { Hint } from "@/components/Hint";
import { notFound } from "next/navigation";
import { ScoreBars } from "@/components/ScoreBars";
import { Gallery } from "@/components/Gallery";
import { api, ApiError } from "@/lib/api";
import { SITE_URL } from "@/lib/site";
import { ASSIST, BODY, DRIVE, FUEL, MARKET_OF, amountUnit, consUnit, isEV, nameOf, nf, thisYear, usd, years } from "@/lib/format";
import type { Car, Nhtsa } from "@/lib/types";
import { CarActions } from "./actions";
import { YearPicker } from "./year";
import { Residual } from "@/components/Residual";
import { ViewPing } from "@/components/ViewPing";
import { Reviews } from "@/components/Reviews";
import { Similar } from "@/components/Similar";
import { Money } from "@/components/Money";

async function getCar(slug: string): Promise<Car> {
  try {
    return await api<Car>(`/api/cars/${encodeURIComponent(slug)}`);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const c = await getCar((await params).slug);
  return {
    title: `${nameOf(c)} (${c.generation})`,
    description: `Характеристики, надійність і витрати на утримання ${nameOf(c)}.`,
    alternates: { canonical: `${SITE_URL}/cars/${c.slug}` },
  };
}

const ND = <span className="nd">Немає даних</span>;
const v = (x: number | null, u = "", d = 0) => (x != null ? `${nf(x, d)}${u ? " " + u : ""}` : ND);

function Section({ title, rows }: { title: string; rows: [string, React.ReactNode][] }) {
  return (
    <div>
      <h4 style={{ marginBottom: 6 }}>{title}</h4>
      <table><tbody>{rows.map(([k, val]) => <tr key={k}><th scope="row">{k}</th><td className="n">{val}</td></tr>)}</tbody></table>
    </div>
  );
}

export default async function CarPage({ params, searchParams }: {
  params: Promise<{ slug: string }>; searchParams: Promise<{ year?: string }>;
}) {
  const c = await getCar((await params).slug);
  const asked = Number((await searchParams).year);
  const year = c.years?.includes(asked) ? asked : null;
  // The API drops list prices when they are switched off for the public site.
  const showPrices = c.price != null || c.tco_5y != null;
  return (
    <div className="stack-lg">
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(c) }} />
      <div className="page-head art art-catalog" style={{ marginBottom: 0 }}>
        <p className="crumb"><Link href="/models">Марки</Link> › <Hint info={c.explain?.brand}>{c.brand}</Hint> › <Link href={`/models/${encodeURIComponent(c.brand)}/${encodeURIComponent(c.model)}`}>{c.model}</Link>{c.explain?.model && <Hint className="hint-icon-inline" info={c.explain.model}><span className="sr-only">Про модель {c.model}</span></Hint>} › <Hint info={c.explain?.generation}>{c.generation}</Hint> › {c.name}</p>
        <h1>{nameOf(c)}</h1>
        <p>{years(c)} · {FUEL[c.fuel]} · {BODY[c.body]} · {DRIVE[c.drive]} привід</p>
      </div>
      <div className="split">
        <div className="stack">
          <Gallery slug={c.slug} body={c.body} brand={c.brand} model={c.model} logo={c.brand_logo} logoDark={c.brand_logo_dark} alt={nameOf(c)} car={c.car_art} />
          <div className="row">{c.market && <span className={`mkt mkt-${c.market}`}>Ринок: {MARKET_OF[c.market]}</span>}<span className="small muted">Джерело: {c.source ?? "—"} · оновлено {c.updated_at ?? "—"}</span></div>
          <CarActions slug={c.slug} />
        </div>
        <div className="stack">
          <div className="stats">
            {showPrices && <div className="stat"><span className="label">Ціна ({year ?? c.year_ref ?? "—"} р.)</span><span className="big-num"><Money v={year ? c.price_by_year?.[String(year)] : c.price} /></span></div>}
            <div className="stat"><span className="label">Вартість 100 км</span><span className="big-num">{c.cost_per_100km != null ? `$${nf(c.cost_per_100km, 2)}` : "—"}</span></div>
            {showPrices
              ? <div className="stat"><span className="label">Володіння 5 років</span><span className="big-num"><Money v={c.tco_5y} /></span><span className="small muted">15 000 км на рік</span></div>
              : <div className="stat"><span className="label">Утримання на рік</span><span className="big-num"><Money v={c.running_per_year} /></span><span className="small muted">пальне, ТО, ремонти, ОСЦПВ · 15 000 км</span></div>}
          </div>
          <ScoreBars series={[{ color: "var(--accent)", scores: c.scores }]} showPrices={showPrices} />
          <p className="small muted">Оцінки 0–100. Надійність і комфорт — експертні індекси, решта — відносно автомобілів у каталозі.</p>
        </div>
      </div>
      <ViewPing slug={c.slug} />
      <YearPicker slug={c.slug} years={c.years ?? []} prices={c.price_by_year ?? {}} year={year} refYear={c.year_ref} showPrices={showPrices} />
      {(() => {
        const y = year ?? c.year_ref;
        const p = y ? c.price_by_year?.[String(y)] : null;
        return p && c.depreciation != null && y ? <Residual price={p} dep={c.depreciation} buyYear={thisYear()} carYear={y} /> : null;
      })()}
      <div className="panel spec-grid">
        <Section title="Двигун і трансмісія" rows={[["Двигун", c.explain?.engine ? <Hint info={c.explain.engine}>{c.explain.engine.title}</Hint> : FUEL[c.fuel]], ["Код двигуна", c.engine_code ? <Hint info={c.explain?.engine}>{c.engine_code}</Hint> : ND], ["Об’єм", c.displacement != null ? `${nf(c.displacement)} см³` : isEV(c) ? "— (електро)" : ND], ["Потужність", v(c.hp, "к.с.")], ["Крутний момент", v(c.torque, "Н·м")], ["КПП", c.transmission ? <Hint info={c.explain?.transmission}>{c.transmission}</Hint> : ND], ["Привід", <Hint info={c.explain?.drive}>{DRIVE[c.drive]}</Hint>]]} />
        <Section title="Динаміка й економічність" rows={[["0–100 км/год", v(c.acc, "с", 1)], ["Макс. швидкість", v(c.vmax, "км/год")], ["Витрата (паспорт)", v(c.cons_pass, consUnit(c), 1)], ["Витрата (реальна)", v(c.cons_real, consUnit(c), 1)], [isEV(c) ? "Батарея (корисна)" : "Бак", isEV(c) ? v(c.battery, "кВт·год") : v(c.tank, amountUnit(c), c.fuel === "hydrogen" ? 1 : undefined)], ["Запас ходу (реальний)", v(c.range_km, "км")]]} />
        <Section title="Кузов і габарити" rows={[["Кузов", <Hint info={c.explain?.body}>{BODY[c.body]}</Hint>], ["Покоління", <Hint info={c.explain?.generation}>{c.generation}</Hint>], ["Д × Ш × В", c.length ? `${nf(c.length)} × ${nf(c.width)} × ${nf(c.height)} мм` : ND], ["Колісна база", v(c.wheelbase, "мм")], ["Кліренс", v(c.clearance, "мм")], ["Багажник", v(c.trunk, "л")], ["Споряджена маса", c.weight != null && c.estimated?.includes("weight") ? <>≈ {nf(c.weight)} кг <span className="small muted">оцінка {c.weight_basis}</span></> : v(c.weight, "кг")]]} />
        <Section title="Безпека й ринок" rows={[["Euro NCAP", c.ncap != null ? <>{`${"★".repeat(c.ncap)}${"☆".repeat(5 - c.ncap)} (${c.ncap_year})`}{" "}
          {c.ncap_source?.startsWith("https://") ? <a className="small" href={c.ncap_source} target="_blank" rel="noopener noreferrer">euroncap.com</a>
            : c.ncap_reference ? <span className="small muted">довідково, не з офіційного джерела</span> : null}</> : ND], ["Подушки безпеки", v(c.airbags)], ["ТО на рік", c.maint_per_year != null ? (c.estimated?.includes("maint_per_year") ? <>≈ <Money v={c.maint_per_year} /> <span className="small muted">оцінка за класом</span></> : <Money v={c.maint_per_year} />) : ND], ["Знецінення на рік", c.depreciation != null ? `${nf(c.depreciation * 100, 1)} %` : ND], ["Ліквідність", c.liquidity ?? ND]]} />
      </div>
      {c.assists.length > 0 && (
        <div><h3 style={{ marginBottom: 8 }}>Асистенти водія</h3><div className="chips">{c.assists.map((a) => c.explain?.assists?.[a]
          ? <Hint key={a} className="chip" info={c.explain.assists[a]}>{ASSIST[a] ?? a}</Hint>
          : <span className="chip" key={a}>{ASSIST[a] ?? a}</span>)}</div></div>
      )}
      <Similar slug={c.slug} showPrices={showPrices} />
      <Reviews slug={c.slug} years={c.years ?? []} />
      <div className="stack">
        <h3>Типові несправності цієї модифікації</h3>
        {c.issues.length ? (
          <>
            <div className="tbl-wrap"><table>
              <thead><tr><th>Вузол</th><th>Частота</th><th className="n">Ремонт</th></tr></thead>
              <tbody>{c.issues.map((i) => <tr key={i.part}><td>{i.part}</td><td><span className={`pill ${i.frequency === "часто" ? "warn" : i.frequency === "іноді" ? "plain" : "good"}`}>{i.frequency}</span></td><td className="n">{i.cost ? <Money v={i.cost} /> : "—"}</td></tr>)}</tbody>
            </table></div>
            <p className="small muted">Рівень упевненості в оцінці надійності: <b>{c.reliability_confidence ?? "—"}</b>.{c.owners_reliability && <> Індекс враховує оцінки власників: {nf(c.owners_reliability.average, 1)} з 5 ({nf(c.owners_reliability.count)}).</>} Вартість ремонту орієнтовна, для незалежного СТО.</p>
          </>
        ) : <p>{ND}</p>}
      </div>
      {c.nhtsa && <OwnersComplaints n={c.nhtsa} />}
    </div>
  );
}

/** Owners' complaints and recalls in the US (NHTSA open data) for this generation. */
function OwnersComplaints({ n }: { n: Nhtsa }) {
  const years = n.years[0] === n.years[1] ? `${n.years[0]}` : `${n.years[0]}–${n.years[1]}`;
  return (
    <div className="stack">
      <h3>Скарги власників у США</h3>
      <p className="small muted">
        {nf(n.complaints)} скарг власників цього покоління (модельні роки {years}) до NHTSA, держрегулятора безпеки США.
        Це не частота поломок, бо невідомо, скільки авто продано, а лише те, на що власники скаржаться найчастіше.
      </p>
      {n.systems.length > 0 && (
        <div className="stack" style={{ gap: 4 }}>
          {n.systems.map((s) => (
            <div key={s.name} className="spread small">
              <span style={{ minWidth: 170 }}>{s.name}</span>
              <span className="bar" style={{ flex: 1, margin: "0 10px" }}><i style={{ width: `${Math.round(s.share * 100)}%` }} /></span>
              <span className="n">{Math.round(s.share * 100)} %</span>
            </div>
          ))}
        </div>
      )}
      {n.recalls_total > 0 && (
        <>
          <p className="small"><b>Відкличні кампанії: {nf(n.recalls_total)}</b> (безкоштовний ремонт у дилера; перевіряйте за VIN).</p>
          <ul className="small" style={{ margin: 0 }}>
            {n.recalls.map((r) => <li key={r.id}>{r.component} <span className="muted">— {r.id}, {r.year}</span></li>)}
          </ul>
        </>
      )}
      <p className="small muted">
        Джерело: <a href={n.page} target="_blank" rel="noopener noreferrer">nhtsa.gov</a> (відкриті дані уряду США). Стосується версій для ринку США.
      </p>
    </div>
  );
}

const FUEL_SCHEMA: Record<string, string> = { petrol: "Gasoline", diesel: "Diesel", hybrid: "Hybrid", electric: "Electric" };
const DRIVE_SCHEMA: Record<string, string> = { FWD: "FrontWheelDriveConfiguration", RWD: "RearWheelDriveConfiguration", AWD: "AllWheelDriveConfiguration" };

/** schema.org/Car for search engines. Only known values are included. */
function jsonLd(c: Car): string {
  const qv = (value: number | null, unitCode: string) => (value == null ? undefined : { "@type": "QuantitativeValue", value, unitCode });
  const data = {
    "@context": "https://schema.org",
    "@type": "Car",
    name: nameOf(c),
    brand: { "@type": "Brand", name: c.brand },
    model: `${c.model} ${c.generation}`,
    vehicleConfiguration: c.name,
    url: `${SITE_URL}/cars/${c.slug}`,
    image: c.photo ? `${SITE_URL}${c.photo.url}` : undefined,
    bodyType: BODY[c.body],
    fuelType: FUEL_SCHEMA[c.fuel],
    driveWheelConfiguration: DRIVE_SCHEMA[c.drive] ? `https://schema.org/${DRIVE_SCHEMA[c.drive]}` : undefined,
    vehicleTransmission: c.transmission ?? undefined,
    productionDate: c.year_from ? String(c.year_from) : undefined,
    vehicleEngine: c.hp != null || c.displacement != null
      ? { "@type": "EngineSpecification", enginePower: qv(c.hp, "BHP"), engineDisplacement: qv(c.displacement, "CMQ"), torque: qv(c.torque, "NU") }
      : undefined,
    accelerationTime: qv(c.acc, "SEC"),
    speed: qv(c.vmax, "KMH"),
    cargoVolume: qv(c.trunk, "LTR"),
    wheelbase: qv(c.wheelbase, "MMT"),
    offers: c.price != null ? { "@type": "AggregateOffer", priceCurrency: "USD", lowPrice: c.price, highPrice: c.price } : undefined,
  };
  // "<" is escaped so the payload can never close the script tag.
  return JSON.stringify(data).replace(/</g, "\\u003c");
}
