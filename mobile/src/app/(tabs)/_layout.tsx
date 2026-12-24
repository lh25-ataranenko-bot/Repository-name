import { router } from "expo-router";
import { Tabs } from "expo-router/tabs";
import { Bubble, linkPeek, usePeek } from "@/components/Touch";
import { Text, type ColorValue } from "react-native";
import { useStore } from "@/lib/store";
import { setThemePref, useThemePref, useTheme } from "@/lib/theme";

const icon = (glyph: string) => ({ color }: { color: ColorValue }) => <Text style={{ color, fontSize: 18 }}>{glyph}</Text>;

/** One round button in the header switches light and dark; its icon shows the theme in use (as on the site). */
function ThemeButton() {
  const t = useTheme();
  const pref = useThemePref();
  const next = pref === "dark" ? "light" : "dark";
  return (
    <Bubble onPress={() => setThemePref(next)} swell={1.2} accessibilityRole="button" accessibilityLabel={next === "dark" ? "Увімкнути темну тему" : "Увімкнути світлу тему"}
      style={{ width: 38, height: 38, borderRadius: 19, marginRight: 12, alignItems: "center", justifyContent: "center", backgroundColor: t.surface, borderColor: t.line, borderWidth: 1,
        shadowColor: "#000", shadowOpacity: 0.12, shadowRadius: 6, shadowOffset: { width: 0, height: 2 }, elevation: 2 }}>
      <Text style={{ fontSize: 18, color: t.ink }}>{pref === "dark" ? "☾" : "☀"}</Text>
    </Bubble>
  );
}

export default function TabsLayout() {
  const t = useTheme();
  const { compare } = useStore();
  const peek = usePeek();
  // holding a tab: what that section is, with "Open"
  const hold = (name: string, title: string, text: string) => ({ tabLongPress: linkPeek(peek, title, text, () => router.navigate(name as never)) });
  return (
    <Tabs screenOptions={{
      tabBarActiveTintColor: t.accent, tabBarInactiveTintColor: t.muted,
      tabBarStyle: { backgroundColor: t.surface, borderTopColor: t.line },
      headerStyle: { backgroundColor: t.surface }, headerTintColor: t.ink, sceneStyle: { backgroundColor: t.bg },
      animation: "fade", // a soft cross-fade between sections
      headerRight: () => <ThemeButton />,
    }}>
      <Tabs.Screen name="index" listeners={hold("/", "Підбір", "Пошук авто, популярні марки й інструменти.")} options={{ title: "Підбір", headerTitle: "AutoWise", tabBarIcon: icon("◎") }} />
      <Tabs.Screen name="catalog" listeners={hold("/catalog", "Каталог", "Усі модифікації з характеристиками, фільтрами й сортуванням.")} options={{ title: "Каталог", tabBarIcon: icon("☰") }} />
      <Tabs.Screen name="compare" listeners={hold("/compare", "Порівняння", "Обрані авто поруч, пункт за пунктом.")} options={{ title: "Порівняння", tabBarIcon: icon("⇆"), tabBarBadge: compare.length || undefined }} />
      <Tabs.Screen name="tco" listeners={hold("/tco", "Витрати", "Скільки коштує авто за 1–10 років.")} options={{ title: "Витрати", tabBarIcon: icon("₴") }} />
      <Tabs.Screen name="account" listeners={hold("/account", "Кабінет", "Обране, гараж, нагадування й налаштування.")} options={{ title: "Кабінет", tabBarIcon: icon("◉") }} />
    </Tabs>
  );
}
