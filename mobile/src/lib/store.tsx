import AsyncStorage from "@react-native-async-storage/async-storage";
import * as SecureStore from "expo-secure-store";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { AppState, Platform } from "react-native";
import { api, ApiError, setToken, setUnauthorizedHandler } from "./api";
import { setFx, type Currency, type Market } from "./format";
import type { User } from "./types";

interface Store {
  ready: boolean;
  compare: string[];
  toggleCompare: (slug: string) => string;
  setCompare: (slugs: string[]) => void;
  /** Production year chosen per car in comparison and TCO */
  years: Record<string, number>;
  setYear: (slug: string, year: number | null) => void;
  favs: string[];
  toggleFav: (slug: string) => void;
  user: User | null;
  signIn: (token: string, user: User) => Promise<void>;
  signOut: () => Promise<void>;
  updateUser: (user: User) => void;
  /** Currency prices are shown in; the catalogue stores US dollars. */
  currency: Currency;
  setCurrency: (c: Currency) => void;
  /** Market the catalogue shows: all, Europe (with Ukraine) or the USA. */
  market: Market;
  setMarket: (m: Market) => void;
  /** UAH for one dollar and one euro; source "nbu" is the official rate of the National Bank of Ukraine for `date`. */
  fx: { usd_uah: number; eur_uah: number; date?: string | null; source?: string };
  /** Whether the API shows catalogue list prices (off by default: they mislead for used cars). */
  showPrices: boolean;
}

const Ctx = createContext<Store | null>(null);
const KEY = "autowise-mobile-v1";
const TOKEN_KEY = "autowise-token";
const DEFAULT_COMPARE = ["toyota-camry-xv70", "vw-passat-b8-20tdi", "bmw-f30-320d-xdrive"];

// The token goes to the OS keychain; on web (dev preview only) SecureStore is unavailable.
const secure = {
  get: () => (Platform.OS === "web" ? AsyncStorage.getItem(TOKEN_KEY) : SecureStore.getItemAsync(TOKEN_KEY)),
  set: (v: string) => (Platform.OS === "web" ? AsyncStorage.setItem(TOKEN_KEY, v) : SecureStore.setItemAsync(TOKEN_KEY, v)),
  del: () => (Platform.OS === "web" ? AsyncStorage.removeItem(TOKEN_KEY) : SecureStore.deleteItemAsync(TOKEN_KEY)),
};

export function StoreProvider({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [compare, setCompareState] = useState<string[]>(DEFAULT_COMPARE);
  const [favs, setFavs] = useState<string[]>([]);
  const [years, setYears] = useState<Record<string, number>>({});
  const [user, setUser] = useState<User | null>(null);
  const [currency, setCurrencyState] = useState<Currency>("USD");
  const [market, setMarketState] = useState<Market>("all");
  const [fx, setFxState] = useState<Store["fx"]>({ usd_uah: 41.6, eur_uah: 48.3, date: null, source: "default" });
  const [showPrices, setShowPrices] = useState(false);
  // The formatter reads a module-level setting; set it while rendering so children format in the new currency.
  setFx(currency, fx.usd_uah, fx.eur_uah);

  const persist = (patch: object) =>
    AsyncStorage.getItem(KEY)
      .then((s) => AsyncStorage.setItem(KEY, JSON.stringify({ ...JSON.parse(s || "{}"), ...patch })))
      .catch(() => null);

  // The official NBU rate changes once a banking day: check it every 30 minutes and when the app comes back.
  useEffect(() => {
    const load = () => api<Store["fx"]>("/api/fx").then((r) => setFxState((cur) =>
      cur.usd_uah === r.usd_uah && cur.eur_uah === r.eur_uah && cur.date === r.date ? cur : r)).catch(() => null);
    const t = setInterval(load, 30 * 60 * 1000);
    const sub = AppState.addEventListener("change", (st) => { if (st === "active") load(); });
    return () => { clearInterval(t); sub.remove(); };
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setToken(null);
      setUser(null);
      persist({ user: undefined });
      secure.del().catch(() => null);
    });
    (async () => {
      try {
        const s = JSON.parse((await AsyncStorage.getItem(KEY)) || "{}");
        if (s.compare) setCompareState(s.compare);
        if (s.favs) setFavs(s.favs);
        if (s.years) setYears(s.years);
        if (["USD", "EUR", "UAH"].includes(s.currency)) setCurrencyState(s.currency);
        if (["all", "eu", "us"].includes(s.market)) setMarketState(s.market);
        api<{ fx?: Store["fx"]; show_prices?: boolean }>("/api/meta").then((m) => { if (m.fx) setFxState(m.fx); setShowPrices(!!m.show_prices); }).catch(() => null);
        const t = await secure.get();
        if (t) {
          setToken(t);
          // The saved profile lets the app work offline; the server copy replaces it when reachable.
          if (s.user) setUser(s.user);
          try {
            const u = await api<User>("/api/me");
            setUser(u);
            persist({ user: u });
            setFavs(await api<string[]>("/api/me/favorites"));
          } catch (e) {
            // Sign out only when the server rejected the session, not when it was unreachable.
            if (e instanceof ApiError && e.status === 401) {
              setToken(null);
              setUser(null);
              persist({ user: undefined });
              await secure.del();
            }
          }
        }
      } finally {
        setReady(true);
      }
    })();
  }, []);

  const setCompare = (slugs: string[]) => {
    setCompareState(slugs);
    persist({ compare: slugs });
  };
  const toggleCompare = (slug: string) => {
    if (compare.includes(slug)) {
      setCompare(compare.filter((s) => s !== slug));
      return "Прибрано з порівняння";
    }
    if (compare.length >= 5) return "Порівнювати можна до 5 автомобілів. Приберіть один зі списку.";
    setCompare([...compare, slug]);
    return `Додано до порівняння (${compare.length + 1}/5)`;
  };
  const setYear = (slug: string, year: number | null) => {
    const next = { ...years };
    if (year) next[slug] = year;
    else delete next[slug];
    setYears(next);
    persist({ years: next });
  };
  const toggleFav = (slug: string) => {
    const on = favs.includes(slug);
    const next = on ? favs.filter((s) => s !== slug) : [...favs, slug];
    setFavs(next);
    persist({ favs: next });
    if (user) api(`/api/me/favorites/${slug}`, { method: on ? "DELETE" : "PUT" }).catch(() => null);
  };
  const signIn = async (t: string, u: User) => {
    setToken(t);
    await secure.set(t);
    setUser(u);
    persist({ user: u });
    await Promise.all(favs.map((s) => api(`/api/me/favorites/${s}`, { method: "PUT" }).catch(() => null)));
    const f = await api<string[]>("/api/me/favorites").catch(() => favs);
    setFavs(f);
    persist({ favs: f });
  };
  const signOut = async () => {
    setToken(null);
    setUser(null);
    persist({ user: undefined });
    await secure.del();
  };

  return (
    <Ctx.Provider value={{ ready, compare, toggleCompare, setCompare, years, setYear, favs, toggleFav, user, signIn, signOut, updateUser: (u: User) => { setUser(u); persist({ user: u }); },
      currency, setCurrency: (c: Currency) => { setCurrencyState(c); persist({ currency: c }); },
      market, setMarket: (m: Market) => { setMarketState(m); persist({ market: m }); }, fx, showPrices }}>
      {children}
    </Ctx.Provider>
  );
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error("useStore outside StoreProvider");
  return s;
}
