import { useEffect, useState } from "react";
import { ScrollView } from "react-native";
import { Chip, Field, Row, T } from "./ui";

/** A year typed by hand; it is applied once four digits inside the catalogue's range are typed; empty = any. */
function YearField({ label, value, min, max, onChange }: { label: string; value: number | null; min?: number | null; max?: number | null; onChange: (v: number | null) => void }) {
  const [text, setText] = useState(value ? String(value) : "");
  useEffect(() => setText(value ? String(value) : ""), [value]);
  const bad = text !== "" && (text.length < 4 || (min != null && +text < min) || (max != null && +text > max));
  return (
    <Field label={label} keyboardType="number-pad" maxLength={4} placeholder="Будь-який" value={text} style={{ minWidth: 120 }}
      onChangeText={(v) => {
        v = v.replace(/\D/g, "").slice(0, 4); setText(v);
        if (!v) onChange(null);
        else if (v.length === 4 && (min == null || +v >= min) && (max == null || +v <= max)) onChange(+v);
      }}
      onBlur={() => { if (bad) setText(value ? String(value) : ""); }} />
  );
}

/** Production years from–to: typed by hand or tapped in the rows of years below. */
export function YearRange({ from, to, years, onChange }: { from: number | null; to: number | null; years: number[]; onChange: (from: number | null, to: number | null) => void }) {
  const min = years.length ? years[years.length - 1] : null, max = years.length ? years[0] : null;
  const setFrom = (y: number | null) => onChange(y, y && to && to < y ? y : to);
  const setTo = (y: number | null) => onChange(y && from && from > y ? y : from, y);
  return (
    <>
      <Row>
        <YearField label="Рік випуску від" value={from} min={min} max={max} onChange={setFrom} />
        <YearField label="Рік випуску до" value={to} min={min} max={max} onChange={setTo} />
      </Row>
      <T v="muted" style={{ fontSize: 12 }}>Введіть рік або виберіть нижче (верхній ряд — «від», нижній — «до»).</T>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
        <Chip label="Від: будь-який" on={!from} onPress={() => setFrom(null)} />
        {years.map((y) => <Chip key={y} label={String(y)} on={from === y} onPress={() => setFrom(y)} />)}
      </ScrollView>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 6 }}>
        <Chip label="До: будь-який" on={!to} onPress={() => setTo(null)} />
        {years.map((y) => <Chip key={y} label={String(y)} on={to === y} onPress={() => setTo(y)} />)}
      </ScrollView>
    </>
  );
}
