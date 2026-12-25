import { View } from "react-native";
import { Seg, T } from "./ui";
import { CURRENCIES, MARKETS, nf } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";

/** The site's band under the header: market (all, Europe, USA) and the currency as glass switches, and the exchange rate.
 *  `band` draws it edge to edge at the top of a section; without it, it sits inside a card. */
export function MarketCurrency({ band = false }: { band?: boolean; showRates?: boolean }) {
  const t = useTheme();
  const { market, setMarket, currency, setCurrency, fx } = useStore();
  const src = fx.source === "nbu" ? `офіційний курс НБУ${fx.date ? ` на ${fx.date.split("-").reverse().join(".")}` : ""}` : "типовий (курс НБУ недоступний)";
  return (
    <View style={[{ gap: 10 }, band && { marginHorizontal: -16, marginTop: -16, paddingHorizontal: 16, paddingVertical: 14, backgroundColor: t.band, borderBottomWidth: 1, borderBottomColor: t.line }]}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
        <T v="muted" style={{ width: 54 }}>Ринок</T>
        <Seg label="Ринок" options={MARKETS.map(([k, l]) => [k, l.replace("Усі ринки", "Усі")] as const)} value={market} onChange={setMarket} />
      </View>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
        <T v="muted" style={{ width: 54 }}>Валюта</T>
        <Seg label="Валюта" options={CURRENCIES.map(([k, l]) => [k, l.replace("Долар", "USD").replace("Євро", "EUR").replace("Гривня", "UAH")] as const)} value={currency} onChange={setCurrency} />
      </View>
      <T v="muted">Курс: $1 = {nf(fx.usd_uah, 2)} грн · €1 = {nf(fx.eur_uah, 2)} грн · {src}</T>
    </View>
  );
}
