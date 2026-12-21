import type { Car } from "./types";

export const nf = (n: number | null | undefined, d = 0) =>
  n == null || !Number.isFinite(n)
    ? "—"
    : n.toLocaleString("uk-UA", { minimumFractionDigits: d, maximumFractionDigits: d });

export type Currency = "USD" | "EUR" | "UAH";
export type Market = "all" | "eu" | "us";
export const CURRENCIES: [Currency, string, string][] = [["USD", "$", "Долар"], ["EUR", "€", "Євро"], ["UAH", "₴", "Гривня"]];
export const MARKETS: [Market, string][] = [["all", "Усі"], ["eu", "Європа"], ["us", "Америка"]];
/** Market label of a modification for cards and car pages. */
export const MARKET_OF: Record<string, string> = { eu: "Європа", us: "США", both: "Європа і США", other: "Інший ринок" };

/** Prices in the catalogue are in US dollars; the store sets the currency the visitor chose and the rates. */
const fx = { currency: "USD" as Currency, usd_uah: 41.6, eur_uah: 48.3 };
export function setFx(currency: Currency, usd_uah?: number, eur_uah?: number) {
  fx.currency = currency;
  if (usd_uah) fx.usd_uah = usd_uah;
  if (eur_uah) fx.eur_uah = eur_uah;
}
export const fxRates = () => ({ ...fx });
/** Converts US dollars into the chosen currency. */
export const convert = (n: number, to: Currency = fx.currency) =>
  to === "UAH" ? n * fx.usd_uah : to === "EUR" ? (n * fx.usd_uah) / fx.eur_uah : n;
/** A price given in US dollars, shown in the currency the visitor chose: $12 300, €10 600 or 512 000 ₴. */
export const usd = (n: number | null | undefined, to: Currency = fx.currency) => {
  if (n == null || !Number.isFinite(n)) return "—";
  const v = convert(n, to);
  const sign = v < 0 ? "−" : "";
  const round = to === "UAH" ? Math.round(Math.abs(v) / 100) * 100 : Math.round(Math.abs(v));
  return to === "UAH" ? `${sign}${nf(round)} ₴` : `${sign}${to === "EUR" ? "€" : "$"}${nf(round)}`;
};
/** A sum typed in the chosen currency, back in US dollars (what the API works with). */
export const toUsd = (n: number, from: Currency = fx.currency) =>
  from === "UAH" ? n / fx.usd_uah : from === "EUR" ? (n * fx.eur_uah) / fx.usd_uah : n;
export const curSign = (to: Currency = fx.currency) => (to === "EUR" ? "€" : to === "UAH" ? "₴" : "$");

export const nameOf = (c: Pick<Car, "brand" | "model" | "name">) => `${c.brand} ${c.model} ${c.name}`;
export const shortOf = (c: Pick<Car, "model" | "name">) => `${c.model} ${c.name}`;
/** The catalogue covers cars from this year to next year (new model years are sold in advance). */
export const MIN_YEAR = 1990;
export const thisYear = () => new Date().getFullYear();
/** «2018–2021», or «2021–досі» for a modification still in production. */
export const span = (from: number | null | undefined, to: number | null | undefined, inProduction?: boolean) =>
  from ? `${from}–${inProduction ? "досі" : to ?? "—"}` : "—";
export const years = (c: Pick<Car, "year_from" | "year_to" | "in_production">) => span(c.year_from, c.year_to, c.in_production);
export const isEV = (c: Pick<Car, "fuel">) => c.fuel === "electric";
// what consumption and the tank are measured in: kWh for EVs, kilograms for hydrogen, litres otherwise
export const amountUnit = (c: Pick<Car, "fuel">) => (isEV(c) ? "кВт·год" : c.fuel === "hydrogen" ? "кг" : "л");
export const consUnit = (c: Pick<Car, "fuel">) => `${amountUnit(c)}/100 км`;
export const yearsWord = (y: number) => (y === 1 ? "рік" : y < 5 ? "роки" : "років");

export const COLORS = ["var(--c1)", "var(--c2)", "var(--c3)", "var(--c4)", "var(--c5)"];

export const FUEL: Record<string, string> = { petrol: "Бензин", diesel: "Дизель", hybrid: "Гібрид", electric: "Електро", hydrogen: "Водень" };
/** Kinds of hybrid, as the API reads them from the modification (see catalog.hybrid_type). */
export const HYBRID_TYPES: Record<string, string> = {
  mhev: "М’який гібрид (MHEV)", parallel: "Повний паралельний (HEV з АКП, DSG/DCT)", series: "Повний послідовно-паралельний (HEV, e-CVT)",
  phev: "Плагін-гібрид (PHEV, заряджається від розетки)", erev: "З подовжувачем запасу ходу (EREV)",
};
export const BODY: Record<string, string> = { sedan: "Седан", liftback: "Ліфтбек", crossover: "Кросовер", hatch: "Хетчбек", wagon: "Універсал", minivan: "Мінівен", van: "Фургон", pickup: "Пікап", coupe: "Купе", cabrio: "Кабріолет / родстер" };
export const DRIVE: Record<string, string> = { FWD: "Передній", RWD: "Задній", AWD: "Повний" };
export const ASSIST: Record<string, string> = {
  AEB: "Автоматичне гальмування", LKA: "Утримання смуги", ACC: "Адаптивний круїз",
  BSM: "Контроль сліпих зон", RCTA: "Попередження при виїзді заднім ходом",
};
export const STATUS: Record<string, [string, string]> = {
  verified: ["Перевірено", "good"], partial: ["Частково перевірено", "warn"], unverified: ["Не перевірено", "bad"],
};
export const CATS: [import("./types").CategoryKey, string][] = [
  ["economy", "Економічність"], ["dynamics", "Динаміка"], ["reliability", "Надійність"], ["comfort", "Комфорт"],
  ["safety", "Безпека"], ["practicality", "Практичність"], ["tco", "Вартість володіння"],
];
/** Category labels as shown: without catalogue prices the "tco" score counts only the yearly running costs. */
export const catsFor = (showPrices: boolean): typeof CATS =>
  showPrices ? CATS : CATS.map(([k, l]) => [k, k === "tco" ? "Витрати на утримання" : l]);
export const PRESETS: Record<string, string> = {
  balanced: "Збалансовано", city: "Місто", highway: "Траса", family: "Сім’я", sport: "Активне водіння", budget: "Мінімальні витрати",
  offroad: "Бездоріжжя", travel: "Подорожі", work: "Робота й вантажі", first: "Перше авто",
};
/** Filters a purpose turns on in the quick pick (shown in the form, and the person can change them). */
export const PRESET_FILTERS: Record<string, { drive?: string; min_clearance?: number }> = { offroad: { drive: "AWD", min_clearance: 180 } };
/** Kinds of automatic gearbox, as stored in trans_type. */
export const AUTO_TYPES: Record<string, string> = {
  auto: "Класичний автомат (гідротрансформатор)", robot: "Робот (DSG / DCT)", cvt: "Варіатор (CVT)", reducer: "Редуктор (електромобілі)",
};

export const ACTION: Record<string, string> = {
  create: "Створення", update: "Зміна", review: "Перевірка", import: "Імпорт", delete: "Видалення", role: "Роль",
};
/** Change-log values are stored raw; show statuses and roles in words. */
export const logValue = (field: string | null, v: string | null) => {
  if (v == null) return "—";
  if (field === "status") return STATUS[v]?.[0] ?? v;
  return ({ user: "Користувач", editor: "Редактор", admin: "Адміністратор" } as Record<string, string>)[v] ?? v;
};

/** Ukrainian plural: plural(1, "модель", "моделі", "моделей") → "модель"; 3 → "моделі"; 5, 11, 12 → "моделей". */
export const plural = (n: number, one: string, few: string, many: string) => {
  const t = Math.abs(n) % 100, u = t % 10;
  return t >= 11 && t <= 14 ? many : u === 1 ? one : u >= 2 && u <= 4 ? few : many;
};
