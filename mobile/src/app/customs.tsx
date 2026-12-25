import { useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import { View } from "react-native";
import { Card, Chip, Field, inRow, Loading, Notice, Row, Screen, T } from "@/components/ui";
import { api } from "@/lib/api";
import { BODY, fxText, nf, type Currency } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";
import type { Car } from "@/lib/types";

interface Money { uah: number; usd: number; eur: number }
interface Result { customs_total: Money; total: Money; lines: (Money & { key: string; label: string; how: string })[] }
interface Delivery { lines: (Money & { label: string; how: string })[]; total: Money; days: string }
interface Options { us_regions: { key: string; label: string }[]; ports: { key: string; label: string }[]; eu_countries: { key: string; label: string; km: number }[] }

const KEY: Record<Currency, keyof Money> = { USD: "usd", EUR: "eur", UAH: "uah" };
const fmt = (m: Money, c: Currency) => (c === "UAH" ? `${nf(m.uah)} ₴` : `${c === "EUR" ? "€" : "$"}${nf(m[KEY[c]])}`);
const others = (m: Money, c: Currency) => (["USD", "EUR", "UAH"] as Currency[]).filter((x) => x !== c).map((x) => fmt(m, x)).join(" · ");

export default function Customs() {
  const t = useTheme();
  const { currency: shown, fx } = useStore();
  const params = useLocalSearchParams<{ slug?: string; year?: string; from?: string }>();
  const [origin, setOrigin] = useState<"eu" | "us">(params.from === "eu" ? "eu" : "us");
  const [form, setForm] = useState({ price: "12000", currency: "USD" as Currency, year: "2018", fuel: "petrol", cc: "2000", kwh: "64", eu: false });
  const [route, setRoute] = useState({ body: "sedan", region: "northeast", port: "klaipeda", country: "germany", mode: "carrier" });
  const [manual, setManual] = useState<string | null>(null);
  const [opts, setOpts] = useState<Options | null>(null);
  const [delivery, setDelivery] = useState<Delivery | null>(null);
  const [data, setData] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { api<Options>("/api/delivery/options").then(setOpts).catch(() => null); }, []);
  useEffect(() => { setForm((f) => ({ ...f, currency: f.currency === "UAH" ? "UAH" : origin === "eu" ? "EUR" : "USD", eu: origin === "eu" && f.eu })); setManual(null); }, [origin]);

  useEffect(() => {
    if (!params.slug) return;
    api<Car>(`/api/cars/${params.slug}`).then((c) => {
      setForm((f) => ({
        ...f, fuel: c.fuel, cc: String(c.displacement ?? f.cc), kwh: String(c.battery ?? f.kwh),
        year: String(Number(params.year) || c.year_ref || f.year), price: String(c.price_by_year?.[params.year ?? ""] ?? c.price ?? f.price),
        currency: "USD",
      }));
      setRoute((r) => ({ ...r, body: c.body }));
      if (c.market === "us" || c.market === "eu") setOrigin(c.market);
    }).catch(() => null);
  }, [params.slug, params.year]);

  useEffect(() => {
    const timer = setTimeout(() => {
      api<Delivery>("/api/delivery", { method: "POST", json: { origin, ...route, fuel: form.fuel, usd_uah: fx.usd_uah, eur_uah: fx.eur_uah } })
        .then(setDelivery).catch((e: Error) => setError(e.message));
    }, 250);
    return () => clearTimeout(timer);
  }, [origin, route, form.fuel, fx.usd_uah, fx.eur_uah]);

  const n = (v: string) => Number(v.replace(",", "."));
  const deliveryValue = manual != null ? n(manual) || 0 : delivery ? delivery.total[KEY[form.currency]] : 0;

  useEffect(() => {
    const timer = setTimeout(() => {
      api<Result>("/api/customs", { method: "POST", json: {
        price: n(form.price), currency: form.currency, delivery: deliveryValue, production_year: n(form.year), fuel: form.fuel,
        cc: form.fuel === "petrol" || form.fuel === "diesel" ? n(form.cc) : null, battery_kwh: form.fuel === "electric" ? n(form.kwh) : null,
        eu_origin: origin === "eu" && form.eu, usd_uah: fx.usd_uah, eur_uah: fx.eur_uah,
      } }).then((d) => { setData(d); setError(null); }).catch((e: Error) => { setData(null); setError(e.message); });
    }, 300);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form, deliveryValue, origin, fx.usd_uah, fx.eur_uah]);

  const set = (k: keyof typeof form) => (v: string) => setForm({ ...form, [k]: v });
  const sign = form.currency === "EUR" ? "€" : form.currency === "UAH" ? "₴" : "$";
  return (
    <Screen>
      <T v="muted">Орієнтовно: доставка до кордону, мито, акциз, ПДВ і збір до Пенсійного фонду. Суми — у доларах, євро й гривнях.</T>
      <T v="label">Звідки їде авто</T>
      <Row><Chip label="З Америки" on={origin === "us"} onPress={() => setOrigin("us")} /><Chip label="З Європи" on={origin === "eu"} onPress={() => setOrigin("eu")} /></Row>

      <Card>
        <T v="h3">Авто</T>
        <Row style={{ alignItems: "flex-start" }}>
          <Field style={inRow} label={`Ціна, ${sign}`} keyboardType="numeric" value={form.price} onChangeText={set("price")} />
          <Field style={inRow} label="Рік випуску" keyboardType="numeric" value={form.year} onChangeText={set("year")} />
        </Row>
        <Row>{(["USD", "EUR", "UAH"] as Currency[]).map((c) => <Chip key={c} label={c === "USD" ? "$ Долар" : c === "EUR" ? "€ Євро" : "₴ Гривня"} on={form.currency === c} onPress={() => { setForm({ ...form, currency: c }); setManual(null); }} />)}</Row>
        <Row>{[["petrol", "Бензин"], ["diesel", "Дизель"], ["hybrid", "Гібрид"], ["electric", "Електро"], ["hydrogen", "Водень"]].map(([k, l]) => <Chip key={k} label={l} on={form.fuel === k} onPress={() => set("fuel")(k)} />)}</Row>
        {(form.fuel === "petrol" || form.fuel === "diesel") && <Field label="Об’єм, см³" keyboardType="numeric" value={form.cc} onChangeText={set("cc")} />}
        {form.fuel === "electric" && <Field label="Батарея, кВт·год" keyboardType="decimal-pad" value={form.kwh} onChangeText={set("kwh")} />}
        <Row>{Object.entries(BODY).map(([k, l]) => <Chip key={k} label={l} on={route.body === k} onPress={() => setRoute({ ...route, body: k })} />)}</Row>
      </Card>

      <Card>
        <T v="h3">Доставка {origin === "us" ? "зі США" : "з Європи"}</T>
        {origin === "us" ? (
          <>
            <T v="label">Де стоїть авто (аукціон)</T>
            <Row>{(opts?.us_regions ?? []).map((r) => <Chip key={r.key} label={r.label.split(" (")[0]} on={route.region === r.key} onPress={() => { setRoute({ ...route, region: r.key }); setManual(null); }} />)}</Row>
            <T v="label">Порт прибуття</T>
            <Row>{(opts?.ports ?? []).map((p) => <Chip key={p.key} label={p.label} on={route.port === p.key} onPress={() => { setRoute({ ...route, port: p.key }); setManual(null); }} />)}</Row>
          </>
        ) : (
          <>
            <T v="label">Країна купівлі</T>
            <Row>{(opts?.eu_countries ?? []).map((c) => <Chip key={c.key} label={c.label} on={route.country === c.key} onPress={() => { setRoute({ ...route, country: c.key }); setManual(null); }} />)}</Row>
            <Row><Chip label="Автовозом" on={route.mode === "carrier"} onPress={() => setRoute({ ...route, mode: "carrier" })} /><Chip label="Своїм ходом" on={route.mode === "drive"} onPress={() => setRoute({ ...route, mode: "drive" })} /></Row>
          </>
        )}
        {delivery && delivery.lines.map((l) => (
          <View key={l.label} style={{ gap: 2, borderBottomWidth: 1, borderBottomColor: t.line, paddingBottom: 6 }}>
            <Row style={{ justifyContent: "space-between" }}><T v="small" style={{ fontWeight: "700", flex: 1 }}>{l.label}</T><T v="small">{fmt(l, shown)}</T></Row>
            <T v="muted">{fxText(l.how, shown)}</T>
          </View>
        ))}
        {delivery && <T v="small" style={{ fontWeight: "800" }}>Доставка до кордону: {fmt(delivery.total, shown)} · {delivery.days}</T>}
        <Field label={`Доставка в митній вартості, ${sign}`} keyboardType="numeric" value={manual ?? String(deliveryValue)} onChangeText={setManual} />
        {manual != null && <T v="small" style={{ color: t.accent, fontWeight: "700" }} onPress={() => setManual(null)}>Повернути розрахунок</T>}
      </Card>

      {origin === "eu"
        ? <Row><Chip label="Виготовлено в ЄС, є EUR.1 (мито 0 %)" on={form.eu} onPress={() => setForm({ ...form, eu: !form.eu })} /></Row>
        : <T v="muted">Авто зі США сплачує мито 10 %: пільга діє лише з сертифікатом EUR.1 при ввезенні з ЄС.</T>}

      {error ? <Notice>{error}</Notice> : !data ? <Loading /> : (
        <>
          <Card>
            <T v="label">Розмитнення</T>
            <T v="num">{fmt(data.customs_total, shown)}</T>
            <T v="muted">≈ {others(data.customs_total, shown)}</T>
            <T v="label" style={{ marginTop: 8 }}>Разом: авто, доставка й розмитнення</T>
            <T v="h2">{fmt(data.total, shown)}</T>
            <T v="muted">≈ {others(data.total, shown)}</T>
          </Card>
          <Card>
            {data.lines.map((l) => (
              <View key={l.key} style={{ gap: 2, borderBottomWidth: 1, borderBottomColor: t.line, paddingBottom: 6 }}>
                <Row style={{ justifyContent: "space-between" }}><T v="small" style={{ fontWeight: "700" }}>{l.label}</T><T v="small">{fmt(l, shown)}</T></Row>
                <T v="muted">{fxText(l.how, shown)}</T>
              </View>
            ))}
          </Card>
          <Notice>Розрахунок орієнтовний: ставки, пільги й тарифи перевізників змінюються. Звірте з митною службою, брокером і перевізником.</Notice>
        </>
      )}
    </Screen>
  );
}
