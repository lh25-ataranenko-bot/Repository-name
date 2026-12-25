import { useEffect, useState } from "react";
import { View } from "react-native";
import { PageHead, Card, Chip, Field, inRow, Loading, Notice, Row, Screen, T } from "@/components/ui";
import { MarketCurrency } from "@/components/MarketCurrency";
import { YearChooser } from "@/components/YearChooser";
import { convert, curSign, nf, toUsd, usd, usdCents, yearsWord } from "@/lib/format";
import { useStore } from "@/lib/store";
import { seriesColor, useTheme } from "@/lib/theme";
import type { Env, TcoNumbers, TcoResponse } from "@/lib/types";
import { useApi } from "@/lib/useApi";

const SEG: [keyof TcoNumbers, string][] = [["depreciation", "Знецінення"], ["F", "Пальне"], ["M", "ТО"], ["R", "Ремонти"], ["I", "Страхування"], ["O", "Інше"], ["C", "Кредит"]];
interface ScenarioRow { label: string; per_month: number; diff_per_month: number }

export default function Tco() {
  const t = useTheme();
  const { compare, ready, years, showPrices, currency, fx } = useStore(); // also re-renders prices when the currency changes
  // purchase prices typed by the visitor, in US dollars; without catalogue prices the TCO needs them
  const [prices, setPrices] = useState<Record<string, number>>({});
  const overrides = Object.fromEntries(Object.entries(prices).filter(([s]) => compare.includes(s)).map(([s, price]) => [s, { price }]));
  const chosen = Object.fromEntries(compare.filter((s) => years[s]).map((s) => [s, years[s]]));
  const [env, setEnv] = useState<Env>({ petrol: 58.5, diesel: 55.9, kwh: 4.32, h2: 650, rate: fx.usd_uah || 41.6, km: 15000, years: 5, other: 250 });
  // the dollar rate follows the official NBU rate (as on the site) until the user types their own
  const [rateTyped, setRateTyped] = useState(false);
  useEffect(() => { if (!rateTyped && fx.usd_uah) setEnv((e) => (e.rate === fx.usd_uah ? e : { ...e, rate: fx.usd_uah })); }, [fx.usd_uah, rateTyped]);
  const [loan, setLoan] = useState<{ down_payment_pct: number; rate_pct: number; term_months: number } | null>(null);
  const { data, error } = useApi<TcoResponse>(ready && compare.length ? "/api/tco" : null, { method: "POST", json: { slugs: compare, env, years: chosen, credit: loan, overrides } });
  const first = compare[0];
  const scen = useApi<{ rows: ScenarioRow[] }>(ready && first ? "/api/tco/scenarios" : null,
    { method: "POST", json: { slug: first, env, year: years[first] ?? null, credit: loan, overrides: overrides[first] ?? {} } }).data;
  const segColors = [t.muted, t.c1, t.c3, t.c2, t.c4, t.line, t.bad];
  const num = (k: keyof Env) => (v: string) => { const n = parseFloat(v.replace(",", ".")); if (Number.isFinite(n) && n >= 0) setEnv({ ...env, [k]: n }); };
  const max = Math.max(1, ...(data?.results ?? []).map((r) => (r.result ? r.result.total : 0)));
  const byName = (slug: string) => data?.results.find((r) => r.slug === slug)?.name;

  return (
    <Screen>
      <MarketCurrency band />
      <PageHead eyebrow="Калькулятор вартості володіння" title="Скільки насправді коштує авто"
        lead="Пальне, ТО, ремонти, страховка й втрата вартості за весь строк. Кожну цифру можна змінити, формула показана повністю." />
      <Card style={{ backgroundColor: t.surface2 }}><T v="mono" style={{ fontSize: 13, color: t.ink }}>TCO = P + F + M + R + I + O − S{"\n"}F = (D × C / 100) × Q</T></Card>
      <Row>{[1, 3, 5, 10].map((y) => <Chip key={y} label={`${y} ${yearsWord(y)}`} on={env.years === y} onPress={() => setEnv({ ...env, years: y })} />)}</Row>
      <Row style={{ alignItems: "flex-start" }}>
        <Field style={inRow} label="Пробіг за рік, км" keyboardType="numeric" defaultValue={String(env.km)} onChangeText={num("km")} />
        <Field style={inRow} label="Бензин, грн/л" keyboardType="decimal-pad" defaultValue={String(env.petrol)} onChangeText={num("petrol")} />
        <Field style={inRow} label="Дизель, грн/л" keyboardType="decimal-pad" defaultValue={String(env.diesel)} onChangeText={num("diesel")} />
        <Field style={inRow} label="Електро, грн/кВт·год" keyboardType="decimal-pad" defaultValue={String(env.kwh)} onChangeText={num("kwh")} />
        <Field style={inRow} label="Водень, грн/кг" keyboardType="decimal-pad" defaultValue={String(env.h2)} onChangeText={num("h2")} />
        <Field style={inRow} label="Курс, грн за $" keyboardType="decimal-pad" key={rateTyped ? "rate" : `rate-${env.rate}`} defaultValue={String(env.rate)}
          onChangeText={(v) => { setRateTyped(true); num("rate")(v); }} />
        {/* a sum: typed in the chosen currency, sent in dollars */}
        <Field style={inRow} label={`Інші витрати, ${curSign(currency)}/рік`} keyboardType="numeric" key={`other-${currency}`} defaultValue={String(Math.round(convert(env.other, currency)))}
          onChangeText={(v) => { const n = parseFloat(v.replace(",", ".")); if (Number.isFinite(n) && n >= 0) setEnv({ ...env, other: toUsd(n, currency) }); }} />
      </Row>
      <T v="label">Страхування</T>
      <Row>
        <Chip label="Лише ОСЦПВ" on={!env.kasko && !loan} onPress={() => !loan && setEnv({ ...env, kasko: false })} />
        <Chip label="ОСЦПВ + КАСКО" on={!!env.kasko || !!loan} onPress={() => setEnv({ ...env, kasko: true })} />
      </Row>
      <T v="muted">ОСЦПВ обов’язкова, її ціна залежить від об’єму двигуна. КАСКО ≈ 3 % ціни на рік{loan ? "; для кредиту банк його вимагає" : ""}. Знецінення й ремонти враховують вік авто, ТО й ремонти — пробіг.</T>
      {!compare.length ? <T v="muted">Додайте автомобілі до порівняння, щоб порахувати витрати.</T> : !data ? <Loading error={error} /> : (
        <>
          {data.comparison && <Notice tone="info">За {env.years} {yearsWord(env.years)} найдешевше обійдеться {byName(data.comparison.cheapest)} — на {usd(data.comparison.difference)} менше, ніж {byName(data.comparison.most_expensive)}.</Notice>}
          {!showPrices && (
            <Card>
              <T v="h3">Ціна купівлі</T>
              <T v="muted">Ринкових цін у каталозі поки немає: введіть, за скільки купуєте кожне авто. Від ціни рахуються знецінення, страхування й ціна перепродажу.</T>
              {data.results.map((r) => (
                <Field key={r.slug} label={`${r.name}, ${curSign(currency)}`} keyboardType="numeric" placeholder="Наприклад, 20000"
                  value={prices[r.slug] != null ? String(Math.round(convert(prices[r.slug], currency))) : ""}
                  onChangeText={(v) => {
                    const n = parseFloat(v.replace(/\s/g, "").replace(",", "."));
                    const next = { ...prices };
                    if (Number.isFinite(n) && n > 0) next[r.slug] = toUsd(n, currency); else delete next[r.slug];
                    setPrices(next);
                  }} />
              ))}
            </Card>
          )}
          {(() => {
            const miss = showPrices ? data.missing : data.missing.filter((m) => prices[m] != null);
            return miss.length > 0 && <Notice>Не вистачає даних для розрахунку: {miss.map(byName).join(", ")}.</Notice>;
          })()}
          <Row>{SEG.map(([k, l], i) => <Row key={k} style={{ gap: 4 }}><View style={{ width: 10, height: 10, borderRadius: 3, backgroundColor: segColors[i] }} /><T v="label">{l}</T></Row>)}</Row>
          <Card>
            <Row style={{ justifyContent: "space-between" }}><T v="h3">Кредит</T>
              <Chip label={loan ? "Купую в кредит ✓" : "Купую в кредит"} on={!!loan} onPress={() => setLoan(loan ? null : { down_payment_pct: 30, rate_pct: 18, term_months: 60 })} /></Row>
            {loan && (
              <Row style={{ alignItems: "flex-start" }}>
                <Field label="Внесок, %" keyboardType="numeric" defaultValue={String(loan.down_payment_pct)} onChangeText={(v) => { const n = Number(v); if (n >= 0 && n <= 95) setLoan({ ...loan, down_payment_pct: n }); }} />
                <Field label="Ставка, %" keyboardType="decimal-pad" defaultValue={String(loan.rate_pct)} onChangeText={(v) => { const n = Number(v.replace(",", ".")); if (n >= 0 && n <= 100) setLoan({ ...loan, rate_pct: n }); }} />
                <Field label="Строк, міс." keyboardType="numeric" defaultValue={String(loan.term_months)} onChangeText={(v) => { const n = Number(v); if (n >= 6 && n <= 120) setLoan({ ...loan, term_months: n }); }} />
              </Row>
            )}
          </Card>
          <YearChooser cars={data.results.map((r) => ({ slug: r.slug, name: r.name, year_from: r.years[0] ?? null, year_to: r.years[r.years.length - 1] ?? null, year_ref: r.year_ref }))} />
          {data.results.map((r, i) => (
            <Card key={r.slug}>
              <T v="h3" style={{ color: seriesColor(t, i) }}>{r.name}{r.year ? ` · ${r.year} р.` : ""}</T>
              {r.age != null && <T v="muted">Вік при купівлі: {r.age} р.</T>}
              {r.result ? (
                <>
                  <View style={{ flexDirection: "row", height: 18, borderRadius: 4, overflow: "hidden", backgroundColor: t.surface2 }}>
                    {SEG.map(([k], j) => <View key={k} style={{ width: `${((r.result![k] as number) / max) * 100}%`, backgroundColor: segColors[j] }} />)}
                  </View>
                  <Row style={{ justifyContent: "space-between" }}>
                    <View><T v="label">Разом</T><T v="num">{usd(r.result.total)}</T></View>
                    <View><T v="label">На місяць</T><T v="h3">{usd(r.result.per_month)}</T></View>
                    <View><T v="label">На 1 км</T><T v="h3">{usdCents(r.result.per_km, currency)}</T>{currency !== "UAH" && <T v="muted">{nf(r.result.per_km * env.rate, 1)} грн</T>}</View>
                  </Row>
                  {r.result.credit && <T v="small">Кредит: {usd(r.result.credit.monthly_payment)} на місяць, відсотки за час володіння {usd(r.result.C)}</T>}
                  <T v="muted">Купівля {usd(r.result.P)} · пальне {usd(r.result.F)} · ТО {usd(r.result.M)} · ремонти {usd(r.result.R)} · страхування {usd(r.result.I)} · перепродаж −{usd(r.result.S)}{r.consumption_real ? "" : " · витрата паспортна"}{r.estimated?.length ? " · ТО й ремонти ≈ оцінка за класом авто" : ""}</T>
                </>
              ) : <T v="muted">{!showPrices && prices[r.slug] == null ? "Введіть ціну купівлі вище" : "Немає даних для розрахунку"}</T>}
            </Card>
          ))}
          {scen && data.results[0] && (
            <Card>
              <T v="h3">Що буде, якщо… ({data.results[0].name})</T>
              {scen.rows.map((r) => (
                <Row key={r.label} style={{ justifyContent: "space-between", flexWrap: "nowrap" }}>
                  <T v="small" style={{ flex: 1 }}>{r.label}</T>
                  <T v="small" style={{ fontWeight: "700", color: r.diff_per_month > 0.5 ? t.bad : r.diff_per_month < -0.5 ? t.good : t.ink }}>
                    {Math.abs(r.diff_per_month) < 0.5 ? `${usd(r.per_month)}/міс` : `${r.diff_per_month > 0 ? "+" : "−"}${usd(Math.abs(r.diff_per_month))}/міс`}</T>
                </Row>
              ))}
            </Card>
          )}
        </>
      )}
    </Screen>
  );
}
