"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

const PRESSABLE = "button, .btn, nav.tabs a, .car-actions > *";
const NOPRESS = ".hint-term, .hint-close";
const HOLDABLE = "button, a[href], .btn, [role='button']";
const NOPEEK = ".hint-term, .hint-close, .info-btn, .peek, .peek-menu, [disabled], [aria-disabled='true']";
const HOLD_MS = 450, MOVE_PX = 10, SWIPE_PX = 90;

type Peek =
  | { kind: "page"; href: string; title: string }
  | { kind: "link"; href: string; title: string; host: string }
  | { kind: "button"; label: string; what: string; el: HTMLElement };

/** Touches, iOS style: a pressed button swells like a glass bubble; holding any button (hint buttons excepted) opens a
 *  small window: a link to another page shows that page, other buttons say what they do; a horizontal swipe goes back
 *  (to the right) or forward (to the left) through the pages visited here.
 *  Fingers are followed with touch events: phones cancel pointer events once their own long-press handling starts. */
export function Touch() {
  const router = useRouter();
  const pathname = usePathname();
  const [peek, setPeek] = useState<Peek | null>(null);
  const [copied, setCopied] = useState(false);
  const card = useRef<HTMLDivElement>(null);
  const ind = useRef<HTMLDivElement>(null);
  const [menuTop, setMenuTop] = useState(0);
  const nav = useRef({ stack: [] as string[], idx: -1, expect: null as null | { url: string; idx: number } });

  // the pages visited in this tab, so a swipe knows whether there is somewhere to go
  useEffect(() => {
    const here = location.pathname + location.search, n = nav.current;
    if (n.expect && n.expect.url === here) { n.idx = n.expect.idx; n.expect = null; return; }
    n.expect = null;
    if (n.stack[n.idx] === here) return;
    if (n.stack[n.idx - 1] === here) { n.idx--; return; } // the browser's own back
    if (n.stack[n.idx + 1] === here) { n.idx++; return; }
    n.stack.splice(n.idx + 1); n.stack.push(here); n.idx = n.stack.length - 1;
  }, [pathname]);

  useEffect(() => {
    let pressed: Element | null = null, timer = 0, x = 0, y = 0, swallow = false, lastTouch = 0;
    const release = () => { pressed?.classList.remove("pressing"); pressed = null; clearTimeout(timer); timer = 0; };
    // what holding this element shows
    const target = (t: Element): (() => void) | null => {
      const el = t.closest<HTMLElement>(HOLDABLE);
      if (!el || el.closest(NOPEEK)) return null;
      if (el instanceof HTMLAnchorElement) {
        if (el.hasAttribute("download")) return null;
        const url = new URL(el.href, location.href);
        if (url.origin !== location.origin) {
          const title = (el.textContent || "").trim().slice(0, 70) || url.host;
          return () => setPeek({ kind: "link", href: url.href, title, host: url.host });
        }
        if (url.pathname === location.pathname) return null; // only other pages of this site
        const title = (el.getAttribute("aria-label") || el.textContent || "").trim().slice(0, 60) || url.pathname;
        return () => setPeek({ kind: "page", href: url.pathname + url.search, title });
      }
      const label = (el.getAttribute("aria-label") || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 60);
      if (!label) return null;
      const what = el.getAttribute("title") || (el.getAttribute("aria-pressed") != null ? "Вмикає або вимикає цей варіант." : (el as HTMLButtonElement).type === "submit" ? "Надсилає форму." : "Виконує цю дію.");
      return () => setPeek({ kind: "button", label, what, el });
    };
    const start = (t: EventTarget | null, cx: number, cy: number) => {
      swallow = false; // a new touch: whatever the last one left behind is over
      release();
      if (!(t instanceof Element)) return;
      pressed = t.closest(PRESSABLE);
      if (pressed?.matches(NOPRESS)) pressed = null;
      pressed?.classList.add("pressing");
      x = cx; y = cy;
      const go = target(t);
      if (!go) return;
      timer = window.setTimeout(() => {
        swallow = true; // the finger lifting must not also press the button
        release();
        navigator.vibrate?.(10);
        setCopied(false);
        go();
      }, HOLD_MS);
    };
    const moved = (cx: number, cy: number) => { if (Math.hypot(cx - x, cy - y) > MOVE_PX) release(); };

    // swipes: right goes back, left goes forward
    const can = (d: number) => { const n = nav.current; return n.idx + d >= 0 && n.idx + d < n.stack.length; };
    const step = (d: number) => {
      const n = nav.current; if (!can(d)) return;
      n.expect = { url: n.stack[n.idx + d], idx: n.idx + d };
      if (d < 0) history.back(); else history.forward();
    };
    const sideways = (el: Element | null) => {
      for (; el && el !== document.body; el = el.parentElement)
        if (el.scrollWidth > el.clientWidth + 2) { const o = getComputedStyle(el).overflowX; if (o === "auto" || o === "scroll") return true; }
      return false;
    };
    let sw: null | { x: number; y: number; t: number; on: boolean; dx: number } = null;
    const hideInd = () => { if (ind.current) ind.current.style.opacity = "0"; };
    const swStart = (e: TouchEvent) => {
      sw = null;
      const t = e.target;
      if (e.touches.length !== 1 || !(t instanceof Element) || t.closest("input, textarea, select, .hint-pop, .peek, .peek-menu, [data-noswipe]") || sideways(t)) return;
      sw = { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now(), on: false, dx: 0 };
    };
    const swMove = (e: TouchEvent) => {
      if (!sw) return;
      const dx = e.touches[0].clientX - sw.x, dy = e.touches[0].clientY - sw.y;
      if (!sw.on) {
        if (Math.abs(dy) > 14 && Math.abs(dy) > Math.abs(dx)) { sw = null; return; }
        if (Math.abs(dx) < 14 || Math.abs(dx) < Math.abs(dy) * 1.4) return;
        sw.on = true; release();
      }
      sw.dx = dx;
      // the finger moving right goes back, moving left goes forward; the arrow comes in from the side the finger left
      const d = dx > 0 ? -1 : 1, side = dx > 0 ? "left" : "right", p = Math.min(1, Math.abs(dx) / SWIPE_PX), ok = can(d), el = ind.current;
      if (!el) return;
      el.className = `swipe-ind ${side}${p >= 1 && ok ? " ready" : ""}`;
      el.textContent = d < 0 ? "‹" : "›";
      el.style.opacity = String(ok ? p : p * 0.35);
      el.style.transform = `translateX(${(side === "left" ? -1 : 1) * (1 - p) * 40}px) scale(${0.7 + 0.3 * p})`;
    };
    const swEnd = () => {
      const s = sw; sw = null; hideInd();
      if (!s?.on) return;
      if (Math.abs(s.dx) >= SWIPE_PX || (Math.abs(s.dx) > 50 && Date.now() - s.t < 250)) step(s.dx > 0 ? -1 : 1);
    };

    const tStart = (e: TouchEvent) => { lastTouch = Date.now(); swStart(e); if (e.touches.length === 1) start(e.target, e.touches[0].clientX, e.touches[0].clientY); else release(); };
    const tMove = (e: TouchEvent) => { moved(e.touches[0].clientX, e.touches[0].clientY); swMove(e); };
    const tEnd = (e: TouchEvent) => { if (swallow) e.preventDefault(); release(); swEnd(); };
    const tCancel = () => { release(); sw = null; hideInd(); };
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
      ["touchend", tEnd as EventListener, { passive: false }], ["touchcancel", tCancel, false],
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

  const indicator = <div ref={ind} className="swipe-ind" aria-hidden="true" />;
  if (!peek) return indicator;
  const close = () => setPeek(null);
  const copy = async (url: string) => {
    try { await navigator.clipboard.writeText(url); setCopied(true); setTimeout(close, 700); } catch { close(); }
  };
  const newTab = (href: string) => <a href={href} target="_blank" rel="noopener" onClick={() => setTimeout(close, 0)}>Відкрити в новій вкладці <span aria-hidden="true">↗</span></a>;
  return (
    <>
      {indicator}
      <div className="peek-back" onClick={close} />
      {peek.kind === "page" ? (
        <>
          <div className="peek" ref={card} tabIndex={-1} role="dialog" aria-label={`Попередній перегляд: ${peek.title}`}>
            <div className="peek-frame"><iframe src={peek.href} title={peek.title} tabIndex={-1} loading="eager" /></div>
            <div className="peek-bar"><b>{peek.title}</b>{location.host}{peek.href}</div>
          </div>
          <div className="peek-menu" style={{ top: menuTop }}>
            <button type="button" onClick={() => { close(); router.push(peek.href); }}>Відкрити <span aria-hidden="true">→</span></button>
            {newTab(peek.href)}
            <button type="button" onClick={() => copy(location.origin + peek.href)}>{copied ? "Скопійовано" : "Скопіювати посилання"} <span aria-hidden="true">⧉</span></button>
          </div>
        </>
      ) : peek.kind === "link" ? (
        <>
          <div className="peek" ref={card} tabIndex={-1} role="dialog" aria-label={`Посилання: ${peek.title}`}>
            <div className="peek-head"><span className="k">Посилання на інший сайт</span><b>{peek.title}</b><p>{peek.host}</p></div>
          </div>
          <div className="peek-menu" style={{ top: menuTop }}>
            {newTab(peek.href)}
            <button type="button" onClick={() => copy(peek.href)}>{copied ? "Скопійовано" : "Скопіювати посилання"} <span aria-hidden="true">⧉</span></button>
          </div>
        </>
      ) : (
        <>
          <div className="peek" ref={card} tabIndex={-1} role="dialog" aria-label={`Кнопка: ${peek.label}`}>
            <div className="peek-head"><span className="k">Кнопка</span><b>{peek.label}</b><p>{peek.what}</p></div>
          </div>
          <div className="peek-menu" style={{ top: menuTop }}>
            <button type="button" onClick={() => { close(); peek.el.click(); }}>Натиснути <span aria-hidden="true">✓</span></button>
          </div>
        </>
      )}
    </>
  );
}
