/* Choose the theme before the stylesheet paints, avoiding a flash of the wrong palette. */
(() => {
  try {
    const stored = localStorage.getItem("ctdp-theme");
    const theme = stored === "light" || stored === "dark"
      ? stored
      : matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
  } catch {
    /* Storage can be disabled; keep the dark theme declared in the markup. */
  }
})();
