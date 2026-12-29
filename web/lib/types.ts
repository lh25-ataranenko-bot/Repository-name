export type Fuel = "petrol" | "diesel" | "hybrid" | "electric" | "hydrogen";
export type CategoryKey = "economy" | "dynamics" | "reliability" | "comfort" | "safety" | "practicality" | "tco";
export type Scores = Record<CategoryKey, number | null>;

export interface Issue { part: string; frequency: "часто" | "іноді" | "рідко"; cost: number }

export interface Car {
  /** with ?group=true: how many versions of this generation the card stands for, and a few of their names */
  group_count?: number;
  group_others?: string[];
  group_more?: { slug: string; name: string }[];
  explain?: Explain;
  slug: string;
  brand: string;
  model: string;
  generation: string;
  name: string;
  year_from: number | null;
  year_to: number | null;
  /** No end year in the catalogue: year_to is then the current year. */
  in_production?: boolean;
  year_ref: number | null;
  body: string;
  fuel: Fuel;
  engine_code: string | null;
  displacement: number | null;
  hp: number | null;
  torque: number | null;
  transmission: string | null;
  trans_type: string;
  hybrid_type?: string | null;
  drive: "FWD" | "RWD" | "AWD";
  acc: number | null;
  vmax: number | null;
  cons_pass: number | null;
  cons_real: number | null;
  tank: number | null;
  battery: number | null;
  length: number | null;
  width: number | null;
  height: number | null;
  wheelbase: number | null;
  clearance: number | null;
  weight: number | null;
  trunk: number | null;
  ncap: number | null;
  ncap_year: number | null;
  /** euroncap.com assessment page (or the public dataset) behind the rating; null for reference (demo) values */
  ncap_source?: string | null;
  /** a rating with no official source and not verified by an editor: shown as reference only */
  ncap_reference?: boolean;
  /** owners' complaints and safety recalls in the US for the generation (NHTSA open data) */
  nhtsa?: Nhtsa | null;
  airbags: number | null;
  assists: string[];
  comfort: number | null;
  reliability: number | null;
  reliability_confidence: string | null;
  /** Present when at least 3 owners rated reliability in published reviews; their ratings are mixed into reliability. */
  owners_reliability?: { count: number; average: number };
  reliability_expert?: number | null;
  reliability_confidence_expert?: string | null;
  maint_per_year: number | null;
  repair_per_year: number | null;
  /** Fields estimated where the catalogue has no data: yearly maintenance and repairs (by class), curb weight. */
  estimated?: string[];
  /** How an estimated curb weight was derived (when "weight" is in estimated). */
  weight_basis?: string;
  depreciation: number | null;
  liquidity: string | null;
  price: number | null;
  source: string | null;
  updated_at: string | null;
  status: "verified" | "partial" | "unverified";
  /** eu — Europe and Ukraine, us — the USA, both — sold in both, other — another market's domestic model */
  market?: "eu" | "us" | "both" | "other";
  issues: Issue[];
  scores: Scores;
  cost_per_100km: number | null;
  range_km: number | null;
  tco_5y: number | null;
  /** Yearly fuel, maintenance, repairs and other costs at 15 000 km, USD (no price-based items) */
  running_per_year?: number | null;
  photo?: CarPhotoRef | null;
  brand_logo?: string | null; // /api/art/logos/<make>.webp, the make's emblem; null when there is none
  brand_logo_dark?: string | null; // a light version of a dark emblem, for the dark theme
  car_art?: { url: string; w: number; h: number } | null; // /api/art/cars/<generation>.webp, a cut-out of this generation
  /** Present when a production year was requested */
  for_year?: number;
  price_for_year?: number | null;
  /** Detail endpoint only */
  years?: number[];
  price_by_year?: Record<string, number | null>;
}

export interface CarPhotoRef { url: string; width: number; height: number; author: string; license: string; source_url: string | null }
export interface CarPhoto { id: number; url: string; width: number; height: number; author: string; license: string; license_label: string; source_url: string | null; is_primary: boolean }

export interface Facets { brands: Record<string, string[]>; year_min: number | null; year_max: number | null }

export interface Meta {
  fuel: Record<string, string>;
  body: Record<string, string>;
  drive: Record<string, string>;
  trans: Record<string, string>;
  assists: Record<string, string>;
  status: Record<string, string>;
  categories: [CategoryKey, string][];
  presets: Record<string, { name: string; w: Record<CategoryKey, number> }>;
  env: Env;
  current_year: number;
}

export interface Env { petrol: number; diesel: number; kwh: number; rate: number; km: number; years: number; other: number; h2?: number; kasko?: boolean }

export interface CompareRow { label: string; values: (string | null)[]; best: number[]; same: boolean; hints?: (HintInfo | null)[]; lead?: string }
/** a plain-language explanation of a term (backend services/explain.py) */
export interface HintInfo { title: string; text: string; facts: string[]; label: string | null }
export interface Explain { transmission: HintInfo | null; engine: HintInfo | null; generation: HintInfo | null; body: HintInfo | null; drive: HintInfo | null; assists: Record<string, HintInfo>; brand?: HintInfo | null; model?: HintInfo | null }
export interface CompareResult {
  cars: Car[];
  table: { group: string; rows: CompareRow[] }[];
  summary: { slug: string; score: number | null; leads: string[]; weak: string[]; tco_5y: number | null }[];
  winner: string;
}

export interface TcoNumbers {
  P: number; F: number; M: number; R: number; I: number; O: number; S: number; C: number;
  credit: { principal: number; monthly_payment: number; interest_total: number; interest_in_period: number; balance_at_sale: number } | null;
  depreciation: number; total: number; per_month: number; per_km: number; years: number; km_per_year: number;
}
export interface TcoInputs { price: number | null; cons: number | null; maint: number | null; repair: number | null; ins: number | null; dep_pct: number | null }
export interface TcoResponse {
  env: Env;
  results: { slug: string; name: string; defaults: TcoInputs; consumption_real: boolean; estimated?: string[]; unit: string; year: number | null; year_ref: number | null; years: number[]; age?: number | null; result: TcoNumbers | null }[];
  comparison: { cheapest: string; most_expensive: string; difference: number } | null;
  missing: string[];
}

export interface Reason { kind: "plus" | "minus" | "note"; text: string }
export interface RatingResponse {
  weights: Record<CategoryKey, number>;
  ranked: { car: Car; score: number | null; used: number; reasons: Reason[] }[];
  matched: number;
  excluded: { slug: string; name: string; reasons: string[] }[];
  excluded_total: number;
}

export interface CheckResponse {
  car: { slug: string; name: string; price: number | null; year_ref: number | null };
  vin: { vin: string; maker: string | null; model_year: number | null; errors: string[]; notes: string[] } | null;
  market: { value: number; low: number; high: number; expected_km: number; mileage_adj: number } | null;
  verdict: { level: "good" | "warn" | "bad"; title: string; text: string; diff_pct: number } | null;
  warnings: string[];
  checklist: { general: string[]; specific: string[]; issues: string[]; questions: string[] };
  disclaimer: string;
}

export interface User { id: number; email: string; name: string; role: "user" | "editor" | "admin"; email_verified: boolean; email_notifications: boolean }

export interface GarageCar {
  id: number; name: string; start_km: number;
  modification: { slug: string; name: string } | null;
  total_uah: number; driven_km: number; current_km: number; per_km_uah: number | null;
  by_type: Record<string, number>;
  entries: { id: number; date: string; type: string; cost_uah: number; km: number; note: string }[];
  service: {
    interval_km: number; interval_months: number; last_km: number | null; last_date: string | null;
    due_km: number; due_date: string; km_left: number; days_left: number; status: "ok" | "soon" | "overdue";
  };
}

export interface TreeBrand {
  brand: string;
  models: { model: string; generations: { generation: string; modifications: { slug: string; name: string }[] }[] }[];
}

export interface VinCandidate {
  slug: string; brand: string; model: string; generation: string; name: string; year_from: number | null; year_to: number | null;
  year_ref: number | null; price: number | null; fuel: string; displacement: number | null; hp: number | null; drive: string | null;
  body: string; market?: string; score?: number;
}
export interface VinResult {
  vin: string; valid: boolean; errors: string[]; notes: string[]; brands: string[]; country: string | null; model_year: number | null;
  check_digit_ok: boolean | null; north_american: boolean; source: "vin" | "nhtsa" | "vin_tables";
  online: { make: string; model: string; trim: string | null; year: number | null; body: string | null; plant: string | null;
    details?: VinDetailGroup[]; error?: string | null } | null;
  /** the VIN split into its sections, with what each says about this car */
  parts?: { pos: string; code: string; part: "wmi" | "vds" | "check" | "year" | "plant" | "serial"; what: string; text: string }[];
  decoded: { brand: string; model: string | null; year: number | null; generation: string | null; displacement?: number | null;
    fuel?: string | null; hp?: number | null; drive?: string | null; trim?: string | null; body?: string | null } | null;
  candidates: VinCandidate[]; best: string | null; choose_model: string[]; choose_brand: string[]; model_options?: string[];
  descriptor?: VinDescriptor | null;
}
export interface VinDetailGroup { group: string; rows: { label: string; value: string }[] }
/** NHTSA's record of the model in the US for one model year (api.nhtsa.gov). */
export interface VinHistory {
  make: string; model: string; year: number; reachable: boolean;
  recalls: { campaign: string; date: string | null; component: string; component_en: string | null; summary: string | null;
    consequence: string | null; remedy: string | null; ota: boolean; park_it: boolean; park_outside: boolean }[] | null;
  complaints: { count: number; top: { component: string; count: number }[]; crashes: number; fires: number; injuries: number } | null;
  ratings: { vehicle: string | null; overall: number | null; front: number | null; side: number | null; rollover: number | null; rollover_risk: number | null }[];
}
/** What the maker's code tables say about positions 4–9 of the VIN. */
export interface VinDescriptor {
  models: { brand: string; model: string; generation: string | null; years: [number, number | null] | null }[];
  engine: { cc?: number; hp?: number; fuel?: string } | null; engines: { cc?: number; hp?: number; fuel?: string }[];
  body: string | null; drive: string | null; lines: { pos: string; code: string; what: string; text: string }[];
}
export interface MoneyLine { label: string; how?: string; usd: number; eur?: number; uah?: number }
export interface Landed {
  bid: number; fees: number; fee_lines: MoneyLine[]; delivery: number; delivery_lines: MoneyLine[]; delivery_days: string;
  customs: number; customs_lines: (MoneyLine & { key: string })[]; other: number; total: number;
}
export interface AuctionResult {
  car: VinCandidate; year: number; km: number; region: string; auction: string;
  market: { value: number; low: number; high: number } | null;
  winning: { low: number; high: number; us_value: number; damage: string; total_low: number; total_high: number } | null;
  recommended: { bid: number; target_total: number; total: number | null } | null;
  current: Landed | null; example: Landed | null; verdict: { tone: "good" | "bad"; kind: "over" | "room"; amount: number } | null;
  notes: string[]; warnings: string[]; links: { label: string; url: string }[]; disclaimer: string;
}

export interface Nhtsa {
  complaints: number;
  years: [number, number];
  crash: number;
  fire: number;
  systems: { name: string; share: number }[];
  recalls_total: number;
  recalls: { id: string; year: number; component: string }[];
  page: string;
}
