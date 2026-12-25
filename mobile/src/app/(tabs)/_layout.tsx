import { router } from "expo-router";
import { Tabs } from "expo-router/tabs";
import { linkPeek, usePeek } from "@/components/Touch";
import { CompareFab, SiteHeader } from "@/components/SiteHeader";
import { View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { ff } from "@/lib/fonts";
import { Text, type ColorValue } from "react-native";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";

const icon = (glyph: string) => ({ color }: { color: ColorValue }) => <Text style={{ color, fontSize: 18 }}>{glyph}</Text>;

export default function TabsLayout() {
  const t = useTheme();
  const { compare } = useStore();
  const peek = usePeek();
  const insets = useSafeAreaInsets();
  // holding a tab: what that section is, with "Open"
  const hold = (name: string, title: string, text: string) => ({ tabLongPress: linkPeek(peek, title, text, () => router.navigate(name as never)) });
  return (
    <View style={{ flex: 1 }}>
    <Tabs screenOptions={{
      tabBarActiveTintColor: t.accent, tabBarInactiveTintColor: t.muted,
      tabBarStyle: { backgroundColor: t.surface, borderTopColor: t.line },
      headerStyle: { backgroundColor: t.surface }, headerTintColor: t.ink, sceneStyle: { backgroundColor: t.bg },
      animation: "fade", // a soft cross-fade between sections
      // the site's header on every section: logo, theme, account and the section links; the tab bar stays below
      header: () => <SiteHeader />,
      tabBarLabelStyle: { fontFamily: ff("body", 500), fontSize: 11 },
    }}>
      <Tabs.Screen name="index" listeners={hold("/", "Підбір", "Пошук авто, популярні марки й інструменти.")} options={{ title: "Підбір", tabBarIcon: icon("◎") }} />
      <Tabs.Screen name="catalog" listeners={hold("/catalog", "Каталог", "Усі модифікації з характеристиками, фільтрами й сортуванням.")} options={{ title: "Каталог", tabBarIcon: icon("☰") }} />
      <Tabs.Screen name="compare" listeners={hold("/compare", "Порівняння", "Обрані авто поруч, пункт за пунктом.")} options={{ title: "Порівняння", tabBarIcon: icon("⇆"), tabBarBadge: compare.length || undefined }} />
      <Tabs.Screen name="tco" listeners={hold("/tco", "Витрати", "Скільки коштує авто за 1–10 років.")} options={{ title: "Витрати", tabBarIcon: icon("₴") }} />
      <Tabs.Screen name="account" listeners={hold("/account", "Кабінет", "Обране, гараж, нагадування й налаштування.")} options={{ title: "Кабінет", tabBarIcon: icon("◉") }} />
    </Tabs>
    <CompareFab bottom={insets.bottom + 49 + 14} />
    </View>
  );
}
