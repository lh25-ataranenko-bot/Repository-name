import { Tabs } from "expo-router/tabs";
import { View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { CompareFab, GlassTabBar, SiteHeader, TAB_BAR_H } from "@/components/SiteHeader";
import { useTheme } from "@/lib/theme";

export default function TabsLayout() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  return (
    <View style={{ flex: 1 }}>
      <Tabs tabBar={(p) => <GlassTabBar {...p} />} screenOptions={{
        headerStyle: { backgroundColor: t.surface }, headerTintColor: t.ink, sceneStyle: { backgroundColor: t.bg },
        animation: "fade", // a soft cross-fade between sections
        header: () => <SiteHeader />, // the logo and the theme; the sections are in the glass bar below
      }}>
        <Tabs.Screen name="index" options={{ title: "Підбір" }} />
        <Tabs.Screen name="catalog" options={{ title: "Каталог" }} />
        <Tabs.Screen name="compare" options={{ title: "Порівняння" }} />
        <Tabs.Screen name="tco" options={{ title: "Витрати" }} />
        <Tabs.Screen name="account" options={{ title: "Кабінет" }} />
      </Tabs>
      <CompareFab bottom={insets.bottom + TAB_BAR_H + 14} />
    </View>
  );
}
