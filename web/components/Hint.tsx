"use client";

import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { Explain, HintInfo } from "@/lib/types";

/** A term (gearbox, engine, body, generation code) the reader can tap to get a short plain-language explanation.
 *  Either `info` is given, or `slug` + `kind` load it from the API when first opened. */
export function Hint({ info, slug, kind, children, className }: {
  info?: HintInfo | null; slug?: string; kind?: Exclude<keyof Explain, "assists">; children: React.ReactNode; className?: string;
}) {
  const [open, setOpen] = useState(false);
  const [data, setData] = useState<HintInfo | null | undefined>(info);
  const [pos, setPos] = useState<{ left: number; top: number; width: number; maxHeight: number } | null>(null);
  const btn = useRef<HTMLButtonElement>(null), pop = useRef<HTMLDivElement>(null);
  const id = useId();

  useEffect(() => setData(info), [info]);
  useEffect(() => {
    if (!open || data !== undefined || !slug || !kind) return;
    api<Explain>(`/api/cars/${encodeURIComponent(slug)}/explain`).then((e) => setData(e[kind] ?? null)).catch(() => setData(null));
  }, [open, data, slug, kind]);

  // fixed position next to the term, so a scrolling table or a card's overflow does not clip it
  useLayoutEffect(() => {
    if (!open || !btn.current) return;
    // the visible area: on phones the browser bars make innerHeight taller than what is shown
    const vw = document.documentElement.clientWidth, vh = Math.round(window.visualViewport?.height ?? window.innerHeight);
    const r = btn.current.getBoundingClientRect(), w = vw <= 480 ? vw - 24 : Math.min(330, vw - 24), maxHeight = vh - 24;
    if (pop.current) { pop.current.style.width = `${w}px`; pop.current.style.maxHeight = `${maxHeight}px`; }
    const h = Math.min(pop.current?.offsetHeight ?? 200, maxHeight);
    // below the term if it fits, else above, else as low as it fits on screen
    const top = r.bottom + 8 + h <= vh - 12 ? r.bottom + 8 : r.top - 8 - h >= 12 ? r.top - 8 - h : Math.max(12, vh - h - 12);
    setPos({ left: Math.max(12, Math.min(r.left, vw - w - 12)), top, width: w, maxHeight });
  }, [open, data]);

  useEffect(() => {
    if (!open) return;
    const close = (e: Event) => {
      if (e.type === "keydown" && (e as KeyboardEvent).key !== "Escape") return;
      if (e.type === "mousedown" && (pop.current?.contains(e.target as Node) || btn.current?.contains(e.target as Node))) return;
      setOpen(false);
      if (e.type === "keydown") btn.current?.focus();
    };
    // a scroll still running from the tap itself (smooth scrolling, momentum) must not close the hint it opened
    const opened = Date.now();
    const away = () => { if (Date.now() - opened > 400) setOpen(false); };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    window.addEventListener("scroll", away, true);
    window.addEventListener("resize", away);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
      window.removeEventListener("scroll", away, true);
      window.removeEventListener("resize", away);
    };
  }, [open]);

  if (info === null && !slug) return <>{children}</>;
  return (
    <>
      <button ref={btn} type="button" className={`hint-term${className ? " " + className : ""}`} aria-expanded={open} aria-controls={open ? id : undefined}
        onClick={(e) => { e.preventDefault(); e.stopPropagation(); setOpen((o) => !o); }}>
        {children}
      </button>
      {open && (
        <div ref={pop} id={id} role="dialog" aria-label={data?.title ?? "Пояснення"} className="hint-pop"
          style={pos ? { left: pos.left, top: pos.top, width: pos.width, maxHeight: pos.maxHeight } : { visibility: "hidden", left: 0, top: 0 }}>
          {data === undefined ? <p className="small muted">Завантаження…</p> : data === null ? <p className="small muted">Пояснення поки немає.</p> : <>
            <b className="hint-title">{data.title}</b>
            <p>{data.text}</p>
            {data.facts.length > 0 && <ul>{data.facts.map((f) => <li key={f}>{f}</li>)}</ul>}
          </>}
          <button type="button" className="hint-close" aria-label="Закрити" onClick={() => { setOpen(false); btn.current?.focus(); }}>×</button>
        </div>
      )}
    </>
  );
}
