// Two themes, light and dark. The choice is kept in this browser and changes only when the visitor picks the other one.
// On the very first visit the phone or computer setting decides, and that result is saved too,
// so a later change of the system setting does not switch the site by itself.
export type Theme = "light" | "dark";
export const THEME_KEY = "aw-theme";

// Runs in <head> before the page paints, so a saved dark theme does not flash white first.
export const THEME_BOOT = `(function(){var t=null;try{t=localStorage.getItem("${THEME_KEY}")}catch(e){}var s=t==="light"||t==="dark";if(!s)t=window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light";document.documentElement.setAttribute("data-theme",t);if(!s)try{localStorage.setItem("${THEME_KEY}",t)}catch(e){}})()`;
