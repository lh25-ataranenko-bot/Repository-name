// Front-view car illustrations, one shape per body type: the catalogue shows no photos without usage rights,
// so a car without a licensed photo gets an AutoWise drawing on a plain studio background (no number plates).
// The same file lives in web/lib/frontView.ts; keep the two in step.

export type Shape =
  | { t: "path"; d: string; fill: string; stroke?: string; sw?: number; op?: number }
  | { t: "rect"; x: number; y: number; w: number; h: number; r: number; fill: string; op?: number }
  | { t: "ellipse"; cx: number; cy: number; rx: number; ry: number; fill: string; op?: number };

export const VIEW = { w: 160, h: 90 };

type Body = { W: number; roof: number; sh: number; gwb: number; gwt: number; clear: number; clad?: boolean; open?: boolean; grille?: number };
// W half-width, roof and shoulder heights, greenhouse half-widths at the base and the top, ground clearance (all in view units)
const BODY: Record<string, Body> = {
  sedan: { W: 40, roof: 19, sh: 50, gwb: 33, gwt: 24, clear: 7 },
  liftback: { W: 40, roof: 20, sh: 50, gwb: 33, gwt: 24, clear: 7 },
  wagon: { W: 40, roof: 18, sh: 50, gwb: 33, gwt: 25, clear: 7 },
  hatch: { W: 39, roof: 15, sh: 50, gwb: 32, gwt: 25, clear: 7 },
  coupe: { W: 41, roof: 25, sh: 52, gwb: 32, gwt: 22, clear: 6 },
  cabrio: { W: 40, roof: 31, sh: 52, gwb: 32, gwt: 28, clear: 6, open: true },
  crossover: { W: 42, roof: 9, sh: 46, gwb: 34, gwt: 27, clear: 10, clad: true },
  pickup: { W: 44, roof: 5, sh: 42, gwb: 35, gwt: 29, clear: 13, clad: true, grille: 0.72 },
  minivan: { W: 42, roof: 6, sh: 48, gwb: 35, gwt: 30, clear: 8 },
  van: { W: 43, roof: 3, sh: 47, gwb: 38, gwt: 35, clear: 9 },
};

// Common paint colours: [body, darker shade]
const PAINT: [string, string][] = [
  ["#f2f3f5", "#c9cdd3"], ["#c3c8cf", "#959ba4"], ["#6b7280", "#4b515b"], ["#23262b", "#121417"],
  ["#1f4e8c", "#163a68"], ["#a3282b", "#7a1d20"], ["#2f5d4a", "#214235"], ["#d9cdb8", "#b5a88f"],
  ["#3b6fb5", "#2b548a"], ["#e5e7ea", "#b9bec6"],
];

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

const n = (v: number) => Math.round(v * 10) / 10;

/** Shapes of the drawing; `seed` (the car's slug) picks a stable paint colour. */
export function frontView(body: string, seed = ""): Shape[] {
  const b = BODY[body] ?? BODY.sedan;
  const [paint, shade] = PAINT[hash(seed || body) % PAINT.length];
  const cx = VIEW.w / 2, g = VIEW.h - 6;
  const { W, roof, sh, gwb, gwt, clear } = b;
  const bl = g - clear; // bottom of the bumper
  const L = cx - W, R = cx + W;
  const s: Shape[] = [
    { t: "rect", x: 0, y: 0, w: VIEW.w, h: VIEW.h, r: 0, fill: "#f3f5f8" },
    { t: "rect", x: 0, y: g - 10, w: VIEW.w, h: VIEW.h - g + 10, r: 0, fill: "#e7ebf0" },
    { t: "ellipse", cx, cy: g, rx: W + 6, ry: 3.2, fill: "#000", op: 0.22 },
  ];
  // tyres
  for (const x of [L + 2, R - 13]) s.push({ t: "rect", x, y: bl - 9, w: 11, h: g - bl + 9, r: 2.5, fill: "#1b1d21" });
  // mirrors
  const my = sh - 9;
  s.push({ t: "path", d: `M${n(cx - gwb + 1)} ${my + 5} L${n(cx - gwb - 7)} ${my + 1} Q${n(cx - gwb - 9)} ${my + 3} ${n(cx - gwb - 7)} ${my + 6} Z`, fill: shade });
  s.push({ t: "path", d: `M${n(cx + gwb - 1)} ${my + 5} L${n(cx + gwb + 7)} ${my + 1} Q${n(cx + gwb + 9)} ${my + 3} ${n(cx + gwb + 7)} ${my + 6} Z`, fill: shade });
  // cabin: pillars and roof
  if (b.open) {
    s.push({ t: "path", d: `M${cx - gwb} ${sh} L${cx - gwt} ${roof} L${cx - gwt + 2.5} ${roof} L${cx - gwb + 3} ${sh} Z M${cx + gwb} ${sh} L${cx + gwt} ${roof} L${cx + gwt - 2.5} ${roof} L${cx + gwb - 3} ${sh} Z M${cx - gwt} ${roof} L${cx + gwt} ${roof} L${cx + gwt} ${roof + 2} L${cx - gwt} ${roof + 2} Z`, fill: "#2a2e35" });
  } else {
    s.push({ t: "path", d: `M${cx - gwb} ${sh} L${cx - gwt} ${roof + 3} Q${cx - gwt} ${roof} ${cx - gwt + 4} ${roof} L${cx + gwt - 4} ${roof} Q${cx + gwt} ${roof} ${cx + gwt} ${roof + 3} L${cx + gwb} ${sh} Z`, fill: paint, stroke: shade, sw: 0.6 });
  }
  // windscreen with a reflection
  const wt = b.open ? roof + 2 : roof + 3.5, ib = 3.2;
  s.push({ t: "path", d: `M${n(cx - gwb + ib)} ${sh - 2} L${n(cx - gwt + ib - 0.6)} ${wt} L${n(cx + gwt - ib + 0.6)} ${wt} L${n(cx + gwb - ib)} ${sh - 2} Z`, fill: "#27303b" });
  s.push({ t: "path", d: `M${n(cx - gwt + 6)} ${wt} L${n(cx - gwt + 14)} ${wt} L${n(cx - gwb + 16)} ${sh - 2} L${n(cx - gwb + 8)} ${sh - 2} Z`, fill: "#8fa3b8", op: 0.35 });
  if (b.open) s.push({ t: "rect", x: cx - gwb + 8, y: sh - 7, w: 2 * gwb - 16, h: 3, r: 1.5, fill: "#3a3f47", op: 0.8 });
  // body: hood, wings and bumper
  s.push({
    t: "path",
    d: `M${L + 3} ${bl} L${L} ${bl - 5} L${L} ${sh + 5} Q${L} ${sh - 1} ${L + 7} ${sh - 2} L${R - 7} ${sh - 2} Q${R} ${sh - 1} ${R} ${sh + 5} L${R} ${bl - 5} L${R - 3} ${bl} Z`,
    fill: paint, stroke: shade, sw: 0.6,
  });
  s.push({ t: "path", d: `M${L + 7} ${sh - 1} L${R - 7} ${sh - 1}`, fill: "none", stroke: "#fff", sw: 1, op: 0.45 });
  s.push({ t: "rect", x: L + 1, y: bl - 9, w: 2 * W - 2, h: 8.5, r: 2, fill: "#000", op: 0.08 });
  if (b.clad) for (const x of [L - 1, R - 6]) s.push({ t: "rect", x, y: sh + 9, w: 7, h: bl - sh - 9, r: 2, fill: "#2b2e34" });
  // headlights
  const hy = sh + 3, hl = W * 0.36;
  s.push({ t: "path", d: `M${n(L + 3)} ${hy} L${n(L + 3 + hl)} ${hy + 1.5} L${n(L + 1 + hl)} ${hy + 5.5} L${n(L + 3)} ${hy + 5} Z`, fill: "#e4eaf1", stroke: "#8e99a6", sw: 0.6 });
  s.push({ t: "path", d: `M${n(R - 3)} ${hy} L${n(R - 3 - hl)} ${hy + 1.5} L${n(R - 1 - hl)} ${hy + 5.5} L${n(R - 3)} ${hy + 5} Z`, fill: "#e4eaf1", stroke: "#8e99a6", sw: 0.6 });
  s.push({ t: "path", d: `M${n(L + 4)} ${hy + 1} L${n(L + 2 + hl)} ${hy + 2.3}`, fill: "none", stroke: "#fff", sw: 1 });
  s.push({ t: "path", d: `M${n(R - 4)} ${hy + 1} L${n(R - 2 - hl)} ${hy + 2.3}`, fill: "none", stroke: "#fff", sw: 1 });
  // grille with a badge
  const gw = W * (b.grille ?? 0.5);
  s.push({ t: "rect", x: n(cx - gw), y: hy + 1, w: n(2 * gw), h: b.grille ? 10 : 7, r: 2.5, fill: "#1f2328" });
  for (let i = 1; i < 3; i++) s.push({ t: "path", d: `M${n(cx - gw + 2)} ${hy + 1 + i * (b.grille ? 3.3 : 2.4)} L${n(cx + gw - 2)} ${hy + 1 + i * (b.grille ? 3.3 : 2.4)}`, fill: "none", stroke: "#3b414a", sw: 0.7 });
  s.push({ t: "ellipse", cx, cy: hy + 4, rx: 2.4, ry: 1.8, fill: "#cfd5dc" });
  // lower air intake and fog lights
  s.push({ t: "rect", x: n(cx - W * 0.55), y: bl - 8, w: n(W * 1.1), h: 4, r: 2, fill: "#24282e" });
  s.push({ t: "ellipse", cx: n(L + 7), cy: bl - 6, rx: 2, ry: 1.3, fill: "#d8dee5" });
  s.push({ t: "ellipse", cx: n(R - 7), cy: bl - 6, rx: 2, ry: 1.3, fill: "#d8dee5" });
  return s;
}
