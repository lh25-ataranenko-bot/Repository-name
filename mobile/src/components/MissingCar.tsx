import { useState } from "react";
import { View } from "react-native";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";
import { Button, Card, Field, Row, T } from "./ui";

interface Known { brand: string; model: string; modifications: number }

/** «Не знайшли авто?»: tells the editors which car is missing. Signed-in users hear back in the cabinet,
 *  visitors may leave an e-mail. */
export function MissingCar({ brand = "", model = "", year = null, query = "" }: { brand?: string; model?: string; year?: number | null; query?: string }) {
  const { user } = useStore();
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ brand, model, year: year ? String(year) : "", details: "", contact: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<{ known: Known | null } | null>(null);

  if (done) {
    const k = done.known;
    return (
      <Card style={{ gap: 6 }}>
        <T style={{ fontWeight: "700" }}>Дякуємо! Запит отримали.</T>
        <T v="small">{k && k.modifications > 0 ? `Схоже, ${k.brand} ${k.model} вже є в каталозі. Якщо там немає потрібної версії, ми її додамо.`
          : k ? `${k.brand} ${k.model} є в довіднику, але ще без характеристик. Додамо їх у першу чергу.` : "Додамо це авто до каталогу. Найчастіші запити опрацьовуємо першими."}</T>
        <T v="muted">{user ? "Коли авто з’явиться, ви отримаєте сповіщення в кабінеті." : f.contact ? "Коли авто з’явиться, надішлемо лист." : "Щоб дізнатися, коли авто з’явиться, увійдіть в обліковий запис."}</T>
      </Card>
    );
  }
  if (!open) {
    return <Button small kind="ghost" title="Не знайшли авто? Повідомте нам" onPress={() => { setF((x) => ({ ...x, brand: x.brand || brand, model: x.model || model, year: x.year || (year ? String(year) : "") })); setOpen(true); }} />;
  }
  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await api<{ in_catalog: Known | null }>("/api/car-requests", { method: "POST", json: {
        brand: f.brand, model: f.model, year: f.year ? Number(f.year) : null, details: f.details, query: query || null,
        contact: !user && f.contact.trim() ? f.contact.trim() : null } });
      setDone({ known: r.in_catalog });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Card style={{ gap: 10 }}>
      <T style={{ fontWeight: "700" }}>Якого авто бракує?</T>
      <Row>
        <Field label="Марка" value={f.brand} onChangeText={(v) => setF({ ...f, brand: v })} maxLength={60} placeholder="Наприклад, Kaiyi" />
        <Field label="Модель" value={f.model} onChangeText={(v) => setF({ ...f, model: v })} maxLength={80} placeholder="Наприклад, X3 Pro" />
      </Row>
      <Field label="Рік (необов’язково)" value={f.year} onChangeText={(v) => setF({ ...f, year: v.replace(/\D/g, "").slice(0, 4) })} keyboardType="number-pad" />
      <Field label="Що саме шукали" value={f.details} onChangeText={(v) => setF({ ...f, details: v })} maxLength={500} placeholder="Двигун, коробка, ринок" />
      {!user && <Field label="Пошта, щоб повідомити, коли додамо" value={f.contact} onChangeText={(v) => setF({ ...f, contact: v })} keyboardType="email-address" autoCapitalize="none" maxLength={200} />}
      {error && <T v="small" style={{ color: "#c0392b" }}>{error}</T>}
      <View style={{ flexDirection: "row", gap: 8 }}>
        <Button small kind="primary" title={busy ? "Надсилаємо…" : "Надіслати"} disabled={busy || !f.brand.trim() || !f.model.trim()} onPress={submit} />
        <Button small kind="ghost" title="Скасувати" onPress={() => setOpen(false)} />
      </View>
    </Card>
  );
}
