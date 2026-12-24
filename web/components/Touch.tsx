"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

const PRESSABLE = "button, .btn, nav.tabs a, .car-actions > *";
const HOLD_MS = 500, MOVE_PX = 10;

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
    let pressed: Element | null = null, timer = 0, x = 0, y = 0, swallow = false;
    const release = () => { pressed?.classList.remove("pressing"); pressed = null; clearTimeout(timer); timer = 0; };
    const down = (e: PointerEvent) => {
      swallow = false; // a new touch: whatever the last one left behind is over
      const t = e.target as Element;
      pressed = t.closest(PRESSABLE);
      pressed?.classList.add("pressing");
      x = e.clientX; y = e.clientY;
      if (e.pointerType === "mouse" && e.button !== 0) return; // a right click keeps the browser's own menu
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
    const move = (e: PointerEvent) => { if (Math.hypot(e.clientX - x, e.clientY - y) > MOVE_PX) release(); };
    const click = (e: MouseEvent) => { if (swallow) { e.preventDefault(); e.stopPropagation(); swallow = false; } };
    const menu = (e: Event) => { if (swallow || timer) e.preventDefault(); }; // no system menu over ours
    document.addEventListener("pointerdown", down, { passive: true });
    document.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("pointerup", release);
    document.addEventListener("pointercancel", release);
    document.addEventListener("click", click, true);
    document.addEventListener("contextmenu", menu);
    return () => {
      document.removeEventListener("pointerdown", down);
      document.removeEventListener("pointermove", move);
      document.removeEventListener("pointerup", release);
      document.removeEventListener("pointercancel", release);
      document.removeEventListener("click", click, true);
      document.removeEventListener("contextmenu", menu);
    };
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
