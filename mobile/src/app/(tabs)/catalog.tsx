import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { FlatList, ScrollView, Text, View } from "react-native";
import { CarRow } from "@/components/CarRow";
import { Bubble, ToTop, usePeek, useToTop } from "@/components/Touch";
import { Button, Chip, Field, Loading, PageHead, Row, T } from "@/components/ui";
import { MissingCar } from "@/components/MissingCar";
import { MarketCurrency } from "@/components/MarketCurrency";
import { useStore } from "@/lib/store";
import { NameSearch } from "@/components/NameSearch";
import { AUTO_TYPES, BODY, DRIVES, FUEL, HYBRID_TYPES, nf, plural } from "@/lib/format";
import { optList, useOptions } from "@/lib/options";
import { YearRange } from "@/components/YearRange";
import { useTheme } from "@/lib/theme";
import type { Car, Facets } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const SORTS: [string, string][] = [["recommended", "Рекомендовані"], ["reliability", "Надійність"], ["newest", "Новіші"], ["price", "Ціна"], ["cost", "Економічність"], ["tco", "Володіння 5 р."], ["acc", "Розгін"]];
// without catalogue prices: no price sort, and "tco" orders by yearly running costs
const SORTS_NO_PRICE: [string, string][] = [["recommended", "Рекомендовані"], ["reliability", "Надійність"], ["newest", "Новіші"], ["cost", "Економічність"], ["tco", "Утримання на рік"], ["acc", "Розгін"]];

export default function Catalog() {
  const list = useRef<FlatList<Car>>(null);
  const top = useToTop();
  const t = useTheme();
  const [q, setQ] = useState("");
  const [fuel, setFuel] = useState("any");
  const [body, setBody] = useState("any");
  const [sort, setSort] = useState("recommended");
  const [brand, setBrand] = useState("");
  const [model, setModel] = useState("");
  const [yFrom, setYFrom] = useState<number | null>(null);
  const [yTo, setYTo] = useState<number | null>(null);
  const year = yFrom && yFrom === yTo ? yFrom : null;
  const [hybridType, setHybridType] = useState("");
  const [trans, setTrans] = useState("any");
  const [transType, setTransType] = useState("");
  const [drive, setDrive] = useState("any");
  const [current, setCurrent] = useState(false);
  const [grouped, setGrouped] = useState(true);
  const [open, setOpen] = useState(false); // the filters stay folded so the list starts on the first screen
  const { market, showPrices } = useStore();
  const facets = useApi<Facets>("/api/catalog/facets").data;
  const years = facets?.year_min && facets.year_max
    ? Array.from({ length: facets.year_max - facets.year_min + 1 }, (_, i) => facets.year_max! - i) : [];
  const params = new URLSearchParams({ sort });
  if (q) params.set("q", q);
  if (fuel !== "any") params.set("fuel", fuel);
  if (fuel === "hybrid" && hybridType) params.set("hybrid_type", hybridType);
  if (body !== "any") params.set("body", body);
  if (brand) params.set("brand", brand);
  if (model) params.set("model", model);
  if (yFrom) params.set("year_from", String(yFrom));
  if (yTo) params.set("year_to", String(yTo));
  if (year) params.set("year", String(year));
  if (trans !== "any") params.set("trans", trans);
  if (transType) params.set("trans_type", transType);
  if (drive !== "any") params.set("drive", drive);
  if (grouped) params.set("group", "true");
  if (current) params.set("in_production", "true");
  if (market !== "all") params.set("market", market);
  params.set("limit", "30");
  const { data, error, loading, reload } = useApi<{ total: number; count: number; versions?: number; items: Car[] }>(`/api/cars?${params}`);
  // the chosen conditions, each removable with one tap
  const chips: [string, () => void][] = [];
  if (q) chips.push([`«${q}»`, () => setQ("")]);
  if (brand) chips.push([brand, () => { setBrand(""); setModel(""); }]);
  if (model) chips.push([model, () => setModel("")]);
  if (yFrom || yTo) chips.push([yFrom && yTo ? (yFrom === yTo ? `${yFrom} р.` : `${yFrom}–${yTo}`) : yFrom ? `від ${yFrom} р.` : `до ${yTo} р.`, () => { setYFrom(null); setYTo(null); }]);
  if (fuel !== "any") chips.push([FUEL[fuel], () => { setFuel("any"); setHybridType(""); }]);
  if (fuel === "hybrid" && hybridType) chips.push([HYBRID_TYPES[hybridType].replace(/ \(.*\)$/, ""), () => setHybridType("")]);
  if (body !== "any") chips.push([BODY[body], () => setBody("any")]);
  if (trans !== "any") chips.push([trans === "manual" ? "Механіка" : "Автомат", () => { setTrans("any"); setTransType(""); }]);
  if (transType) chips.push([AUTO_TYPES[transType].replace(/ \(.*\)$/, ""), () => setTransType("")]);
  if (drive !== "any") chips.push([`${DRIVES[drive]} привід`, () => setDrive("any")]);
  if (current) chips.push(["Випускаються зараз", () => setCurrent(false)]);
  const opts = useOptions({ brand, model, year_from: yFrom, year_to: yTo, body, fuel, hybrid_type: fuel === "hybrid" ? hybridType : "", trans, trans_type: transType, drive, in_production: current ? "true" : "" });
  const resetAll = () => chips.forEach(([, off]) => off());
  // the sort is a drop-down, as on the site: a small menu of the orders
  const sorts = showPrices ? SORTS : SORTS_NO_PRICE;
  const sortName = sorts.find(([k]) => k === sort)?.[1] ?? sorts[0][1];
  const peek = usePeek();
  const chooseSort = () => peek({ kicker: "Сортування", title: "Сортувати за", text: "Порядок карток у каталозі.",
    actions: sorts.map(([k, v]) => ({ label: v, icon: k === sort ? "✓" : " ", run: () => setSort(k) })) });
  // Further pages are appended as the list scrolls.
  const [extra, setExtra] = useState<Car[]>([]);
  const [paging, setPaging] = useState(false);
  useEffect(() => setExtra([]), [data]);
  const items = [...(data?.items ?? []), ...extra];
  const loadMore = async () => {
    if (!data || paging || items.length >= data.count) return;
    setPaging(true);
    const p = new URLSearchParams(params);
    p.set("offset", String(items.length));
    try {
      const next = await api<{ items: Car[] }>(`/api/cars?${p}`);
      setExtra((e) => [...e, ...next.items]);
    } catch {
      /* the next scroll retries */
    } finally {
      setPaging(false);
    }
  };

  return (
    <View style={{ flex: 1, backgroundColor: t.bg }}>
    <FlatList
      ref={list}
      onScroll={top.onScroll}
      scrollEventThrottle={100}
      style={{ backgroundColor: t.bg }}
      contentContainerStyle={{ padding: 16, gap: 12, paddingBottom: 96 }}
      data={items}
      onEndReached={loadMore}
      onEndReachedThreshold={0.5}
      ListFooterComponent={paging ? <Loading /> : data && data.items.length > 0 ? <View style={{ paddingVertical: 12 }}><MissingCar brand={brand} model={model} year={year} query={q} /></View> : undefined}
      keyExtractor={(c) => c.slug}
      renderItem={({ item }) => <CarRow car={item}
        // «+N» on a grouped card shows the whole generation, as on the site
        onAllVersions={() => { setBrand(item.brand); setModel(item.model); setQ(item.generation); setGrouped(false); }} />}
      refreshing={loading && !!data}
      onRefresh={reload}
      keyboardShouldPersistTaps="handled"
      ListHeaderComponent={
        <View style={{ gap: 12 }}>
          <MarketCurrency band />
          <PageHead eyebrow={`Каталог · модифікацій: ${data ? nf(data.total) : "…"}${facets ? ` · марок: ${nf(Object.keys(facets.brands ?? {}).length)}` : ""}${facets?.year_min ? ` · роки ${facets.year_min}–${facets.year_max}` : ""}`}
            title="Каталог автомобілів" lead="Кожен двигун і коробка — окремою карткою." />
          {data ? <T v="lead" style={{ fontSize: 15 }}>{grouped
            ? `Знайдено: ${nf(data.versions ?? data.count)} ${plural(data.versions ?? data.count, "модифікація", "модифікації", "модифікацій")} у ${nf(data.count)} ${plural(data.count, "поколінні", "поколіннях", "поколіннях")}`
            : `Знайдено: ${nf(data.count)} з ${nf(data.total)}`}</T> : <Loading error={error} />}
          <Field label="Пошук" placeholder="Модель, покоління, код двигуна" value={q} onChangeText={setQ} autoCorrect={false} />
          {/* the site's row of controls: filters, grouping, the sort as a drop-down */}
          <Row style={{ alignItems: "center", gap: 10 }}>
            <Button small title={open ? "Сховати фільтри" : `Фільтри${chips.length ? ` (${chips.length})` : ""}`} onPress={() => setOpen(!open)} />
            <Bubble onPress={() => setGrouped(!grouped)} accessibilityRole="checkbox" accessibilityState={{ checked: grouped }} swell={1.08}
              style={{ flexDirection: "row", alignItems: "center", gap: 7, paddingVertical: 6 }}>
              <View style={{ width: 20, height: 20, borderRadius: 5, borderWidth: 1.5, borderColor: grouped ? t.accent : t.muted, backgroundColor: grouped ? t.accent : "transparent", alignItems: "center", justifyContent: "center" }}>
                {grouped && <Text style={{ color: t.accentInk, fontSize: 13, fontWeight: "800", lineHeight: 15 }}>✓</Text>}
              </View>
              <T>Групувати</T>
            </Bubble>
            <Bubble onPress={chooseSort} accessibilityRole="button" accessibilityLabel={`Сортування: ${sortName}`} swell={1.08}
              style={{ flexDirection: "row", alignItems: "center", gap: 6, borderWidth: 1, borderColor: t.line, borderRadius: 8, paddingHorizontal: 12, paddingVertical: 8, backgroundColor: t.surface }}>
              <T>{sortName}</T><T v="muted">▾</T>
            </Bubble>
          </Row>
          {chips.length > 0 && <Row>{chips.map(([l, off]) => <Chip key={l} label={`${l}  ×`} on onPress={off} />)}<Button small kind="ghost" title="Скинути все" onPress={resetAll} /></Row>}
          {open && <>
          <NameSearch onPick={(s) => { setBrand(s.brand); setModel(s.type === "model" ? s.model ?? "" : ""); }} />
          <Chip label="Лише ті, що випускаються зараз" on={current} onPress={() => setCurrent(!current)} />
          <T v="label">Марка</T>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
            <Chip label="Усі марки" on={!brand} onPress={() => { setBrand(""); setModel(""); }} />
            {Object.keys(facets?.brands ?? {}).map((b) => <Chip key={b} label={b} on={brand === b} onPress={() => { setBrand(b); setModel(""); }} />)}
          </ScrollView>
          {brand !== "" && (
            <>
              <T v="label">Модель</T>
              <Row>
                <Chip label="Усі моделі" on={!model} onPress={() => setModel("")} />
                {(facets?.brands[brand] ?? []).map((m) => <Chip key={m} label={m} on={model === m} onPress={() => setModel(m)} />)}
              </Row>
            </>
          )}
          <YearRange from={yFrom} to={yTo} years={years} onChange={(a, b) => { setYFrom(a); setYTo(b); }} />
          {year !== null && <T v="muted">Модифікації, що випускалися у {year} році, з оцінкою ціни для цього року.</T>}
          <Row><Chip label="Будь-яке паливо" on={fuel === "any"} onPress={() => { setFuel("any"); setHybridType(""); }} />{optList(Object.entries(FUEL), opts?.fuels, fuel).map(([k, v]) => <Chip key={k} label={v} on={fuel === k} onPress={() => { setFuel(k); setHybridType(""); }} />)}</Row>
          {fuel === "hybrid" && <Row><Chip label="Будь-який гібрид" on={!hybridType} onPress={() => setHybridType("")} />{optList(Object.entries(HYBRID_TYPES), opts?.hybrid_types, hybridType).map(([k, v]) => <Chip key={k} label={v} on={hybridType === k} onPress={() => setHybridType(k)} />)}</Row>}
          <Row><Chip label="Будь-який кузов" on={body === "any"} onPress={() => setBody("any")} />{optList(Object.entries(BODY), opts?.bodies, body).map(([k, v]) => <Chip key={k} label={v} on={body === k} onPress={() => setBody(k)} />)}</Row>
          <Row><Chip label="Будь-яка коробка" on={trans === "any"} onPress={() => { setTrans("any"); setTransType(""); }} />{optList([["automatic", "Автомат"], ["manual", "Механіка"]], opts?.trans, trans).map(([k, v]) => <Chip key={k} label={v} on={trans === k} onPress={() => { setTrans(k); setTransType(""); }} />)}</Row>
          {trans === "automatic" && <Row><Chip label="Будь-який автомат" on={!transType} onPress={() => setTransType("")} />{optList(Object.entries(AUTO_TYPES), opts?.trans_types, transType).map(([k, v]) => <Chip key={k} label={v} on={transType === k} onPress={() => setTransType(k)} />)}</Row>}
          <Row><Chip label="Будь-який привід" on={drive === "any"} onPress={() => setDrive("any")} />{optList(Object.entries(DRIVES), opts?.drives, drive).map(([k, v]) => <Chip key={k} label={v} on={drive === k} onPress={() => setDrive(k)} />)}</Row>
          </>}
        </View>
      }
      ListEmptyComponent={data ? <View style={{ gap: 10 }}><T v="muted">Нічого не знайдено. Послабте фільтри.</T>
        <MissingCar key={`${brand}|${model}|${year}|${q}`} brand={brand} model={model} year={year} query={q} /></View> : undefined}
    />
    <ToTop show={top.show} onPress={() => list.current?.scrollToOffset({ offset: 0, animated: true })} />
    </View>
  );
}
