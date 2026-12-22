import { router, Stack, useLocalSearchParams } from "expo-router";
import { CarRow } from "@/components/CarRow";
import { Button, Card, Loading, Notice, Screen, T } from "@/components/ui";
import { BODY, span } from "@/lib/format";
import type { Car, HintInfo } from "@/lib/types";
import { Hint } from "@/components/Hint";
import { useApi } from "@/lib/useApi";

interface ModelPage {
  brand: string; model: string; alias?: string | null; year_from: number | null; year_to: number | null; in_production?: boolean;
  years_note?: string | null; bodies: string[]; modifications: number;
  generations_list: { generation: string; year_from: number; year_to: number; in_production?: boolean; modifications: Car[]; hint?: HintInfo | null }[];
  hint?: HintInfo | null; brand_hint?: HintInfo | null;
}

/** One model: years of the whole line and, if the catalogue has them, its generations with modifications. */
export default function Model() {
  const { brand, model } = useLocalSearchParams<{ brand: string; model: string }>();
  const { data: d, error } = useApi<ModelPage>(`/api/models/${encodeURIComponent(brand)}/${encodeURIComponent(model)}`);
  if (!d) return <Screen><Loading error={error} /></Screen>;
  return (
    <Screen>
      <Stack.Screen options={{ title: `${d.brand} ${d.model}` }} />
      <Card>
        <Hint v="h2" info={d.hint} text={`${d.brand} ${d.model}`} />
        {d.brand_hint ? <Hint v="muted" info={d.brand_hint} text={`Про марку ${d.brand}`} /> : null}
        <T>{span(d.year_from, d.year_to, d.in_production)}{d.years_note ? ` (${d.years_note})` : ""} · {d.bodies.map((b) => BODY[b] ?? b).join(", ")}</T>
        {d.alias ? <T v="muted">Також відома як {d.alias}</T> : null}
      </Card>
      {!d.modifications ? (
        <Notice tone="info">Характеристики цієї моделі ще не додані: у довіднику є роки випуску й тип кузова. Двигуни, витрата, надійність і ціни з’являться пізніше.</Notice>
      ) : d.generations_list.slice().reverse().map((g) => (
        <Card key={g.generation}>
          <Hint v="h3" info={g.hint} text={`${d.brand} ${d.model} ${g.generation}`} />
          <T v="muted">{span(g.year_from, g.year_to, g.in_production)}</T>
          {g.modifications.map((c) => <CarRow key={c.slug} car={c} />)}
        </Card>
      ))}
      <Button title={`Усі моделі ${d.brand}`} onPress={() => router.push({ pathname: "/brand/[name]", params: { name: d.brand } })} />
    </Screen>
  );
}
