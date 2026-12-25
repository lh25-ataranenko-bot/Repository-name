import { router } from "expo-router";
import { useEffect, useState } from "react";
import { Image, View } from "react-native";
import { Bubble, linkPeek, usePeek } from "@/components/Touch";
import { Button, Card, Chip, Field, inRow, PageHead, Row, Screen, Select, T } from "@/components/ui";
import { MarketCurrency } from "@/components/MarketCurrency";
import { CarRow } from "@/components/CarRow";
import { api } from "@/lib/api";
import { API_BASE } from "@/lib/api";
import { BODY, DRIVES, FUEL, nf, PRESET_FILTERS, PRESETS } from "@/lib/format";
import { useTheme } from "@/lib/theme";
import { useApi } from "@/lib/useApi";
import type { Car } from "@/lib/types";

// The same makes and tools as on the site's home page.
const MAKES = ["Toyota", "Volkswagen", "Skoda", "Renault", "Hyundai", "Kia", "BMW", "Mercedes-Benz", "Audi", "Nissan", "Ford", "Mazda"];
const TOOLS: [string, string, string][] = [
  ["/compare", "Порівняння", "До 5 модифікацій поруч: характеристики, витрати, надійність"],
  ["/tco", "Вартість володіння", "Пальне, ТО, ремонти, страховка й втрата вартості за роки"],
  ["/customs", "Розмитнення і доставка", "Мито, акциз, ПДВ і доставка з Європи чи США"],
  ["/auction", "Аукціони США і VIN", "Copart та IAAI: скільки ставити і що це за авто за VIN"],
  ["/check", "Аналіз оголошення", "Чи справедлива ціна і на що дивитися при огляді"],
  ["/assistant", "AI-помічник", "Запитання своїми словами"],
];
// the site's "how it works" and principles blocks
const STEPS: [string, string][] = [
  ["Задайте умови", "Бюджет, кузов, паливо, коробка, привід і призначення."],
  ["Отримайте список", "Модифікації, відсортовані за вашими пріоритетами."],
  ["Додайте 2–5 версій", "Порівняння конкретних двигунів і років."],
  ["Перегляньте різницю", "Таблиця, графіки, переваги й недоліки."],
  ["Порахуйте витрати", "Ваш пробіг, ціна пального, строк володіння."],
  ["Збережіть рішення", "У кабінеті або перейдіть до перевірки оголошення."],
];
const PRINCIPLES: [string, string][] = [
  ["«Немає даних» замість здогадок", "Якщо характеристики немає, ми не підставляємо значення іншої модифікації."],
  ["Паспорт окремо від реальності", "Паспортна й реальна витрата позначені окремо і не змішуються."],
  ["Видимі припущення", "Кожну цифру в калькуляторі можна змінити, а формула показана повністю."],
  ["Джерело і дата", "Кожна модифікація має джерело й дату оновлення."],
];
interface BrandRow { brand: string; models: number; modifications: number; logo?: string | null }

interface Parsed { filters: Record<string, string | number>; preset: string | null; tags: string[] }

export default function Home() {
  const peek = usePeek();
  const t = useTheme();
  const [q, setQ] = useState("");
  const brands = useApi<BrandRow[]>("/api/brands").data ?? [];
  const sum = (k: "models" | "modifications") => brands.reduce((a, b) => a + (b[k] || 0), 0);
  const makes = MAKES.map((m) => brands.find((b) => b.brand === m)).filter((b): b is BrandRow => !!b?.logo);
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

  // the site's quick pick: purpose, body, fuel, drive and gearbox, then the ranking
  const [qp, setQp] = useState({ preset: "balanced", body: "any", fuel: "any", drive: "any", trans: "any" });
  const pick = (k: keyof typeof qp) => (v: string) => setQp({ ...qp, [k]: v });
  const tile = { borderWidth: 1, borderColor: t.line, borderRadius: 14, backgroundColor: t.surface } as const;
  const sectionHead = (title: string, link?: [string, () => void]) => (
    <View style={{ flexDirection: "row", alignItems: "baseline", justifyContent: "space-between", marginTop: 12 }}>
      <T v="h2">{title}</T>
      {link && <T accessibilityRole="link" onPress={link[1]} style={{ color: t.accent, textDecorationLine: "underline", fontSize: 14.5 }}>{link[0]} →</T>}
    </View>
  );


  return (
    <Screen>
      <MarketCurrency band />
      <PageHead eyebrow="Порівняння конкретних модифікацій" title="Оберіть авто за фактами, а не за враженнями"
        lead="Порівнюйте конкретні версії з точним двигуном, коробкою передач і роками випуску. Рахуйте повну вартість володіння та дізнавайтеся, які вузли саме цієї модифікації ламаються найчастіше." />
      {brands.length > 0 && (
        <Row style={{ gap: 26 }}>
          {([[nf(brands.length), "марок"], [nf(sum("models")), "моделей"], [nf(sum("modifications")), "модифікацій"]] as [string, string][])
            .map(([v, l]) => <View key={l}><T v="num">{v}</T><T v="muted">{l}</T></View>)}
        </Row>
      )}
      <View style={{ gap: 8 }}>
        <Field label="Опишіть, яке авто шукаєте" value={q} onChangeText={setQ} maxLength={500} returnKeyType="search" placeholder="Напр. кросовер з автоматом для сім'ї"
          onSubmitEditing={() => parsed && go(parsed.filters, parsed.preset ?? "balanced", parsed.tags)} />
        {parsed?.tags.length ? <Row>{parsed.tags.map((x) => <Chip key={x} label={x} on />)}</Row> : null}
        <Button kind="primary" title="Підібрати" disabled={!parsed || !q.trim()} onPress={() => parsed && go(parsed.filters, parsed.preset ?? "balanced", parsed.tags)} />
        <T v="muted">{q.trim() && !parsed?.tags.length ? "Поки нічого не розпізнано" : "Напишіть кількома словами: кузов, паливо, коробку, марку чи для чого авто"}</T>
        <T v="muted">Пошук розпізнає паливо, КПП, привід, кузов і призначення авто. Приклади: «дизель повний привід», «економне авто для міста».</T>
      </View>
      <Card style={{ padding: 18, gap: 12, borderRadius: 16 }}>
        <T v="h2" style={{ fontSize: 19 }}>Швидкий підбір</T>
        <Row style={{ gap: 12, alignItems: "flex-start" }}>
          <Select label="Кузов" value={qp.body} onChange={pick("body")} style={inRow}
            options={[["any", "Будь-який"], ...Object.entries(BODY).filter(([k]) => ["sedan", "hatch", "crossover", "wagon", "liftback", "minivan", "pickup"].includes(k))] as [string, string][]} />
          <Select label="Паливо" value={qp.fuel} onChange={pick("fuel")} style={inRow}
            options={[["any", "Будь-яке"], ...Object.entries(FUEL).filter(([k]) => k !== "hydrogen")] as [string, string][]} />
          <Select label="Привід" value={qp.drive} onChange={pick("drive")} style={inRow} options={[["any", "Будь-який"], ...Object.entries(DRIVES)] as [string, string][]} />
          <Select label="Коробка" value={qp.trans} onChange={pick("trans")} style={inRow} options={[["any", "Будь-яка"], ["manual", "Механіка"], ["automatic", "Автомат"]]} />
          <Select label="Призначення" value={qp.preset} onChange={pick("preset")} style={inRow} options={Object.entries(PRESETS) as [string, string][]} />
        </Row>
        <Button kind="primary" title="Показати рейтинг варіантів" onPress={() => go({ max_price: 30000, ...PRESET_FILTERS[qp.preset],
          ...Object.fromEntries(Object.entries({ body: qp.body, fuel: qp.fuel, drive: qp.drive, trans: qp.trans }).filter(([, v]) => v !== "any")) }, qp.preset)} />
      </Card>
      {popular.length > 0 && (
        <>
          {sectionHead("Популярні модифікації", ["Весь каталог", () => router.navigate("/catalog")])}
          {popular.map((c) => <CarRow key={c.slug} car={c} big />)}
        </>
      )}
      {makes.length > 0 && (
        <>
          {sectionHead("Популярні марки", [`Усі ${nf(brands.length)} марок`, () => router.push("/brands")])}
          <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 10 }}>
            {makes.map((b) => (
              <Bubble key={b.brand} accessibilityRole="link" accessibilityLabel={b.brand} swell={1.06} onPress={() => router.push({ pathname: "/brand/[name]", params: { name: b.brand } })}
                onLongPress={linkPeek(peek, b.brand, "Моделі й покоління марки, довідка про неї.", () => router.push({ pathname: "/brand/[name]", params: { name: b.brand } }))}
                style={[tile, { width: "31%", flexGrow: 1, alignItems: "center", paddingVertical: 14, gap: 8 }]}>
                {/* the emblem keeps its colours on a light disc, so dark ones stay visible in the dark theme */}
                <View style={{ width: 62, height: 62, borderRadius: 31, backgroundColor: "#eef1f5", alignItems: "center", justifyContent: "center" }}>
                  <Image source={{ uri: API_BASE + b.logo }} style={{ width: 44, height: 36 }} resizeMode="contain" />
                </View>
                <T style={{ fontSize: 13, textAlign: "center", fontWeight: "500" }} numberOfLines={1}>{b.brand}</T>
              </Bubble>
            ))}
          </View>
        </>
      )}
      {sectionHead("Інструменти")}
      <View style={{ gap: 10 }}>
        {TOOLS.map(([href, title, d]) => (
          <Bubble key={href} accessibilityRole="link" swell={1.03} onPress={() => router.push(href as never)} onLongPress={linkPeek(peek, title, d, () => router.push(href as never))}
            style={[tile, { padding: 16, gap: 4 }]}>
            <T v="h3">{title}</T>
            <T v="muted">{d}</T>
          </Bubble>
        ))}
      </View>
      {sectionHead("Як проходить підбір")}
      <View style={{ flexDirection: "row", flexWrap: "wrap", rowGap: 18 }}>
        {STEPS.map(([title, d], i) => (
          <View key={title} style={{ width: "50%", paddingRight: 12, gap: 4, borderTopWidth: 1, borderTopColor: t.line, paddingTop: 10 }}>
            <T v="mono" style={{ color: t.needle, fontWeight: "500" }}>{i + 1}</T>
            <T v="h3" style={{ fontSize: 15 }}>{title}</T>
            <T v="muted">{d}</T>
          </View>
        ))}
      </View>
      <View style={[tile, { marginTop: 12 }]}>
        {PRINCIPLES.map(([title, d], i) => (
          <View key={title} style={{ padding: 16, gap: 4, borderTopWidth: i ? 1 : 0, borderTopColor: t.line }}>
            <T v="h3" style={{ fontSize: 15 }}>{title}</T>
            <T v="muted">{d}</T>
          </View>
        ))}
      </View>
      <T v="muted" style={{ fontSize: 12, marginTop: 8, marginBottom: 56 }}>
        AutoWise. Характеристики з відкритих джерел (виробники, Euro NCAP, NHTSA, Wikidata та ін.); у кожної модифікації вказані джерело й дата оновлення. Оцінки й розрахунки довідкові: перед купівлею перевіряйте авто наживо. Емблеми марок належать їхнім власникам.
      </T>
    </Screen>
  );
}
