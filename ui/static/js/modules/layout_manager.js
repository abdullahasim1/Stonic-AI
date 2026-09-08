// =========================================================
// LAYOUT MANAGER MODULE (layout_manager.js)
// Dynamic Cockpit Modes, Holographic Telemetry & Ambient Halo
// =========================================================

import {
  state,
  playHapticClick,
  showToast,
  escapeAndFormatHtml,
} from "./state.js";

const COCKPIT_STORAGE_KEY = "stonic_cockpit_mode";
const TELEMETRY_VISIBLE_KEY = "stonic_telemetry_visible";

export const COCKPIT_MODES = {
  panoramica: {
    id: "panoramica",
    label: "Panoramica Matrix",
    icon: "fa-border-all",
    class: "cockpit-mode-panoramica",
    desc: "Balanced 3-column panoramic command matrix",
  },
  companion: {
    id: "companion",
    label: "Companion Sanctum",
    icon: "fa-heart",
    class: "cockpit-mode-companion",
    desc: "Stonic living voice core & neural chat centered",
  },
  agents: {
    id: "agents",
    label: "Agent Town War Room",
    icon: "fa-users-gear",
    class: "cockpit-mode-agents",
    desc: "Multi-agent autonomous co-working & terminal maximized",
  },
  tactical: {
    id: "tactical",
    label: "Tactical Sensor Deck",
    icon: "fa-globe",
    class: "cockpit-mode-tactical",
    desc: "3D World Globe, ADB phone & screen vision expanded",
  },
};

let currentMode = "panoramica";

export function initLayoutManager() {
  currentMode = localStorage.getItem(COCKPIT_STORAGE_KEY) || "panoramica";
  if (!COCKPIT_MODES[currentMode]) currentMode = "panoramica";

  // Default to companion focus on small mobile screens for immediate voice/chat access
  const isMobile = window.innerWidth <= 767;
  if (
    isMobile &&
    (!localStorage.getItem(COCKPIT_STORAGE_KEY) || currentMode === "panoramica")
  ) {
    currentMode = "companion";
  }

  // 1. Setup Cockpit Mode Buttons (Header)
  const modeButtons = document.querySelectorAll(".cockpit-mode-btn");
  modeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const modeId = btn.getAttribute("data-mode");
      if (modeId && COCKPIT_MODES[modeId]) {
        applyCockpitMode(modeId, true);
      }
    });
  });

  // 2. Setup Mobile Bottom Navigation Dock
  const mobileNavButtons = document.querySelectorAll(".mobile-nav-btn");
  mobileNavButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const modeId = btn.getAttribute("data-mode");
      const action = btn.getAttribute("data-action");
      if (action === "memory") {
        playHapticClick();
        const m = document.getElementById("modal-memory");
        if (m) {
          m.style.display = "flex";
          if (typeof window.renderMemoryItems === "function") {
            window.renderMemoryItems();
          }
        }
        return;
      }
      if (modeId && COCKPIT_MODES[modeId]) {
        applyCockpitMode(modeId, true);
      }
    });
  });

  // 3. Setup Telemetry Ribbon Collapse/Expand Toggle
  const toggleTelemBtn = document.getElementById("btn-toggle-telemetry");
  const telemRibbon = document.getElementById("holographic-telemetry-ribbon");

  const isTelemVisible =
    localStorage.getItem(TELEMETRY_VISIBLE_KEY) !== "false";
  if (telemRibbon && !isTelemVisible) {
    telemRibbon.classList.add("collapsed");
    toggleTelemBtn?.classList.add("active");
  }

  toggleTelemBtn?.addEventListener("click", () => {
    playHapticClick();
    if (telemRibbon) {
      const isCollapsed = telemRibbon.classList.toggle("collapsed");
      toggleTelemBtn.classList.toggle("active", isCollapsed);
      localStorage.setItem(TELEMETRY_VISIBLE_KEY, (!isCollapsed).toString());
      triggerCanvasResize();
    }
  });

  // 4. Apply Initial Mode
  applyCockpitMode(currentMode, false);

  // 5. Start Live Telemetry Updates
  initLiveTelemetry();

  // 6. Setup Ambient Halo
  initAmbientHalo();

  // 7. Orientation Change Listeners
  window.addEventListener("orientationchange", () => {
    triggerCanvasResize();
  });
}

export function applyCockpitMode(modeId, notify = true) {
  if (!COCKPIT_MODES[modeId]) return;
  currentMode = modeId;
  localStorage.setItem(COCKPIT_STORAGE_KEY, modeId);

  const grid = document.querySelector(".command-grid");
  if (grid) {
    // Remove all previous cockpit classes
    Object.values(COCKPIT_MODES).forEach((m) => grid.classList.remove(m.class));
    grid.classList.add(COCKPIT_MODES[modeId].class);
  }

  // Update header button active states
  document.querySelectorAll(".cockpit-mode-btn").forEach((btn) => {
    const bMode = btn.getAttribute("data-mode");
    if (bMode === modeId) {
      btn.classList.add("active");
    } else {
      btn.classList.remove("active");
    }
  });

  // Update mobile bottom nav button active states
  document.querySelectorAll(".mobile-nav-btn").forEach((btn) => {
    const bMode = btn.getAttribute("data-mode");
    if (bMode === modeId) {
      btn.classList.add("active");
    } else {
      btn.classList.remove("active");
    }
  });

  if (notify) {
    playHapticClick();
    showToast(`Cockpit View: ${COCKPIT_MODES[modeId].label}`, "info");
  }

  // Smoothly trigger Three.js and Canvas viewport re-calculations
  triggerCanvasResize();
}

function triggerCanvasResize() {
  setTimeout(() => {
    window.dispatchEvent(new Event("resize"));
  }, 100);
  setTimeout(() => {
    window.dispatchEvent(new Event("resize"));
  }, 350);
}

// -------------------------------------------------------------
// Live Holographic Radial Telemetry Gauges
// -------------------------------------------------------------
const CIRCUMFERENCE = 251.2; // 2 * pi * r (r = 40 in 100x100 SVG)

export function updateRadialGauge(gaugeId, percent, mainText, subText = null) {
  const card = document.getElementById(gaugeId);
  if (!card) return;

  const circleFill = card.querySelector(".radial-fill");
  const centerText = card.querySelector(".radial-center-text");
  const subTextEl = card.querySelector(".gauge-sub");

  const clamped = Math.max(0, Math.min(100, percent));
  const offset = CIRCUMFERENCE - (clamped / 100) * CIRCUMFERENCE;

  if (circleFill) {
    circleFill.style.strokeDashoffset = offset.toFixed(1);
  }
  if (centerText) {
    centerText.textContent =
      mainText !== undefined ? mainText : `${Math.round(clamped)}%`;
  }
  if (subText && subTextEl) {
    subTextEl.textContent = subText;
  }
}

async function initLiveTelemetry() {
  // Update living brain count from backend
  async function syncBrainCount() {
    try {
      const res = await fetch("/api/memory/overview");
      if (res.ok) {
        const data = await res.json();
        const total =
          data.total_memories !== undefined
            ? data.total_memories
            : (data.facts?.length || 0) +
              (data.habits?.length || 0) +
              (data.episodes?.length || 0);

        const percent = Math.min(100, Math.max(20, total * 6));
        updateRadialGauge(
          "gauge-brain",
          percent,
          `${total}T`,
          `${total} Learned Items`,
        );
      }
    } catch (e) {}
  }

  syncBrainCount();
  setInterval(syncBrainCount, 30000);

  // Poll system health metrics
  async function syncSystemGauges() {
    try {
      const res = await fetch("/api/system/info");
      if (res.ok) {
        const sys = await res.json();
        const cpu = parseFloat(sys.cpu_percent) || 24;
        const ram = parseFloat(sys.ram_percent) || 45;
        const cores = sys.cpu_count || 8;
        const ramGb = sys.ram_used_gb
          ? `${sys.ram_used_gb}/${sys.ram_total_gb} GB`
          : "Active";

        updateRadialGauge(
          "gauge-cpu",
          cpu,
          `${Math.round(cpu)}%`,
          `${cores} Cores Active`,
        );
        updateRadialGauge("gauge-ram", ram, `${Math.round(ram)}%`, ramGb);
      }
    } catch (e) {}
  }

  syncSystemGauges();
  setInterval(syncSystemGauges, 5000);

  // Default Duplex Audio Gauge
  updateRadialGauge("gauge-audio", 92, "Sarah", "24kHz Sweet Female HD");
}

// -------------------------------------------------------------
// Audio-Reactive Emotion Halo
// -------------------------------------------------------------
const EMOTION_COLORS = {
  Calm: "#06b6d4", // Cyan
  Happy: "#10b981", // Emerald
  Empathetic: "#ec4899", // Pink
  Curious: "#38bdf8", // Sky
  Urgent: "#ef4444", // Red
  Playful: "#a855f7", // Purple
};

function initAmbientHalo() {
  const frame = document.getElementById("app-window-frame");
  if (!frame) return;

  // Insert ambient emotion halo overlay element if not exists
  let halo = document.getElementById("cockpit-emotion-halo");
  if (!halo) {
    halo = document.createElement("div");
    halo.id = "cockpit-emotion-halo";
    halo.className = "cockpit-emotion-halo";
    frame.prepend(halo);
  }
}

export function updateEmotionHalo(emotionName) {
  const halo = document.getElementById("cockpit-emotion-halo");
  if (!halo) return;

  const normName = (emotionName || "Calm").trim();
  const color = EMOTION_COLORS[normName] || EMOTION_COLORS.Calm;

  halo.style.setProperty("--halo-color", color);
  halo.classList.remove("pulse-active");
  void halo.offsetWidth; // Trigger reflow for animation restart
  halo.classList.add("pulse-active");
}
