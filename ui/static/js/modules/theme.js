// =========================================================
// THEME & ACCESSIBILITY MODULE (theme.js)
// =========================================================

import { state, playSciFiSound } from "./state.js";

const appBody = document.getElementById("app-body");

export function initThemeAndAccessibility() {
  applyTheme(state.activeTheme);

  document.querySelectorAll(".theme-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      const theme = pill.getAttribute("data-theme");
      applyTheme(theme);
    });
  });

  // Font Scaler Controls
  applyFontScale(state.currentFontScale);

  document.getElementById("font-scale-up")?.addEventListener("click", () => {
    state.currentFontScale = Math.min(
      1.3,
      Math.round((state.currentFontScale + 0.1) * 10) / 10,
    );
    applyFontScale(state.currentFontScale);
  });

  document.getElementById("font-scale-down")?.addEventListener("click", () => {
    state.currentFontScale = Math.max(
      0.8,
      Math.round((state.currentFontScale - 0.1) * 10) / 10,
    );
    applyFontScale(state.currentFontScale);
  });

  document.getElementById("font-scale-reset")?.addEventListener("click", () => {
    state.currentFontScale = 1.0;
    applyFontScale(state.currentFontScale);
  });
}

export function applyTheme(theme) {
  state.activeTheme = theme;
  localStorage.setItem("stonic_theme", theme);
  document
    .querySelectorAll(".theme-pill")
    .forEach((p) => p.classList.remove("active"));
  document
    .querySelector(`.theme-pill[data-theme="${theme}"]`)
    ?.classList.add("active");

  if (appBody) {
    appBody.className = `stonic-body theme-${theme}`;
  }
  playSciFiSound("activate");
}

export function applyFontScale(scale) {
  document.documentElement.style.setProperty("--font-scale", scale);
  localStorage.setItem("stonic_font_scale", scale);
}
