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
  const termTop = useRef(0), shifted = useRef(false);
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
    // the narrowest of the layout, the visible area and the screen: inside an app's frame the page can be wider than the phone
    const vw = Math.min(document.documentElement.clientWidth, window.visualViewport?.width ?? Infinity, window.screen?.width || Infinity);
    const vh = Math.round(window.visualViewport?.height ?? window.innerHeight);
    const r = btn.current.getBoundingClientRect(), w = Math.min(vw <= 480 ? 340 : 330, vw - 24);
    const maxHeight = vw <= 480 ? Math.round(Math.min(vh * 0.55, vh - 24)) : vh - 24;
    if (pop.current) { pop.current.style.width = `${w}px`; pop.current.style.maxHeight = `${maxHeight}px`; }
    const h = Math.min(pop.current?.offsetHeight ?? 200, maxHeight);
    // below the term if it fits, else above, else as low as it fits on screen
    const top = r.bottom + 8 + h <= vh - 12 ? r.bottom + 8 : r.top - 8 - h >= 12 ? r.top - 8 - h : Math.max(12, vh - h - 12);
    termTop.current = r.top; shifted.current = false;
    setPos({ left: Math.max(12, Math.min(r.left, vw - w - 12)), top, width: w, maxHeight });
  }, [open, data]);

  // an ancestor with a transform (a card's hover lift, a dialog sliding in) makes "fixed" relative to it instead of the
  // screen: shift by the measured offset so the popover still lands where it was placed
  useLayoutEffect(() => {
    const el = pop.current;
    if (!open || !pos || !el || shifted.current) return;
    shifted.current = true; // once per placement: following the term on scroll keeps the same offset
    el.style.translate = "";
    el.style.animation = "none"; // measure without the opening scale
    const r = el.getBoundingClientRect(), dx = pos.left - r.left, dy = pos.top - r.top;
    el.style.animation = "";
    if (Math.abs(dx) > 1 || Math.abs(dy) > 1) el.style.translate = `${dx}px ${dy}px`;
  }, [open, pos]);

  useEffect(() => {
    if (!open) return;
    const close = (e: Event) => {
      if (e.type === "keydown" && (e as KeyboardEvent).key !== "Escape") return;
      if (e.type === "mousedown" && (pop.current?.contains(e.target as Node) || btn.current?.contains(e.target as Node))) return;
      setOpen(false);
      if (e.type === "keydown") btn.current?.focus();
    };
    // scrolling inside the hint scrolls its text; when the page scrolls the hint moves with its term, staying on screen,
    // and closes once the term is well off screen (more than a third of a screen away). Also ×, Escape or a tap outside.
    let raf = 0;
    const follow = () => {
      raf = 0;
      if (!btn.current || !pop.current) return;
      const vh = Math.round(window.visualViewport?.height ?? window.innerHeight);
      const tr = btn.current.getBoundingClientRect();
      if (tr.bottom < -vh * 0.3 || tr.top > vh * 1.3) { setOpen(false); return; } // scrolled well past its term
      const tt = tr.top, d = tt - termTop.current, h = Math.min(pop.current.offsetHeight, vh - 24);
      termTop.current = tt;
      if (d) setPos((p) => p && { ...p, top: Math.max(12, Math.min(p.top + d, vh - h - 12)) });
    };
    const away = (e: Event) => {
      if (e.type === "scroll" && pop.current?.contains(e.target as Node)) return;
      if (!raf) raf = requestAnimationFrame(follow);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    window.addEventListener("scroll", away, true);
    window.addEventListener("resize", away);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
      window.removeEventListener("scroll", away, true);
      window.removeEventListener("resize", away);
      cancelAnimationFrame(raf);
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
