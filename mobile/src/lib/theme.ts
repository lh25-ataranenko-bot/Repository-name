import AsyncStorage from "@react-native-async-storage/async-storage";
import { useSyncExternalStore } from "react";
import { Appearance } from "react-native";

// Same palette as the website: cool slate neutrals, cobalt accent, amber "needle" for highlights.
const light = {
  bg: "#ECEFF3", surface: "#FFFFFF", surface2: "#F4F6F9", ink: "#111922", muted: "#566273", line: "#D2D9E1",
  accent: "#1946C7", accentInk: "#FFFFFF", accentSoft: "#E2E9FB", needle: "#D98E00", needleSoft: "#FFF1D2",
  good: "#167A4A", goodSoft: "#DFF2E7", warn: "#995800", warnSoft: "#FCEFD9", bad: "#B42318", badSoft: "#FBE5E2",
  c1: "#4A6FA5", c2: "#B08440", c3: "#4E8B80", c4: "#A06A86", c5: "#6E7787",
  // the site's glass buttons: a bright frosted fill, a light rim, a soft drop shadow; a darker track for switches
  glass: "rgba(255,255,255,0.72)", glassOn: "#FFFFFF", glassRim: "rgba(200,205,215,0.75)", glassShadow: 0.14, track: "rgba(0,0,0,0.05)", glassTop: "#FFFFFF",
  band: "#F7F8FA", primaryTop: "#4678FF",
  // the site's glass, layer by layer (globals.css --g-*): a frosted gradient fill, an inner highlight on top,
  // a hairline ring and a soft shadow; pressed, a brighter fill, a glow and a shine from above
  gFill: "linear-gradient(180deg, rgba(255,255,255,0.78), rgba(255,255,255,0.52))",
  gFillOn: "linear-gradient(180deg, rgba(255,255,255,0.96), rgba(255,255,255,0.82))",
  gShadow: "inset 0 1px 1px rgba(255,255,255,0.9), inset 0 -1px 1px rgba(0,0,0,0.05), 0 0 0 0.5px rgba(0,0,0,0.10), 0 8px 24px rgba(0,0,0,0.12)",
  gShadowOn: "inset 0 1px 2px #ffffff, 0 0 0 0.5px rgba(0,0,0,0.08), 0 0 22px rgba(255,255,255,0.9), 0 14px 34px rgba(0,0,0,0.18)",
  gShine: "rgba(255,255,255,0.95)",
  gPill: "linear-gradient(180deg, #ffffff, rgba(255,255,255,0.88))",
};
const dark: typeof light = {
  bg: "#0C1117", surface: "#141B24", surface2: "#1A232E", ink: "#E6EBF1", muted: "#97A3B2", line: "#283444",
  accent: "#7EA2FF", accentInk: "#0C1117", accentSoft: "#1B2A4D", needle: "#FFBE3B", needleSoft: "#3A2C0E",
  good: "#4CC38A", goodSoft: "#12301F", warn: "#F0B35A", warnSoft: "#382810", bad: "#FF7F73", badSoft: "#3B1714",
  c1: "#8DA6CF", c2: "#CDAE74", c3: "#86B5AB", c4: "#C49AB0", c5: "#9AA3B0",
  glass: "rgba(255,255,255,0.13)", glassOn: "rgba(255,255,255,0.22)", glassRim: "rgba(255,255,255,0.26)", glassShadow: 0.5, glassTop: "rgba(255,255,255,0.55)", track: "rgba(255,255,255,0.06)",
  band: "#10161E", primaryTop: "#4678FF",
  gFill: "linear-gradient(180deg, rgba(255,255,255,0.16), rgba(255,255,255,0.06))",
  gFillOn: "linear-gradient(180deg, rgba(255,255,255,0.28), rgba(255,255,255,0.14))",
  gShadow: "inset 0 1px 1px rgba(255,255,255,0.25), 0 0 0 0.5px rgba(0,0,0,0.5), 0 8px 24px rgba(0,0,0,0.45)",
  gShadowOn: "inset 0 1px 2px rgba(255,255,255,0.4), 0 0 24px rgba(255,255,255,0.12), 0 14px 34px rgba(0,0,0,0.6)",
  gShine: "rgba(255,255,255,0.3)",
  gPill: "linear-gradient(180deg, rgba(255,255,255,0.2), rgba(255,255,255,0.1))",
};
export type Theme = typeof light;

/** Light or dark. On the first launch the phone setting decides and is saved; after that the theme
 *  changes only when the user picks the other one, not when the phone setting changes. */
export type ThemePref = "light" | "dark";
const PREF_KEY = "autowise-theme";
let pref: ThemePref = Appearance.getColorScheme() === "dark" ? "dark" : "light";
const listeners = new Set<() => void>();
const subscribe = (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; };
const getPref = () => pref;

export function setThemePref(p: ThemePref) {
  pref = p;
  listeners.forEach((f) => f());
  AsyncStorage.setItem(PREF_KEY, p).catch(() => null);
}
AsyncStorage.getItem(PREF_KEY).then((v) => {
  if (v === "light" || v === "dark") { if (v !== pref) { pref = v; listeners.forEach((f) => f()); } }
  else AsyncStorage.setItem(PREF_KEY, pref).catch(() => null);
}).catch(() => null);

export const useThemePref = () => useSyncExternalStore(subscribe, getPref, getPref);

export function useIsDark(): boolean {
  return useThemePref() === "dark";
}

export function useTheme(): Theme {
  return useIsDark() ? dark : light;
}

export const seriesColor = (t: Theme, i: number) => [t.c1, t.c2, t.c3, t.c4, t.c5][i % 5];
