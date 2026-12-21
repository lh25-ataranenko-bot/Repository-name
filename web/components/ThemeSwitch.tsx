"use client";

import { useEffect, useState } from "react";
import { THEME_KEY, type Theme } from "@/lib/theme";

const Sun = () => (
  <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5" /><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" /></svg>
);
const Moon = () => <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" /></svg>;

/** One button: a click switches between light and dark; the icon shows the theme in use, and the choice is saved in the browser. */
export function ThemeSwitch() {
  const [theme, setTheme] = useState<Theme>("light");
  useEffect(() => {
    setTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light");
  }, []);
  const next: Theme = theme === "dark" ? "light" : "dark";
  const choose = () => {
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem(THEME_KEY, next); } catch {}
  };
  return (
    <button type="button" className="btn btn-sm btn-ghost theme-btn" onClick={choose}
      aria-label={`Тема: ${theme === "dark" ? "темна" : "світла"}. Натисніть, щоб увімкнути ${next === "dark" ? "темну" : "світлу"}`}
      title={theme === "dark" ? "Темна тема" : "Світла тема"}>
      {theme === "dark" ? <Moon /> : <Sun />}
    </button>
  );
}
