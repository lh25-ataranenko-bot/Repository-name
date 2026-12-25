import { router } from "expo-router";
import { useState } from "react";
import { Image, Text, View } from "react-native";
import { API_BASE } from "@/lib/api";
import { ff } from "@/lib/fonts";
import { BODY, DRIVES, FUEL, amountUnit, nf, plural, usd, years, MARKET_OF } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useIsDark, useTheme } from "@/lib/theme";
import { Hint } from "./Hint";
import type { Car } from "@/lib/types";
import { Button, ND, CarArt, T, useToast } from "./ui";
import { Bubble, usePeek } from "./Touch";

/** A car as on the site's cards. `big`: the picture across the top (the home page); otherwise the catalogue's compact card,
 *  the picture on the left. */
export function CarRow({ car: c, right, big = false, onAllVersions }: { car: Car; right?: React.ReactNode; big?: boolean; onAllVersions?: () => void }) {
  const t = useTheme();
  const isDark = useIsDark();
  const { compare, toggleCompare, showPrices, favs, toggleFav } = useStore();
  const toast = useToast();
  const [allVersions, setAllVersions] = useState(false);
  const inCmp = compare.includes(c.slug);
  const fav = favs.includes(c.slug);
  const cons = c.cons_real ?? c.cons_pass;
  const peek = usePeek();
  const openSlug = (slug: string, year?: number | null) => router.push({ pathname: "/car/[slug]", params: year ? { slug, year: String(year) } : { slug } });
  const open = () => openSlug(c.slug, c.for_year);
  const picture = (w: number) => c.photo
    ? <Image source={{ uri: API_BASE + c.photo.url }} style={{ width: w, height: Math.round(w * 0.62), borderRadius: 10 }} resizeMode="cover" accessibilityLabel={`${c.brand} ${c.model}`} />
    : <View style={{ borderRadius: 10, overflow: "hidden" }}><CarArt body={c.body} brand={c.brand} model={c.model} logo={c.brand_logo} logoDark={c.brand_logo_dark} car={c.car_art} width={w} /></View>;
  const facts: [string, string][] = [
    ["Потужність", c.hp != null ? `${nf(c.hp)} к.с.` : ND],
    [big ? "0–100 км/год" : "0–100 км/год", c.acc != null ? `${nf(c.acc, 1)} с` : ND],
    [c.cons_real != null || cons == null ? (big ? "Витрата (реальна)" : "Витрата") : "Витрата (паспорт)", cons != null ? `${nf(cons, 1)} ${amountUnit(c).replace("л/100 км", "л")}` : ND],
    ["Надійність", c.reliability != null ? `${c.reliability}/100` : ND],
  ];
  // holding the card: the car's picture and main figures, "Open" and the comparison
  const hold = () => peek({
    kicker: "Авто", title: `${c.brand} ${c.model} ${c.name}`, text: `${years(c)} · ${FUEL[c.fuel]} · ${c.transmission ?? "—"}`,
    art: picture(300), facts: facts.filter(([, v]) => v !== ND),
    actions: [{ label: "Відкрити", icon: "→", run: open }, { label: inCmp ? "Прибрати з порівняння" : "Додати до порівняння", icon: "⇆", run: () => toast(toggleCompare(c.slug)) }],
  });
  const sub = [years(c), FUEL[c.fuel], BODY[c.body], c.drive ? `${DRIVES[c.drive] ?? c.drive} привід` : null].filter(Boolean).join(" · ");
  const more = c.group_more ?? [];
  const shown = allVersions ? more : more.slice(0, 2);
  const verChip = { borderWidth: 1, borderColor: t.line, borderRadius: 6, paddingHorizontal: 8, paddingVertical: 3, backgroundColor: t.surface } as const;

  const identity = (
    <View style={{ flex: 1, gap: 4 }}>
      <View style={{ flexDirection: "row", alignItems: "flex-start", gap: 6 }}>
        <View style={{ flex: 1, flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 }}>
          {/* the make's emblem on a light chip (dark emblems stay visible in the dark theme) */}
          {c.brand_logo && (
            <View style={{ width: 22, height: 22, borderRadius: 11, backgroundColor: isDark && c.brand_logo_dark ? "transparent" : "#eef1f5", alignItems: "center", justifyContent: "center" }}>
              <Image source={{ uri: API_BASE + ((isDark && c.brand_logo_dark) || c.brand_logo) }} style={{ width: 17, height: 14 }} resizeMode="contain" accessible={false} />
            </View>
          )}
          {/* make, model and generation explain themselves when tapped, as on the site */}
          <Hint slug={c.slug} kind="brand" text={c.brand} style={{ fontSize: 12, fontFamily: ff("display", 800), letterSpacing: 1, textTransform: "uppercase", color: t.ink }} />
          <Hint slug={c.slug} kind="model" text={c.model} style={{ fontSize: 13, fontFamily: ff("body", 600), color: t.ink }} />
        </View>
        <Bubble onPress={() => toggleFav(c.slug)} swell={1.3} hitSlop={10} accessibilityRole="button" accessibilityState={{ selected: fav }}
          accessibilityLabel={fav ? "Прибрати з обраного" : "Додати в обране"}>
          <Text style={{ fontSize: 17, color: fav ? t.needle : t.muted, lineHeight: 20 }}>{fav ? "★" : "☆"}</Text>
        </Bubble>
      </View>
      <View style={{ flexDirection: "row" }}>
        <Hint slug={c.slug} kind="generation" text={c.generation}
          style={{ fontSize: 10.5, fontFamily: ff("mono"), letterSpacing: 0.4, color: t.muted, backgroundColor: t.surface2, borderRadius: 4, paddingHorizontal: 6, paddingVertical: 2, overflow: "hidden" }} />
      </View>
      <T v="h3" style={{ fontSize: big ? 18 : 15.5, lineHeight: big ? 22 : 19 }}>{c.name}</T>
      <T v="muted" style={{ fontSize: 12.5, lineHeight: 17 }}>{sub}</T>
    </View>
  );

  return (
    <Bubble onPress={open} onLongPress={hold} swell={1.02} accessibilityRole="link">
      <View style={{ backgroundColor: t.surface, borderColor: t.line, borderWidth: 1, borderRadius: 16, padding: big ? 16 : 12, gap: 10 }}>
        {big ? <>{identity}<View style={{ alignItems: "center" }}>{picture(310)}</View></> : (
          <View style={{ flexDirection: "row", gap: 12, alignItems: "center" }}>
            {picture(118)}
            {identity}
          </View>
        )}
        {/* the four main figures: two columns on the big card, one row on the compact one */}
        <View style={{ flexDirection: "row", flexWrap: "wrap", rowGap: 8 }}>
          {facts.map(([l, v]) => (
            <View key={l} style={{ width: big ? "50%" : "25%", paddingRight: 6 }}>
              <T v="muted" numberOfLines={1} style={{ fontSize: 10.5, lineHeight: 14 }}>{l}</T>
              <T style={{ fontSize: 13.5, fontFamily: ff("body", 600) }}>{v}</T>
            </View>
          ))}
        </View>
        <View style={{ flexDirection: "row", alignItems: "baseline", justifyContent: "space-between", gap: 8, borderTopWidth: 1, borderTopColor: t.line, paddingTop: 10 }}>
          {showPrices ? <>
            <T v="num" style={{ fontSize: 20, fontWeight: "700" }}>{(c.for_year ? c.price_for_year : c.price) != null ? usd(c.for_year ? c.price_for_year! : c.price!) : ND}</T>
            <T v="muted" style={{ fontSize: 12, flexShrink: 1, textAlign: "right" }}>{c.for_year ? `оцінка для ${c.for_year} р.` : `ціна, ${c.year_ref ?? "—"} р.`}{c.market ? ` · ${MARKET_OF[c.market]}` : ""}</T>
          </> : <>
            <T v="num" style={{ fontSize: 20, fontWeight: "700" }}>{c.running_per_year != null ? usd(c.running_per_year) : ND}</T>
            <T v="muted" style={{ fontSize: 12, flexShrink: 1, textAlign: "right" }}>утримання на рік, 15 000 км</T>
          </>}
        </View>
        {(c.group_count ?? 1) > 1 && (
          <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 6 }}>
            <T v="muted">Ще {c.group_count! - 1} {plural(c.group_count! - 1, "версія", "версії", "версій")}:</T>
            {/* a few other versions open directly; «+N» shows the whole generation */}
            {shown.map((m) => (
              <Bubble key={m.slug} onPress={() => openSlug(m.slug)} swell={1.08} accessibilityRole="link" style={verChip}>
                <Text style={{ fontSize: 12, fontFamily: ff("body", 500), color: t.ink }}>{m.name}</Text>
              </Bubble>
            ))}
            {(() => {
              const rest = c.group_count! - 1 - shown.length;
              return (
                <Bubble onPress={onAllVersions ?? (() => setAllVersions(!allVersions))} swell={1.08} accessibilityRole="button" style={[verChip, { backgroundColor: t.surface2 }]}>
                  <Text style={{ fontSize: 12, fontFamily: ff("body", 600), color: t.ink }}>{rest > 0 ? `+${rest}` : "Усі"}</Text>
                </Bubble>
              );
            })()}
          </View>
        )}
        {right ?? (
          <View style={{ flexDirection: "row", gap: 10 }}>
            <Button title="Детальніше" onPress={open} style={{ flex: 1 }} accessibilityHint="Відкриває картку модифікації." />
            <Button title={inCmp ? "У порівнянні" : "+ Порівняти"} check={inCmp} onPress={() => toast(toggleCompare(c.slug))} style={{ flex: 1 }} />
          </View>
        )}
      </View>
    </Bubble>
  );
}
