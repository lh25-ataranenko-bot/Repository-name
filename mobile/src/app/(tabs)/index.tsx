import { router } from "expo-router";
import { useEffect, useState } from "react";
import { Image, View } from "react-native";
import { Bubble, linkPeek, usePeek } from "@/components/Touch";
import { Button, Card, Chip, Field, Row, Screen, T } from "@/components/ui";
import { CarRow } from "@/components/CarRow";
import { api } from "@/lib/api";
import { API_BASE } from "@/lib/api";
import { nf, PRESET_FILTERS, PRESETS } from "@/lib/format";
import { useTheme } from "@/lib/theme";
import { useApi } from "@/lib/useApi";
import type { Car } from "@/lib/types";

// The same makes and tools as on the site's home page.
const MAKES = ["Toyota", "Volkswagen", "Skoda", "Renault", "Hyundai", "Kia", "BMW", "Mercedes-Benz", "Audi", "Nissan", "Ford", "Mazda"];
const TOOLS: [string, string, string][] = [
  ["/compare", "Порівняння", "До 5 модифікацій поруч"],
  ["/tco", "Вартість володіння", "Пальне, ТО, ремонти, страховка"],
  ["/customs", "Розмитнення", "Мито, акциз, ПДВ і доставка"],
  ["/auction", "Аукціони США і VIN", "Copart та IAAI: скільки ставити"],
  ["/check", "Аналіз оголошення", "Чи справедлива ціна"],
  ["/assistant", "AI-помічник", "Запитання своїми словами"],
];
interface BrandRow { brand: string; models: number; modifications: number; logo?: string | null }

interface Parsed { filters: Record<string, string | number>; preset: string | null; tags: string[] }

export default function Home() {
  const peek = usePeek();
  const t = useTheme();
  const [q, setQ] = useState("");
  const brands = useApi<BrandRow[]>("/api/brands").data ?? [];
  const meta = useApi<{ year_min: number; year_max: number }>("/api/meta").data;
  const sum = (k: "models" | "modifications") => brands.reduce((a, b) => a + (b[k] || 0), 0);
  const makes = MAKES.map((m) => brands.find((b) => b.brand === m)).filter((b): b is BrandRow => !!b?.logo);
  const tile = { borderWidth: 1, borderColor: t.line, borderRadius: 10, backgroundColor: t.surface } as const;
  const [parsed, setParsed] = useState<Parsed | null>(null);
  useEffect(() => {
    const t = setTimeout(() => api<Parsed>("/api/search/parse", { method: "POST", json: { q } }).then(setParsed).catch(() => setParsed(null)), 300);
    return () => clearTimeout(t);
  }, [q]);
  // most viewed modifications of the last 30 days, the same block as on the site's home page
  const [popular, setPopular] = useState<Car[]>([]);
  useEffect(() => {
    api<{ slug: string; views: number }[]>("/api/popular?days=30&limit=4")
      .then((rows) => Promise.all(rows.map((r) => api<Car>(`/api/cars/${encodeURIComponent(r.slug)}`).catch(() => null))))
      .then((cars) => setPopular(cars.filter(Boolean) as Car[]))
      .catch(() => setPopular([]));
  }, []);

  const go = (filters: Record<string, string | number>, preset: string, tags: string[] = []) =>
    router.push({ pathname: "/rating", params: { ...Object.fromEntries(Object.entries(filters).map(([k, v]) => [k, String(v)])), preset, tags: tags.join("|") } });

  return (
    <Screen>
      <T v="eyebrow">Порівняння конкретних модифікацій</T>
      <T v="h1">Оберіть авто за фактами, а не за враженнями</T>
      <T v="muted">Опишіть, що шукаєте. Ми перетворимо запит на фільтри й покажемо рейтинг з поясненнями.</T>
      {brands.length > 0 && (
        <Row style={{ gap: 18 }}>
          {([[nf(brands.length), "марок"], [nf(sum("models")), "моделей"], [nf(sum("modifications")), "модифікацій"]] as [string, string][])
            .concat(meta ? [[`${meta.year_min}–${meta.year_max}`, "роки"]] : [])
            .map(([v, l]) => <View key={l}><T v="h3">{v}</T><T v="muted">{l}</T></View>)}
        </Row>
      )}
      <Card>
        <Field label="Яке авто шукаєте" value={q} onChangeText={setQ} maxLength={500} returnKeyType="search" placeholder="Напр. кросовер з автоматом для сім'ї"
          onSubmitEditing={() => parsed && go(parsed.filters, parsed.preset ?? "balanced", parsed.tags)} />
        <Row>
          {parsed?.tags.length ? parsed.tags.map((t) => <Chip key={t} label={t} on />) : <T v="muted">{q.trim() ? "Поки нічого не розпізнано" : "Кузов, паливо, коробка, марка чи для чого авто"}</T>}
        </Row>
        <Button kind="primary" title="Підібрати" disabled={!parsed || !q.trim()} onPress={() => parsed && go(parsed.filters, parsed.preset ?? "balanced", parsed.tags)} />
      </Card>
      {popular.length > 0 && (
        <>
          <Row style={{ justifyContent: "space-between" }}>
            <T v="h2">Популярне зараз</T>
            <Button kind="ghost" small title="Весь каталог" onPress={() => router.push("/catalog")} />
          </Row>
          {popular.map((c) => <CarRow key={c.slug} car={c} />)}
        </>
      )}
      {makes.length > 0 && (
        <>
          <Row style={{ justifyContent: "space-between" }}>
            <T v="h2">Популярні марки</T>
            <Button kind="ghost" small title={`Усі ${nf(brands.length)}`} onPress={() => router.push("/brands")} />
          </Row>
          <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
            {makes.map((b) => (
              <Bubble key={b.brand} accessibilityRole="link" accessibilityLabel={b.brand} swell={1.06} onPress={() => router.push({ pathname: "/brand/[name]", params: { name: b.brand } })}
                onLongPress={linkPeek(peek, b.brand, "Моделі й покоління марки, довідка про неї.", () => router.push({ pathname: "/brand/[name]", params: { name: b.brand } }))}
                style={[tile, { width: "31.5%", alignItems: "center", paddingVertical: 10, gap: 6 }]}>
                {/* the emblem keeps its colours on a light chip, so dark ones stay visible in the dark theme */}
                <View style={{ width: 52, height: 52, borderRadius: 26, backgroundColor: "#eef1f5", alignItems: "center", justifyContent: "center" }}>
                  <Image source={{ uri: API_BASE + b.logo }} style={{ width: 36, height: 30 }} resizeMode="contain" />
                </View>
                <T style={{ fontSize: 12.5, textAlign: "center" }} numberOfLines={1}>{b.brand}</T>
              </Bubble>
            ))}
          </View>
        </>
      )}
      <T v="h2">Інструменти</T>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
        {TOOLS.map(([href, title, d]) => (
          <Bubble key={href} accessibilityRole="link" swell={1.04} onPress={() => router.push(href as never)} onLongPress={linkPeek(peek, title, d, () => router.push(href as never))}
            style={[tile, { width: "48.5%", padding: 12, gap: 2 }]}>
            <T v="h3" style={{ fontSize: 15 }}>{title}</T>
            <T v="muted" style={{ fontSize: 12.5 }}>{d}</T>
          </Bubble>
        ))}
      </View>
      <T v="h2">Швидкий старт</T>
      <Row>
        {Object.entries(PRESETS).map(([k, name]) => <Chip key={k} label={name} onPress={() => go({ max_price: 30000, ...PRESET_FILTERS[k] }, k)} />)}
      </Row>
    </Screen>
  );
}
