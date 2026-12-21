// Three-quarter front view of a car, one shape per body type: the catalogue shows no photos without usage rights,
// so a car without a licensed photo gets an AutoWise drawing on a plain studio background (no number plates),
// with the brand's emblem behind it and the model's name on the bumper. The body is a small 3D model
// projected from the front-left, so the front and the side are both in view.
// The same file lives in mobile/src/lib/frontView.ts; keep the two in step.

export type Stop = [number, string, number?];
export type Grad = { id: string; x1: number; y1: number; x2: number; y2: number; stops: Stop[]; radial?: boolean };
export type Shape =
  | { t: "path"; d: string; fill: string; stroke?: string; sw?: number; op?: number }
  | { t: "ellipse"; cx: number; cy: number; rx: number; ry: number; fill: string; op?: number; rot?: number }
  | { t: "rect"; x: number; y: number; w: number; h: number; r: number; fill: string; op?: number }
  | { t: "image"; x: number; y: number; w: number; h: number; href: string; op?: number; m?: number[] }
  | { t: "text"; x: number; y: number; text: string; size: number; fill: string; weight?: number; spacing?: number; op?: number; m?: number[] };

export const VIEW = { w: 160, h: 90 };

// Metres. x runs from the front bumper backwards; z up. hf front of the bonnet, belt the waistline,
// ws/rf/rr/rw the windscreen base, roof front, roof rear and rear-window base; rt height of the tail, wb wheelbase,
// fo front overhang, r wheel radius.
type Body = { L: number; W: number; H: number; clr: number; hf: number; belt: number; ws: number; rf: number; rr: number; rw: number; rt: number; wb: number; fo: number; r: number; open?: boolean; clad?: boolean; bed?: boolean; box?: boolean };
const BODY: Record<string, Body> = {
  sedan: { L: 4.75, W: 1.82, H: 1.45, clr: 0.14, hf: 0.72, belt: 0.94, ws: 1.3, rf: 2.0, rr: 3.2, rw: 3.95, rt: 0.98, wb: 2.82, fo: 0.95, r: 0.33 },
  liftback: { L: 4.7, W: 1.82, H: 1.45, clr: 0.14, hf: 0.72, belt: 0.94, ws: 1.3, rf: 2.0, rr: 3.15, rw: 4.3, rt: 0.97, wb: 2.8, fo: 0.95, r: 0.33 },
  wagon: { L: 4.8, W: 1.82, H: 1.48, clr: 0.14, hf: 0.72, belt: 0.95, ws: 1.3, rf: 2.0, rr: 4.45, rw: 4.7, rt: 1.0, wb: 2.82, fo: 0.95, r: 0.33 },
  hatch: { L: 4.28, W: 1.79, H: 1.47, clr: 0.14, hf: 0.72, belt: 0.95, ws: 1.15, rf: 1.85, rr: 3.75, rw: 4.18, rt: 1.0, wb: 2.63, fo: 0.88, r: 0.32 },
  coupe: { L: 4.7, W: 1.86, H: 1.37, clr: 0.12, hf: 0.68, belt: 0.9, ws: 1.4, rf: 2.15, rr: 2.95, rw: 3.95, rt: 0.94, wb: 2.82, fo: 0.95, r: 0.34 },
  cabrio: { L: 4.5, W: 1.8, H: 1.25, clr: 0.12, hf: 0.68, belt: 0.88, ws: 1.35, rf: 1.85, rr: 1.85, rw: 3.6, rt: 0.92, wb: 2.6, fo: 0.9, r: 0.33, open: true },
  crossover: { L: 4.6, W: 1.86, H: 1.68, clr: 0.2, hf: 0.86, belt: 1.06, ws: 1.18, rf: 1.88, rr: 4.05, rw: 4.5, rt: 1.12, wb: 2.69, fo: 0.92, r: 0.37, clad: true },
  pickup: { L: 5.35, W: 1.9, H: 1.84, clr: 0.23, hf: 1.04, belt: 1.16, ws: 1.5, rf: 2.15, rr: 3.05, rw: 3.2, rt: 1.16, wb: 3.27, fo: 0.95, r: 0.39, clad: true, bed: true },
  minivan: { L: 5.1, W: 1.99, H: 1.78, clr: 0.16, hf: 0.86, belt: 1.02, ws: 0.95, rf: 1.85, rr: 4.85, rw: 5.02, rt: 1.12, wb: 3.09, fo: 0.95, r: 0.36 },
  van: { L: 5.3, W: 2.0, H: 2.45, clr: 0.18, hf: 0.96, belt: 1.16, ws: 0.78, rf: 1.55, rr: 5.25, rw: 5.3, rt: 2.4, wb: 3.3, fo: 0.92, r: 0.37, box: true },
};

// Common paint colours: [light, base, dark]
const PAINT: [string, string, string][] = [
  ["#ffffff", "#e6e9ed", "#a9afb8"], ["#eef1f4", "#b4bac3", "#6f7782"], ["#9aa1ab", "#5c636d", "#30353c"],
  ["#5a606a", "#23262b", "#0b0c0e"], ["#5a86c2", "#1d4479", "#0b213f"], ["#e0585c", "#9e1f24", "#560e11"],
  ["#5f8d78", "#2a5242", "#132a21"], ["#f4ecdf", "#cdbfa6", "#8f826b"], ["#8ea1b8", "#4b5d74", "#243142"],
];

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
const n = (v: number) => Math.round(v * 100) / 100;

export type FrontViewInput = { body: string; seed?: string; model?: string; logo?: string | null; brand?: string };

/** Gradients and shapes of the drawing; `seed` (the car's slug) picks a stable paint colour. */
export function frontView({ body, seed = "", model, logo, brand }: FrontViewInput): { grads: Grad[]; shapes: Shape[] } {
  const b = BODY[body] ?? BODY.sedan;
  const hs = hash(seed || body);
  const [light, paint, dark] = PAINT[hs % PAINT.length];
  const gid = (k: string) => `cv${hs.toString(36)}${k}`;
  const f = (k: string) => `url(#${gid(k)})`;

  // camera: front-left, 32° off the car's axis, 9° above the horizon
  const phi = (32 * Math.PI) / 180, eps = (9 * Math.PI) / 180;
  const sp = Math.sin(phi), cp = Math.cos(phi), se = Math.sin(eps), ce = Math.cos(eps);
  const half = b.W / 2;
  // car coordinates: x from the front bumper backwards, y to the left (towards the camera), z up
  const raw = (x: number, y: number, z: number) => {
    const X = b.L / 2 - x;
    const depth = X * cp + y * sp;
    return [-X * sp + y * cp, z * ce - depth * se, depth] as const;
  };
  // fit the car's bounding box (plus the mirror) into the frame
  const us: number[] = [], vs: number[] = [];
  for (const x of [0, b.L]) for (const y of [-half, half + 0.2]) for (const z of [0, b.H]) {
    const [u, v] = raw(x, y, z);
    us.push(u); vs.push(v);
  }
  const u0 = Math.min(...us), u1 = Math.max(...us), v0 = Math.min(...vs), v1 = Math.max(...vs);
  const scale = Math.min((VIEW.w - 14) / (u1 - u0), (VIEW.h - 13) / (v1 - v0));
  const ox = VIEW.w / 2 - ((u0 + u1) / 2) * scale, oy = VIEW.h - 6 + v0 * scale;
  const P = (x: number, y: number, z: number) => {
    const [u, v] = raw(x, y, z);
    return [n(ox + u * scale), n(oy - v * scale)] as const;
  };
  const poly = (pts: (readonly [number, number])[]) => "M" + pts.map((p) => `${p[0]} ${p[1]}`).join(" L") + " Z";
  const line = (pts: (readonly [number, number])[]) => "M" + pts.map((p) => `${p[0]} ${p[1]}`).join(" L");

  const grads: Grad[] = [
    { id: gid("bg"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, "#ffffff"], [0.7, "#f2f4f7"], [1, "#e2e6eb"]] },
    { id: gid("sh"), x1: 0, y1: 0, x2: 0, y2: 0, radial: true, stops: [[0, "#000", 0.5], [0.6, "#000", 0.22], [1, "#000", 0]] },
    { id: gid("sd"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, light], [0.28, paint], [0.62, paint], [1, dark]] },
    { id: gid("fr"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, paint], [0.55, paint], [1, dark]] },
    { id: gid("tp"), x1: 0, y1: 0, x2: 1, y2: 1, stops: [[0, light], [0.6, paint], [1, light]] },
    { id: gid("gl"), x1: 0, y1: 0, x2: 0, y2: 1, stops: [[0, "#5c6b7c"], [0.45, "#222a33"], [1, "#0c1015"]] },
    { id: gid("sg"), x1: 0, y1: 0, x2: 1, y2: 0, stops: [[0, "#1a2028"], [0.5, "#38434f"], [1, "#151a20"]] },
    { id: gid("ty"), x1: 0, y1: 0, x2: 1, y2: 0, stops: [[0, "#0a0b0d"], [0.5, "#26292e"], [1, "#0a0b0d"]] },
    { id: gid("rm"), x1: 0, y1: 0, x2: 1, y2: 1, stops: [[0, "#f3f5f7"], [0.5, "#a8b0ba"], [1, "#5d6570"]] },
  ];
  const s: Shape[] = [{ t: "rect", x: 0, y: 0, w: VIEW.w, h: VIEW.h, r: 0, fill: f("bg") }];
  if (logo) s.push({ t: "image", x: VIEW.w / 2 - 60, y: 2, w: 120, h: 56, href: logo, op: 0.11 });
  else if (brand) s.push({ t: "text", x: VIEW.w / 2, y: 24, text: brand.toUpperCase(), size: 15, fill: "#1f2937", weight: 800, spacing: 2, op: 0.08 });

  const { L, W, clr, hf, belt, ws, rf, rr, rw, rt, wb, fo, r } = b;
  const yC = half - 0.1; // where the front's rounded corner starts
  // ground shadow
  const g = [P(-0.25, half + 0.25, 0), P(L + 0.3, half + 0.25, 0), P(L + 0.3, -half - 0.2, 0), P(-0.25, -half - 0.2, 0)];
  const gx = g.map((p) => p[0]), gy = g.map((p) => p[1]);
  s.push({ t: "ellipse", cx: n((Math.min(...gx) + Math.max(...gx)) / 2), cy: n((Math.min(...gy) + Math.max(...gy)) / 2), rx: n((Math.max(...gx) - Math.min(...gx)) / 2), ry: n((Math.max(...gy) - Math.min(...gy)) / 2 + 1), fill: f("sh") });

  // wheels: an ellipse in the side plane
  const wheel = (x: number, y: number, near: boolean) => {
    const c = P(x, y, r);
    const rx = r * sp * scale, ry = r * ce * scale;
    s.push({ t: "ellipse", cx: c[0], cy: c[1], rx: n(rx * 1.12 + 0.6), ry: n(ry), fill: f("ty") });
    if (!near) return;
    s.push({ t: "ellipse", cx: n(c[0] + rx * 0.12), cy: c[1], rx: n(rx * 0.72), ry: n(ry * 0.72), fill: f("rm") });
    for (let i = 0; i < 5; i++) {
      const a = (i * 2 * Math.PI) / 5 + 0.3;
      s.push({ t: "path", d: `M${n(c[0] + rx * 0.12)} ${c[1]} L${n(c[0] + rx * 0.12 + Math.cos(a) * rx * 0.66)} ${n(c[1] + Math.sin(a) * ry * 0.66)}`, fill: "none", stroke: "#4c535c", sw: n(rx * 0.16) });
    }
    s.push({ t: "ellipse", cx: n(c[0] + rx * 0.12), cy: c[1], rx: n(rx * 0.2), ry: n(ry * 0.2), fill: "#2b3036" });
  };
  wheel(fo, -half + 0.12, false); // far front wheel, seen under the bumper
  wheel(fo + wb, -half + 0.12, false);

  // side of the body (y = +half): bumper to tail along the waist, with the wheel arches darkened later
  const side = [P(0.08, half, clr + 0.05), P(0.18, half, hf - 0.02), P(ws, half, belt), P(rw, half, belt + 0.02), P(L, half, b.box ? belt + 0.02 : rt), P(L, half, clr + 0.1), P(L - 0.12, half, clr)];
  if (b.bed) side.splice(4, 0, P(rw, half, rt));
  s.push({ t: "path", d: poly(side), fill: f("sd"), stroke: dark, sw: 0.3 });
  // the waist line and a sill shadow
  s.push({ t: "path", d: line([P(0.3, half + 0.001, hf + 0.04), P(ws + 0.2, half, belt - 0.05), P(L - 0.1, half, (b.box ? belt : rt) - 0.06)]), fill: "none", stroke: "#fff", sw: 0.7, op: 0.5 });
  s.push({ t: "path", d: poly([P(0.4, half, clr + 0.02), P(L - 0.15, half, clr + 0.02), P(L - 0.15, half, clr + 0.12), P(0.4, half, clr + 0.12)]), fill: "#000", op: 0.18 });
  if (b.clad) s.push({ t: "path", d: poly([P(0.15, half, clr), P(L - 0.05, half, clr), P(L - 0.05, half, clr + 0.16), P(0.15, half, clr + 0.16)]), fill: "#202328" });
  // wheel arches
  for (const x of [fo, fo + wb]) {
    const c = P(x, half, r);
    s.push({ t: "ellipse", cx: c[0], cy: n(c[1] - 0.6), rx: n(r * sp * scale * 1.3), ry: n(r * ce * scale * 1.18), fill: b.clad ? "#1d2024" : "#121417" });
  }
  // front face (x = 0) with the rounded corner into the side
  const front = [P(0, -yC, clr + 0.04), P(0, yC, clr + 0.04), P(0.08, half, clr + 0.05), P(0.18, half, hf - 0.02), P(0.04, yC, hf), P(0.04, -yC, hf)];
  s.push({ t: "path", d: poly(front), fill: f("fr"), stroke: dark, sw: 0.3 });
  // bonnet
  s.push({ t: "path", d: poly([P(0.04, -yC, hf), P(0.04, yC, hf), P(0.18, half, hf - 0.02), P(ws, half - 0.04, belt), P(ws, -half + 0.04, belt)]), fill: f("tp"), stroke: dark, sw: 0.3 });
  s.push({ t: "path", d: line([P(0.1, 0.28, hf + 0.01), P(ws - 0.05, 0.3, belt - 0.005)]), fill: "none", stroke: dark, sw: 0.3, op: 0.5 });
  s.push({ t: "path", d: line([P(0.1, -0.28, hf + 0.01), P(ws - 0.05, -0.3, belt - 0.005)]), fill: "none", stroke: dark, sw: 0.3, op: 0.5 });
  if (b.bed) s.push({ t: "path", d: poly([P(rw, half, rt), P(L, half, rt), P(L, -half, rt), P(rw, -half, rt)]), fill: "#1b1e22" });
  else if (!b.box && rw < L - 0.05) s.push({ t: "path", d: poly([P(rw, half - 0.06, belt + 0.02), P(L, half, rt), P(L, -half, rt), P(rw, -half + 0.06, belt + 0.02)]), fill: f("tp"), stroke: dark, sw: 0.3 });

  // cabin
  const gb = b.box ? half : half - 0.06, gt = b.box ? half - 0.08 : half - 0.22, H = b.H;
  if (b.open) {
    for (const x of [ws + 0.55, ws + 1.15]) s.push({ t: "path", d: poly([P(x, 0.55, belt), P(x + 0.12, 0.55, belt + 0.32), P(x + 0.12, 0.2, belt + 0.32), P(x, 0.2, belt)]), fill: "#24282e" });
    s.push({ t: "path", d: poly([P(ws, gb, belt), P(rf, gt, H), P(rf, -gt, H), P(ws, -gb, belt)]), fill: f("gl"), op: 0.75 });
    s.push({ t: "path", d: line([P(ws, gb, belt), P(rf, gt, H), P(rf, -gt, H), P(ws, -gb, belt)]), fill: "none", stroke: "#2c3137", sw: 0.9 });
  } else {
    // side of the cabin, the windscreen and the roof
    s.push({ t: "path", d: poly([P(ws, gb, belt), P(rf, gt, H), P(rr, gt, H), P(rw, gb, b.box ? H : belt + 0.02), P(rw, gb, belt + 0.02)]), fill: f("sd"), stroke: dark, sw: 0.3 });
    s.push({ t: "path", d: poly([P(ws, gb, belt), P(rf, gt, H), P(rf, -gt, H), P(ws, -gb, belt)]), fill: f("gl"), stroke: dark, sw: 0.3 });
    s.push({ t: "path", d: poly([P(ws + 0.12, gb - 0.25, belt + 0.03), P(rf - 0.05, gt - 0.3, H - 0.02), P(rf - 0.05, gt - 0.62, H - 0.02), P(ws + 0.12, gb - 0.62, belt + 0.03)]), fill: "#d5e0ea", op: 0.16 });
    s.push({ t: "path", d: poly([P(rf, gt, H), P(rr, gt, H), P(rr, -gt, H), P(rf, -gt, H)]), fill: f("tp"), stroke: dark, sw: 0.3 });
    s.push({ t: "path", d: line([P(rf + 0.1, gt - 0.02, H), P(rr - 0.1, gt - 0.02, H)]), fill: "none", stroke: "#fff", sw: 0.6, op: 0.6 });
    // side windows with the pillars
    const wEnd = b.box ? rf + 0.75 : rw - 0.12, wTop = H - 0.07, wBot = belt + 0.05;
    const at = (x: number) => { // the glass follows the A-pillar and the rear slope
      const zA = wBot + ((x - ws) / (rf - ws)) * (H - belt);
      const zR = b.box ? wTop : wBot + ((rw - x) / Math.max(rw - rr, 0.01)) * (H - belt);
      return Math.min(wTop, zA, zR);
    };
    const xs: number[] = [];
    for (let x = ws + 0.12; x <= wEnd; x += 0.05) xs.push(x);
    const top = xs.map((x) => P(x, gt + ((gb - gt) * (H - at(x))) / (H - belt) + 0.005, at(x)));
    const glass = [P(ws + 0.12, gb + 0.005, wBot), ...top, P(wEnd, gb + 0.005, wBot)];
    s.push({ t: "path", d: poly(glass), fill: f("sg") });
    const bx = (ws + 0.12 + Math.min(wEnd, rr)) / 2 + 0.15;
    if (wEnd - ws > 1.2) s.push({ t: "path", d: poly([P(bx, gb, wBot - 0.02), P(bx + 0.09, gb, wBot - 0.02), P(bx + 0.09, gt, H), P(bx, gt, H)]), fill: "#15181c" });
  }
  // door shut lines, handles and the tail light on the side
  const doors = b.box ? [ws + 0.15, rf + 0.85] : b.bed || body === "coupe" || body === "cabrio" ? [ws + 0.12, rf + 0.95] : [ws + 0.12, (ws + rr) / 2 + 0.28, rr - 0.05];
  doors.forEach((x, i) => {
    s.push({ t: "path", d: line([P(x, half + 0.002, clr + 0.16), P(x + (i ? 0.03 : 0.08), half + 0.002, belt - 0.01)]), fill: "none", stroke: dark, sw: 0.35, op: 0.8 });
    if (i < doors.length - 1) s.push({ t: "path", d: line([P(doors[i + 1] - 0.32, half + 0.004, belt - 0.13), P(doors[i + 1] - 0.14, half + 0.004, belt - 0.13)]), fill: "none", stroke: dark, sw: 0.9, op: 0.7 });
  });
  const tz = b.box ? belt + 0.3 : rt - 0.04;
  s.push({ t: "path", d: poly([P(L - 0.22, half, tz), P(L, half - 0.02, tz), P(L, half - 0.02, tz - 0.14), P(L - 0.16, half, tz - 0.12)]), fill: "#b3202a", stroke: "#5c0d12", sw: 0.25 });
  // mirror
  s.push({ t: "path", d: poly([P(ws + 0.05, half - 0.02, belt + 0.02), P(ws + 0.05, half + 0.2, belt + 0.06), P(ws + 0.2, half + 0.2, belt + 0.14), P(ws + 0.22, half - 0.02, belt + 0.14)]), fill: f("sd"), stroke: "#15181c", sw: 0.4 });

  wheel(fo, half, true);
  wheel(fo + wb, half, true);

  // headlights wrapping round the corner, grille, intake, fog lights
  const hz0 = hf - 0.17, hz1 = hf - 0.04;
  for (const k of [-1, 1]) {
    const yo = k * (yC - 0.02), yi = k * (yC - 0.48);
    // the near light wraps round the corner onto the side
    const pts = k > 0
      ? [P(0.24, half, hz1 - 0.05), P(0.12, half - 0.01, hz1 - 0.02), P(0.03, yo, hz1), P(0.03, yi, hz1 - 0.03), P(0.02, yi, hz0 + 0.02), P(0.02, yo, hz0), P(0.08, half - 0.02, hz0), P(0.2, half, hz0 + 0.02)]
      : [P(0.03, yo, hz1), P(0.03, yi, hz1 - 0.03), P(0.02, yi, hz0 + 0.02), P(0.02, yo, hz0)];
    s.push({ t: "path", d: poly(pts), fill: "#161b22", stroke: "#9aa6b3", sw: 0.35 });
    s.push({ t: "path", d: line([P(0.03, yo, hz1 - 0.025), P(0.03, yi, hz1 - 0.05)]), fill: "none", stroke: "#f3f8ff", sw: 0.9 });
    for (const t of [0.3, 0.62]) {
      const c = P(0.025, yo + (yi - yo) * t, hz0 + 0.06);
      s.push({ t: "ellipse", cx: c[0], cy: c[1], rx: n(0.055 * cp * scale), ry: n(0.045 * scale), fill: "#dfe7f0" });
    }
  }
  const gW = W * (b.bed ? 0.34 : 0.27), gz0 = hf - (b.bed ? 0.42 : 0.3), gz1 = hf - 0.06;
  s.push({ t: "path", d: poly([P(0.02, -gW, gz1), P(0.02, gW, gz1), P(0.02, gW - 0.05, gz0), P(0.02, -gW + 0.05, gz0)]), fill: "#111418", stroke: "#c3cad2", sw: 0.45 });
  for (let i = 1; i < (b.bed ? 4 : 3); i++) {
    const z = gz0 + ((gz1 - gz0) * i) / (b.bed ? 4 : 3);
    s.push({ t: "path", d: line([P(0.02, -gW + 0.06, z), P(0.02, gW - 0.06, z)]), fill: "none", stroke: "#343a42", sw: 0.4 });
  }
  // the front plane as an SVG matrix, for the emblem and the model's name
  const o = P(0, 0, 0), ey = P(0, 1, 0), ez = P(0, 0, 1);
  const m = (cx: number, cz: number) => {
    const c = P(0.01, cx, cz);
    return [n((ey[0] - o[0]) / scale), n((ey[1] - o[1]) / scale), n((o[0] - ez[0]) / scale), n((o[1] - ez[1]) / scale), c[0], c[1]];
  };
  const gc = (gz0 + gz1) / 2;
  if (logo) {
    s.push({ t: "ellipse", cx: P(0.01, 0, gc)[0], cy: P(0.01, 0, gc)[1], rx: n(0.13 * cp * scale), ry: n(0.09 * scale), fill: "#e9edf1" });
    s.push({ t: "image", x: -0.11 * scale, y: -0.075 * scale, w: n(0.22 * scale), h: n(0.15 * scale), href: logo, m: m(0, gc) });
  }
  const iz0 = clr + 0.1, iz1 = clr + 0.26, iW = W * 0.33;
  s.push({ t: "path", d: poly([P(0.02, -iW, iz1), P(0.02, iW, iz1), P(0.02, iW - 0.06, iz0), P(0.02, -iW + 0.06, iz0)]), fill: "#15181c" });
  if (model) {
    const name = model.toUpperCase();
    s.push({ t: "text", x: 0, y: 0.045 * scale, text: name, size: n((name.length > 10 ? 0.09 : 0.115) * scale), fill: "#eef2f6", weight: 700, spacing: 0.3, m: m(0, (iz0 + iz1) / 2) });
  }
  for (const k of [-1, 1]) {
    const c = P(0.03, k * (yC - 0.18), clr + 0.2);
    s.push({ t: "ellipse", cx: c[0], cy: c[1], rx: n(0.06 * cp * scale), ry: n(0.035 * scale), fill: "#dbe2ea" });
  }
  return { grads, shapes: s };
}
