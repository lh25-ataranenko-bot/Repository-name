"use client";

import Link from "next/link";
import { useState } from "react";
import { api } from "@/lib/api";
import { useStore } from "@/lib/store";

interface Known { brand: string; model: string; modifications: number }
interface Prefill { brand?: string; model?: string; year?: string; query?: string }

const modelHref = (k: Known) => `/models/${encodeURIComponent(k.brand)}/${encodeURIComponent(k.model)}`;

/** «Не знайшли авто?»: tells the editors which car is missing. Signed-in users hear back in the cabinet,
 *  visitors may leave an e-mail. Opens as a small form in place of the button. */
export function MissingCar({ prefill = {}, label = "Не знайшли авто? Повідомте нам", compact = false }: { prefill?: Prefill; label?: string; compact?: boolean }) {
  const { user } = useStore();
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ brand: prefill.brand ?? "", model: prefill.model ?? "", year: prefill.year ?? "", details: "", contact: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<{ known: Known | null } | null>(null);

  const start = () => {
    // the filters may have changed since the component was first drawn
    setF((x) => ({ ...x, brand: x.brand || prefill.brand || "", model: x.model || prefill.model || "", year: x.year || prefill.year || "" }));
    setOpen(true);
  };

  if (done) {
    const k = done.known;
    return (
      <div className="panel panel-tight stack" role="status" style={{ gap: 6 }}>
        <b>Дякуємо! Запит отримали.</b>
        {k && k.modifications > 0
          ? <span className="small">Схоже, {k.brand} {k.model} вже є в каталозі: <Link href={modelHref(k)}>відкрити сторінку моделі</Link>. Якщо там немає потрібної версії, ми її додамо.</span>
          : k
            ? <span className="small">{k.brand} {k.model} є в довіднику, але ще без характеристик. Додамо їх у першу чергу, бо про цю модель уже питали.</span>
            : <span className="small">Додамо це авто до каталогу. Найчастіші запити опрацьовуємо першими.</span>}
        <span className="small muted">{user ? "Коли авто з’явиться, ви отримаєте сповіщення в кабінеті." : f.contact ? "Коли авто з’явиться, надішлемо лист." : "Щоб дізнатися, коли авто з’явиться, увійдіть або залиште пошту наступного разу."}</span>
        <button className="btn-ghost btn-sm" style={{ justifySelf: "start" }} onClick={() => { setDone(null); setOpen(false); setF({ brand: "", model: "", year: "", details: "", contact: "" }); }}>Повідомити про інше авто</button>
      </div>
    );
  }

  if (!open) {
    return <button type="button" className={`btn-missing${compact ? " compact" : ""}`} onClick={start}><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></svg><span>{label}</span></button>;
  }

  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await api<{ in_catalog: Known | null }>("/api/car-requests", {
        method: "POST",
        json: { brand: f.brand, model: f.model, year: f.year ? Number(f.year) : null, details: f.details, query: prefill.query || null,
          contact: !user && f.contact.trim() ? f.contact.trim() : null },
      });
      setDone({ known: r.in_catalog });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="panel panel-tight stack" onSubmit={submit} aria-label="Повідомити про авто, якого немає в каталозі" style={{ gap: 10 }}>
      <b>Якого авто бракує?</b>
      <div className="row" style={{ alignItems: "end" }}>
        <div className="field" style={{ flex: "1 1 140px" }}><label htmlFor="mc-brand">Марка</label><input id="mc-brand" required maxLength={60} value={f.brand} onChange={set("brand")} placeholder="Наприклад, Kaiyi" /></div>
        <div className="field" style={{ flex: "1 1 140px" }}><label htmlFor="mc-model">Модель</label><input id="mc-model" required maxLength={80} value={f.model} onChange={set("model")} placeholder="Наприклад, X3 Pro" /></div>
        <div className="field" style={{ flex: "0 1 110px" }}><label htmlFor="mc-year">Рік</label><input id="mc-year" type="number" min={1990} max={2027} value={f.year} onChange={set("year")} placeholder="Необов’язково" /></div>
      </div>
      <div className="field"><label htmlFor="mc-details">Що саме шукали</label><input id="mc-details" maxLength={500} value={f.details} onChange={set("details")} placeholder="Двигун, коробка, ринок: наприклад, 1.5 CVT, версія для Китаю" /></div>
      {!user && <div className="field"><label htmlFor="mc-contact">Пошта, щоб повідомити, коли додамо</label><input id="mc-contact" type="email" maxLength={200} value={f.contact} onChange={set("contact")} placeholder="Необов’язково" /></div>}
      {error && <p className="err">{error}</p>}
      <div className="row">
        <button className="btn-primary btn-sm" type="submit" disabled={busy || !f.brand.trim() || !f.model.trim()}>{busy ? "Надсилаємо…" : "Надіслати"}</button>
        <button className="btn-ghost btn-sm" type="button" onClick={() => setOpen(false)}>Скасувати</button>
      </div>
    </form>
  );
}
