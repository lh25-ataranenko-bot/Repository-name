// Front-view car illustrations, one shape per body type: the catalogue shows no photos without usage rights,
// so a car without a licensed photo gets an AutoWise drawing on a plain studio background (no number plates),
// with the brand's emblem behind it and the model's name on the bumper.
// The same file lives in mobile/src/lib/frontView.ts; keep the two in step.

export type Stop = [number, string, number?];
export type Grad = { id: string; x1: number; y1: number; x2: number; y2: number; stops: Stop[]; radial?: boolean };
export type Shape =
  | { t: "path"; d: string; fill: string; stroke?: string; sw?: number; op?: number }
  | { t: "rect"; x: number; y: number; w: number; h: number; r: number; fill: string; stroke?: string; sw?: number; op?: number }
  | { t: "ellipse"; cx: number; cy: number; rx: number; ry: number; fill: string; op?: number }
  | { t: "image"; x: number; y: number; w: number; h: number; href: string; op?: number }
  | { t: "text"; x: number; y: number; text: string; size: number; fill: string; weight?: number; spacing?: number; op?: number };

export const VIEW = { w: 160, h: 90 };

type Body = { W: number; roof: number; sh: number; gwb: number; gwt: number; clear: number; clad?: boolean; open?: boolean; grille?: number };
// W half-width, roof and shoulder heights, greenhouse half-widths at the base and the top, ground clearance (view units)
const BODY: Record<string, Body> = {
  sedan: { W: 47, roof: 30, sh: 55, gwb: 37, gwt: 27, clear: 7 },
  liftback: { W: 47, roof: 30, sh: 55, gwb: 37, gwt: 27, clear: 7 },
  wagon: { W: 47, roof: 29, sh: 55, gwb: 37, gwt: 28, clear: 7 },
  hatch: { W: 45, roof: 27, sh: 54, gwb: 35, gwt: 27, clear: 7 },
  coupe: { W: 48, roof: 35, sh: 57, gwb: 36, gwt: 25, clear: 5 },
  cabrio: { W: 47, roof: 39, sh: 57, gwb: 36, gwt: 30, clear: 5, open: true },
  crossover: { W: 48, roof: 21, sh: 51, gwb: 38, gwt: 30, clear: 11, clad: true },
  pickup: { W: 50, roof: 15, sh: 47, gwb: 39, gwt: 32, clear: 14, clad: true, grille: 0.66 },
  minivan: { W: 47, roof: 16, sh: 53, gwb: 39, gwt: 33, clear: 8 },
  van: { W: 48, roof: 11, sh: 52, gwb: 41, gwt: 38, clear: 9 },
};

// Common paint colours: [light, base, dark]
const PAINT: [string, string, string][] = [
  ["#ffffff", "#e9ebee", "#b9bec6"], ["#e3e7ec", "#b8bec6", "#7f8791"], ["#8d949e", "#5f6670", "#3a3f47"],
  ["#4a4f57", "#22252a", "#0d0e10"], ["#3f6fae", "#1d4479", "#0f2a4f"], ["#d0464a", "#9e1f24", "#661316"],
  ["#4d7a66", "#2a5242", "#17332a"], ["#efe6d6", "#cdbfa6", "#9c8f77"], ["#7a8fa8", "#4b5d74", "#2c3a4c"],
];

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

const n = (v: number) => Math.round(v * 10) / 10;

export type FrontViewInput = { body: string; seed?: string; model?: string; logo?: string | null; brand?: string };

/** Gradients and shapes of the drawing; `seed` (the car's slug) picks a stable paint colour. */
export function frontView({ body, seed = "", model, logo, brand }: FrontViewInput): { grads: Grad[]; shapes: Shape[] } {
  const b = BODY[body] ?? BODY.sedan;
  const h = hash(seed || body);
  const [light, paint, dark] = PAINT[h % PAINT.length];
  const id = (k: string) => `fv${h.toString(36)}${k}`;
  const cx = VIEW.w / 2, g = VIEW.h - 5;
  const { W, roof, sh, gwb, gwt, clear } = b;
  const bl = g - clear, L = cx - W, R = cx + W;
  const grads: Grad[] = [
    { id: id("bg"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, "#ffffff"], [0.72, "#f1f3f6"], [1, "#e3e7ec"]] },
    { id: id("sh"), x1: 0.5, y1: 0.5, x2: 0.5, y2: 0.5, radial: true, stops: [[0, "#000", 0.42], [1, "#000", 0]] },
    { id: id("pb"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, light], [0.35, paint], [1, dark]] },
    { id: id("hd"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, paint], [1, light]] },
    { id: id("gl"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, "#4b5a6b"], [0.55, "#1d252e"], [1, "#0e1217"]] },
    { id: id("ty"), x1: 0, y1: 0, x2: 1, y2: 0, stops: [[0, "#0b0c0e"], [0.5, "#2b2e33"], [1, "#0b0c0e"]] },
    { id: id("hl"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, "#f4f8fc"], [1, "#9fb0c2"]] },
  ];
  const f = (k: string) => `url(#${id(k)})`;
  const s: Shape[] = [
    { t: "rect", x: 0, y: 0, w: VIEW.w, h: VIEW.h, r: 0, fill: f("bg") },
  ];
  // the brand's emblem across the background
  if (logo) s.push({ t: "image", x: cx - 62, y: 1, w: 124, h: 62, href: logo, op: 0.13 });
  else if (brand) s.push({ t: "text", x: cx, y: 22, text: brand.toUpperCase(), size: 15, fill: "#1f2937", weight: 800, spacing: 2, op: 0.09 });
  s.push({ t: "ellipse", cx, cy: g - 0.5, rx: W + 12, ry: 5, fill: f("sh") });
  // tyres
  for (const x of [L + 1.5, R - 14.5]) {
    s.push({ t: "rect", x, y: bl - 10, w: 13, h: g - bl + 10, r: 3, fill: f("ty") });
    s.push({ t: "path", d: `M${x + 3} ${g - 1.5} L${x + 10} ${g - 1.5}`, fill: "none", stroke: "#3c4046", sw: 0.6 });
  }
  // mirrors
  const my = sh - 10;
  for (const k of [-1, 1]) {
    const bx = cx + k * (gwb - 1), ox = cx + k * (gwb + 9);
    s.push({ t: "path", d: `M${n(bx)} ${my + 6.5} L${n(ox)} ${my + 1.5} Q${n(ox + k * 2)} ${my + 3.5} ${n(ox)} ${my + 6.5} L${n(bx)} ${my + 8} Z`, fill: f("pb"), stroke: dark, sw: 0.4 });
    s.push({ t: "path", d: `M${n(bx)} ${my + 8} L${n(ox - k * 2)} ${my + 6.6}`, fill: "none", stroke: "#15181c", sw: 1.1 });
  }
  // cabin
  if (b.open) {
    for (const x of [cx - 14, cx + 8]) s.push({ t: "rect", x, y: roof + 7, w: 6, h: 8, r: 2.8, fill: "#23272d" });
    s.push({ t: "path", d: `M${cx - gwb} ${sh} L${cx - gwt} ${roof} L${cx + gwt} ${roof} L${cx + gwb} ${sh} L${cx + gwb - 2.4} ${sh} L${cx + gwt - 1.4} ${roof + 1.4} L${cx - gwt + 1.4} ${roof + 1.4} L${cx - gwb + 2.4} ${sh} Z`, fill: "#2b3036" });
  } else {
    s.push({ t: "path", d: `M${cx - gwb} ${sh} L${cx - gwt} ${roof + 3} Q${cx - gwt} ${roof} ${cx - gwt + 5} ${roof} L${cx + gwt - 5} ${roof} Q${cx + gwt} ${roof} ${cx + gwt} ${roof + 3} L${cx + gwb} ${sh} Z`, fill: f("pb"), stroke: dark, sw: 0.4 });
    s.push({ t: "path", d: `M${cx - gwt + 5} ${roof + 0.8} L${cx + gwt - 5} ${roof + 0.8}`, fill: "none", stroke: "#fff", sw: 0.8, op: 0.55 });
  }
  // windscreen with reflections and the mirror mount
  const wt = b.open ? roof + 1.8 : roof + 4.5, ib = 4.4, wb = sh - 6;
  s.push({ t: "path", d: `M${n(cx - gwb + ib)} ${wb} L${n(cx - gwt + ib - 0.8)} ${wt} L${n(cx + gwt - ib + 0.8)} ${wt} L${n(cx + gwb - ib)} ${wb} Z`, fill: f("gl") });
  s.push({ t: "path", d: `M${n(cx - gwt + 7)} ${wt} L${n(cx - gwt + 17)} ${wt} L${n(cx - gwb + 20)} ${wb} L${n(cx - gwb + 9)} ${wb} Z`, fill: "#c9d6e3", op: 0.16 });
  s.push({ t: "path", d: `M${n(cx + 4)} ${wt} L${n(cx + 8)} ${wt} L${n(cx + 3)} ${wb} L${n(cx - 1)} ${wb} Z`, fill: "#c9d6e3", op: 0.08 });
  if (!b.open) s.push({ t: "rect", x: cx - 2.5, y: wt, w: 5, h: 3, r: 1, fill: "#0c0f12" });
  // body: wings and bumper
  s.push({
    t: "path",
    d: `M${L + 4} ${bl} Q${L} ${bl} ${L} ${bl - 5} L${L} ${sh + 6} Q${L} ${sh - 1} ${L + 8} ${sh - 2.5} L${R - 8} ${sh - 2.5} Q${R} ${sh - 1} ${R} ${sh + 6} L${R} ${bl - 5} Q${R} ${bl} ${R - 4} ${bl} Z`,
    fill: f("pb"), stroke: dark, sw: 0.5,
  });
  // hood with two creases
  s.push({ t: "path", d: `M${n(cx - gwb + 1)} ${wb + 0.5} L${n(cx + gwb - 1)} ${wb + 0.5} L${n(R - 6)} ${sh - 1.5} L${n(L + 6)} ${sh - 1.5} Z`, fill: f("hd"), stroke: dark, sw: 0.3 });
  for (const k of [-1, 1]) s.push({ t: "path", d: `M${n(cx + k * 9)} ${wb + 1} L${n(cx + k * 15)} ${sh - 2}`, fill: "none", stroke: dark, sw: 0.4, op: 0.6 });
  s.push({ t: "path", d: `M${L + 7} ${sh - 1} L${R - 7} ${sh - 1}`, fill: "none", stroke: "#fff", sw: 0.9, op: 0.6 });
  if (b.clad) for (const k of [-1, 1]) {
    const x0 = k < 0 ? L - 1.2 : R + 1.2, x1 = k < 0 ? L + 6 : R - 6;
    s.push({ t: "path", d: `M${x0} ${sh + 9} L${x1} ${sh + 11} L${x1} ${bl - 1} L${x0} ${bl - 3} Z`, fill: "#25282d" });
  }
  // headlights: dark housing, LED strip, projector
  const hy = sh + 2.5, hl = W * 0.42;
  for (const k of [-1, 1]) {
    const o = cx + k * (W - 3), i2 = cx + k * (W - 3 - hl);
    s.push({ t: "path", d: `M${n(o)} ${hy} L${n(i2)} ${hy + 2.2} L${n(i2 + k * 1.5)} ${hy + 6.5} L${n(o)} ${hy + 6} Z`, fill: "#1a1f26", stroke: "#8a96a3", sw: 0.4 });
    s.push({ t: "path", d: `M${n(o - k * 0.8)} ${hy + 0.9} L${n(i2 + k * 0.8)} ${hy + 2.8}`, fill: "none", stroke: "#f2f7ff", sw: 1.1 });
    s.push({ t: "ellipse", cx: n(o - k * hl * 0.35), cy: hy + 4.3, rx: 2, ry: 1.5, fill: f("hl") });
    s.push({ t: "ellipse", cx: n(o - k * hl * 0.68), cy: hy + 4.6, rx: 1.6, ry: 1.2, fill: f("hl") });
  }
  // grille: chrome surround, slats, emblem
  const gw = W * (b.grille ?? 0.52), gh = b.grille ? 12 : 8.5, gy = hy + 0.6;
  s.push({ t: "path", d: `M${n(cx - gw)} ${gy} L${n(cx + gw)} ${gy} L${n(cx + gw - 2.5)} ${gy + gh} L${n(cx - gw + 2.5)} ${gy + gh} Z`, fill: "#14171b", stroke: "#b9c1ca", sw: 0.7 });
  const slats = b.grille ? 4 : 3;
  for (let i = 1; i < slats; i++) {
    const y = gy + (i * gh) / slats;
    s.push({ t: "path", d: `M${n(cx - gw + 1.5)} ${n(y)} L${n(cx + gw - 1.5)} ${n(y)}`, fill: "none", stroke: "#3a4048", sw: 0.6 });
  }
  if (logo) {
    s.push({ t: "ellipse", cx, cy: gy + gh / 2, rx: 5.2, ry: 3.6, fill: "#e9edf1", op: 0.95 });
    s.push({ t: "image", x: cx - 4.4, y: gy + gh / 2 - 2.9, w: 8.8, h: 5.8, href: logo });
  } else s.push({ t: "ellipse", cx, cy: gy + gh / 2, rx: 3, ry: 2.1, fill: "#d3d9e0" });
  // lower intake with side vents
  const iy = bl - 9.5;
  s.push({ t: "path", d: `M${n(cx - W * 0.6)} ${iy} L${n(cx + W * 0.6)} ${iy} L${n(cx + W * 0.54)} ${iy + 5.5} L${n(cx - W * 0.54)} ${iy + 5.5} Z`, fill: "#181b20" });
  for (const i of model ? [1, 5] : [1, 2, 3, 4, 5]) s.push({ t: "path", d: `M${n(cx - W * 0.6 + i * W * 0.2)} ${iy + 0.6} L${n(cx - W * 0.6 + i * W * 0.2 - 0.6)} ${iy + 5}`, fill: "none", stroke: "#2d3239", sw: 0.5 });
  for (const k of [-1, 1]) {
    s.push({ t: "path", d: `M${n(cx + k * (W - 3))} ${iy - 1} L${n(cx + k * (W - 10))} ${iy} L${n(cx + k * (W - 10))} ${iy + 4} L${n(cx + k * (W - 3))} ${iy + 4.5} Z`, fill: "#181b20" });
    s.push({ t: "path", d: `M${n(cx + k * (W - 4))} ${iy + 0.4} L${n(cx + k * (W - 9))} ${iy + 1}`, fill: "none", stroke: "#e7eef7", sw: 0.8 });
  }
  // model name on the lower intake, where the number plate would be
  if (model) {
    const name = model.toUpperCase();
    s.push({ t: "text", x: cx, y: iy + 4.1, text: name, size: name.length > 12 ? 3.2 : 3.9, fill: "#eef2f6", weight: 700, spacing: 0.5 });
  }
  s.push({ t: "path", d: `M${L + 3} ${bl - 0.6} L${R - 3} ${bl - 0.6}`, fill: "none", stroke: "#000", sw: 1.2, op: 0.25 });
  return { grads, shapes: s };
}
