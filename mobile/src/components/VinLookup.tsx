import { useState } from "react";
import { View } from "react-native";
import { Button, Chip, Field, Notice, Row, T } from "@/components/ui";
import { api } from "@/lib/api";
import { FUEL, span, usd } from "@/lib/format";
import { useStore } from "@/lib/store";
import { useTheme } from "@/lib/theme";
import type { VinCandidate, VinResult } from "@/lib/types";

/** VIN → decoded car → catalogue modifications to pick from (a sure match is taken at once when autoPick is set). */
export function VinLookup({ onPick, autoPick = false, exclude = [], actionLabel = "Обрати", label = "VIN" }: {
  onPick: (c: VinCandidate, r: VinResult) => void; autoPick?: boolean; exclude?: string[]; actionLabel?: string; label?: string;
}) {
  const t = useTheme();
  useStore();
  const [raw, setRaw] = useState("");
  const [res, setRes] = useState<VinResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const look = async (extra: Record<string, string> = {}) => {
    const v = raw.replace(/[\s-]/g, "").toUpperCase();
    if (!v) return;
    setBusy(true); setErr(null);
    try {
      const qs = new URLSearchParams(extra).toString();
      const r = await api<VinResult>(`/api/vin/${encodeURIComponent(v)}${qs ? "?" + qs : ""}`);
      setRes(r);
      const best = r.best ? r.candidates.find((c) => c.slug === r.best) : undefined;
      if (autoPick && best && !exclude.includes(best.slug)) { onPick(best, r); setRes({ ...r, candidates: [] }); setRaw(""); }
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  const d = res?.decoded;
  return (
    <View style={{ gap: 8 }}>
      <Field label={label} value={raw} onChangeText={setRaw} autoCapitalize="characters" autoCorrect={false} maxLength={20}
        placeholder="17 символів" onSubmitEditing={() => look()} />
      <Button kind="primary" title={busy ? "Визначаю…" : "Визначити авто"} disabled={busy || !raw.trim()} onPress={() => look()} />
      {err && <Notice>{err}</Notice>}
      {res && !res.valid && <Notice>{res.errors.join(" ")}</Notice>}
      {res?.valid && (
        <View style={{ gap: 6 }}>
          <T v="small" style={{ fontWeight: "700" }}>
            {d ? `${d.brand}${d.model ? " " + d.model : ""}${d.year ? `, ${d.year} р.` : ""}${d.generation ? ` · ${d.generation}` : ""}` : res.brands.join(" / ") || "Виробник невідомий"}
            {d?.displacement ? ` · ${(d.displacement / 1000).toFixed(1)} л` : ""}{d?.fuel ? ` · ${FUEL[d.fuel] ?? d.fuel}` : ""}
          </T>
          <T v="muted">{res.country ? `Зібрано: ${res.country}. ` : ""}{res.source === "nhtsa" ? "Дані NHTSA (США)." : "Розшифровано з VIN."}</T>
          {res.choose_brand.length > 0 && <><T v="label">Оберіть марку</T><Row>{res.choose_brand.map((b) => <Chip key={b} label={b} onPress={() => look({ brand: b })} />)}</Row></>}
          {res.choose_model.length > 0 && (
            <><T v="label">VIN не каже модель — оберіть</T>
              <Row>{res.choose_model.map((m) => <Chip key={m} label={m} onPress={() => look({ model: m, ...(d?.brand ? { brand: d.brand } : {}) })} />)}</Row></>
          )}
          {res.candidates.map((c) => (
            <View key={c.slug} style={{ borderWidth: 1, borderColor: t.line, borderRadius: 10, padding: 10, gap: 6 }}>
              <T v="small" style={{ fontWeight: "700" }}>{c.brand} {c.model} {c.generation} · {c.name}</T>
              <T v="muted">{span(c.year_from, c.year_to)}{c.price != null ? ` · ${usd(c.price)}` : ""}{c.slug === res.best ? " · збіг за VIN" : ""}</T>
              <Button small title={exclude.includes(c.slug) ? "Уже обрано" : actionLabel} disabled={exclude.includes(c.slug)} onPress={() => onPick(c, res)} />
            </View>
          ))}
        </View>
      )}
    </View>
  );
}
