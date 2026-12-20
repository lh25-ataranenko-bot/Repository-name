import { useEffect, useState } from "react";
import { Linking, View } from "react-native";
import { VinLookup } from "@/components/VinLookup";
import { Card, Chip, Field, inRow, Notice, Row, Screen, T } from "@/components/ui";
import { api } from "@/lib/api";
import { span, usd, type Currency } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";
import type { AuctionResult, Landed, VinCandidate } from "@/lib/types";

type Options = { damage: { key: string; label: string }[]; states: string[]; ports: { key: string; label: string }[] };
const num = (s: string) => (s.trim() === "" ? null : Math.max(0, Number(s.replace(",", ".")) || 0));

export default function Auction() {
  const t = useTheme();
  const { currency, fx, showPrices } = useStore();
  const [opts, setOpts] = useState<Options | null>(null);
  const [auction, setAuction] = useState<"copart" | "iaai">("copart");
  const [car, setCar] = useState<VinCandidate | null>(null);
  const [vin, setVin] = useState<string | null>(null);
  const [f, setF] = useState({ year: "", lot: "", state: "NJ", port: "klaipeda", damage: "front", odo: "", retail: "", bid: "", market: "", broker: "400", margin: "10" });
  const [runDrive, setRunDrive] = useState(true);
  const [clean, setClean] = useState(false);
  const [res, setRes] = useState<AuctionResult | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => { api<Options>("/api/auction/options").then(setOpts).catch(() => null); }, []);
  useEffect(() => {
    if (!car) return;
    const timer = setTimeout(() => {
      api<AuctionResult>("/api/auction", { method: "POST", json: {
        slug: car.slug, year: num(f.year) || undefined, auction, lot: f.lot.trim() || undefined, vin: vin ?? undefined, state: f.state, port: f.port,
        damage: f.damage, run_drive: runDrive, clean_title: clean, odometer_mi: num(f.odo) ?? undefined, retail_value: num(f.retail) || undefined,
        bid: num(f.bid) ?? undefined, market_price: num(f.market) || undefined, broker: num(f.broker) ?? 0, margin_pct: Math.min(60, num(f.margin) ?? 0), usd_uah: fx.usd_uah, eur_uah: fx.eur_uah,
      } }).then((r) => { setRes(r); setErr(null); }).catch((e: Error) => setErr(e.message));
    }, 300);
    return () => clearTimeout(timer);
  }, [car, vin, f, auction, runDrive, clean, fx.usd_uah, fx.eur_uah]);

  const set = (k: keyof typeof f) => (v: string) => setF({ ...f, [k]: v });
  const others = (v: number) => (["USD", "EUR", "UAH"] as Currency[]).filter((c) => c !== currency).map((c) => usd(v, c)).join(" · ");
  const sc: Landed | null = res ? res.current ?? res.example : null;
  const line = (label: string, v: number, how?: string) => (
    <View key={label + how} style={{ gap: 2, borderBottomWidth: 1, borderBottomColor: t.line, paddingBottom: 6 }}>
      <Row style={{ justifyContent: "space-between", flexWrap: "nowrap" }}><T v="small" style={{ fontWeight: "700", flex: 1 }}>{label}</T><T v="small">{usd(v)}</T></Row>
      {how ? <T v="muted">{how}</T> : null}
    </View>
  );

  return (
    <Screen>
      <T v="muted">Введіть VIN і дані з картки лоту Copart чи IAAI: порахуємо ціну виграшу, рекомендовану ставку й повну вартість в Україні без ремонту.</T>
      <Row><Chip label="Copart" on={auction === "copart"} onPress={() => setAuction("copart")} /><Chip label="IAAI" on={auction === "iaai"} onPress={() => setAuction("iaai")} /></Row>
      <Card>
        <T v="h3">Авто</T>
        <VinLookup label="VIN з картки лоту" autoPick actionLabel="Рахувати"
          onPick={(c, r) => { setCar(c); setVin(r.vin); setF((x) => ({ ...x, year: String(r.decoded?.year ?? c.year_ref ?? "") })); }} />
        {car && <Notice tone="info">{car.brand} {car.model} {car.generation} · {car.name} · {span(car.year_from, car.year_to)}</Notice>}
        <Field label="Номер лоту (необов’язково)" keyboardType="numeric" value={f.lot} onChangeText={(v) => set("lot")(v.replace(/[^0-9A-Za-z-]/g, ""))} />
        <T v="muted">Аукціони не віддають дані лотів стороннім застосункам: перепишіть пошкодження, штат і ставку з картки лоту.</T>
      </Card>
      <Card>
        <T v="h3">Дані лоту</T>
        <Row style={{ alignItems: "flex-start" }}>
          <Field style={inRow} label="Рік" keyboardType="numeric" value={f.year} onChangeText={set("year")} />
          <Field style={inRow} label="Пробіг, миль" keyboardType="numeric" value={f.odo} onChangeText={set("odo")} />
          <Field style={inRow} label="Est. Retail / ACV, $" keyboardType="numeric" value={f.retail} onChangeText={set("retail")} />
          <Field style={inRow} label="Поточна ставка, $" keyboardType="numeric" value={f.bid} onChangeText={set("bid")} />
        </Row>
        <Field label="Ринкова ціна в Україні, $" keyboardType="numeric" value={f.market} onChangeText={set("market")}
          placeholder={showPrices ? "оцінимо самі" : "такого ж авто з оголошень"} />
        <T v="muted">{showPrices ? "Необов’язково: замінить нашу оцінку." : "Потрібна для рекомендованої ставки: ціна такого ж авто в доброму стані."}</T>
        <T v="label">Пошкодження</T>
        <Row>{(opts?.damage ?? []).map((d) => <Chip key={d.key} label={d.label} on={f.damage === d.key} onPress={() => set("damage")(d.key)} />)}</Row>
        <T v="label">Штат майданчика</T>
        <Row>{(opts?.states ?? []).map((s) => <Chip key={s} label={s} on={f.state === s} onPress={() => set("state")(s)} />)}</Row>
        <T v="label">Порт прибуття</T>
        <Row>{(opts?.ports ?? []).map((p) => <Chip key={p.key} label={p.label} on={f.port === p.key} onPress={() => set("port")(p.key)} />)}</Row>
        <Row><Chip label="Заводиться і їде" on={runDrive} onPress={() => setRunDrive(!runDrive)} /><Chip label="Чистий титул" on={clean} onPress={() => setClean(!clean)} /></Row>
        <Row style={{ alignItems: "flex-start" }}>
          <Field style={inRow} label="Брокер, $" keyboardType="numeric" value={f.broker} onChangeText={set("broker")} />
          <Field style={inRow} label="Запас від ринку, %" keyboardType="numeric" value={f.margin} onChangeText={set("margin")} />
        </Row>
      </Card>
      {err && <Notice>{err}</Notice>}
      {car && res && (
        <>
          <Card>
            {res.winning && <><T v="label">Очікувана ціна виграшу</T><T v="num">{usd(res.winning.low)} – {usd(res.winning.high)}</T>
              <T v="muted">{res.winning.damage}; без пошкоджень у США ≈ {usd(res.winning.us_value)}</T></>}
            {res.recommended && <><T v="label" style={{ marginTop: 8 }}>Рекомендована макс. ставка</T><T v="num">{res.recommended.bid > 0 ? usd(res.recommended.bid) : "—"}</T>
              <T v="muted">без ремонту, із запасом {f.margin || 0} % від ринку</T></>}
            {res.market && <><T v="label" style={{ marginTop: 8 }}>Ринкова ціна в Україні</T><T v="num">{usd(res.market.value)}</T>
              <T v="muted">у доброму стані, без ремонту</T></>}
            {sc && <><T v="label" style={{ marginTop: 8 }}>Разом в Україні {res.current ? "за вашою ставкою" : "за рекомендованою ставкою"}</T><T v="h2">{usd(sc.total)}</T>
              <T v="muted">з доставкою й розмитненням, без ремонту · {others(sc.total)}</T></>}
          </Card>
          {res.verdict && <Notice tone={res.verdict.tone === "bad" ? "warn" : "info"}>{res.verdict.kind === "over"
            ? `Поточна ставка вища за рекомендовану: без ремонту авто обійдеться ≈ ${usd(res.verdict.amount)}.`
            : `Є запас: можна піднімати ставку ще ≈ на ${usd(res.verdict.amount)}.`}</Notice>}
          {res.warnings.map((w) => <Notice key={w}>{w}</Notice>)}
          {sc && (
            <Card>
              <T v="h3">З чого складається</T>
              {line("Ставка на аукціоні", sc.bid)}
              {sc.fee_lines.map((l) => line(l.label, l.usd, res.auction))}
              {sc.delivery_lines.map((l) => line(l.label, l.usd, l.how))}
              {sc.customs_lines.map((l) => line(l.label, l.usd, l.how))}
              {line("Брокер, сертифікація, реєстрація", sc.other)}
              <T v="small" style={{ fontWeight: "800" }}>Разом без ремонту: {usd(sc.total)} · доставка {sc.delivery_days}</T>
            </Card>
          )}
          {res.links.map((l) => <T key={l.url} v="small" style={{ color: t.accent, fontWeight: "700" }} onPress={() => Linking.openURL(l.url)}>{l.label} ↗</T>)}
          {res.notes.map((n) => <T key={n} v="muted">{n}</T>)}
          <Notice>{res.disclaimer}</Notice>
        </>
      )}
    </Screen>
  );
}
