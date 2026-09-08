// =========================================================
// PHONE CONTROL PANEL MODULE (phone_control.js)
// =========================================================

import { state, showToast, escapeAndFormatHtml } from "./state.js";

let phoneConnected = false;
let phoneMode = null;
let phoneStatusPoll = null;
let notifPoll = null;
let mirrorActive = false;

export function initPhoneControl() {
  setupConnectionPanel();
  setupControlButtons();
  setupMirrorControls();
  loadConnectionMethods();
}

// ==========================================
// CONNECTION PANEL
// ==========================================

function setupConnectionPanel() {
  document.getElementById("phone-connect-btn")?.addEventListener("click", connectPhone);
  document.getElementById("phone-disconnect-btn")?.addEventListener("click", disconnectPhone);
  document.getElementById("phone-mode-select")?.addEventListener("change", onModeChange);
}

async function connectPhone() {
  const modeSelect = document.getElementById("phone-mode-select");
  const ipInput = document.getElementById("phone-ip-input");
  const mode = modeSelect?.value || "auto";
  const ip = ipInput?.value?.trim();

  const payload = { mode };
  if (ip) payload.ip = ip;

  updateConnectionUI("connecting");

  try {
    const res = await fetch("/api/phone/connect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    if (data.success) {
      phoneConnected = true;
      phoneMode = data.mode;
      updateConnectionUI("connected");
      showToast(`Phone connected via ${data.mode.toUpperCase()}`, "success");
      startStatusPoll();
      startNotifPoll();
      loadPhoneStatus();
    } else {
      updateConnectionUI("disconnected");
      showToast(data.output || "Connection failed", "error");
    }
  } catch (e) {
    updateConnectionUI("disconnected");
    showToast("Connection error", "error");
  }
}

async function disconnectPhone() {
  try {
    await fetch("/api/phone/disconnect", { method: "POST" });
    phoneConnected = false;
    phoneMode = null;
    updateConnectionUI("disconnected");
    stopStatusPoll();
    stopNotifPoll();
    showToast("Phone disconnected", "info");
  } catch (e) {
    showToast("Disconnect failed", "error");
  }
}

function onModeChange() {
  const mode = document.getElementById("phone-mode-select")?.value;
  const ipGroup = document.getElementById("phone-ip-group");
  if (ipGroup) {
    ipGroup.style.display = mode === "wifi" || mode === "tailscale" ? "flex" : "none";
  }
}

function updateConnectionUI(status) {
  const indicator = document.getElementById("phone-conn-indicator");
  const connBtn = document.getElementById("phone-connect-btn");
  const discBtn = document.getElementById("phone-disconnect-btn");
  const statusText = document.getElementById("phone-conn-status");

  if (!indicator) return;

  const colors = { connecting: "#f59e0b", connected: "#10b981", disconnected: "#6b7280" };
  const labels = { connecting: "CONNECTING...", connected: "CONNECTED", disconnected: "OFFLINE" };

  indicator.style.background = colors[status] || colors.disconnected;
  if (statusText) statusText.textContent = labels[status] || labels.disconnected;
  if (connBtn) connBtn.style.display = status === "disconnected" ? "flex" : "none";
  if (discBtn) discBtn.style.display = status === "connected" ? "flex" : "none";
}

async function loadConnectionMethods() {
  try {
    const res = await fetch("/api/phone/methods");
    const data = await res.json();
    const select = document.getElementById("phone-mode-select");
    if (select && data.methods) {
      select.innerHTML = data.methods.map(m =>
        `<option value="${m.mode}">${m.name} ${m.available ? "" : "(unavailable)"}</option>`
      ).join("");
    }
  } catch (e) {
    // silently fail
  }
}

// ==========================================
// PHONE STATUS
// ==========================================

function startStatusPoll() {
  stopStatusPoll();
  phoneStatusPoll = setInterval(loadPhoneStatus, 5000);
}

function stopStatusPoll() {
  if (phoneStatusPoll) clearInterval(phoneStatusPoll);
  phoneStatusPoll = null;
}

async function loadPhoneStatus() {
  if (!phoneConnected) return;

  try {
    const res = await fetch("/api/phone/status");
    const data = await res.json();

    if (!data.connected) {
      phoneConnected = false;
      updateConnectionUI("disconnected");
      return;
    }

    updateStatusDisplay(data);
  } catch (e) {
    // silently fail
  }
}

function updateStatusDisplay(status) {
  // Battery
  const batteryEl = document.getElementById("phone-battery");
  if (batteryEl && status.battery) {
    const level = status.battery.level;
    const charging = status.battery.charging;
    batteryEl.innerHTML = `
      <span class="phone-stat-icon"><i class="fas fa-battery-${level > 75 ? "full" : level > 40 ? "half" : "quarter"} ${charging ? "text-green" : level < 20 ? "text-red" : "text-yellow"}"></i></span>
      <span class="phone-stat-val">${level}%</span>
      <span class="phone-stat-label">${charging ? "⚡" : ""}</span>
    `;
  }

  // WiFi
  const wifiEl = document.getElementById("phone-wifi");
  if (wifiEl && status.wifi) {
    wifiEl.innerHTML = `
      <span class="phone-stat-icon"><i class="fas fa-wifi text-cyan"></i></span>
      <span class="phone-stat-val">${status.wifi.signal_percent || 0}%</span>
      <span class="phone-stat-label">${status.wifi.ssid || "?"}</span>
    `;
  }

  // Storage
  const storageEl = document.getElementById("phone-storage");
  if (storageEl && status.storage) {
    storageEl.innerHTML = `
      <span class="phone-stat-icon"><i class="fas fa-database text-purple"></i></span>
      <span class="phone-stat-val">${status.storage.used_gb || 0}G</span>
      <span class="phone-stat-label">${status.storage.percent_used || 0}% used</span>
    `;
  }

  // Signal
  const signalEl = document.getElementById("phone-signal");
  if (signalEl && status.signal) {
    signalEl.innerHTML = `
      <span class="phone-stat-icon"><i class="fas fa-signal text-emerald"></i></span>
      <span class="phone-stat-val">${status.signal.bars || "?"}</span>
      <span class="phone-stat-label">Cellular</span>
    `;
  }

  // Model
  const modelEl = document.getElementById("phone-model");
  if (modelEl && status.model) {
    modelEl.textContent = status.model;
  }

  // Screen state
  const screenEl = document.getElementById("phone-screen-state");
  if (screenEl && status.screen) {
    screenEl.textContent = status.screen.state;
    screenEl.className = `phone-screen-badge ${status.screen.on ? "on" : "off"}`;
  }
}

// ==========================================
// REMOTE CONTROLS
// ==========================================

function setupControlButtons() {
  // Navigation buttons
  document.getElementById("phone-btn-back")?.addEventListener("click", () => sendKey("back"));
  document.getElementById("phone-btn-home")?.addEventListener("click", () => sendKey("home"));
  document.getElementById("phone-btn-tasks")?.addEventListener("click", () => sendKey("menu"));

  // Quick action buttons
  document.getElementById("phone-btn-screenshot")?.addEventListener("click", takeScreenshot);
  document.getElementById("phone-btn-wakeup")?.addEventListener("click", () => sendKey("power"));
  document.getElementById("phone-btn-volume-up")?.addEventListener("click", () => sendKey("volume_up"));
  document.getElementById("phone-btn-volume-down")?.addEventListener("click", () => sendKey("volume_down"));

  // Shell command
  document.getElementById("phone-shell-btn")?.addEventListener("click", runShellCommand);
  document.getElementById("phone-shell-input")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") runShellCommand();
  });
}

async function sendKey(key) {
  if (!phoneConnected) return showToast("Phone not connected", "error");
  try {
    await fetch("/api/phone/key", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ key }),
    });
  } catch (e) {
    showToast("Key send failed", "error");
  }
}

async function takeScreenshot() {
  if (!phoneConnected) return showToast("Phone not connected", "error");
  try {
    const res = await fetch("/api/phone/screenshot", { method: "POST" });
    const data = await res.json();
    if (data.success && data.frame) {
      // Display screenshot in mirror viewport
      const canvas = document.getElementById("phone-mirror-canvas");
      if (canvas) {
        const img = new Image();
        img.onload = () => {
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        };
        img.src = data.frame;
      }
      showToast("Screenshot captured", "success");
    }
  } catch (e) {
    showToast("Screenshot failed", "error");
  }
}

async function runShellCommand() {
  if (!phoneConnected) return showToast("Phone not connected", "error");
  const input = document.getElementById("phone-shell-input");
  const output = document.getElementById("phone-shell-output");
  const cmd = input?.value?.trim();
  if (!cmd) return;

  if (output) output.textContent = "Running...";

  try {
    const res = await fetch("/api/phone/shell", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command: cmd }),
    });
    const data = await res.json();
    if (output) output.textContent = data.output || "(no output)";
  } catch (e) {
    if (output) output.textContent = "Command failed";
  }
}

// ==========================================
// SCREEN MIRROR
// ==========================================

function setupMirrorControls() {
  document.getElementById("mirror-start-btn")?.addEventListener("click", startMirror);
  document.getElementById("mirror-stop-btn")?.addEventListener("click", stopMirror);
  document.getElementById("mirror-quality-select")?.addEventListener("change", restartMirror);
}

async function startMirror() {
  if (!phoneConnected) return showToast("Phone not connected", "error");
  const quality = document.getElementById("mirror-quality-select")?.value || "medium";

  try {
    const res = await fetch("/api/phone/mirror/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quality }),
    });
    const data = await res.json();
    if (data.success) {
      mirrorActive = true;
      document.getElementById("mirror-start-btn")?.classList.add("hidden");
      document.getElementById("mirror-stop-btn")?.classList.remove("hidden");
      showToast("Screen mirror started", "success");
    } else {
      showToast(data.output || "Mirror failed", "error");
    }
  } catch (e) {
    showToast("Mirror start failed", "error");
  }
}

async function stopMirror() {
  try {
    await fetch("/api/phone/mirror/stop", { method: "POST" });
    mirrorActive = false;
    document.getElementById("mirror-start-btn")?.classList.remove("hidden");
    document.getElementById("mirror-stop-btn")?.classList.add("hidden");
    showToast("Screen mirror stopped", "info");
  } catch (e) {
    showToast("Mirror stop failed", "error");
  }
}

async function restartMirror() {
  if (mirrorActive) {
    await stopMirror();
    await startMirror();
  }
}

// ==========================================
// NOTIFICATIONS
// ==========================================

function startNotifPoll() {
  stopNotifPoll();
  notifPoll = setInterval(loadNotifications, 3000);
}

function stopNotifPoll() {
  if (notifPoll) clearInterval(notifPoll);
  notifPoll = null;
}

async function loadNotifications() {
  if (!phoneConnected) return;

  try {
    const res = await fetch("/api/phone/notifications?limit=10");
    const data = await res.json();
    if (data.success && data.notifications) {
      updateNotifDisplay(data.notifications);
    }
  } catch (e) {
    // silently fail
  }
}

function updateNotifDisplay(notifs) {
  const container = document.getElementById("phone-notif-list");
  if (!container) return;

  if (notifs.length === 0) {
    container.innerHTML = '<div class="phone-notif-empty">No new notifications</div>';
    return;
  }

  container.innerHTML = notifs.map(n => {
    const parts = n.split(":");
    const app = parts[0] || "Unknown";
    const content = parts.slice(1).join(":").trim();
    return `
      <div class="phone-notif-item">
        <span class="phone-notif-app">${escapeAndFormatHtml(app)}</span>
        <span class="phone-notif-text">${escapeAndFormatHtml(content)}</span>
      </div>
    `;
  }).join("");
}

// ==========================================
// TAP HANDLING ON PHONE CANVAS
// ==========================================

export function setupPhoneTapHandler() {
  const viewport = document.getElementById("phone-mirror-viewport");
  if (!viewport) return;

  viewport.addEventListener("click", async (e) => {
    if (!phoneConnected) return;
    if (e.target.closest(".phone-nav-btn") || e.target.closest(".phone-app-icon")) return;

    const rect = viewport.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width).toFixed(2);
    const y = ((e.clientY - rect.top) / rect.height).toFixed(2);

    try {
      await fetch("/api/phone/tap", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ x: parseFloat(x), y: parseFloat(y) }),
      });
    } catch (e) {
      // silently fail
    }
  });
}

// Export state for external access
export function getPhoneState() {
  return { connected: phoneConnected, mode: phoneMode, mirrorActive };
}
