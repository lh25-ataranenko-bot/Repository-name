import { View } from "react-native";
import { Chip, Row, T } from "./ui";
import { CURRENCIES, MARKETS, nf } from "@/lib/format";
import { useStore } from "@/lib/store";

/** Market (all, Europe, USA) and the currency prices are shown in; both are remembered on the device. */
export function MarketCurrency({ showRates = false }: { showRates?: boolean }) {
  const { market, setMarket, currency, setCurrency, fx } = useStore();
  return (
    <View style={{ gap: 6 }}>
      <Row><T v="label">Ринок:</T>{MARKETS.map(([k, l]) => <Chip key={k} label={l} on={market === k} onPress={() => setMarket(k)} />)}</Row>
      <Row><T v="label">Валюта:</T>{CURRENCIES.map(([k, l]) => <Chip key={k} label={l} on={currency === k} onPress={() => setCurrency(k)} />)}</Row>
      {showRates && <T v="muted">Курс: 1 $ = {nf(fx.usd_uah, 2)} ₴ · 1 € = {nf(fx.eur_uah, 2)} ₴</T>}
    </View>
  );
}
