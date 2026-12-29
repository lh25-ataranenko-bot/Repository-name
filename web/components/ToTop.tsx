"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const PARENT: [RegExp, string][] = [[/^\/models\/[^/]+\/[^/]+/, "models-brand"], [/^\/models\/[^/]+$/, "/models"], [/^\/cars\//, "/catalog"]];

/** Round buttons in the corners once the page is scrolled: «Вгору» everywhere, and «Назад» on phones (inner pages only). */
export function ToTop() {
  const [on, setOn] = useState(false);
  const path = usePathname();
  const router = useRouter();
  useEffect(() => {
    // phones scroll long pages: the buttons show after one screen there, after two on a computer
    const f = () => setOn(window.scrollY > window.innerHeight * (window.matchMedia("(max-width: 600px)").matches ? 1 : 2));
    f();
    window.addEventListener("scroll", f, { passive: true });
    return () => window.removeEventListener("scroll", f);
  }, [path]);
  const smooth = () => (window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth") as ScrollBehavior;
  const back = () => {
    if (window.history.length > 1 && document.referrer.startsWith(location.origin)) return router.back();
    const hit = PARENT.find(([re]) => re.test(path));
    router.push(hit ? (hit[1] === "models-brand" ? path.split("/").slice(0, 3).join("/") : hit[1]) : "/");
  };
  return (
    <>
      {path !== "/" && (
        <button type="button" className={`to-back${on ? " on" : ""}`} aria-label="Назад" title="Назад" tabIndex={on ? 0 : -1} aria-hidden={!on} onClick={back}>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" /></svg>
        </button>
      )}
      <button type="button" className={`to-top${on ? " on" : ""}`} aria-label="Вгору" title="Вгору" tabIndex={on ? 0 : -1} aria-hidden={!on}
        onClick={() => window.scrollTo({ top: 0, behavior: smooth() })}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 15l7-7 7 7" /></svg>
      </button>
    </>
  );
}
