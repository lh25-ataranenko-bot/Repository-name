// The car picture shown when a modification has no licensed photo: a studio picture of its body type
// (backend/app/static/art/bodies), the make's emblem across the whole frame, seen through the car,
// and the model's name on a number plate on the front bumper.
// The same file lives in mobile/src/lib/carArt.ts; keep the two in step.

export const ART = { w: 1344, h: 756 };

export type ArtShape =
  | { t: "rect"; x: number; y: number; w: number; h: number; r?: number; fill: string; op?: number; stroke?: string; sw?: number }
  | { t: "circle"; cx: number; cy: number; r: number; fill: string }
  | { t: "image"; x: number; y: number; w: number; h: number; href: string; op?: number }
  | { t: "text"; x: number; y: number; text: string; size: number; fill: string; weight?: number; op?: number; spacing?: number }
  | { t: "group"; transform: string; children: ArtShape[] };

// Where the front plate sits in each body picture (frame pixels): centre, width, and the bumper's slope.
const PLATE: Record<string, { x: number; y: number; w: number; k: number }> = {
  crossover: { x: 300, y: 476, w: 171, k: 0.04 },
  sedan: { x: 300, y: 494, w: 162, k: 0.03 },
  hatch: { x: 312, y: 476, w: 168, k: 0.03 },
  coupe: { x: 285, y: 482, w: 157, k: 0.04 },
  minivan: { x: 270, y: 521, w: 174, k: 0.02 },
  pickup: { x: 300, y: 487, w: 162, k: 0.03 },
  van: { x: 300, y: 550, w: 139, k: 0.03 },
  cabrio: { x: 280, y: 492, w: 145, k: 0.04 },
  liftback: { x: 270, y: 492, w: 145, k: 0.03 },
  wagon: { x: 260, y: 500, w: 160, k: 0.03 },
};
export const BODIES = Object.keys(PLATE);

/** Layers of the picture, back to front. `base` is the API origin ("" on the site, where /api is proxied). */
export function carArt({ body, brand, model, logo, base = "" }: { body: string; brand: string; model: string; logo?: string | null; base?: string }): ArtShape[] {
  const b = PLATE[body] ? body : "sedan";
  const p = PLATE[b];
  const emblem = (op: number): ArtShape =>
    logo
      ? { t: "image", x: 40, y: 18, w: ART.w - 80, h: ART.h - 36, href: base + logo, op }
      : { t: "text", x: ART.w / 2, y: 455, text: brand.toUpperCase(), size: Math.min(260, Math.round(1250 / (0.75 * Math.max(brand.length, 1)))), fill: "#4b5563", weight: 800, spacing: 4, op };
  const pw = p.w, ph = pw / 4;
  const name = model.toUpperCase();
  const fs = Math.round(Math.min(ph * 0.72, (pw * 0.78) / (Math.max(name.length, 2) * 0.84)) * 10) / 10;
  const band = pw * 0.11;
  const plate: ArtShape = {
    t: "group",
    transform: `translate(${p.x} ${p.y}) skewY(${Math.round(Math.atan(p.k) * 5730) / 100})`,
    children: [
      { t: "rect", x: -pw / 2 - 3, y: -ph / 2 - 2, w: pw + 6, h: ph + 5, r: 5, fill: "#000000", op: 0.35 },
      { t: "rect", x: -pw / 2, y: -ph / 2, w: pw, h: ph, r: 4, fill: "#f3f4f5", stroke: "#1b1f24", sw: 1.6 },
      { t: "rect", x: -pw / 2 + 2, y: -ph / 2 + 2, w: band, h: ph - 4, r: 2, fill: "#1f4ea8" },
      { t: "rect", x: -pw / 2 + 2 + pw * 0.025, y: -ph / 2 + 4, w: pw * 0.06, h: ph * 0.18, fill: "#2f7be0" },
      { t: "rect", x: -pw / 2 + 2 + pw * 0.025, y: -ph / 2 + 4 + ph * 0.18, w: pw * 0.06, h: ph * 0.18, fill: "#f7d117" },
      { t: "text", x: -pw / 2 + 2 + band / 2, y: ph / 2 - 5, text: "UA", size: Math.round(ph * 3) / 10, fill: "#ffffff", weight: 700 },
      { t: "text", x: pw * 0.055, y: Math.round(fs * 3.6) / 10, text: name, size: fs, fill: "#101215", weight: 700, spacing: 1 },
      { t: "circle", cx: -pw / 2 + pw * 0.2, cy: 0, r: 1.8, fill: "#9aa3ad" },
      { t: "circle", cx: pw / 2 - pw * 0.06, cy: 0, r: 1.8, fill: "#9aa3ad" },
      { t: "rect", x: -pw / 2, y: -ph / 2, w: pw, h: ph * 0.45, r: 4, fill: "#ffffff", op: 0.25 },
    ],
  };
  return [
    { t: "rect", x: 0, y: 0, w: ART.w, h: ART.h, fill: "url(#artbg)" },
    emblem(0.95),
    { t: "image", x: 0, y: 0, w: ART.w, h: ART.h, href: `${base}/api/art/bodies/${b}.webp` },
    emblem(0.32),
    plate,
  ];
}
