import type { ReactNode } from "react";
import { ART, carArt, type ArtShape, type CarPicture } from "@/lib/carArt";

// Colours come from CSS variables (globals.css: --art-*), so the backdrop follows the site's light or dark theme.
function draw(s: ArtShape, i: number): ReactNode {
  switch (s.t) {
    case "rect": return <rect key={i} x={s.x} y={s.y} width={s.w} height={s.h} rx={s.r} fill={s.fill} opacity={s.op} stroke={s.stroke} strokeWidth={s.sw} />;
    case "circle": return <circle key={i} cx={s.cx} cy={s.cy} r={s.r} fill={s.fill} />;
    case "ellipse": return <ellipse key={i} cx={s.cx} cy={s.cy} rx={s.rx} ry={s.ry} fill={s.fill} />;
    case "image": return <image key={i} className={s.theme ? `art-on-${s.theme}` : undefined} x={s.x} y={s.y} width={s.w} height={s.h} href={s.href} opacity={s.op} preserveAspectRatio="xMidYMid meet" />;
    case "text": return <text key={i} x={s.x} y={s.y} textAnchor="middle" fontSize={s.size} fontWeight={s.weight} letterSpacing={s.spacing} style={{ fill: s.fill }} opacity={s.op} fontFamily="'DejaVu Sans Condensed', 'Arial Narrow', Arial, sans-serif">{s.text}</text>;
    case "group": return <g key={i} transform={s.transform}>{s.children.map(draw)}</g>;
  }
}

/** The AutoWise picture of a car without a licensed photo: the generation's cut-out picture when there is one, otherwise
 *  its body type with the model on the plate; the make's emblem behind. */
export function CarArt({ body, brand, model, logo, logoDark, alt, car }: { body: string; brand: string; model: string; logo?: string | null; logoDark?: string | null; alt?: string; car?: CarPicture | null }) {
  return (
    <svg className="car-art" viewBox={`0 0 ${ART.w} ${ART.h}`} role="img" aria-label={alt ?? `${brand} ${model}`}>
      <defs>
        <linearGradient id="artbg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" style={{ stopColor: "var(--art-bg1)" }} /><stop offset="0.65" style={{ stopColor: "var(--art-bg2)" }} /><stop offset="1" style={{ stopColor: "var(--art-bg3)" }} />
        </linearGradient>
        <radialGradient id="arthalo" cx="0.5" cy="0.45" r="0.55">
          <stop offset="0" style={{ stopColor: "#ffffff", stopOpacity: "var(--art-halo)" }} /><stop offset="1" style={{ stopColor: "#ffffff", stopOpacity: 0 }} />
        </radialGradient>
        <radialGradient id="artshadow" cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#000000" stopOpacity="0.42" /><stop offset="1" stopColor="#000000" stopOpacity="0" />
        </radialGradient>
      </defs>
      {carArt({ body, brand, model, logo, logoDark, ink: "var(--art-ink)", car }).map(draw)}
    </svg>
  );
}
