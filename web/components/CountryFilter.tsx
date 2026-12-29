"use client";

import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

/** «Країна марки»: folded behind a button; several countries can be ticked at once (kept in the address as ?country=A,B). */
export function CountryFilter({ countries, chosen, total }: { countries: [string, number][]; chosen: string[]; total: number }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [, start] = useTransition();
  const go = (list: string[]) => {
    const p = new URLSearchParams(window.location.search);
    p.delete("q");
    if (list.length) p.set("country", list.join(",")); else p.delete("country");
    start(() => router.replace(`/models${p.size ? `?${p}` : ""}`, { scroll: false }));
  };
  const toggle = (c: string) => go(chosen.includes(c) ? chosen.filter((x) => x !== c) : [...chosen, c]);
  return (
    <div className={`adv country-filter${open ? " open" : ""}`}>
      <div className="row cf-head">
        <button type="button" className="adv-toggle" aria-expanded={open} aria-controls="cf-list" onClick={() => setOpen(!open)}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z" /></svg>
          <span>Країна марки</span>{chosen.length > 0 && <span className="badge">{chosen.length}</span>}
          <svg className="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" /></svg>
        </button>
      </div>
      {!open && chosen.length > 0 && (
        <div className="chips cf-chosen">
          {chosen.map((c) => <button key={c} type="button" className="chip on" onClick={() => toggle(c)} aria-label={`Прибрати країну: ${c}`}>{c} <span aria-hidden="true">×</span></button>)}
          <button type="button" className="btn-reset" onClick={() => go([])}><span>Усі країни</span></button>
        </div>
      )}
      {open && (
        <div className="adv-body" id="cf-list">
          <p className="small muted">Можна обрати кілька країн. Країна — де марку засновано або де її головний офіс.</p>
          <div className="chips country-chips" role="group" aria-label="Країни">
            <button type="button" className="chip" aria-pressed={!chosen.length} onClick={() => go([])}>Усі країни <span className="muted">{total}</span></button>
            {countries.map(([c, n]) => (
              <button key={c} type="button" className="chip" aria-pressed={chosen.includes(c)} onClick={() => toggle(c)}>{c} <span className="muted">{n}</span></button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
