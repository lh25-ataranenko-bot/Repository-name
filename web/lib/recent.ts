/** The cars this browser opened lately (newest first), kept on the device only. */
export const RECENT = "autowise.recent";
const MAX = 8;

export function readRecent(): string[] {
  try { const v = JSON.parse(localStorage.getItem(RECENT) || "[]"); return Array.isArray(v) ? v.filter((x) => typeof x === "string") : []; } catch { return []; }
}
export function pushRecent(slug: string) {
  try { localStorage.setItem(RECENT, JSON.stringify([slug, ...readRecent().filter((s) => s !== slug)].slice(0, MAX))); } catch { /* storage off */ }
}
export function clearRecent() {
  try { localStorage.removeItem(RECENT); } catch { /* storage off */ }
}
