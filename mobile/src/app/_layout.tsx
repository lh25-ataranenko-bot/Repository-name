import { Stack } from "expo-router/stack";
import { StatusBar } from "expo-status-bar";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { ToastProvider } from "@/components/ui";
import { PeekProvider, SwipeNav } from "@/components/Touch";
import { HintHost } from "@/components/Hint";
import { StoreProvider } from "@/lib/store";
import { configureNotifications } from "@/lib/serviceReminders";
import { useIsDark, useTheme } from "@/lib/theme";
import { useAppFonts } from "@/lib/fonts";
import { ff } from "@/lib/fonts";

configureNotifications();

export default function RootLayout() {
  const t = useTheme();
  const isDark = useIsDark();
  // the site's fonts are bundled with the app; the first frame waits for them (a fraction of a second)
  if (!useAppFonts()) return null;
  return (
    <SafeAreaProvider>
      <StoreProvider>
        <ToastProvider>
        <PeekProvider>
        <HintHost>
        <SwipeNav>
          <StatusBar style={isDark ? "light" : "dark"} />
          <Stack screenOptions={{ headerStyle: { backgroundColor: t.surface }, headerTintColor: t.ink, contentStyle: { backgroundColor: t.bg }, headerBackTitle: "Назад", headerTitleStyle: { fontFamily: ff("display", 700) } }}>
            <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
            <Stack.Screen name="car/[slug]" options={{ title: "Модифікація" }} />
            <Stack.Screen name="check" options={{ title: "Аналіз оголошення" }} />
            <Stack.Screen name="rating" options={{ title: "Рейтинг" }} />
            <Stack.Screen name="assistant" options={{ title: "AI-помічник" }} />
            <Stack.Screen name="customs" options={{ title: "Розмитнення і доставка" }} />
            <Stack.Screen name="auction" options={{ title: "Аукціони США" }} />
            <Stack.Screen name="brands" options={{ title: "Марки" }} />
            <Stack.Screen name="brand/[name]" options={{ title: "Марка" }} />
            <Stack.Screen name="model" options={{ title: "Модель" }} />
            <Stack.Screen name="account/reset" options={{ title: "Новий пароль" }} />
            <Stack.Screen name="account/verify" options={{ title: "Підтвердження пошти" }} />
          </Stack>
        </SwipeNav>
        </HintHost>
        </PeekProvider>
        </ToastProvider>
      </StoreProvider>
    </SafeAreaProvider>
  );
}
