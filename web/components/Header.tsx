"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import { CURRENCIES, MARKETS, nf } from "@/lib/format";
import { useStore } from "@/lib/store";
import { Bell } from "./Bell";
import { ThemeSwitch } from "./ThemeSwitch";

const LINKS = [
  ["/", "Головна"], ["/catalog", "Каталог"], ["/models", "Марки"], ["/compare", "Порівняння"], ["/rating", "Рейтинг"],
];
// Calculators are grouped in one menu so the header does not turn into a long row of links.
const TOOLS = [
  ["/tco", "Вартість володіння", "Скільки коштує авто за роки"],
  ["/customs", "Розмитнення і доставка", "З Європи чи США, у трьох валютах"],
  ["/auction", "Аукціони США", "Скільки ставити на Copart чи IAAI"],
  ["/check", "Аналіз оголошення", "Чи справедлива ціна"],
  ["/vin", "Перевірка VIN", "Що відомо про авто за VIN"],
];
// The account page is reached from the button on the right («Увійти» or the user's name), not from the menu.

export function Header() {
  const path = usePathname();
  const { compare, user, market, setMarket, currency, setCurrency, fx } = useStore();
  const active = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));
  const toolOn = TOOLS.some(([h]) => active(h));
  const hidden = useHideOnScroll();
  // the header's height as a CSS variable: side panels stick just below it (it is taller with the market/currency row)
  const head = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = head.current; if (!el) return;
    const set = () => document.documentElement.style.setProperty("--top-h", `${Math.round(el.offsetHeight)}px`);
    set(); const ro = new ResizeObserver(set); ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return (
    <header ref={head} className={`top${user ? " signed" : ""}${hidden ? " hide" : ""}`}>
      <div className="wrap">
        <Link className="logo" href="/" aria-label="AutoWise — головна">
          <svg viewBox="0 0 32 32" aria-hidden="true">
            <path className="g-arc" d="M5 22 A12 12 0 1 1 27 22" />
            <path className="g-val" d="M5 22 A12 12 0 0 1 22 7" />
            <line className="g-needle" x1="16" y1="18" x2="23" y2="10" />
          </svg>
          AutoWise
        </Link>
        <nav className="tabs" aria-label="Розділи">
          {LINKS.map(([href, label]) => (
            <Link key={href} href={href} aria-current={active(href) ? "page" : undefined}>
              {label}
              {href === "/compare" && compare.length > 0 && <span className="badge">{compare.length}</span>}
            </Link>
          ))}
          <details className="menu" key={path}>
            <summary aria-current={toolOn ? "page" : undefined}>Калькулятори</summary>
            <div className="menu-list">
              {TOOLS.map(([href, label, hint]) => (
                <Link key={href} href={href} aria-current={active(href) ? "page" : undefined}><b>{label}</b><span>{hint}</span></Link>
              ))}
            </div>
          </details>
          {TOOLS.map(([href, label]) => (
            <Link key={href} className="tool-flat" href={href} aria-current={active(href) ? "page" : undefined}>{label}</Link>
          ))}
          <Link href="/assistant" aria-current={active("/assistant") ? "page" : undefined}>AI-помічник</Link>
        </nav>
        <div className="acct">
          <ThemeSwitch />
          <Bell />
          {user && user.role !== "user" && (
            <Link className="btn btn-sm btn-ghost" href="/admin" aria-current={active("/admin") ? "page" : undefined}>Адмінпанель</Link>
          )}
          {user ? <Link className="btn btn-sm btn-ghost" href="/account">{user.name || user.email}</Link>
                : <Link className="btn btn-login" href="/account">Увійти</Link>}
        </div>
      </div>
      <div className="subbar">
        <div className="wrap">
          <div className="seg-group">
            <span className="seg-label" id="mk-label">Ринок</span>
            <div className="seg" role="group" aria-labelledby="mk-label">
              {MARKETS.map(([k, l]) => (
                <button key={k} type="button" aria-pressed={market === k} onClick={() => setMarket(k)}
                  title={k === "eu" ? "Авто й модифікації європейського та українського ринку" : k === "us" ? "Авто й модифікації ринку США" : "Увесь каталог"}>{l}</button>
              ))}
            </div>
          </div>
          <div className="seg-group">
            <span className="seg-label" id="cur-label">Валюта</span>
            <div className="seg" role="group" aria-labelledby="cur-label">
              {CURRENCIES.map(([k, s, l]) => (
                <button key={k} type="button" aria-pressed={currency === k} onClick={() => setCurrency(k)} aria-label={l}>{s} {k}</button>
              ))}
            </div>
          </div>
          <span className="fx-note" title={fx.source === "nbu" ? "Офіційний курс НБУ, оновлюється автоматично" : "Курс НБУ поки недоступний: показано типовий"}>
            <span className={`fx-dot${fx.source === "nbu" ? " live" : ""}`} aria-hidden="true" />
            <span className="fx-pair"><span className="fx-cur">1 $</span> = <b>{nf(fx.usd_uah, 2)} ₴</b></span>
            <span className="fx-sep" aria-hidden="true" />
            <span className="fx-pair"><span className="fx-cur">1 €</span> = <b>{nf(fx.eur_uah, 2)} ₴</b></span>
            <span className="fx-src">{fx.source === "nbu" && fx.date ? `НБУ на ${fx.date.slice(8, 10)}.${fx.date.slice(5, 7)}` : "типовий курс"}</span>
          </span>
        </div>
      </div>
    </header>
  );
}

/**
 * On phones the header (menu, market, currency, rate) slides away while the page is scrolled down and comes back
 * after a small scroll up, as in apps, so it does not take a third of the screen. On wider screens it always stays.
 */
function useHideOnScroll(): boolean {
  const [hidden, setHidden] = useState(false);
  const last = useRef(0), travel = useRef(0);
  useEffect(() => {
    const phone = window.matchMedia("(max-width: 720px)");
    const onScroll = () => {
      const y = Math.max(0, window.scrollY), d = y - last.current;
      last.current = y;
      if (!phone.matches || y < 120) { travel.current = 0; setHidden(false); return; }
      // count travel in one direction; a direction change starts again, so a jitter does not flip it
      travel.current = Math.sign(d) === Math.sign(travel.current) ? travel.current + d : d;
      if (travel.current > 24) setHidden(true);
      else if (travel.current < -16) setHidden(false);
    };
    last.current = window.scrollY;
    window.addEventListener("scroll", onScroll, { passive: true });
    phone.addEventListener("change", onScroll);
    return () => { window.removeEventListener("scroll", onScroll); phone.removeEventListener("change", onScroll); };
  }, []);
  // a header link or the menu getting keyboard focus brings it back
  useEffect(() => {
    const onFocus = (e: FocusEvent) => { if ((e.target as Element | null)?.closest?.(".top")) setHidden(false); };
    document.addEventListener("focusin", onFocus);
    return () => document.removeEventListener("focusin", onFocus);
  }, []);
  return hidden;
}
