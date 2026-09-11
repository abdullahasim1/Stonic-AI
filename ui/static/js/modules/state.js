// =========================================================
// STATE & UTILITIES MODULE (state.js)
// =========================================================

export const clientId = `stonic_${Math.random().toString(36).substr(2, 9)}`;

export const state = {
  currentAgentState: "STANDBY",
  isListening: false,
  wakeWordActive: false,
  wakeWordTimeout: null,
  isCameraActive: false,
  isScreenSharing: false,
  screenStream: null,
  globeMode: "3D",
  mediaViewMode: "radar",
  circuitsData: {},
  activeTheme: localStorage.getItem("stonic_theme") || "professional",
  currentFontScale:
    parseFloat(localStorage.getItem("stonic_font_scale")) || 1.0,
  currentEmotion: {
    emotion: "Calm",
    color: "#6366f1",
    rate: 1.0,
    pitch: 0.95,
  },
  currentStreamingMsgEl: null,
  currentStreamingContentEl: null,
  activeNeuralAudio: null,
  sfxEnabled: localStorage.getItem("jarvis_sfx_enabled") !== "false",
  activeConsoleTab: "voice",
  selectedAgent: "ALICE",
  // Streaming TTS: pending audio state
  _pendingAudioSync: null,
  _pendingAudioTarget: null,
  _pendingAudioText: null,
  _pendingAudioCallbacks: null,
  _pendingAudioEmotion: null,
  _pendingAudioSpeechText: null,
  _pendingAudioTimer: null,
};

// --- Web Audio API (Futuristic Sci-Fi Sound FX) ---
let audioCtx = null;

export function getAudioContext() {
  if (
    !audioCtx &&
    typeof window !== "undefined" &&
    (window.AudioContext || window.webkitAudioContext)
  ) {
    try {
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const unlockAudio = () => {
        if (audioCtx && audioCtx.state === "suspended") {
          audioCtx.resume().catch(() => {});
        }
        window.removeEventListener("click", unlockAudio);
        window.removeEventListener("keydown", unlockAudio);
        window.removeEventListener("touchstart", unlockAudio);
      };
      window.addEventListener("click", unlockAudio, { passive: true });
      window.addEventListener("keydown", unlockAudio, { passive: true });
      window.addEventListener("touchstart", unlockAudio, { passive: true });
    } catch (e) {}
  }
  return audioCtx;
}

export function toggleSFX() {
  state.sfxEnabled = !state.sfxEnabled;
  localStorage.setItem(
    "jarvis_sfx_enabled",
    state.sfxEnabled ? "true" : "false",
  );
  return state.sfxEnabled;
}

export function playSciFiSound(type = "activate") {
  if (!state.sfxEnabled) return;
  try {
    const ctx = getAudioContext();
    if (!ctx) return;
    if (ctx.state === "suspended") {
      ctx.resume().catch(() => {});
      return;
    }
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain);
    gain.connect(ctx.destination);

    const now = ctx.currentTime;
    if (type === "activate") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(520, now);
      osc.frequency.exponentialRampToValueAtTime(980, now + 0.15);
      gain.gain.setValueAtTime(0.06, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      osc.start(now);
      osc.stop(now + 0.22);
    } else if (type === "response") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(440, now);
      osc.frequency.exponentialRampToValueAtTime(660, now + 0.12);
      gain.gain.setValueAtTime(0.05, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.18);
      osc.start(now);
      osc.stop(now + 0.18);
    } else if (type === "complete") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(660, now);
      osc.frequency.exponentialRampToValueAtTime(1100, now + 0.25);
      gain.gain.setValueAtTime(0.07, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
      osc.start(now);
      osc.stop(now + 0.3);
    } else if (type === "error") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(180, now);
      osc.frequency.exponentialRampToValueAtTime(90, now + 0.25);
      gain.gain.setValueAtTime(0.08, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
      osc.start(now);
      osc.stop(now + 0.3);
    } else if (type === "keystroke") {
      // Bob's mechanical keyboard click
      osc.type = "triangle";
      osc.frequency.setValueAtTime(1600, now);
      osc.frequency.exponentialRampToValueAtTime(320, now + 0.035);
      gain.gain.setValueAtTime(0.025, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.04);
      osc.start(now);
      osc.stop(now + 0.04);
    } else if (type === "espresso") {
      // Carol's espresso machine steam hiss
      osc.type = "sine";
      osc.frequency.setValueAtTime(950, now);
      osc.frequency.linearRampToValueAtTime(1400, now + 0.25);
      osc.frequency.linearRampToValueAtTime(750, now + 0.5);
      gain.gain.setValueAtTime(0.03, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.5);
      osc.start(now);
      osc.stop(now + 0.5);
    } else if (type === "chime") {
      // Alice's executive briefing chime
      osc.type = "sine";
      osc.frequency.setValueAtTime(587.33, now); // D5
      osc.frequency.exponentialRampToValueAtTime(880, now + 0.15); // A5
      gain.gain.setValueAtTime(0.07, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.4);
      osc.start(now);
      osc.stop(now + 0.4);
    } else if (type === "sentry_alert") {
      // Dave's tactical threat alarm
      osc.type = "square";
      osc.frequency.setValueAtTime(740, now);
      osc.frequency.setValueAtTime(920, now + 0.1);
      gain.gain.setValueAtTime(0.05, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.28);
      osc.start(now);
      osc.stop(now + 0.28);
    } else if (type === "warp_sprint") {
      // Task sprint energetic sweep
      osc.type = "sine";
      osc.frequency.setValueAtTime(280, now);
      osc.frequency.exponentialRampToValueAtTime(1350, now + 0.18);
      gain.gain.setValueAtTime(0.055, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      osc.start(now);
      osc.stop(now + 0.22);
    }
  } catch (e) {
    // Audio policy
  }
}

export function playHapticClick() {
  playSciFiSound("keystroke");
}

export function showToast(message, type = "info") {
  if (typeof window !== "undefined" && typeof window.showToast === "function") {
    window.showToast(message, type);
  } else {
    console.log(`[Toast ${type}]`, message);
  }
}

// --- HTML Escaping & Formatting ---
export function extractCleanMessage(raw) {
  if (!raw || typeof raw !== "string") return raw || "";
  let text = raw.trim();
  if (text.startsWith("```")) {
    text = text
      .replace(/^```(?:json)?\s*/i, "")
      .replace(/\s*```$/, "")
      .trim();
  }
  if (text.startsWith("{") && text.endsWith("}")) {
    try {
      const parsed = JSON.parse(text);
      if (parsed && typeof parsed === "object" && parsed.reply) {
        return String(parsed.reply).trim();
      }
    } catch (e) {
      const match = text.match(/"reply"\s*:\s*"((?:[^"\\]|\\.)*)"/s);
      if (match) {
        try {
          return JSON.parse(`"${match[1]}"`).trim();
        } catch (_) {
          return match[1].replace(/\\"/g, '"').replace(/\\n/g, "\n").trim();
        }
      }
    }
  }
  return text;
}

export function escapeHtml(str) {
  if (typeof str !== "string") return str;
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

export function escapeAndFormatHtml(text) {
  if (!text) return "";
  const cleaned = extractCleanMessage(text);
  let safe = escapeHtml(cleaned);
  safe = safe.replace(/`([^`]+)`/g, "<code>$1</code>");
  safe = safe.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  safe = safe.replace(/\n/g, "<br>");
  return safe;
}

export function stopAnyActiveSpeech() {
  if (state.activeNeuralAudio) {
    try {
      state.activeNeuralAudio.pause();
      state.activeNeuralAudio.currentTime = 0;
    } catch (e) {}
    state.activeNeuralAudio = null;
  }
  if (window.speechSynthesis && window.speechSynthesis.speaking) {
    window.speechSynthesis.cancel();
  }
}
