"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

const PRESSABLE = "button, .btn, nav.tabs a, .car-actions > *";
const HOLD_MS = 450, MOVE_PX = 10;

type Peek = { href: string; title: string };

/** Touches, iOS style: a pressed button swells like a glass bubble, and holding a finger (or the mouse button) on a link
 *  to another page opens a small window with that page, plus "Open", "Open in a new tab" and "Copy link". */
export function Touch() {
  const router = useRouter();
  const [peek, setPeek] = useState<Peek | null>(null);
  const [copied, setCopied] = useState(false);
  const card = useRef<HTMLDivElement>(null);
  const [menuTop, setMenuTop] = useState(0);

  useEffect(() => {
    // Fingers are followed with touch events: phones cancel pointer events once their own long-press handling starts.
    let pressed: Element | null = null, timer = 0, x = 0, y = 0, swallow = false, lastTouch = 0;
    const release = () => { pressed?.classList.remove("pressing"); pressed = null; clearTimeout(timer); timer = 0; };
    const start = (t: EventTarget | null, cx: number, cy: number) => {
      swallow = false; // a new touch: whatever the last one left behind is over
      release();
      if (!(t instanceof Element)) return;
      pressed = t.closest(PRESSABLE);
      pressed?.classList.add("pressing");
      x = cx; y = cy;
      const a = t.closest<HTMLAnchorElement>("a[href]");
      if (!a || a.target === "_blank" || a.hasAttribute("download")) return;
      const url = new URL(a.href, location.href);
      if (url.origin !== location.origin || url.pathname === location.pathname) return; // only other pages of this site
      timer = window.setTimeout(() => {
        swallow = true; // the finger lifting must not also follow the link
        release();
        navigator.vibrate?.(10);
        setCopied(false);
        setPeek({ href: url.pathname + url.search, title: (a.getAttribute("aria-label") || a.textContent || "").trim().slice(0, 60) || url.pathname });
      }, HOLD_MS);
    };
    const moved = (cx: number, cy: number) => { if (Math.hypot(cx - x, cy - y) > MOVE_PX) release(); };
    const tStart = (e: TouchEvent) => { lastTouch = Date.now(); if (e.touches.length === 1) start(e.target, e.touches[0].clientX, e.touches[0].clientY); else release(); };
    const tMove = (e: TouchEvent) => moved(e.touches[0].clientX, e.touches[0].clientY);
    const tEnd = (e: TouchEvent) => { if (swallow) e.preventDefault(); release(); };
    const pDown = (e: PointerEvent) => {
      if (e.pointerType === "touch" || Date.now() - lastTouch < 800) return; // fingers are handled above
      if (e.button !== 0) return; // a right click keeps the browser's own menu, "Open in new tab" included
      start(e.target, e.clientX, e.clientY);
    };
    const pMove = (e: PointerEvent) => { if (e.pointerType !== "touch") moved(e.clientX, e.clientY); };
    const pUp = (e: PointerEvent) => { if (e.pointerType !== "touch") release(); };
    const click = (e: MouseEvent) => { if (swallow) { e.preventDefault(); e.stopPropagation(); swallow = false; } };
    const menu = (e: Event) => { if (swallow || (timer && Date.now() - lastTouch < 800)) e.preventDefault(); }; // no system menu over ours
    const on: [string, EventListener, AddEventListenerOptions | boolean][] = [
      ["touchstart", tStart as EventListener, { passive: true }], ["touchmove", tMove as EventListener, { passive: true }],
      ["touchend", tEnd as EventListener, { passive: false }], ["touchcancel", release, false],
      ["pointerdown", pDown as EventListener, false], ["pointermove", pMove as EventListener, { passive: true }], ["pointerup", pUp as EventListener, false],
      ["click", click as EventListener, true], ["contextmenu", menu, false],
    ];
    on.forEach(([n, f, o]) => document.addEventListener(n, f, o));
    return () => on.forEach(([n, f, o]) => document.removeEventListener(n, f, o));
  }, []);

  useEffect(() => {
    if (!peek) return;
    const r = card.current?.getBoundingClientRect();
    if (r) setMenuTop(Math.round(r.bottom + 12));
    card.current?.focus({ preventScroll: true }); // for screen readers and Escape, without a focus ring on a touch
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setPeek(null); };
    document.addEventListener("keydown", esc);
    return () => document.removeEventListener("keydown", esc);
  }, [peek]);

  if (!peek) return null;
  const close = () => setPeek(null);
  const copy = async () => {
    try { await navigator.clipboard.writeText(location.origin + peek.href); setCopied(true); setTimeout(close, 700); } catch { close(); }
  };
  return (
    <>
      <div className="peek-back" onClick={close} />
      <div className="peek" ref={card} tabIndex={-1} role="dialog" aria-label={`Попередній перегляд: ${peek.title}`}>
        <div className="peek-frame"><iframe src={peek.href} title={peek.title} tabIndex={-1} loading="eager" /></div>
        <div className="peek-bar"><b>{peek.title}</b>{location.host}{peek.href}</div>
      </div>
      <div className="peek-menu" style={{ top: menuTop }}>
        <button type="button" onClick={() => { close(); router.push(peek.href); }}>Відкрити <span aria-hidden="true">→</span></button>
        <a href={peek.href} target="_blank" rel="noopener" onClick={() => setTimeout(close, 0)}>Відкрити в новій вкладці <span aria-hidden="true">↗</span></a>
        <button type="button" onClick={copy}>{copied ? "Скопійовано" : "Скопіювати посилання"} <span aria-hidden="true">⧉</span></button>
      </div>
    </>
  );
}
