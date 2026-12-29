/** VINs the user chose to keep, in this browser only (with the day they were saved). */
export const SAVED_VINS = "autowise.vins";
export type SavedVin = { vin: string; title: string; at?: string };
export const readVins = (): SavedVin[] => {
  try { const v = JSON.parse(localStorage.getItem(SAVED_VINS) || "[]"); return Array.isArray(v) ? v : []; } catch { return []; }
};
export const writeVins = (list: SavedVin[]) => { try { localStorage.setItem(SAVED_VINS, JSON.stringify(list)); } catch { /* storage off */ } };
export const vinDate = (at?: string) => (at ? new Date(at).toLocaleDateString("uk-UA", { day: "numeric", month: "long", year: "numeric" }) : "");
/** copies to the clipboard; false when the browser does not allow it */
export async function copyText(t: string) {
  try { await navigator.clipboard.writeText(t); return true; } catch { return false; }
}
