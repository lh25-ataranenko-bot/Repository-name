import { router, usePathname } from "expo-router";
import type { BottomTabBarProps } from "expo-router/tabs";
import { Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Svg, { Circle, Line, Path } from "react-native-svg";
import { ff } from "@/lib/fonts";
import { useStore } from "@/lib/store";
import { setThemePref, useThemePref, useTheme } from "@/lib/theme";
import { Bubble, linkPeek, usePeek } from "./Touch";
import { glassStyle } from "./ui";

/** The AutoWise mark: a gauge with its needle, as in the site's header. */
export function Logo({ size = 28 }: { size?: number }) {
  const t = useTheme();
  return (
    <Svg width={size} height={size} viewBox="0 0 32 32" accessible={false}>
      <Path d="M5 22 A12 12 0 1 1 27 22" stroke={t.line} strokeWidth={3} fill="none" />
      <Path d="M5 22 A12 12 0 0 1 22 7" stroke={t.accent} strokeWidth={3} strokeLinecap="round" fill="none" />
      <Line x1={16} y1={18} x2={23} y2={10} stroke={t.needle} strokeWidth={2.5} strokeLinecap="round" />
    </Svg>
  );
}

function SunMoon({ dark, color }: { dark: boolean; color: string }) {
  return (
    <Svg width={18} height={18} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round">
      {dark
        ? <Path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />
        : <>
          <Circle cx={12} cy={12} r={4} />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => {
            const r = (a * Math.PI) / 180;
            return <Line key={a} x1={12 + Math.cos(r) * 7} y1={12 + Math.sin(r) * 7} x2={12 + Math.cos(r) * 9.5} y2={12 + Math.sin(r) * 9.5} />;
          })}
        </>}
    </Svg>
  );
}

/** One round glass button switches light and dark; its icon shows the theme in use. */
export function ThemeButton() {
  const t = useTheme();
  const pref = useThemePref();
  const next = pref === "dark" ? "light" : "dark";
  const peek = usePeek();
  const label = next === "dark" ? "Темна тема" : "Світла тема";
  return (
    <Bubble onPress={() => setThemePref(next)} swell={1.2}
      onLongPress={() => peek({ kicker: "Кнопка", title: label, text: "Перемикає світлу й темну тему.", actions: [{ label: "Натиснути", icon: "✓", run: () => setThemePref(next) }] })} accessibilityRole="button" accessibilityLabel={next === "dark" ? "Увімкнути темну тему" : "Увімкнути світлу тему"}
      style={[glassStyle(t), { width: 40, height: 40, alignItems: "center", justifyContent: "center" }]}>
      <SunMoon dark={pref === "dark"} color={t.ink} />
    </Bubble>
  );
}

/** The top of the sections: the logo and the theme switch. The sections themselves are in the glass tab bar below. */
export function SiteHeader() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const peek = usePeek();
  return (
    <View style={{ backgroundColor: t.surface, borderBottomWidth: 1, borderBottomColor: t.line, paddingTop: insets.top + 6, paddingBottom: 6 }}>
      <View style={{ flexDirection: "row", alignItems: "center", paddingHorizontal: 16, gap: 10, minHeight: 48 }}>
        <Bubble onPress={() => router.navigate("/")} accessibilityRole="link" accessibilityLabel="AutoWise, головна" swell={1.05}
          onLongPress={linkPeek(peek, "Головна", "Пошук авто, популярні моделі й марки, інструменти.", () => router.navigate("/"))}
          style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
          <Logo />
          <Text style={{ fontFamily: ff("display", 800), fontSize: 21, letterSpacing: 0.6, color: t.ink }}>AutoWise</Text>
        </Bubble>
        <View style={{ flex: 1 }} />
        <ThemeButton />
      </View>
    </View>
  );
}

const TABS: Record<string, [string, string, string]> = {
  index: ["◎", "Підбір", "Пошук авто, популярні марки й інструменти."],
  catalog: ["☰", "Каталог", "Усі модифікації з характеристиками, фільтрами й сортуванням."],
  compare: ["⇆", "Порівняння", "Обрані авто поруч, пункт за пунктом."],
  tco: ["₴", "Витрати", "Скільки коштує авто за 1–10 років."],
  account: ["◉", "Кабінет", "Обране, гараж, нагадування й налаштування."],
};
/** height of the tab bar above the bottom inset */
export const TAB_BAR_H = 64;

/** The site's glass navigation at the bottom: the open section sits in a raised glass bubble, a pressed one swells,
 *  holding one shows what the section is with "Open". */
export function GlassTabBar({ state, navigateToTab }: BottomTabBarProps) {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const peek = usePeek();
  const { compare } = useStore();
  return (
    <View style={{ backgroundColor: t.surface, borderTopWidth: 1, borderTopColor: t.line, paddingTop: 7, paddingBottom: insets.bottom + 7, paddingHorizontal: 6,
      flexDirection: "row", gap: 2 }}>
      {state.routes.map((r, i) => {
        const [glyph, label, text] = TABS[r.name] ?? ["•", r.name, ""];
        const on = state.index === i;
        const go = () => { if (!on) navigateToTab(r.key); };
        return (
          <Bubble key={r.key} onPress={go} swell={1.14} accessibilityRole="tab" accessibilityState={{ selected: on }} accessibilityLabel={label}
            onLongPress={linkPeek(peek, label, text, () => navigateToTab(r.key))}
            style={[{ flex: 1, minHeight: TAB_BAR_H - 14, alignItems: "center", justifyContent: "center", gap: 1, borderRadius: 999, borderWidth: 1.5, borderColor: "transparent" },
              on && glassStyle(t, true)]}>
            <Text style={{ fontSize: 18, lineHeight: 22, color: on ? t.accent : t.muted }}>{glyph}</Text>
            <Text numberOfLines={1} adjustsFontSizeToFit style={{ fontSize: 11, fontFamily: ff("body", on ? 600 : 500), color: on ? t.ink : t.muted }}>{label}</Text>
            {r.name === "compare" && compare.length > 0 && (
              <Text style={{ position: "absolute", top: 3, right: "22%", minWidth: 18, paddingHorizontal: 5, borderRadius: 9, overflow: "hidden", backgroundColor: t.bad, color: "#fff",
                fontSize: 11, lineHeight: 18, textAlign: "center", fontFamily: ff("body", 600) }}>{compare.length}</Text>
            )}
          </Bubble>
        );
      })}
    </View>
  );
}

/** The site's floating "Compare (N)" capsule: always one tap from the comparison while cars are chosen. */
export function CompareFab({ bottom }: { bottom: number }) {
  const { compare } = useStore();
  const path = usePathname();
  const peek = usePeek();
  if (!compare.length || path.startsWith("/compare")) return null;
  return (
    <Bubble onPress={() => router.navigate("/compare")} accessibilityRole="button" swell={1.1}
      onLongPress={linkPeek(peek, "Порівняння", `Обрано авто: ${compare.length}. Поруч, пункт за пунктом.`, () => router.navigate("/compare"))}
      style={{ position: "absolute", right: 16, bottom, minHeight: 44, paddingHorizontal: 18, borderRadius: 999, justifyContent: "center",
        backgroundColor: "#2C62EE", borderWidth: 1.5, borderColor: "rgba(255,255,255,0.45)",
        shadowColor: "#1E50DC", shadowOpacity: 0.3, shadowRadius: 11, shadowOffset: { width: 0, height: 8 }, elevation: 6 }}>
      <Text style={{ color: "#fff", fontFamily: ff("body", 600), fontSize: 15 }}>Порівняти ({compare.length})</Text>
    </Bubble>
  );
}
