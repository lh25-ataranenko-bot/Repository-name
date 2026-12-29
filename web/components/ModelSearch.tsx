"use client";
import { useEffect, useRef, useState, useTransition } from "react";
import { useRouter } from "next/navigation";

/**
 * The search box on «Марки»: results follow the typing (a short pause, then the list updates)
 * and the «Лише з характеристиками» box applies at once. The button still works without JavaScript.
 */
export function ModelSearch({ q, specs, country = "" }: { q: string; specs: boolean; country?: string }) {
  const router = useRouter();
  const [text, setText] = useState(q);
  const [only, setOnly] = useState(specs);
  const [pending, start] = useTransition();
  const first = useRef(true);

  useEffect(() => {
    if (first.current) { first.current = false; return; }
    const t = setTimeout(() => {
      const p = new URLSearchParams();
      if (text.trim()) p.set("q", text.trim());
      if (only) p.set("specs", "1");
      if (country && !text.trim()) p.set("country", country); // the chosen country stays while browsing makes
      const qs = p.toString();
      if (qs === window.location.search.slice(1)) return;
      start(() => router.replace(qs ? `/models?${qs}` : "/models", { scroll: false }));
    }, text.trim().length === 1 ? 600 : 300);
    return () => clearTimeout(t);
  }, [text, only, router]);

  return (
    <form className="panel row" role="search" action="/models" style={{ marginBottom: 20, alignItems: "end" }}
      onSubmit={(e) => { e.preventDefault(); const p = new URLSearchParams(); if (text.trim()) p.set("q", text.trim()); if (only) p.set("specs", "1"); start(() => router.replace(`/models${p.size ? `?${p}` : ""}`, { scroll: false })); }}>
      <div className="field" style={{ flex: "1 1 260px" }}>
        <label htmlFor="m-q">Знайти марку чи модель</label>
        <input id="m-q" name="q" type="search" value={text} onChange={(e) => setText(e.target.value)}
          placeholder="Українською чи латиницею: тойота прадо, хайлюкс, Octavia" autoComplete="off" />
      </div>
      <label className="check"><input type="checkbox" name="specs" value="1" checked={only} onChange={(e) => setOnly(e.target.checked)} /> Лише з характеристиками</label>
      <button className="btn-primary" type="submit" aria-busy={pending}>{pending ? "Шукаю…" : "Знайти"}</button>
    </form>
  );
}
