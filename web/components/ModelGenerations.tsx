"use client";

import Link from "next/link";
import { CarCard } from "./CarCard";
import { BODY, span } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Car, HintInfo } from "@/lib/types";
import { Hint } from "./Hint";

type Gen = { generation: string; year_from: number; year_to: number; in_production?: boolean; modifications: Car[]; hint?: HintInfo | null };

const inMarket = (c: Car, market: string) => market === "all" || c.market === market || c.market === "both";

/** Generations of a model with their modifications, limited to the market chosen in the header. */
export function ModelGenerations({ brand, model, generations }: { brand: string; model: string; generations: Gen[] }) {
  const { market, setMarket } = useStore();
  const shown = generations.map((g) => ({ ...g, modifications: g.modifications.filter((c) => inMarket(c, market)) })).filter((g) => g.modifications.length);
  const hidden = generations.reduce((n, g) => n + g.modifications.length, 0) - shown.reduce((n, g) => n + g.modifications.length, 0);
  return (
    <>
      {hidden > 0 && (
        <div className="notice info row">
          <span>{shown.length ? `Приховано ${hidden} модифікацій іншого ринку.` : `У ${model} немає модифікацій ${market === "eu" ? "європейського" : "американського"} ринку в каталозі (${hidden} — для іншого ринку).`}</span>
          <button type="button" className="btn-ghost btn-sm" onClick={() => setMarket("all")}>Показати всі</button>
        </div>
      )}
      {[...shown].reverse().map((g) => (
        <section key={g.generation} id={`gen-${g.generation.replace(/\W+/g, "-")}`} className="stack" style={{ scrollMarginTop: 120 }}>
          <div className="spread"><h2>{brand} {model} <Hint info={g.hint}>{g.generation}</Hint></h2><span className="muted">{span(g.year_from, g.year_to, g.in_production)} · {g.modifications.map((c) => BODY[c.body]).filter((v, i, a) => a.indexOf(v) === i).join(", ")}</span></div>
          <div className="cards">{g.modifications.map((c) => <CarCard key={c.slug} car={c} />)}</div>
          {g.modifications.length > 1 && (
            <p className="small"><Link href={`/compare?add=${g.modifications.slice(0, 5).map((c) => c.slug).join(",")}`}>Порівняти модифікації {g.generation}</Link></p>
          )}
        </section>
      ))}
    </>
  );
}
