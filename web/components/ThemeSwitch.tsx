"use client";

import { useEffect, useState } from "react";
import { THEME_KEY, type Theme } from "@/lib/theme";

const Sun = () => (
  <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5" /><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" /></svg>
);
const Moon = () => <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" /></svg>;

/** Two buttons, light and dark; the pressed one is the theme in use, and the choice is saved in the browser. */
export function ThemeSwitch() {
  const [theme, setTheme] = useState<Theme | null>(null);
  useEffect(() => {
    const a = document.documentElement.getAttribute("data-theme");
    setTheme(a === "dark" ? "dark" : "light");
  }, []);
  const choose = (t: Theme) => {
    setTheme(t);
    document.documentElement.setAttribute("data-theme", t);
    try { localStorage.setItem(THEME_KEY, t); } catch {}
  };
  return (
    <div className="theme-switch" role="group" aria-label="Тема оформлення">
      <button type="button" aria-pressed={theme === "light"} onClick={() => choose("light")} title="Світла тема" aria-label="Світла тема"><Sun /></button>
      <button type="button" aria-pressed={theme === "dark"} onClick={() => choose("dark")} title="Темна тема" aria-label="Темна тема"><Moon /></button>
    </div>
  );
}
