import { router } from "expo-router";
import { Image, View } from "react-native";
import { API_BASE } from "@/lib/api";
import { FUEL, amountUnit, isEV, nf, usd, years, MARKET_OF } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useIsDark, useTheme } from "@/lib/theme";
import { Hint } from "./Hint";
import type { Car } from "@/lib/types";
import { Button, Card, ND, Row, CarArt, T, useToast } from "./ui";
import { Bubble, usePeek } from "./Touch";

export function CarRow({ car: c, right }: { car: Car; right?: React.ReactNode }) {
  const t = useTheme();
  const isDark = useIsDark();
  const { compare, toggleCompare, showPrices } = useStore();
  const toast = useToast();
  const inCmp = compare.includes(c.slug);
  const cons = c.cons_real ?? c.cons_pass;
  const peek = usePeek();
  const open = () => router.push({ pathname: "/car/[slug]", params: c.for_year ? { slug: c.slug, year: String(c.for_year) } : { slug: c.slug } });
  // holding the card: the car's picture and main figures, "Open" and the comparison
  const hold = () => peek({
    kicker: "Авто", title: `${c.brand} ${c.model} ${c.name}`, text: `${years(c)} · ${FUEL[c.fuel]} · ${c.transmission ?? "—"}`,
    art: c.photo ? <Image source={{ uri: API_BASE + c.photo.url }} style={{ width: 300, height: 180 }} resizeMode="cover" accessibilityLabel={`${c.brand} ${c.model}`} />
      : <CarArt body={c.body} brand={c.brand} model={c.model} logo={c.brand_logo} logoDark={c.brand_logo_dark} car={c.car_art} width={300} />,
    facts: [
      ...(c.hp != null ? [["Потужність", `${nf(c.hp)} к.с.`] as [string, string]] : []),
      ...(c.acc != null ? [["0–100 км/год", `${nf(c.acc, 1)} с`] as [string, string]] : []),
      ...(cons != null ? [["Витрата", `${nf(cons, 1)} ${amountUnit(c)}`] as [string, string]] : []),
      ...(c.reliability != null ? [["Надійність", `${c.reliability}/100`] as [string, string]] : []),
    ],
    actions: [{ label: "Відкрити", icon: "→", run: open }, { label: inCmp ? "Прибрати з порівняння" : "Додати до порівняння", icon: "⇆", run: () => toast(toggleCompare(c.slug)) }],
  });
  return (
    <Bubble onPress={open} onLongPress={hold} swell={1.02} accessibilityRole="link">
      <Card>
        <Row style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
          <View style={{ flex: 1, gap: 2 }}>
            <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 }}>
              {/* the make's emblem on a light chip, as on the site's cards (dark emblems stay visible in the dark theme) */}
              {c.brand_logo && (
                <View style={{ width: 24, height: 24, borderRadius: 6, backgroundColor: isDark && c.brand_logo_dark ? "transparent" : "#eef1f5", alignItems: "center", justifyContent: "center" }}>
                  <Image source={{ uri: API_BASE + ((isDark && c.brand_logo_dark) || c.brand_logo) }} style={{ width: 19, height: 16 }} resizeMode="contain" accessible={false} />
                </View>
              )}
              {/* make, model and generation explain themselves when tapped, as on the site */}
              <Hint slug={c.slug} kind="brand" text={c.brand} style={{ fontSize: 11.5, fontWeight: "800", letterSpacing: 0.9, textTransform: "uppercase", color: t.ink }} />
              <T style={{ fontSize: 12.5, fontWeight: "600", color: t.ink }}>·</T>
              <Hint slug={c.slug} kind="model" text={c.model} style={{ fontSize: 12.5, fontWeight: "600", color: t.ink }} />
              <Hint slug={c.slug} kind="generation" text={c.generation} style={{ fontSize: 10.5, letterSpacing: 0.6, color: t.muted, backgroundColor: t.surface2, borderRadius: 4, paddingHorizontal: 6, paddingVertical: 2, overflow: "hidden" }} />
            </View>
            <T v="h3">{c.name}</T>
            <T v="muted">{years(c)} · {FUEL[c.fuel]} · {c.transmission ?? "—"}</T>
          </View>
          {c.photo
            ? <Image source={{ uri: API_BASE + c.photo.url }} style={{ width: 96, height: 64, borderRadius: 6 }} accessibilityLabel={`${c.brand} ${c.model}`} />
            : <CarArt body={c.body} brand={c.brand} model={c.model} logo={c.brand_logo} logoDark={c.brand_logo_dark} car={c.car_art} width={96} />}
        </Row>
        <Row style={{ justifyContent: "space-between" }}>
          <Stat label="Потужність" value={c.hp != null ? `${nf(c.hp)} к.с.` : ND} />
          <Stat label="0–100" value={c.acc != null ? `${nf(c.acc, 1)} с` : ND} />
          <Stat label={c.cons_real != null || cons == null ? "Витрата" : "Витрата (паспорт)"} value={cons != null ? `${nf(cons, 1)} ${amountUnit(c)}` : ND} />
          <Stat label="Надійність" value={c.reliability != null ? `${c.reliability}/100` : ND} />
        </Row>
        <Row style={{ justifyContent: "space-between", borderTopWidth: 1, borderTopColor: t.line, paddingTop: 10 }}>
          <View>
            {showPrices ? <>
              <T v="num" style={{ fontSize: 19 }}>{(c.for_year ? c.price_for_year : c.price) != null ? usd(c.for_year ? c.price_for_year! : c.price!) : ND}</T>
              <T v="label">{c.for_year ? `оцінка для ${c.for_year} р.` : `ціна, ${c.year_ref ?? "—"} р.`}{c.market ? ` · ${MARKET_OF[c.market]}` : ""}</T>
            </> : <>
              <T v="num" style={{ fontSize: 19 }}>{c.running_per_year != null ? usd(c.running_per_year) : ND}</T>
              <T v="label">утримання на рік, 15 000 км{c.market ? ` · ${MARKET_OF[c.market]}` : ""}</T>
            </>}
          </View>
          {right ?? <Button small kind={inCmp ? "primary" : "default"} title={inCmp ? "У порівнянні" : "+ Порівняти"} check={inCmp} onPress={() => toast(toggleCompare(c.slug))} />}
        </Row>
      </Card>
    </Bubble>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <View style={{ minWidth: 70 }}>
      <T v="label">{label}</T>
      <T v="small" style={{ fontWeight: "700" }}>{value}</T>
    </View>
  );
}
