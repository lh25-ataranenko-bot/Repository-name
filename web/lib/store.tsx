"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, setToken, setUnauthorizedHandler } from "./api";
import { setFx, type Currency, type Market } from "./format";

/** UAH for one dollar and one euro; source "nbu" is the official rate of the National Bank of Ukraine for `date`. */
export interface Fx { usd_uah: number; eur_uah: number; date: string | null; source: string }
import type { User } from "./types";

interface Store {
  compare: string[];
  toggleCompare: (slug: string) => void;
  setCompare: (slugs: string[]) => void;
  /** Production year chosen per car in comparison and TCO */
  years: Record<string, number>;
  setYear: (slug: string, year: number | null) => void;
  favs: string[];
  toggleFav: (slug: string) => void;
  user: User | null;
  signIn: (token: string, user: User) => void;
  signOut: () => void;
  updateUser: (user: User) => void;
  toast: (msg: string) => void;
  ready: boolean;
  /** Currency prices are shown in; the catalogue stores US dollars. */
  currency: Currency;
  setCurrency: (c: Currency) => void;
  /** Market the catalogue shows: all, Europe (with Ukraine) or the USA. */
  market: Market;
  setMarket: (m: Market) => void;
  fx: Fx;
  /** False while catalogue prices are hidden (new-car list prices mislead for used cars): no budgets, the user types prices. */
  showPrices: boolean;
}

const Ctx = createContext<Store | null>(null);
const KEY = "autowise-web-v1";
const DEFAULT_COMPARE = ["toyota-camry-xv70", "vw-passat-b8-20tdi", "bmw-f30-320d-xdrive"];

function read(): { compare?: string[]; favs?: string[]; token?: string; user?: User; years?: Record<string, number>; currency?: Currency; market?: Market } {
  try {
    return JSON.parse(localStorage.getItem(KEY) || "{}");
  } catch {
    return {};
  }
}
function write(patch: object) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ ...read(), ...patch }));
  } catch {
    /* storage blocked */
  }
}

export function StoreProvider({ children }: { children: ReactNode }) {
  const [compare, setCompareState] = useState<string[]>(DEFAULT_COMPARE);
  const [favs, setFavs] = useState<string[]>([]);
  const [years, setYears] = useState<Record<string, number>>({});
  const [user, setUser] = useState<User | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [ready, setReady] = useState(false);
  const [currency, setCurrencyState] = useState<Currency>("USD");
  const [market, setMarketState] = useState<Market>("all");
  const [fx, setFxState] = useState<Fx>({ usd_uah: 41.6, eur_uah: 48.3, date: null, source: "default" });
  const [showPrices, setShowPrices] = useState(false);
  // The formatter reads a module-level setting; set it while rendering so children format in the new currency.
  setFx(currency, fx.usd_uah, fx.eur_uah);

  const toast = useCallback((m: string) => {
    setMsg(m);
    setTimeout(() => setMsg((cur) => (cur === m ? null : cur)), 2600);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler((m) => {
      setToken(null);
      setUser(null);
      write({ token: undefined, user: undefined });
      toast(m);
    });
    const s = read();
    if (s.compare) setCompareState(s.compare);
    if (s.favs) setFavs(s.favs);
    if (s.years) setYears(s.years);
    if (s.currency && ["USD", "EUR", "UAH"].includes(s.currency)) setCurrencyState(s.currency);
    if (s.market && ["all", "eu", "us"].includes(s.market)) setMarketState(s.market);
    api<{ fx?: Fx; show_prices?: boolean }>("/api/meta").then((m) => {
      if (m.fx) setFxState(m.fx);
      setShowPrices(!!m.show_prices);
    }).catch(() => null);
    if (s.token && s.user) {
      setToken(s.token);
      setUser(s.user);
      api<User>("/api/me").then((u) => { setUser(u); write({ user: u }); }).catch(() => null);
      // A rejected session (401) signs out through the unauthorized handler above; any other failure (server
      // busy, rate limit, no connection) keeps the user signed in with the favourites saved on this device.
      api<string[]>("/api/me/favorites").then(setFavs).catch(() => null);
    }
    setReady(true);
  }, []);

  // The official NBU rate changes once a banking day: check it every 30 minutes and when the tab comes back.
  useEffect(() => {
    const load = () => api<Fx>("/api/fx").then((r) => setFxState((cur) =>
      cur.usd_uah === r.usd_uah && cur.eur_uah === r.eur_uah && cur.date === r.date ? cur : r)).catch(() => null);
    const t = setInterval(load, 30 * 60 * 1000);
    const vis = () => { if (document.visibilityState === "visible") load(); };
    document.addEventListener("visibilitychange", vis);
    return () => { clearInterval(t); document.removeEventListener("visibilitychange", vis); };
  }, []);

  const setCompare = (slugs: string[]) => {
    setCompareState(slugs);
    write({ compare: slugs });
  };

  const toggleCompare = (slug: string) => {
    if (compare.includes(slug)) {
      setCompare(compare.filter((s) => s !== slug));
      toast("Прибрано з порівняння");
    } else if (compare.length >= 5) {
      toast("Порівнювати можна до 5 автомобілів. Приберіть один зі списку.");
    } else {
      setCompare([...compare, slug]);
      toast(`Додано до порівняння (${compare.length + 1}/5)`);
    }
  };

  const toggleFav = (slug: string) => {
    const on = favs.includes(slug);
    const next = on ? favs.filter((s) => s !== slug) : [...favs, slug];
    setFavs(next);
    write({ favs: next });
    toast(on ? "Прибрано з обраного" : "Додано в обране");
    if (user) api(`/api/me/favorites/${slug}`, { method: on ? "DELETE" : "PUT" }).catch(() => toast("Не вдалося зберегти обране на сервері"));
  };

  const signIn = (token: string, u: User) => {
    setToken(token);
    setUser(u);
    write({ token, user: u });
    // merge favourites collected before sign-in
    Promise.all(favs.map((s) => api(`/api/me/favorites/${s}`, { method: "PUT" }).catch(() => null)))
      .then(() => api<string[]>("/api/me/favorites"))
      .then((f) => {
        setFavs(f);
        write({ favs: f });
      })
      .catch(() => null);
  };

  const setYear = (slug: string, year: number | null) => {
    const next = { ...years };
    if (year) next[slug] = year;
    else delete next[slug];
    setYears(next);
    write({ years: next });
  };

  const setCurrency = (c: Currency) => { setCurrencyState(c); write({ currency: c }); };
  const setMarket = (m: Market) => { setMarketState(m); write({ market: m }); };

  const updateUser = (u: User) => {
    setUser(u);
    write({ user: u });
  };

  const signOut = () => {
    setToken(null);
    setUser(null);
    write({ token: undefined, user: undefined });
    toast("Ви вийшли з облікового запису");
  };

  return (
    <Ctx.Provider value={{ compare, toggleCompare, setCompare, years, setYear, favs, toggleFav, user, signIn, signOut, updateUser, toast, ready, currency, setCurrency, market, setMarket, fx, showPrices }}>
      {children}
      {msg && (
        <div className="toast" role="status">
          {msg}
        </div>
      )}
    </Ctx.Provider>
  );
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error("useStore outside StoreProvider");
  return s;
}
