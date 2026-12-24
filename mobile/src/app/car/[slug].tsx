import { router, Stack, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { api, API_BASE } from "@/lib/api";
import { Image, Linking, ScrollView, View } from "react-native";
import { Bubble, linkPeek, usePeek } from "@/components/Touch";
import { Button, Card, Chip, Loading, Pill, Row, ScoreBars, Screen, CarArt, T, useToast } from "@/components/ui";
import { ASSIST, BODY, DRIVE, FUEL, MARKET_OF, amountUnit, consUnit, isEV, nameOf, nf, span, usd, years } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";
import type { Car, CarPhoto, HintInfo, Nhtsa } from "@/lib/types";
import { useApi } from "@/lib/useApi";
import { Reviews } from "@/components/Reviews";
import { Hint } from "@/components/Hint";

export default function CarScreen() {
  const peek = usePeek();
  const { slug, year: yearParam } = useLocalSearchParams<{ slug: string; year?: string }>();
  const [year, setYear] = useState<number | null>(yearParam ? Number(yearParam) : null);
  const t = useTheme();
  const toast = useToast();
  const { compare, toggleCompare, setCompare, setYear: setCarYear, favs, toggleFav, showPrices } = useStore();
  const { data: c, error } = useApi<Car>(`/api/cars/${encodeURIComponent(slug)}`);
  useEffect(() => { api(`/api/cars/${encodeURIComponent(slug)}/view`, { method: "POST" }).catch(() => null); }, [slug]);
  const photos = useApi<CarPhoto[]>(`/api/cars/${encodeURIComponent(slug)}/photos`).data ?? [];
  const family = useApi<{ generations_list: { generation: string; year_from: number; year_to: number; in_production?: boolean; modifications: Car[] }[] }>(
    c ? `/api/models/${encodeURIComponent(c.brand)}/${encodeURIComponent(c.model)}` : null).data;
  const similar = useApi<{ items: (Car & { diff: { price: number | null; tco_5y: number | null; running_per_year?: number | null } })[] }>(`/api/cars/${encodeURIComponent(slug)}/similar`).data;
  if (!c) return <Screen><Loading error={error} /></Screen>;
  const ND = "Немає даних";
  const v = (x: number | null, u = "", d = 0) => (x != null ? `${nf(x, d)}${u ? " " + u : ""}` : ND);
  const section = (title: string, rows: ([string, string] | [string, string, HintInfo | null | undefined])[]) => (
    <Card>
      <T v="h3">{title}</T>
      {rows.map(([k, val, hint]) => (
        <Row key={k} style={{ justifyContent: "space-between", flexWrap: "nowrap" }}>
          <T v="muted" style={{ flex: 1 }}>{k}</T>
          <Hint info={val === ND ? null : hint} text={val} style={{ fontWeight: "600", color: val === "Немає даних" ? t.muted : t.ink, textAlign: "right", flexShrink: 1 }} />
        </Row>
      ))}
    </Card>
  );
  const inCmp = compare.includes(c.slug);
  const fav = favs.includes(c.slug);

  return (
    <Screen>
      <Stack.Screen options={{ title: `${c.model} ${c.name}` }} />
      <Row style={{ gap: 4 }}>
        <Hint v="eyebrow" info={c.explain?.brand} text={c.brand} /><T v="eyebrow">›</T>
        <Hint v="eyebrow" info={c.explain?.model} text={c.model} /><T v="eyebrow">›</T>
        <Hint v="eyebrow" info={c.explain?.generation} text={c.generation} />
      </Row>
      <T v="h1">{nameOf(c)}</T>
      <T v="muted">{years(c)} · {FUEL[c.fuel]} · {BODY[c.body]} · {DRIVE[c.drive]} привід</T>
      {c.photo ? (
        <View style={{ gap: 4 }}>
          <Image source={{ uri: API_BASE + c.photo.url }} style={{ width: "100%", aspectRatio: c.photo.width / c.photo.height, borderRadius: 10 }} accessibilityLabel={nameOf(c)} />
          <T v="muted">Фото: {c.photo.author} · {c.photo.license}</T>
          {photos.length > 1 && (
            // the other photos of this modification, each with its author and licence (the main one is above)
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 8 }}>
              {photos.filter((p) => p.url !== c.photo!.url).map((p) => (
                <View key={p.id} style={{ width: 200, gap: 2 }}>
                  <Image source={{ uri: API_BASE + p.url }} style={{ width: 200, aspectRatio: p.width / p.height, borderRadius: 8 }} accessibilityLabel={nameOf(c)} />
                  <T v="small" numberOfLines={2}>Фото: {p.author} · {p.license_label}</T>
                </View>
              ))}
            </ScrollView>
          )}
        </View>
      ) : <View style={{ alignItems: "center" }}><CarArt body={c.body} brand={c.brand} model={c.model} logo={c.brand_logo} logoDark={c.brand_logo_dark} car={c.car_art} width={300} /></View>}
      <Row>{c.market && <Pill text={`Ринок: ${MARKET_OF[c.market]}`} tone="plain" />}<T v="muted">{c.source ?? "—"} · {c.updated_at ?? "—"}</T></Row>
      <Row>
        <Button kind={inCmp ? "primary" : "default"} title={inCmp ? "У порівнянні" : "+ Порівняти"} check={inCmp} onPress={() => toast(toggleCompare(c.slug))} />
        <Button title={fav ? "★ В обраному" : "☆ В обране"} onPress={() => { toggleFav(c.slug); toast(fav ? "Прибрано з обраного" : "Додано в обране"); }} />
        <Button title="Розрахувати витрати" onPress={() => {
          // The TCO tab works on the comparison list: put this car first and keep the chosen year.
          setCompare([c.slug, ...compare.filter((x) => x !== c.slug)].slice(0, 5));
          if (year) setCarYear(c.slug, year);
          router.push("/tco");
        }} />
        <Button title="Перевірити оголошення" onPress={() => router.push({ pathname: "/check", params: year ? { slug: c.slug, year: String(year) } : { slug: c.slug } })} />
        <Button title="Розмитнення" onPress={() => router.push({ pathname: "/customs", params: year ? { slug: c.slug, year: String(year) } : { slug: c.slug } })} />
      </Row>
      {showPrices && (c.years?.length ?? 0) > 0 && (
        <Card>
          <T v="h3">Ціна за роком випуску</T>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
            {c.years!.map((y) => <Chip key={y} label={String(y)} on={(year ?? c.year_ref) === y} onPress={() => setYear(y)} />)}
          </ScrollView>
          <T v="small">Орієнтовна ціна авто {year ?? c.year_ref} року: <T v="small" style={{ fontWeight: "800" }}>{usd(c.price_by_year?.[String(year ?? c.year_ref)] ?? null)}</T></T>
          <T v="muted">Розраховано від ціни {c.year_ref} р. зі знеціненням за рік.</T>
        </Card>
      )}
      <Row style={{ justifyContent: "space-between" }}>
        {showPrices && <View><T v="label">Ціна ({year ?? c.year_ref} р.)</T><T v="num">{usd(year ? c.price_by_year?.[String(year)] ?? null : c.price)}</T></View>}
        <View><T v="label">100 км</T><T v="num">{c.cost_per_100km != null ? `$${nf(c.cost_per_100km, 2)}` : "—"}</T></View>
        {showPrices
          ? <View><T v="label">5 років</T><T v="num">{usd(c.tco_5y)}</T></View>
          : <View><T v="label">Утримання на рік</T><T v="num">{usd(c.running_per_year ?? null)}</T></View>}
      </Row>
      {(() => {
        const y = year ?? c.year_ref;
        const p = y ? c.price_by_year?.[String(y)] : null;
        if (!p || c.depreciation == null) return null;
        const at = (n: number) => p * Math.pow(1 - c.depreciation!, n);
        return (
          <Card>
            <T v="h3">Прогноз вартості</T>
            <T v="muted">Якщо купити авто {y} року зараз за {usd(p)}:</T>
            <Row style={{ justifyContent: "space-between" }}>
              {[3, 5, 10].map((n) => <View key={n}><T v="label">через {n} р.</T><T v="h3">{usd(at(n))}</T></View>)}
            </Row>
          </Card>
        );
      })()}
      <Card><T v="h3">Оцінки</T><ScoreBars series={[c.scores]} /></Card>
      {section("Двигун і трансмісія", [["Двигун", c.explain?.engine?.title ?? FUEL[c.fuel], c.explain?.engine], ["Код двигуна", c.engine_code ?? ND, c.explain?.engine], ["Об’єм", c.displacement != null ? `${nf(c.displacement)} см³` : isEV(c) ? "— (електро)" : ND], ["Потужність", v(c.hp, "к.с.")], ["Крутний момент", v(c.torque, "Н·м")], ["КПП", c.transmission ?? ND, c.explain?.transmission], ["Привід", DRIVE[c.drive] ?? ND, c.explain?.drive]])}
      {section("Динаміка й економічність", [["0–100 км/год", v(c.acc, "с", 1)], ["Макс. швидкість", v(c.vmax, "км/год")], ["Витрата (паспорт)", v(c.cons_pass, consUnit(c), 1)], ["Витрата (реальна)", v(c.cons_real, consUnit(c), 1)], [isEV(c) ? "Батарея (корисна)" : "Бак", isEV(c) ? v(c.battery, "кВт·год") : v(c.tank, amountUnit(c), c.fuel === "hydrogen" ? 1 : 0)], ["Запас ходу (реальний)", v(c.range_km, "км")]])}
      {section("Кузов і габарити", [["Кузов", BODY[c.body] ?? ND, c.explain?.body], ["Покоління", c.generation, c.explain?.generation], ["Д × Ш × В", c.length ? `${nf(c.length)} × ${nf(c.width)} × ${nf(c.height)} мм` : ND], ["Колісна база", v(c.wheelbase, "мм")], ["Кліренс", v(c.clearance, "мм")], ["Багажник", v(c.trunk, "л")], ["Споряджена маса", c.weight != null && c.estimated?.includes("weight") ? `≈ ${nf(c.weight)} кг (оцінка ${c.weight_basis})` : v(c.weight, "кг")]])}
      {section("Безпека й ринок", [["Euro NCAP", c.ncap != null ? `${"★".repeat(c.ncap)}${"☆".repeat(5 - c.ncap)} (${c.ncap_year}${c.ncap_reference ? ", довідково" : ""})` : ND], ["Подушки безпеки", v(c.airbags)], ["ТО на рік", c.maint_per_year != null ? `${c.estimated?.includes("maint_per_year") ? "≈ " : ""}${usd(c.maint_per_year)}` : ND], ["Знецінення на рік", c.depreciation != null ? `${nf(c.depreciation * 100, 1)} %` : ND], ["Ліквідність", c.liquidity ?? ND]])}
      {/* the official Euro NCAP report, when the rating came from it (as the site links it) */}
      {c.ncap != null && c.ncap_source?.startsWith("https://") && <T v="small" accessibilityRole="link" style={{ color: t.accent }} onPress={() => Linking.openURL(c.ncap_source!)}>Звіт Euro NCAP на euroncap.com ↗</T>}
      {c.assists.length > 0 && (
        <Card>
          <T v="h3">Асистенти водія</T>
          <Row>{c.assists.map((a) => (
            <View key={a} style={{ backgroundColor: t.surface2, borderRadius: 999, paddingHorizontal: 10, paddingVertical: 4, borderWidth: 1, borderColor: t.line }}>
              <Hint info={c.explain?.assists?.[a]} text={ASSIST[a] ?? a} />
            </View>
          ))}</Row>
        </Card>
      )}
      {family && family.generations_list.reduce((n, g) => n + g.modifications.length, 0) > 1 && (
        <Card>
          <T v="h3">Інші версії {c.model}</T>
          {family.generations_list.slice().reverse().map((g) => (
            <View key={g.generation} style={{ gap: 4 }}>
              <T v="label">{g.generation} · {span(g.year_from, g.year_to, g.in_production)}</T>
              <Row>{g.modifications.map((m) => (
                <Chip key={m.slug} label={m.name} on={m.slug === c.slug}
                  onPress={() => m.slug !== c.slug && router.push({ pathname: "/car/[slug]", params: { slug: m.slug } })} />
              ))}</Row>
            </View>
          ))}
        </Card>
      )}
      {similar && similar.items.length > 0 && (
        <Card>
          <T v="h3">{showPrices ? "Схожі за класом і ціною" : "Схожі за класом"}</T>
          <T v="muted">{showPrices ? "Інші моделі того ж типу кузова з ціною в межах ±30 %." : "Інші моделі того ж типу кузова, схожі за розміром, потужністю й роками випуску."}</T>
          {similar.items.map((s) => (
            <Bubble key={s.slug} accessibilityRole="link" swell={1.02} onPress={() => router.push({ pathname: "/car/[slug]", params: { slug: s.slug } })}
              onLongPress={() => peek({ kicker: "Авто", title: `${s.brand} ${s.model} ${s.name}`, facts: [["Надійність", s.reliability != null ? `${s.reliability}/100` : "—"], ["Потужність", s.hp != null ? `${nf(s.hp)} к.с.` : "—"]],
                actions: [{ label: "Відкрити", icon: "→", run: () => router.push({ pathname: "/car/[slug]", params: { slug: s.slug } }) }] })}
              style={{ paddingVertical: 6, borderTopWidth: 1, borderTopColor: t.line }}>
              <T style={{ fontWeight: "700" }}>{s.brand} {s.model} {s.name}</T>
              {showPrices
                ? <T v="small">{usd(s.price)} · володіння 5 р.: {usd(s.tco_5y)}{s.diff.tco_5y != null ? ` (${s.diff.tco_5y < 0 ? "дешевше" : "дорожче"} на ${usd(Math.abs(s.diff.tco_5y))})` : ""} · надійність {s.reliability ?? "—"}</T>
                : <T v="small">утримання {usd(s.running_per_year ?? null)}/рік{s.diff.running_per_year != null && Math.abs(s.diff.running_per_year) >= 0.5 ? ` (${s.diff.running_per_year < 0 ? "дешевше" : "дорожче"} на ${usd(Math.abs(s.diff.running_per_year))})` : ""} · надійність {s.reliability ?? "—"} · {s.hp != null ? `${nf(s.hp)} к.с.` : "—"}</T>}
            </Bubble>
          ))}
        </Card>
      )}
      <Reviews slug={c.slug} />
      <Card>
        <T v="h3">Типові несправності</T>
        {c.issues.length ? c.issues.map((i) => (
          <Row key={i.part} style={{ justifyContent: "space-between", flexWrap: "nowrap" }}>
            <View style={{ flex: 1 }}><T v="small">{i.part}</T><T v="label">{i.frequency}</T></View>
            <T v="small" style={{ fontWeight: "700" }}>{i.cost ? usd(i.cost) : "—"}</T>
          </Row>
        )) : <T v="muted">Немає даних</T>}
        <T v="muted">Упевненість в оцінці надійності: {c.reliability_confidence ?? "—"}{c.owners_reliability ? `. Враховано оцінки власників: ${c.owners_reliability.average} з 5 (${nf(c.owners_reliability.count)})` : ""}</T>
      </Card>
      {c.nhtsa && <OwnersComplaints n={c.nhtsa} />}
    </Screen>
  );
}

function OwnersComplaints({ n }: { n: Nhtsa }) {
  return (
    <Card>
      <T v="h3">Скарги власників у США (NHTSA)</T>
      <T v="muted">{nf(n.complaints)} скарг за {n.years[0]}–{n.years[1]} мод. роки{n.crash ? `, ДТП: ${n.crash}` : ""}{n.fire ? `, займання: ${n.fire}` : ""}</T>
      {n.systems.map((s) => (
        <Row key={s.name} style={{ justifyContent: "space-between", flexWrap: "nowrap" }}>
          <T v="small" style={{ flex: 1 }}>{s.name}</T>
          <T v="small" style={{ fontWeight: "700" }}>{Math.round(s.share * 100)}%</T>
        </Row>
      ))}
      {n.recalls_total > 0 && <T v="small">Відкличні кампанії: {nf(n.recalls_total)}{n.recalls.length ? ` (${n.recalls.slice(0, 3).map((r) => `${r.year} ${r.component.toLowerCase()}`).join("; ")})` : ""}</T>}
      <T v="muted">Це кількість звернень до регулятора, а не частота поломок. Для версій, що не продавалися в США, даних може не бути.</T>
    </Card>
  );
}
