"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { PRESETS, catsFor, nameOf } from "@/lib/format";
import { useStore } from "@/lib/store";
import type { Car, CategoryKey, Meta } from "@/lib/types";

/** «Хто кращий для мене»: pick what matters, and the compared cars are re-scored with the rating's weights for it. */
export function BestForMe({ cars, colors }: { cars: Car[]; colors: string[] }) {
  const { showPrices } = useStore();
  const CATS = catsFor(showPrices);
  const [presets, setPresets] = useState<Meta["presets"] | null>(null);
  const [key, setKey] = useState("family");
  useEffect(() => { api<Meta>("/api/meta").then((m) => setPresets(m.presets)).catch(() => null); }, []);
  if (!presets) return null;
  const w = (presets[key] ?? presets.balanced).w;
  const scored = cars.map((c, i) => {
    let sum = 0, wsum = 0;
    (Object.keys(w) as CategoryKey[]).forEach((k) => { const s = c.scores?.[k]; if (s != null && w[k] > 0) { sum += s * w[k]; wsum += w[k]; } });
    return { c, i, score: wsum ? Math.round(sum / wsum) : null };
  }).sort((a, b) => (b.score ?? -1) - (a.score ?? -1));
  const best = scored[0];
  const second = scored[1];
  // the categories that weigh most for this purpose, so the verdict says why
  const heavy = (Object.entries(w) as [CategoryKey, number][]).sort((a, b) => b[1] - a[1]).slice(0, 2)
    .map(([k]) => (CATS.find(([ck]) => ck === k)?.[1] ?? k).toLowerCase());
  const close = best?.score != null && second?.score != null && best.score - second.score <= 2;
  return (
    <div className="best-me stack">
      <div className="row" style={{ gap: 8 }}><b>Хто кращий для мене?</b><span className="small muted">Оберіть, для чого авто:</span></div>
      <div className="chips" role="group" aria-label="Для чого авто">
        {Object.entries(PRESETS).filter(([k]) => presets[k]).map(([k, l]) => (
          <button key={k} type="button" className="chip" aria-pressed={key === k} onClick={() => setKey(k)}>{l}</button>
        ))}
      </div>
      {best?.score != null && (
        <p className="best-me-verdict">
          {close
            ? <>Для «{PRESETS[key]}» <b>{nameOf(best.c)}</b> і <b>{nameOf(second.c)}</b> майже рівні ({best.score} і {second.score} з 100) — вирішують ваші особисті вподобання.</>
            : <>Для «{PRESETS[key]}» найкраще підходить <b>{nameOf(best.c)}</b>: {best.score}/100. Тут найбільше важать {heavy.join(" і ")}.</>}
        </p>
      )}
      <ol className="best-me-list">
        {scored.map((s) => (
          <li key={s.c.slug}>
            <span className="bm-dot" style={{ background: colors[s.i] }} aria-hidden="true" />
            <span className="bm-name">{nameOf(s.c)}</span>
            <span className="bm-bar" aria-hidden="true"><span style={{ width: `${s.score ?? 0}%`, background: colors[s.i] }} /></span>
            <b className="bm-score">{s.score ?? "—"}</b>
          </li>
        ))}
      </ol>
    </div>
  );
}
