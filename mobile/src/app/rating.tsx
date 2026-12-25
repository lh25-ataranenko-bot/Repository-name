import { router, useLocalSearchParams } from "expo-router";
import { useState } from "react";
import { ScrollView, View } from "react-native";
import { Bar, Button, Card, Chip, Field, Loading, Row, Screen, T, useToast } from "@/components/ui";
import { AUTO_TYPES, catsFor, DRIVES, FUEL, HYBRID_TYPES, PRESET_FILTERS, PRESETS, usd, years, convert, curSign, toUsd, nf, fxText } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";
import type { CategoryKey, Facets, Meta, RatingResponse } from "@/lib/types";
import { useApi } from "@/lib/useApi";
import { optList, useOptions } from "@/lib/options";
import { YearRange } from "@/components/YearRange";

export default function Rating() {
  const p = useLocalSearchParams<Record<string, string>>();
  const t = useTheme();
  const toast = useToast();
  const { compare, toggleCompare, market, currency, showPrices } = useStore();
  const CATS = catsFor(showPrices);
  const [preset, setPreset] = useState(p.preset ?? "balanced");
  const [budget, setBudget] = useState(Number(p.max_price ?? 30000));
  const [weights, setWeights] = useState<Record<CategoryKey, number> | null>(null);
  const [editing, setEditing] = useState(false);
  const meta = useApi<Meta>("/api/meta");
  const num = (v?: string) => (v ? Number(v) : null);
  const [yFrom, setYFrom] = useState<number | null>(num(p.year_from ?? p.year));
  const [yTo, setYTo] = useState<number | null>(num(p.year_to ?? p.year));
  const [trans, setTrans] = useState(p.trans ?? "any");
  const [transType, setTransType] = useState(p.trans_type ?? "");
  const [drive, setDrive] = useState(p.drive ?? PRESET_FILTERS[p.preset ?? ""]?.drive ?? "any");
  const [fuel, setFuel] = useState(p.fuel ?? "any");
  const [hybridType, setHybridType] = useState(p.hybrid_type ?? "");
  const [clearance, setClearance] = useState<number | null>(num(p.min_clearance) ?? PRESET_FILTERS[p.preset ?? ""]?.min_clearance ?? null);
  const facets = useApi<Facets>("/api/catalog/facets").data;
  const yearList = facets?.year_min && facets.year_max
    ? Array.from({ length: facets.year_max - facets.year_min + 1 }, (_, i) => facets.year_max! - i) : [];
  const filters = {
    market, max_price: showPrices ? budget : null, year_from: yFrom, year_to: yTo, year: yFrom && yFrom === yTo ? yFrom : null,
    trans, trans_type: trans === "automatic" && transType ? transType : null, drive, min_clearance: clearance, fuel, hybrid_type: fuel === "hybrid" && hybridType ? hybridType : null, body: p.body ?? "any",
    brand: p.brand || null, model: p.model || null,
  };
  const opts = useOptions({ brand: p.brand, model: p.model, year_from: yFrom, year_to: yTo, body: p.body, fuel, hybrid_type: filters.hybrid_type, trans, trans_type: filters.trans_type, drive });
  const { data, error } = useApi<RatingResponse>("/api/rating", { method: "POST", json: weights ? { weights, filters } : { preset, filters } });
  const choosePreset = (k: string) => {
    const was = PRESET_FILTERS[preset], now = PRESET_FILTERS[k];
    setPreset(k); setWeights(null);
    // "Бездоріжжя" turns on all-wheel drive and 180 mm+ clearance; leaving it turns them off again
    if (now) { if (now.drive) setDrive(now.drive); setClearance(now.min_clearance ?? null); }
    else if (was) { if (was.drive && drive === was.drive) setDrive("any"); setClearance(null); }
  };
  const shown = weights ?? (meta.data ? meta.data.presets[preset]?.w ?? meta.data.presets.balanced.w : null);
  const bump = (k: CategoryKey, d: number) => {
    if (!shown) return;
    setWeights({ ...shown, [k]: Math.max(0, Math.min(10, shown[k] + d)) });
  };
  const tags = p.tags ? p.tags.split("|").filter(Boolean) : [];

  return (
    <Screen>
      {tags.length > 0 && <Row><T v="label">З вашого запиту:</T>{tags.map((x) => <Chip key={x} label={x} on />)}</Row>}
      <T v="label">Пріоритет</T>
      <Row>
        {Object.entries(PRESETS).map(([k, n]) => <Chip key={k} label={n} on={!weights && preset === k} onPress={() => choosePreset(k)} />)}
        <Chip label={weights ? "Власні ваги ✓" : "Налаштувати ваги"} on={!!weights || editing} onPress={() => setEditing(!editing)} />
      </Row>
      {editing && shown && (
        <Card>
          <T v="muted">Вага 0 — категорія не враховується, 10 — найважливіша. {showPrices ? "Бюджет і обов’язкові умови" : "Обов’язкові умови"} все одно працюють як фільтри.</T>
          {CATS.map(([k, l]) => (
            <Row key={k} style={{ flexWrap: "nowrap", justifyContent: "space-between" }}>
              <T v="small" style={{ flex: 1 }}>{l}</T>
              <Button small title="−" accessibilityLabel={`Зменшити вагу: ${l}`} disabled={shown[k] <= 0} onPress={() => bump(k, -1)} />
              <T v="h3" style={{ width: 28, textAlign: "center" }}>{shown[k]}</T>
              <Button small title="+" accessibilityLabel={`Збільшити вагу: ${l}`} disabled={shown[k] >= 10} onPress={() => bump(k, 1)} />
            </Row>
          ))}
          {weights && <Button small kind="ghost" title="Повернути профіль" onPress={() => setWeights(null)} />}
        </Card>
      )}
      {showPrices && <>
      <T v="label">Бюджет: {budget ? usd(budget) : "без обмеження"}</T>
      <Row>{[10000, 20000, 30000, 50000, 100000, 250000, 0].map((b) => <Chip key={b} label={b ? usd(b) : "Без обмеження"} on={budget === b} onPress={() => setBudget(b)} />)}</Row>
      <Field label={`Точна сума, ${curSign(currency)}`} keyboardType="number-pad" value={budget ? String(Math.round(convert(budget, currency))) : ""} placeholder="Без обмеження"
        onChangeText={(v) => setBudget(Math.max(0, Math.round(toUsd(Number(v.replace(/\D/g, "")) || 0, currency))))} />
      </>}
      <YearRange from={yFrom} to={yTo} years={yearList} onChange={(a, b) => { setYFrom(a); setYTo(b); }} />
      <T v="label">Паливо</T>
      <Row>
        <Chip label="Будь-яке" on={fuel === "any"} onPress={() => { setFuel("any"); setHybridType(""); }} />
        {optList(Object.entries(FUEL), opts?.fuels, fuel).map(([k, l]) => <Chip key={k} label={l} on={fuel === k} onPress={() => { setFuel(k); setHybridType(""); }} />)}
      </Row>
      {fuel === "hybrid" && <>
        <T v="label">Тип гібриду</T>
        <Row>
          <Chip label="Будь-який" on={!hybridType} onPress={() => setHybridType("")} />
          {optList(Object.entries(HYBRID_TYPES), opts?.hybrid_types, hybridType).map(([k, l]) => <Chip key={k} label={l} on={hybridType === k} onPress={() => setHybridType(k)} />)}
        </Row>
      </>}
      <T v="label">Коробка</T>
      <Row>
        <Chip label="Будь-яка" on={trans === "any"} onPress={() => { setTrans("any"); setTransType(""); }} />
        {optList([["automatic", "Автоматична"], ["manual", "Механіка"]], opts?.trans, trans).map(([k, l]) =>
          <Chip key={k} label={l} on={trans === k} onPress={() => { setTrans(k); setTransType(""); }} />)}
      </Row>
      {trans === "automatic" && <>
        <T v="label">Тип автомата</T>
        <Row>
          <Chip label="Будь-який" on={!transType} onPress={() => setTransType("")} />
          {optList(Object.entries(AUTO_TYPES), opts?.trans_types, transType).map(([k, l]) => <Chip key={k} label={l} on={transType === k} onPress={() => setTransType(k)} />)}
        </Row>
      </>}
      <T v="label">Привід</T>
      <Row>
        <Chip label="Будь-який" on={drive === "any"} onPress={() => setDrive("any")} />
        {optList(Object.entries(DRIVES), opts?.drives, drive).map(([k, l]) => <Chip key={k} label={l} on={drive === k} onPress={() => setDrive(k)} />)}
      </Row>
      <T v="label">Кліренс</T>
      <Row>
        {[null, 150, 180, 200].map((c) => <Chip key={String(c)} label={c ? `від ${c} мм` : "Будь-який"} on={clearance === c} onPress={() => setClearance(c)} />)}
      </Row>
      {!data ? <Loading error={error} /> : (
        <>
          <T v="muted">Підходить: {nf(data.matched)} з {nf(data.matched + data.excluded_total)}{data.matched > data.ranked.length ? `, показано найкращі ${nf(data.ranked.length)}` : ""}. {showPrices ? "Бюджет та інші умови" : "Умови"} працюють як фільтри.</T>
          {data.ranked.map((r, i) => (
            <Card key={r.car.slug} style={i === 0 ? { borderColor: t.needle, borderWidth: 1 } : undefined}>
              <Row style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
                <T v="num" style={{ color: i === 0 ? t.needle : t.muted, width: 28 }}>{i + 1}</T>
                <View style={{ flex: 1, gap: 2 }}>
                  <T v="h3">{r.car.brand} {r.car.model} {r.car.name}</T>
                  <T v="muted">{years(r.car)} · {FUEL[r.car.fuel]}{!showPrices ? "" : r.car.for_year ? ` · ${usd(r.car.price_for_year ?? null)} за авто ${r.car.for_year} р.` : ` · ${usd(r.car.price)}`}</T>
                </View>
                <View style={{ alignItems: "center" }}><T v="num">{r.score ?? "—"}</T><T v="label">з 100</T></View>
              </Row>
              <View style={{ gap: 4 }}>
                {CATS.map(([k, l]) => (
                  <Row key={k} style={{ flexWrap: "nowrap" }}><T v="label" style={{ width: 120 }}>{l}</T><Bar value={r.car.scores[k]} /></Row>
                ))}
              </View>
              {r.reasons.map((x) => (
                <T v="small" key={x.text} style={{ color: x.kind === "minus" ? t.bad : x.kind === "note" ? t.muted : t.ink }}>
                  {x.kind === "plus" ? "+ " : x.kind === "minus" ? "− " : "· "}{fxText(x.text, currency)}
                </T>
              ))}
              <Row>
                <Button small title="Детальніше" onPress={() => router.push({ pathname: "/car/[slug]", params: { slug: r.car.slug } })} />
                <Button small kind={compare.includes(r.car.slug) ? "primary" : "default"} title={compare.includes(r.car.slug) ? "У порівнянні" : "+ Порівняти"} check={compare.includes(r.car.slug)} onPress={() => toast(toggleCompare(r.car.slug))} />
              </Row>
            </Card>
          ))}
          {data.excluded.length > 0 && (
            <Card>
              <T v="h3">Не пройшли обов’язкові умови</T>
              {data.excluded.map((x) => <T v="small" key={x.slug}>{x.name}: <T v="muted">{x.reasons.map((y) => fxText(y, currency)).join("; ")}</T></T>)}
            </Card>
          )}
        </>
      )}
    </Screen>
  );
}
