import { router } from "expo-router";
import { nf } from "@/lib/format";
import { useState } from "react";
import { FlatList, Image, View } from "react-native";
import { Bubble, linkPeek, ToTop, usePeek, useToTop } from "@/components/Touch";
import { useRef } from "react";
import { API_BASE } from "@/lib/api";
import { Chip, Field, Loading, Row, T } from "@/components/ui";
import { Hint } from "@/components/Hint";
import type { HintInfo } from "@/lib/types";
import { useIsDark, useTheme } from "@/lib/theme";
import { useApi } from "@/lib/useApi";

interface BrandRow { brand: string; country: string | null; alias: string | null; models: number; models_in_production: number; models_with_specs: number; logo?: string | null; logo_dark?: string | null; hint?: HintInfo | null }
interface ModelRow { brand: string; model: string; alias?: string | null; modifications: number; hint?: HintInfo | null }

/** All brands since 1990; typing searches models across every brand. */
export default function Brands() {
  const peek = usePeek();
  const top = useToTop();
  const list = useRef<FlatList<Item>>(null);
  const t = useTheme();
  const isDark = useIsDark();
  const [q, setQ] = useState("");
  const [specsOnly, setSpecsOnly] = useState(false);
  const brands = useApi<BrandRow[]>("/api/brands");
  // brands and models in any spelling: "камри", "octvia", "бмв х5"
  const hits = useApi<{ type: "brand" | "model"; brand: string; model?: string; alias?: string | null; modifications?: number }[]>(
    q.trim().length >= 2 ? `/api/suggest?${new URLSearchParams({ q, limit: "30" })}` : null);
  type Item = BrandRow | ModelRow;
  const found: Item[] | null = q.trim().length >= 2 && hits.data
    ? hits.data.map((h) => h.type === "model"
        ? { brand: h.brand, model: h.model!, alias: h.alias, modifications: h.modifications ?? 0 }
        : brands.data?.find((b) => b.brand === h.brand) ?? { brand: h.brand, country: null, alias: null, models: 0, models_in_production: 0, models_with_specs: 0 })
      .filter((x) => !specsOnly || ("model" in x && x.modifications > 0))
    : null;
  if (!brands.data) return <Loading error={brands.error} />;
  const row = { paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: t.line, gap: 2 } as const;
  return (
    <View style={{ flex: 1, backgroundColor: t.bg }}>
    <FlatList
      ref={list}
      onScroll={top.onScroll}
      scrollEventThrottle={100}
      contentContainerStyle={{ padding: 16, gap: 4, backgroundColor: t.bg }}
      style={{ backgroundColor: t.bg }}
      ListHeaderComponent={<View style={{ gap: 8, marginBottom: 8 }}>
        <T v="muted">Оберіть марку, щоб побачити її моделі. Усі марки й моделі з 1990 року. Для частини моделей уже є характеристики, ціни й надійність.</T>
        <Field label="Знайти марку чи модель" value={q} onChangeText={setQ} placeholder="тойота прадо, хайлюкс, Octavia…" autoCorrect={false} />
        {q.trim().length >= 2 && <Row><Chip label="Лише з характеристиками" on={specsOnly} onPress={() => setSpecsOnly(!specsOnly)} /></Row>}
      </View>}
      data={(found ?? brands.data) as Item[]}
      keyExtractor={(x) => ("model" in x ? `${x.brand}|${x.model}` : x.brand)}
      ListEmptyComponent={<T v="muted">Нічого не знайдено.</T>}
      renderItem={({ item }: { item: Item }) => "model" in item ? (
        <Bubble accessibilityRole="link" style={row} swell={1.02} onPress={() => router.push({ pathname: "/model", params: { brand: item.brand, model: item.model } })}
          onLongPress={linkPeek(peek, `${item.brand} ${item.model}`, "Покоління й модифікації моделі.", () => router.push({ pathname: "/model", params: { brand: item.brand, model: item.model } }))}>
          {/* "ⓘ" explains the model in plain words, as on the site's brand list */}
          <Row style={{ gap: 6 }}><T style={{ fontWeight: "700" }}>{item.brand} {item.model}</T>{item.hint && <Hint v="body" info={item.hint} text="ⓘ" />}</Row>
          <T v="small">{item.modifications ? `модифікацій: ${nf(item.modifications)}` : "характеристики ще не додані"}{item.alias ? ` · також ${item.alias}` : ""}</T>
        </Bubble>
      ) : (
        <Bubble accessibilityRole="link" style={[row, { overflow: "hidden" }]} swell={1.02} onPress={() => router.push({ pathname: "/brand/[name]", params: { name: item.brand } })}
          onLongPress={linkPeek(peek, item.brand, "Моделі й покоління марки, довідка про неї.", () => router.push({ pathname: "/brand/[name]", params: { name: item.brand } }))}>
          {/* the emblem large and faint on the right, behind the text */}
          {item.logo && <Image source={{ uri: API_BASE + ((isDark && item.logo_dark) || item.logo) }} resizeMode="contain" accessible={false}
            style={{ position: "absolute", right: 0, top: 0, bottom: 0, width: 96, opacity: isDark ? 0.24 : 0.2 }} />}
          <Row style={{ gap: 6 }}><T style={{ fontWeight: "700" }}>{item.brand}</T>{item.hint && <Hint v="body" info={item.hint} text="ⓘ" />}</Row>
          <T v="small">{item.country ?? "—"} · моделей: {nf(item.models)} · випускаються: {nf(item.models_in_production)} · з характеристиками: {nf(item.models_with_specs)}</T>
        </Bubble>
      )}
    />
    <ToTop show={top.show} onPress={() => list.current?.scrollToOffset({ offset: 0, animated: true })} />
    </View>
  );
}
