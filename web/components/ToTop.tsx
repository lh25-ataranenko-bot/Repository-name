"use client";

import { useEffect, useState } from "react";

/** A round "back to the top" button that appears after two screens of scrolling. */
export function ToTop() {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const f = () => setOn(window.scrollY > window.innerHeight * 2);
    f();
    window.addEventListener("scroll", f, { passive: true });
    return () => window.removeEventListener("scroll", f);
  }, []);
  return (
    <button type="button" className={`to-top${on ? " on" : ""}`} aria-label="Вгору" tabIndex={on ? 0 : -1} aria-hidden={!on}
      onClick={() => window.scrollTo({ top: 0, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" })}>↑</button>
  );
}
