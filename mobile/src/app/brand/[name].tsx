import { router, Stack, useLocalSearchParams } from "expo-router";
import { SectionList } from "react-native";
import { Bubble, linkPeek, usePeek } from "@/components/Touch";
import { Loading, T } from "@/components/ui";
import { BODY, span, nf } from "@/lib/format";
import { useTheme } from "@/lib/theme";
import { useApi } from "@/lib/useApi";
import { Hint } from "@/components/Hint";
import type { HintInfo } from "@/lib/types";

interface ModelRow { brand: string; model: string; alias?: string | null; year_from: number | null; year_to: number | null; in_production?: boolean; bodies: string[]; modifications: number; hint?: HintInfo | null }

export default function Brand() {
  const peek = usePeek();
  const t = useTheme();
  const { name } = useLocalSearchParams<{ name: string }>();
  const { data, error } = useApi<ModelRow[]>(`/api/models?brand=${encodeURIComponent(name)}`);
  const { data: brands } = useApi<{ brand: string; hint?: HintInfo | null }[]>("/api/brands");
  const about = brands?.find((b) => b.brand === name)?.hint;
  if (!data) return <Loading error={error} />;
  const sections = [
    { title: "Випускаються зараз", data: data.filter((m) => m.in_production) },
    { title: "Зняті з виробництва", data: data.filter((m) => !m.in_production) },
  ].filter((s) => s.data.length);
  return (
    <>
      <Stack.Screen options={{ title: name }} />
      <SectionList
        style={{ backgroundColor: t.bg }}
        contentContainerStyle={{ padding: 16 }}
        sections={sections}
        keyExtractor={(m) => m.model}
        ListHeaderComponent={about ? <Hint v="body" info={about} text={`Про марку ${name}`} style={{ color: t.accent }} /> : undefined}
        renderSectionHeader={({ section }) => <T v="h3" style={{ marginTop: 12, marginBottom: 4, backgroundColor: t.bg }}>{section.title} · {nf(section.data.length)}</T>}
        renderItem={({ item: m }) => (
          <Bubble accessibilityRole="link" swell={1.02} style={{ paddingVertical: 10, borderBottomWidth: 1, borderBottomColor: t.line, gap: 2 }}
            onPress={() => router.push({ pathname: "/model", params: { brand: m.brand, model: m.model } })}
            onLongPress={linkPeek(peek, `${m.brand} ${m.model}`, "Покоління й модифікації моделі.", () => router.push({ pathname: "/model", params: { brand: m.brand, model: m.model } }))}>
            <T style={{ fontWeight: "700" }}>{m.model}{m.alias ? ` (${m.alias})` : ""}</T>
            <T v="small">{span(m.year_from, m.year_to, m.in_production)} · {m.bodies.map((b) => BODY[b] ?? b).join(", ")} · {m.modifications ? `модифікацій: ${nf(m.modifications)}` : "характеристики ще не додані"}</T>
          </Bubble>
        )}
      />
    </>
  );
}
