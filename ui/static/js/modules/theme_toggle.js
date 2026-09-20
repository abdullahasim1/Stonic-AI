/* theme_toggle.js — Dark/Light theme toggle + Voice Activity Detection indicator */

(function() {
  const STORAGE_KEY = "jarvis_theme";
  const root = document.documentElement;

  // Theme Toggle
  function getTheme() {
    return localStorage.getItem(STORAGE_KEY) || "dark";
  }

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    localStorage.setItem(STORAGE_KEY, theme);
    const btn = document.getElementById("theme-toggle-btn");
    if (btn) {
      const icon = btn.querySelector("i");
      if (icon) icon.className = theme === "dark" ? "fas fa-adjust" : "fas fa-moon";
    }
  }

  function toggleTheme() {
    applyTheme(getTheme() === "dark" ? "light" : "dark");
  }

  // Init theme on load
  applyTheme(getTheme());

  // Bind toggle button
  document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("theme-toggle-btn");
    if (btn) btn.addEventListener("click", toggleTheme);
  });

  // Light theme CSS variables (injected)
  const lightCSS = document.createElement("style");
  lightCSS.id = "theme-light";
  lightCSS.textContent = `
    [data-theme="light"] {
      --bg-primary: #f0f2f5;
      --bg-card: rgba(0,0,0,0.03);
      --bg-card-hover: rgba(0,0,0,0.06);
      --accent: #0066cc;
      --accent-glow: rgba(0,102,204,0.2);
      --text-primary: #1a1a2e;
      --text-secondary: #555;
      --border: rgba(0,0,0,0.1);
    }
    [data-theme="light"] body {
      background: #f0f2f5;
      color: #1a1a2e;
    }
    [data-theme="light"] .chat-messages,
    [data-theme="light"] .console-output {
      background: rgba(255,255,255,0.8);
      color: #1a1a2e;
    }
  `;
  document.head.appendChild(lightCSS);

  // ── Voice Activity Detection (VAD) Indicator ──
  let vadIndicator = null;

  function createVADIndicator() {
    if (vadIndicator) return;
    vadIndicator = document.createElement("div");
    vadIndicator.id = "vad-indicator";
    vadIndicator.style.cssText = `
      position: fixed; bottom: 80px; left: 16px; z-index: 9997;
      display: none; align-items: center; gap: 6px;
      background: rgba(0,0,0,0.7); backdrop-filter: blur(8px);
      padding: 6px 12px; border-radius: 20px; font-size: 11px;
      color: #2ed573; border: 1px solid rgba(46,213,115,0.3);
    `;
    vadIndicator.innerHTML = `
      <span style="width:8px;height:8px;border-radius:50%;background:#2ed573;animation:pulse 1s infinite"></span>
      <span>VAD Active</span>
    `;
    document.body.appendChild(vadIndicator);

    // Add pulse animation
    if (!document.getElementById("vad-pulse-style")) {
      const s = document.createElement("style");
      s.id = "vad-pulse-style";
      s.textContent = `@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.3}}`;
      document.head.appendChild(s);
    }
  }

  // Expose VAD control globally
  window JarvisVAD = {
    show() { createVADIndicator(); vadIndicator.style.display = "flex"; },
    hide() { if (vadIndicator) vadIndicator.style.display = "none"; },
    active(state) {
      createVADIndicator();
      vadIndicator.style.display = state ? "flex" : "none";
    }
  };
})();
