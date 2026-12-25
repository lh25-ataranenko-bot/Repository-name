import type { Theme } from "./theme";

/** The site's glass pill (globals.css, "liquid glass"): a frosted gradient fill, a rim that catches the light on top,
 *  an inner highlight, a hairline ring and a soft shadow. `on` is the open/chosen one (a brighter fill). */
export function glassStyle(t: Theme, on = false) {
  return {
    backgroundColor: on ? t.glassOn : t.glass, backgroundImage: on ? t.gFillOn : t.gFill,
    borderColor: t.glassRim, borderTopColor: t.glassTop, borderWidth: 1.5, borderRadius: 999,
    boxShadow: t.gShadow,
  } as const;
}
/** Pressed glass, as the site's .pressing: brighter fill, a glow around and a shine from above (the bubble also swells). */
export function glassPressed(t: Theme) {
  return {
    backgroundColor: t.glassOn, backgroundImage: `radial-gradient(120% 90% at 50% 0%, ${t.gShine}, transparent 60%), ${t.gFillOn}`,
    borderTopColor: t.glassTop, boxShadow: t.gShadowOn,
  } as const;
}
/** The main action: a blue glass capsule; pressed, it lights up blue. */
export const PRIMARY = {
  backgroundColor: "#2C62EE", backgroundImage: "linear-gradient(180deg, rgba(70,120,255,0.95), rgba(30,85,235,0.92))",
  borderColor: "rgba(255,255,255,0.45)", borderWidth: 1.5, borderRadius: 999,
  boxShadow: "inset 0 1px 1px rgba(255,255,255,0.6), 0 8px 22px rgba(30,80,220,0.28)",
} as const;
export const PRIMARY_PRESSED = { boxShadow: "inset 0 1px 2px rgba(255,255,255,0.8), 0 0 22px rgba(70,120,255,0.45), 0 14px 30px rgba(30,80,220,0.35)" } as const;
/** windows (hold window, lists, hints): the site's card shadow */
export const POP_SHADOW = "0 24px 48px -16px rgba(0,0,0,0.32), 0 4px 12px rgba(0,0,0,0.08)";

