// ==============================================================================
// STONIC AI — NEXT-GEN HUD FX ENGINE (hud_fx.js)
// ==============================================================================
// Level 3 sci-fi layer:
//   1. Voice waveform visualizer (canvas, TTS/audio-reactive)
//   2. Wake-word orb (always-listening indicator + click controls)
//   3. Action replay timeline (tool executions with screenshot thumbs)
//   4. Risk confirmation card (voice yes/no + click)
//   5. Ripple micro-interactions + staggered entrances
// ==============================================================================

import { state, showToast } from "./state.js";

// ─────────────────────────────────────────────────────────────────────────────
// 1. VOICE WAVEFORM VISUALIZER
// ─────────────────────────────────────────────────────────────────────────────

const WaveformEngine = {
  canvas: null,
  ctx: null,
  raf: null,
  active: false,
  mode: "idle", // idle | speaking | listening
  t: 0,
  bars: 48,
  levels: [],

  init(canvasEl) {
    this.canvas = canvasEl;
    this.ctx = canvasEl.getContext("2d");
    this.levels = new Array(this.bars).fill(0.1);
    this.loop = this._tick.bind(this);
    this.resize();
    window.addEventListener("resize", () => this.resize());
    this.loop();
  },

  resize() {
    if (!this.canvas) return;
    const rect = this.canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    this.canvas.width = rect.width * dpr;
    this.canvas.height = rect.height * dpr;
    this.canvas.style.width = `${rect.width}px`;
    this.canvas.style.height = `${rect.height}px`;
    this.ctx.scale(dpr, dpr);
  },

  start(mode = "speaking") {
    this.mode = mode;
    this.active = true;
    this.canvas?.classList.add("active");
  },

  stop() {
    this.active = false;
    this.mode = "idle";
    // Fade bars out gracefully
    setTimeout(() => this.canvas?.classList.remove("active"), 800);
  },

  _tick() {
    const c = this.ctx;
    const w = this.canvas.width / (window.devicePixelRatio || 1);
    const h = this.canvas.height / (window.devicePixelRatio || 1);
    this.t += 0.045;

    c.clearRect(0, 0, w, h);

    const barW = w / this.bars;
    const cx = w / 2;

    for (let i = 0; i < this.bars; i++) {
      let target;

      if (!this.active) {
        target = 0.04 + 0.02 * Math.sin(this.t * 0.8 + i * 0.3);
      } else if (this.mode === "speaking") {
        // Voice-like: layered sine noise, stronger in the middle
        const centerBoost = 1 - Math.abs(i - this.bars / 2) / (this.bars / 2);
        const wob =
          Math.sin(this.t * 2.1 + i * 0.55) * 0.32 +
          Math.sin(this.t * 3.7 + i * 0.21) * 0.22 +
          Math.sin(this.t * 5.3 + i * 1.3) * 0.16 +
          Math.random() * 0.18;
        target = Math.min(1, (0.28 + wob) * (0.45 + centerBoost * 0.75));
      } else {
        // Listening: gentle scanning ripple
        const scan = Math.sin(this.t * 1.4 - i * 0.18);
        target = 0.1 + Math.max(0, scan) * 0.3;
      }

      // Smooth pursuit
      this.levels[i] += (target - this.levels[i]) * 0.25;

      const amp = this.levels[i];
      const barH = Math.max(2, amp * h * 0.82);
      const x = i * barW;
      const y = (h - barH) / 2;

      // Color: cyan core → pink edge
      const edge = Math.abs(i - this.bars / 2) / (this.bars / 2);
      const grad = c.createLinearGradient(0, y, 0, y + barH);
      if (this.mode === "listening") {
        grad.addColorStop(0, "rgba(0, 240, 255, 0.9)");
        grad.addColorStop(1, "rgba(0, 240, 255, 0.25)");
      } else {
        grad.addColorStop(0, `rgba(0, 240, 255, ${0.95 - edge * 0.5})`);
        grad.addColorStop(0.55, `rgba(120, 80, 255, ${0.7 - edge * 0.3})`);
        grad.addColorStop(1, `rgba(255, 45, 117, ${0.85 - edge * 0.4})`);
      }
      c.fillStyle = grad;

      // Rounded bars
      const r = Math.min(3, barW * 0.35, barH / 2);
      c.beginPath();
      c.roundRect ? c.roundRect(x + barW * 0.22, y, barW * 0.56, barH, r)
                  : c.rect(x + barW * 0.22, y, barW * 0.56, barH);
      c.fill();

      // Mirror glow
      c.globalAlpha = 0.18;
      c.fillRect(x + barW * 0.22, y + barH + 2, barW * 0.56, 2);
      c.globalAlpha = 1;
    }

    // Center line shimmer when idle
    if (!this.active) {
      c.strokeStyle = "rgba(0, 240, 255, 0.12)";
      c.lineWidth = 1;
      c.beginPath();
      c.moveTo(0, h / 2);
      c.lineTo(w, h / 2);
      c.stroke();
      void cx;
    }

    this.raf = requestAnimationFrame(() => this._tick());
  },
};

// ─────────────────────────────────────────────────────────────────────────────
// 2. WAKE-WORD ORB (always-listening voice indicator + controls)
// ─────────────────────────────────────────────────────────────────────────────

const WakeWordOrb = {
  el: null,
  label: null,
  running: false,
  pollTimer: null,
  lastState: null,

  init() {
    // Create orb + label
    this.el = document.createElement("div");
    this.el.className = "wake-word-orb";
    this.el.id = "wake-word-orb";
    this.el.title = "Voice Command Engine";
    this.el.innerHTML = `<i class="fas fa-microphone-slash"></i>`;

    this.label = document.createElement("div");
    this.label.className = "wake-word-label";
    this.label.textContent = "Voice OFF";

    document.body.appendChild(this.el);
    document.body.appendChild(this.label);

    // Click → toggle
    this.el.addEventListener("click", () => this.toggle());

    // Initial status fetch
    this.refreshStatus();
    // Poll every 6s for state changes (recording/awake flashes)
    this.pollTimer = setInterval(() => this.refreshStatus(), 6000);
  },

  async toggle() {
    if (this.running) {
      const res = await fetch("/api/voice-command/stop", { method: "POST" });
      const data = await res.json();
      if (data.success) {
        this.running = false;
        showToast("Voice engine stopped", "info");
      }
    } else {
      const res = await fetch("/api/voice-command/start", { method: "POST" });
      const data = await res.json();
      if (data.success) {
        this.running = true;
        showToast("Say 'Hey Stonic' ya 'Suno' 🎤", "success");
      } else {
        showToast(data.error || "Voice start failed", "error");
      }
    }
    this.refreshStatus();
  },

  async refreshStatus() {
    try {
      const res = await fetch("/api/voice-command/status");
      const s = await res.json();
      this.running = !!s.running;
      this._render(s);
    } catch {
      /* server down — ignore */
    }
  },

  _render(s) {
    const icon = this.el.querySelector("i");
    if (!this.running) {
      this.el.className = "wake-word-orb";
      icon.className = "fas fa-microphone-slash";
      this.label.textContent = "VOICE OFF";
      this.label.classList.remove("show");
      WaveformEngine.stop();
    } else {
      this.el.className = "wake-word-orb listening";
      icon.className = "fas fa-microphone";
      this.label.textContent = "LISTENING — SAY 'HEY STONIC'";
      this.label.classList.add("show");
      WaveformEngine.start("listening");

      // Flash states
      if (s.recording && this.lastState !== "recording") {
        this.el.classList.add("recording");
        this.el.classList.remove("awake");
        this.label.textContent = "RECORDING COMMAND...";
        this.lastState = "recording";
      } else if (s.transcribing && this.lastState !== "transcribing") {
        this.label.textContent = "TRANSCRIBING...";
        this.lastState = "transcribing";
      } else if (s.last_wake_word && !s.recording && this.lastState !== "awake") {
        this.el.classList.add("awake");
        this.el.classList.remove("recording");
        this.label.textContent = "SUN RAHI HOUN — BOL DOST!";
        setTimeout(() => this.el.classList.remove("awake"), 2200);
        this.lastState = "awake";
      }
    }
  },

  destroy() {
    clearInterval(this.pollTimer);
  },
};

// ─────────────────────────────────────────────────────────────────────────────
// 3. ACTION REPLAY TIMELINE (system-control tool executions)
// ─────────────────────────────────────────────────────────────────────────────

const ActionTimeline = {
  container: null,
  max: 12,

  init(containerEl) {
    this.container = containerEl;
  },

  add(toolName, result, args = {}) {
    if (!this.container) return;
    const ok = result?.success === true;
    const pending = result?.success === undefined;

    const item = document.createElement("div");
    item.className = "action-timeline-item";

    const time = new Date().toLocaleTimeString("en-GB", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });

    const summary =
      result?.output || result?.error || result?.message ||
      JSON.stringify(args).slice(0, 60) || "executed";

    item.innerHTML = `
      <div class="action-status-dot ${ok ? "success" : pending ? "pending" : "fail"}"></div>
      <div class="action-meta">
        <div class="action-tool-name">${toolName}</div>
        <div class="action-result" title="${escapeHtml(String(summary))}">${escapeHtml(String(summary).slice(0, 90))}</div>
        <div class="action-time">${time}</div>
      </div>
    `;

    // Newest first
    this.container.prepend(item);
    // Trim old
    while (this.container.children.length > this.max) {
      this.container.lastChild.remove();
    }
  },
};

function escapeHtml(s) {
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}

// ─────────────────────────────────────────────────────────────────────────────
// 4. RISK CONFIRMATION CARD (voice yes/no + click)
// ─────────────────────────────────────────────────────────────────────────────

const ConfirmationCard = {
  el: null,
  active: null,

  init() {
    this.el = document.createElement("div");
    this.el.className = "confirmation-card glass-strong hidden";
    document.body.appendChild(this.el);
  },

  show(confirmation) {
    // confirmation: {id, tool, args, question}
    this.active = confirmation;
    this.el.classList.remove("hidden");
    this.el.innerHTML = `
      <div class="confirm-question">${escapeHtml(confirmation.question || "Kya main ye karun?")}</div>
      <div class="confirm-voice-hint"><i class="fas fa-microphone"></i> Bolo bhi: "haan kar do" ya "nahi"</div>
      <div class="confirm-btn-row">
        <button class="confirm-btn yes" id="confirm-yes"><i class="fas fa-check"></i> HAAN</button>
        <button class="confirm-btn no" id="confirm-no"><i class="fas fa-times"></i> NAHI</button>
      </div>
    `;

    document.getElementById("confirm-yes")?.addEventListener("click", () => this.resolve("haan kar do"));
    document.getElementById("confirm-no")?.addEventListener("click", () => this.resolve("nahi mat karo"));

    // Wake the orb — user will answer by voice
    WakeWordOrb.el?.classList.add("awake");
    setTimeout(() => WakeWordOrb.el?.classList.remove("awake"), 2000);
  },

  async resolve(spokenText) {
    if (!this.active) return;
    const pending = this.active;
    this.hide();
    try {
      // Send the yes/no as a normal command — agent resolves pending confirmation
      const res = await fetch("/api/system-command", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: spokenText }),
      });
      const data = await res.json();
      if (data?.reply) showToast(data.reply, data.success === false ? "error" : "success");
    } catch {
      showToast("Confirmation send failed", "error");
    }
    void pending;
  },

  hide() {
    this.active = null;
    this.el?.classList.add("hidden");
  },
};

// ─────────────────────────────────────────────────────────────────────────────
// 5. RIPPLE MICRO-INTERACTIONS
// ─────────────────────────────────────────────────────────────────────────────

function initRipples() {
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(
      ".phone-ctrl-btn, .camera-ctrl-btn, .mode-btn, .cockpit-mode-btn, .action-chip, button"
    );
    if (!btn || btn.classList.contains("ripple-host") === false) {
      btn?.classList.add("ripple-host");
    }
    if (!btn) return;
    const rect = btn.getBoundingClientRect();
    const span = document.createElement("span");
    const size = Math.max(rect.width, rect.height);
    span.className = "ripple";
    span.style.width = span.style.height = `${size}px`;
    span.style.left = `${e.clientX - rect.left - size / 2}px`;
    span.style.top = `${e.clientY - rect.top - size / 2}px`;
    btn.appendChild(span);
    setTimeout(() => span.remove(), 650);
  });
}

// ─────────────────────────────────────────────────────────────────────────────
// 6. PUBLIC API + BOOT
// ─────────────────────────────────────────────────────────────────────────────

export function initHudFx() {
  // Waveform — place INSIDE the Stonic terminal card, right above the input bar
  const waveHost =
    document.getElementById("stonic-wave-host") ||
    (() => {
      const host = document.createElement("div");
      host.className = "wave-container";
      host.id = "stonic-wave-host";
      host.style.cssText = "height:64px;margin:8px 0;border-radius:14px;";
      const canvas = document.createElement("canvas");
      canvas.id = "stonic-voice-wave";
      host.appendChild(canvas);

      // Best spot: directly above the command input bar (always visible context)
      const inputBar = document.querySelector(".command-input-bar.voice-input-bar");
      if (inputBar && inputBar.parentElement) {
        inputBar.parentElement.insertBefore(host, inputBar);
      } else {
        // Fallback: inside the terminal card, at the end (before input area)
        const terminal =
          document.querySelector(".hud-card.terminal-card") ||
          document.querySelector("#view-stonic-console")?.parentElement;
        if (terminal) {
          terminal.appendChild(host);
        } else {
          // Last resort: hidden — never overlay the body
          host.style.display = "none";
          document.body.appendChild(host);
        }
      }
      return host;
    })();

  const canvas = waveHost.querySelector("canvas");
  WaveformEngine.init(canvas);

  // Wake word orb
  WakeWordOrb.init();

  // Confirmation card
  ConfirmationCard.init();

  // Action timeline — inject inside the terminal card (above console views)
  let timelineEl = document.getElementById("action-timeline");
  if (!timelineEl) {
    const wrap = document.createElement("div");
    wrap.id = "action-timeline-wrap";
    wrap.style.cssText = "padding:8px 10px;";
    wrap.innerHTML = `
      <div style="font-family:'Chakra Petch',sans-serif;font-size:12px;letter-spacing:.1em;color:var(--neon-cyan,#00f0ff);margin-bottom:8px;text-transform:uppercase;">
        <i class="fas fa-bolt"></i> Action Replay
      </div>
      <div class="action-timeline" id="action-timeline"></div>
    `;

    // Insert inside the Stonic terminal card, before the console view container
    const consoleView = document.querySelector(
      "#view-stonic-console, .console-view-container.active-view"
    );
    const terminalCard = document.querySelector(".hud-card.terminal-card");
    if (consoleView && consoleView.parentElement) {
      consoleView.parentElement.insertBefore(wrap, consoleView);
    } else if (terminalCard) {
      terminalCard.insertBefore(wrap, terminalCard.firstChild);
    } else {
      // No safe host found — don't render (avoid overlaying the app)
      wrap.style.display = "none";
      document.body.appendChild(wrap);
    }
    timelineEl = document.getElementById("action-timeline");
  }
  ActionTimeline.init(timelineEl);

  // Ripples
  initRipples();

  console.log("[HUD FX] Next-gen sci-fi layer initialized");
}

// Exports for websocket.js wiring
export { WaveformEngine, WakeWordOrb, ActionTimeline, ConfirmationCard };

// WebSocket event hooks — called from websocket.js
export function handleHudWsEvent(msg) {
  // Avatar mirrors Stonic's state
  try {
    if (msg.type === "assistant_speaking" || msg.type === "audio_chunk") {
      import("./avatar.js").then(m => m.avatarSpeaking(true));
    } else if (msg.type === "assistant_silent") {
      import("./avatar.js").then(m => m.avatarSpeaking(false));
    } else if (msg.emotion) {
      import("./avatar.js").then(m => m.avatarSetEmotion(msg.emotion));
    }
  } catch {}

  switch (msg.type) {
    case "tool_progress":
      ActionTimeline.add(msg.tool, msg.result || {});
      break;
    case "confirmation_request":
      ConfirmationCard.show(msg.confirmation || {});
      break;
    case "voice_command_result":
      showToast(`🎤 "${msg.transcript}" → ${msg.reply?.slice(0, 80) || ""}`, "info");
      WaveformEngine.start("speaking");
      setTimeout(() => WaveformEngine.stop(), 4000);
      break;
    case "voice_partial_transcript":
      // Live streaming caption — show near the orb
      WakeWordOrb.showTranscript?.(msg.text);
      WaveformEngine.start("listening");
      break;
    case "voice_wake_word":
      WaveformEngine.start("listening");
      break;
    case "voice_barge_in":
      // Stonic was speaking and user interrupted — stop all audio
      document.querySelectorAll("audio").forEach(a => { try { a.pause(); } catch {} });
      WaveformEngine.stop();
      showToast("🎤 Interrupted — boliye!", "info");
      break;
    case "assistant_speaking":
      WaveformEngine.start("speaking");
      break;
    case "assistant_silent":
      WaveformEngine.stop();
      break;
    default:
      break;
  }
}
