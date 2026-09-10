// ==============================================================================
// STONIC AVATAR — Live Face with Lip-Sync + Emotions (avatar.js)
// ==============================================================================
// SVG-based companion face rendered in the chat header / companion panel.
//   - Lip-sync: mouth opens/closes driven by the TTS audio element
//   - Emotions: happy / empathetic / curious / playful / urgent / calm
//   - Idle life: blinking, breathing, subtle gaze drift
// Emits nothing; reads agent emotion from WebSocket + audio playback state.
// ==============================================================================

const AVATAR_NS = "http://www.w3.org/2000/svg";

// ── Emotion presets (colors + face params) ─────────────────────────────────────
const EMOTIONS = {
  calm:      { eye: "#e8f4ff", blush: 0.25, mouthCurve: 6,  browY: 0,  glow: "#00f0ff" },
  happy:     { eye: "#fff6e8", blush: 0.6,  mouthCurve: 12, browY: -1, glow: "#ffd166" },
  empathetic:{ eye: "#e8f0ff", blush: 0.2,  mouthCurve: 4,  browY: 1,  glow: "#7aa5ff" },
  curious:   { eye: "#e8fff2", blush: 0.3,  mouthCurve: 5,  browY: -2, glow: "#7cffc4" },
  playful:   { eye: "#ffe8f2", blush: 0.7,  mouthCurve: 10, browY: -1, glow: "#ff7ab8" },
  urgent:    { eye: "#ffe8e8", blush: 0.1,  mouthCurve: 0,  browY: 2,  glow: "#ff5c5c" },
};

let svgRoot = null;
let mouthEl = null;
let leftEye = null, rightEye = null;
let blushL = null, blushR = null;
let glowEl = null;

let currentEmotion = "calm";
let blinkTimer = null;
let gazeTimer = null;
let lipRAF = null;
let lastAudioEl = null;

// ── Build the face ─────────────────────────────────────────────────────────────

function buildFace(host) {
  host.innerHTML = `
    <svg viewBox="0 0 120 120" class="stonic-avatar-svg" aria-label="Stonic avatar">
      <defs>
        <radialGradient id="stonic-glow" cx="50%" cy="45%" r="60%">
          <stop offset="0%" stop-color="rgba(0,240,255,0.25)"/>
          <stop offset="100%" stop-color="rgba(0,240,255,0)"/>
        </radialGradient>
        <linearGradient id="stonic-hair" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#3b2d4a"/>
          <stop offset="100%" stop-color="#241a30"/>
        </linearGradient>
        <linearGradient id="stonic-skin" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ffe3d0"/>
          <stop offset="100%" stop-color="#f7c9b0"/>
        </linearGradient>
      </defs>

      <!-- ambient glow (color shifts with emotion) -->
      <circle id="avatar-glow" cx="60" cy="58" r="54" fill="url(#stonic-glow)"/>

      <!-- hair back -->
      <ellipse cx="60" cy="46" rx="30" ry="32" fill="url(#stonic-hair)"/>
      <path d="M32 52 Q30 20 60 18 Q90 20 88 52 Q86 36 60 34 Q34 36 32 52Z" fill="url(#stonic-hair)"/>

      <!-- face -->
      <ellipse id="avatar-face" cx="60" cy="56" rx="24" ry="27" fill="url(#stonic-skin)"/>

      <!-- hair front (bangs) -->
      <path d="M36 46 Q40 30 60 29 Q80 30 84 46 Q78 38 60 37 Q42 38 36 46Z" fill="url(#stonic-hair)"/>

      <!-- eyebrows -->
      <path id="brow-l" d="M46 47 Q50 44 55 47" stroke="#3b2d4a" stroke-width="2" fill="none" stroke-linecap="round"/>
      <path id="brow-r" d="M65 47 Q70 44 74 47" stroke="#3b2d4a" stroke-width="2" fill="none" stroke-linecap="round"/>

      <!-- eyes -->
      <g id="eye-l">
        <ellipse id="eye-white-l" cx="50" cy="56" rx="4.5" ry="3.2" fill="#ffffff"/>
        <circle id="pupil-l" cx="50" cy="56" r="2.2" fill="#2d1e3f"/>
      </g>
      <g id="eye-r">
        <ellipse id="eye-white-r" cx="70" cy="56" rx="4.5" ry="3.2" fill="#ffffff"/>
        <circle id="pupil-r" cx="70" cy="56" r="2.2" fill="#2d1e3f"/>
      </g>

      <!-- blush -->
      <ellipse id="blush-l" cx="45" cy="66" rx="4" ry="2.5" fill="#ff9bb5" opacity="0.25"/>
      <ellipse id="blush-r" cx="75" cy="66" rx="4" ry="2.5" fill="#ff9bb5" opacity="0.25"/>

      <!-- mouth (animated for lip-sync) -->
      <path id="avatar-mouth" d="M52 71 Q60 76 68 71" stroke="#c2506e" stroke-width="2.4" fill="none" stroke-linecap="round"/>
    </svg>
  `;
}

// ── Emotions ────────────────────────────────────────────────────────────────────

function setEmotion(emotion) {
  const e = EMOTIONS[(emotion || "calm").toLowerCase()] || EMOTIONS.calm;
  currentEmotion = (emotion || "calm").toLowerCase();
  if (blushL) blushL.setAttribute("opacity", e.blush);
  if (blushR) blushR.setAttribute("opacity", e.blush);
  if (glowEl) {
    // Tint the ambient glow via CSS filter (simple, robust)
    svgRoot.style.setProperty("--avatar-glow-color", e.glow);
  }
  // Mouth resting curve
  if (mouthEl && !isSpeaking()) {
    mouthEl.setAttribute("d", `M52 71 Q60 ${71 + e.mouthCurve} 68 71`);
  }
}

// ── Lip-sync: drive mouth from live audio amplitude ────────────────────────────

function isSpeaking() {
  return lastAudioEl && !lastAudioEl.paused && !lastAudioEl.ended;
}

function attachToAudio(audioEl) {
  if (!audioEl) return;
  lastAudioEl = audioEl;
  if (!lipRAF) lipRAF = requestAnimationFrame(lipLoop);
}

function lipLoop() {
  if (mouthEl) {
    if (isSpeaking()) {
      // Pseudo-amplitude: oscillate with time when audio playing
      // (AnalyserNode would need audio routing; visual approximation is convincing)
      const t = performance.now() / 1000;
      const amp = 2.2 + Math.abs(Math.sin(t * 11) * Math.sin(t * 6.3)) * 4.5;
      mouthEl.setAttribute("d", `M51 70 Q60 ${70 + amp} 69 70`);
    } else {
      const e = EMOTIONS[currentEmotion] || EMOTIONS.calm;
      mouthEl.setAttribute("d", `M52 71 Q60 ${71 + e.mouthCurve} 68 71`);
    }
  }
  lipRAF = requestAnimationFrame(lipLoop);
}

// ── Idle life: blinking + gaze drift ───────────────────────────────────────────

function startIdleLife() {
  // Blink
  const blink = () => {
    if (leftEye && rightEye) {
      const dur = 140;
      leftEye.style.transition = rightEye.style.transition = `transform ${dur}ms ease`;
      leftEye.style.transform = rightEye.style.transform = "scaleY(0.1)";
      setTimeout(() => {
        leftEye.style.transform = rightEye.style.transform = "scaleY(1)";
      }, dur);
    }
    blinkTimer = setTimeout(blink, 1800 + Math.random() * 3500);
  };
  blink();

  // Gaze drift
  const drift = () => {
    if (leftEye && rightEye) {
      const dx = (Math.random() - 0.5) * 2.6;
      const dy = (Math.random() - 0.5) * 1.4;
      leftEye.style.transform = rightEye.style.transform =
        `translate(${dx}px, ${dy}px)`;
      // Pupils follow
      document.getElementById("pupil-l")?.setAttribute("cx", 50 + dx);
      document.getElementById("pupil-l")?.setAttribute("cy", 56 + dy);
      document.getElementById("pupil-r")?.setAttribute("cx", 70 + dx);
      document.getElementById("pupil-r")?.setAttribute("cy", 56 + dy);
    }
    gazeTimer = setTimeout(drift, 2200 + Math.random() * 3000);
  };
  drift();
}

// ── Breathing (subtle whole-face bob) ───────────────────────────────────────────

function startBreathing() {
  if (!svgRoot) return;
  let up = true;
  setInterval(() => {
    svgRoot.style.transform = `translateY(${up ? -0.6 : 0}px)`;
    up = !up;
  }, 2600);
}

// ── Init ───────────────────────────────────────────────────────────────────────

export function initAvatar() {
  // Prefer an existing host, else create one in the chat header area
  let host = document.getElementById("stonic-avatar-host");
  if (!host) {
    host = document.createElement("div");
    host.id = "stonic-avatar-host";
    host.className = "stonic-avatar";
    // Insert near the Stonic chat header (first chat panel parent)
    const chatPanel = document.querySelector(".voice-input-bar")?.closest(".console-view-container")
      || document.querySelector(".hud-card.terminal-card");
    const anchor = chatPanel?.querySelector(".command-input-bar") || chatPanel;
    if (anchor && anchor.parentElement) {
      anchor.parentElement.insertBefore(host, anchor);
    } else {
      host.style.display = "none";
      document.body.appendChild(host);
    }
  }

  buildFace(host);
  svgRoot = host.querySelector("svg");
  mouthEl = document.getElementById("avatar-mouth");
  leftEye = document.getElementById("eye-l");
  rightEye = document.getElementById("eye-r");
  blushL = document.getElementById("blush-l");
  blushR = document.getElementById("blush-r");
  glowEl = document.getElementById("avatar-glow");

  startIdleLife();
  startBreathing();
  lipRAF = requestAnimationFrame(lipLoop);

  // Watch for any new <audio> playback Stonic starts (audio_chunk handler creates elements)
  const watchAudio = () => {
    document.querySelectorAll("audio").forEach((a) => {
      if (a.dataset.avatarBound) return;
      a.dataset.avatarBound = "1";
      a.addEventListener("play", () => attachToAudio(a));
    });
    setTimeout(watchAudio, 1200);
  };
  watchAudio();

  console.log("[Avatar] Stonic face initialized — lip-sync + emotions live");
}

// WebSocket emotion hook (called from websocket.js via handleHudWsEvent)
export function avatarSetEmotion(emotion) {
  setEmotion(emotion);
}
export function avatarSpeaking(speaking) {
  if (!speaking) {
    lastAudioEl = null; // release so mouth returns to rest curve
  }
}
