// Theme choice: "auto" follows the phone or computer setting; the choice is kept in this browser only.
export type Theme = "auto" | "light" | "dark";
export const THEME_KEY = "aw-theme";

// Runs in <head> before the page paints, so a saved dark theme does not flash white first.
export const THEME_BOOT = `try{var t=localStorage.getItem("${THEME_KEY}");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(e){}`;
