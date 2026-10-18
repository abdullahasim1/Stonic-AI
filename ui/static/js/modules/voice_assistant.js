// =========================================================
// VOICE ASSISTANT MODULE (voice_assistant.js)
// =========================================================

import { state, playSciFiSound, stopAnyActiveSpeech } from "./state.js";
import {
  updateAgentState,
  showLiveVoiceTranscription,
  appendChatMessage,
  updateEmotionIndicator,
} from "./chat_terminal.js";

let coreScene, coreCamera, coreRenderer, coreParticles, coreNebulaMesh;
let recognition = null;
let currentEmotionKey = "CALM";
let particleRandomWeights = null;

const createColor = (hex) =>
  typeof THREE !== "undefined" ? new THREE.Color(hex) : hex;

export const EMOTION_PALETTES = {
  CALM: {
    primary: new THREE.Color(0x06b6d4),
    secondary: new THREE.Color(0x0284c7),
    highlight: new THREE.Color(0xe0f2fe),
    nebula: new THREE.Color(0x083344),
    primary: createColor(0x06b6d4),
    secondary: createColor(0x0284c7),
    highlight: createColor(0xe0f2fe),
    nebula: createColor(0x083344),
    speed: 1.0,
    ringColor: "#06b6d4",
  },
  HAPPY: {
    primary: new THREE.Color(0x10b981),
    secondary: new THREE.Color(0xf59e0b),
    highlight: new THREE.Color(0xfef08a),
    nebula: new THREE.Color(0x064e3b),
    primary: createColor(0x10b981),
    secondary: createColor(0xf59e0b),
    highlight: createColor(0xfef08a),
    nebula: createColor(0x064e3b),
    speed: 1.25,
    ringColor: "#10b981",
  },
  EMPATHETIC: {
    primary: new THREE.Color(0xec4899),
    secondary: new THREE.Color(0xf43f5e),
    highlight: new THREE.Color(0xfce7f3),
    nebula: new THREE.Color(0x4c0519),
    primary: createColor(0xec4899),
    secondary: createColor(0xf43f5e),
    highlight: createColor(0xfce7f3),
    nebula: createColor(0x4c0519),
    speed: 0.85,
    ringColor: "#ec4899",
  },
  CURIOUS: {
    primary: new THREE.Color(0x38bdf8),
    secondary: new THREE.Color(0x6366f1),
    highlight: new THREE.Color(0xccfbf1),
    nebula: new THREE.Color(0x0c2d48),
    primary: createColor(0x38bdf8),
    secondary: createColor(0x6366f1),
    highlight: createColor(0xccfbf1),
    nebula: createColor(0x0c2d48),
    speed: 1.15,
    ringColor: "#38bdf8",
  },
  URGENT: {
    primary: new THREE.Color(0xef4444),
    secondary: new THREE.Color(0xf97316),
    highlight: new THREE.Color(0xffedd5),
    nebula: new THREE.Color(0x450a0a),
    primary: createColor(0xef4444),
    secondary: createColor(0xf97316),
    highlight: createColor(0xffedd5),
    nebula: createColor(0x450a0a),
    speed: 1.75,
    ringColor: "#ef4444",
  },
  PLAYFUL: {
    primary: new THREE.Color(0xd946ef),
    secondary: new THREE.Color(0xa855f7),
    highlight: new THREE.Color(0xfae8ff),
    nebula: new THREE.Color(0x3b0764),
    primary: createColor(0xd946ef),
    secondary: createColor(0xa855f7),
    highlight: createColor(0xfae8ff),
    nebula: createColor(0x3b0764),
    speed: 1.3,
    ringColor: "#d946ef",
  },
};

// =========================================================
// 1. EXACT 45-DEGREE SCI-FI CIRCUIT TRACES & CHAMBER POLYGON
// =========================================================
export function drawMindCircuits() {
  const svg = document.getElementById("mind-circuits-svg");
  const chassis = document.querySelector(".mind-chassis");
  const chamber =
    document.getElementById("core-chamber") ||
    document.querySelector(".voice-brain-chamber") ||
    document.querySelector(".core-chamber");
  if (!svg || !chassis || !chamber) return;

  const chassisRect = chassis.getBoundingClientRect();
  const chamberRect = chamber.getBoundingClientRect();
  const svgW = chassisRect.width;
  const svgH = chassisRect.height;
  if (svgW <= 0 || svgH <= 0) return;

  svg.setAttribute("viewBox", `0 0 ${svgW} ${svgH}`);
  svg.innerHTML = `
    <defs>
      <filter id="glow-cyan" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="3" result="blur" />
        <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
      <filter id="glow-orange" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="3" result="blur" />
        <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
      <filter id="glow-green" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="3" result="blur" />
        <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
      <filter id="glow-silver" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="3" result="blur" />
        <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
    </defs>
  `;

  // Chamber boundary coordinates relative to chassis
  const cLeft = chamberRect.left - chassisRect.left;
  const cTop = chamberRect.top - chassisRect.top;
  const cW = chamberRect.width;
  const cH = chamberRect.height;
  const cRight = cLeft + cW;
  const cBottom = cTop + cH;
  const chamfer = 18;

  // Draw the Chamfered Crimson Chamber Polygon matching reference image
  const chamberPolygon = document.createElementNS(
    "http://www.w3.org/2000/svg",
    "polygon",
  );
  const polyPoints = [
    `${cLeft + chamfer},${cTop}`,
    `${cRight - chamfer},${cTop}`,
    `${cRight},${cTop + chamfer}`,
    `${cRight},${cBottom - chamfer}`,
    `${cRight - chamfer},${cBottom}`,
    `${cLeft + chamfer},${cBottom}`,
    `${cLeft},${cBottom - chamfer}`,
    `${cLeft},${cTop + chamfer}`,
  ].join(" ");
  chamberPolygon.setAttribute("points", polyPoints);
  chamberPolygon.setAttribute("fill", "#070609");
  chamberPolygon.setAttribute("stroke", "#8b1828");
  chamberPolygon.setAttribute("stroke-width", "1.6");
  svg.appendChild(chamberPolygon);

  // Chamber center and entry wall
  const chamberEntryX = cLeft + 1;
  const chamberCenterY = cTop + cH / 2;

  const pills = [
    {
      id: "pill-memory",
      color: "#00e5ff",
      glow: "glow-cyan",
      entryOffset: -12,
    },
    {
      id: "pill-skills",
      color: "#f97316",
      glow: "glow-orange",
      entryOffset: -4,
    },
    { id: "pill-soul", color: "#10b981", glow: "glow-green", entryOffset: 4 },
    {
      id: "pill-settings",
      color: "#cbd5e1",
      glow: "glow-silver",
      entryOffset: 12,
    },
  ];

  pills.forEach((p, idx) => {
    const el = document.getElementById(p.id);
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const dotEl =
      el.querySelector(".pill-connector-dot") || el.querySelector(".pill-dot");
    const dotRect = dotEl ? dotEl.getBoundingClientRect() : rect;

    const startX = dotRect.left - chassisRect.left + dotRect.width / 2;
    const startY = dotRect.top - chassisRect.top + dotRect.height / 2;

    const targetY = chamberCenterY + p.entryOffset;

    // Exact 45-degree diagonal slopes matching reference screenshot
    const bend1X = startX + 32;
    const dy = targetY - startY;
    const bend2X = bend1X + Math.abs(dy);

    const pathData = `M ${startX} ${startY} L ${bend1X} ${startY} L ${bend2X} ${targetY} L ${chamberEntryX} ${targetY}`;

    // 1. Faint outer glow line
    const glowLine = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "path",
    );
    glowLine.setAttribute("d", pathData);
    glowLine.setAttribute("fill", "none");
    glowLine.setAttribute("stroke", p.color);
    glowLine.setAttribute("stroke-width", "3.5");
    glowLine.setAttribute("stroke-opacity", "0.35");
    glowLine.setAttribute("filter", `url(#${p.glow})`);
    svg.appendChild(glowLine);

    // 2. Crisp main circuit trace line
    const mainLine = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "path",
    );
    mainLine.setAttribute("d", pathData);
    mainLine.setAttribute("fill", "none");
    mainLine.setAttribute("stroke", p.color);
    mainLine.setAttribute("stroke-width", "2");
    mainLine.setAttribute("stroke-opacity", "0.95");
    mainLine.setAttribute("stroke-linejoin", "round");
    svg.appendChild(mainLine);

    // 3. Solder dot at Bend 1
    const dot1 = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "circle",
    );
    dot1.setAttribute("cx", bend1X);
    dot1.setAttribute("cy", startY);
    dot1.setAttribute("r", "2.6");
    dot1.setAttribute("fill", p.color);
    dot1.setAttribute("filter", `url(#${p.glow})`);
    svg.appendChild(dot1);

    // 4. Solder dot at Bend 2
    const dot2 = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "circle",
    );
    dot2.setAttribute("cx", bend2X);
    dot2.setAttribute("cy", targetY);
    dot2.setAttribute("r", "2.6");
    dot2.setAttribute("fill", p.color);
    dot2.setAttribute("filter", `url(#${p.glow})`);
    svg.appendChild(dot2);

    // 5. Flowing signal packet (pulse moving along the path)
    const pulse = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "circle",
    );
    pulse.setAttribute("r", "3.0");
    pulse.setAttribute("fill", "#ffffff");
    pulse.setAttribute("filter", `drop-shadow(0 0 5px ${p.color})`);

    const anim = document.createElementNS(
      "http://www.w3.org/2000/svg",
      "animateMotion",
    );
    anim.setAttribute("path", pathData);
    anim.setAttribute("dur", `${1.5 + idx * 0.25}s`);
    anim.setAttribute("repeatCount", "indefinite");

    pulse.appendChild(anim);
    svg.appendChild(pulse);
  });

  // Floating reference node dot just outside chamber entry (from reference screenshot)
  const floatDot = document.createElementNS(
    "http://www.w3.org/2000/svg",
    "circle",
  );
  floatDot.setAttribute("cx", cLeft - 10);
  floatDot.setAttribute("cy", chamberCenterY);
  floatDot.setAttribute("r", "2.6");
  floatDot.setAttribute("fill", "#00e5ff");
  floatDot.setAttribute("filter", "url(#glow-cyan)");
  svg.appendChild(floatDot);
}

// =========================================================
// 2. 3D LIVING PARTICLE CORE VISUALIZER
// =========================================================
export function initCoreVisualizer() {
  const coreCanvas = document.getElementById("core-canvas");
  if (!coreCanvas || typeof THREE === "undefined") return;
  const width = coreCanvas.clientWidth || 180;
  const height = coreCanvas.clientHeight || 180;

  coreScene = new THREE.Scene();
  coreCamera = new THREE.PerspectiveCamera(60, width / height, 0.1, 1000);
  coreCamera.position.z = 175;

  coreRenderer = new THREE.WebGLRenderer({
    canvas: coreCanvas,
    alpha: true,
    antialias: true,
  });
  coreRenderer.setSize(width, height);
  coreRenderer.setPixelRatio(window.devicePixelRatio);

  // Volumetric Celestial Particle Cloud
  const particleCount = 2000;
  const geometry = new THREE.BufferGeometry();
  const positions = new Float32Array(particleCount * 3);
  const colors = new Float32Array(particleCount * 3);
  particleRandomWeights = new Float32Array(particleCount);

  for (let i = 0; i < particleCount; i++) {
    const u = Math.random();
    const v = Math.random();
    const theta = u * 2.0 * Math.PI;
    const phi = Math.acos(2.0 * v - 1.0);
    const r = Math.cbrt(Math.random()) * 52 + 10;

    const sinPhi = Math.sin(phi);
    const x = r * sinPhi * Math.cos(theta);
    const y = r * sinPhi * Math.sin(theta);
    const z = r * Math.cos(phi);

    positions[i * 3] = x;
    positions[i * 3 + 1] = y;
    positions[i * 3 + 2] = z;

    particleRandomWeights[i] = Math.random();
    colors[i * 3] = 0.02;
    colors[i * 3 + 1] = 0.71;
    colors[i * 3 + 2] = 0.83;
  }

  geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));

  const material = new THREE.PointsMaterial({
    size: 2.0,
    vertexColors: true,
    transparent: true,
    opacity: 0.92,
    blending: THREE.AdditiveBlending,
  });

  coreParticles = new THREE.Points(geometry, material);
  coreScene.add(coreParticles);

  // Dynamic ambient nebula core
  const innerGeom = new THREE.SphereGeometry(22, 24, 24);
  const innerMat = new THREE.MeshBasicMaterial({
    color: 0x083344,
    transparent: true,
    opacity: 0.5,
    blending: THREE.AdditiveBlending,
  });
  coreNebulaMesh = new THREE.Mesh(innerGeom, innerMat);
  coreScene.add(coreNebulaMesh);

  updateCoreEmotion("Calm", true);
  animateCore();
}

export function updateCoreEmotion(emotionName, immediate = false) {
  if (!emotionName) return;
  const key = (
    typeof emotionName === "string"
      ? emotionName
      : emotionName.emotion || "CALM"
  ).toUpperCase();
  const palette = EMOTION_PALETTES[key] || EMOTION_PALETTES["CALM"];
  currentEmotionKey = key;

  // Update holographic arc rings if present
  const arcRings = document.querySelectorAll(".arc-ring");
  arcRings.forEach((ring) => {
    ring.style.borderColor = palette.ringColor;
  });

  if (!coreParticles) return;
  const colorAttr = coreParticles.geometry.attributes.color;
  if (!colorAttr) return;

  if (immediate && particleRandomWeights) {
    const colors = colorAttr.array;
    for (let i = 0; i < particleRandomWeights.length; i++) {
      const rnd = particleRandomWeights[i];
      const targetC =
        rnd > 0.65
          ? palette.highlight
          : rnd > 0.3
            ? palette.secondary
            : palette.primary;
      colors[i * 3] = targetC.r;
      colors[i * 3 + 1] = targetC.g;
      colors[i * 3 + 2] = targetC.b;
    }
    colorAttr.needsUpdate = true;
    if (coreNebulaMesh) {
      coreNebulaMesh.material.color.copy(palette.nebula);
    }
  }
}
window._updateCoreEmotion = updateCoreEmotion;

let audioContext = null;
let audioAnalyser = null;
let audioDataArray = null;

// ─────────────────────────────────────────────────────────────────────────
// STREAMING PCM PLAYER — gapless Gemini voice via AudioContext scheduling
// Chunks arrive ~2-3s after reply → voice starts immediately
// ─────────────────────────────────────────────────────────────────────────
const pcmStream = {
  ctx: null,
  queue: [],          // Float32 audio buffers queued
  nextTime: 0,        // AudioContext time where next chunk plays
  sampleRate: 24000,
  playing: false,
  onFinished: null,
  bytesReceived: 0,

  start(sampleRate = 24000, onFinished = null) {
    this.stop();
    if (!audioContext) {
      audioContext = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioContext.state === "suspended") audioContext.resume();
    this.ctx = audioContext;
    this.sampleRate = sampleRate || 24000;
    this.queue = [];
    this.nextTime = 0;
    this.playing = true;
    this.bytesReceived = 0;
    this.onFinished = onFinished;
  },

  pushChunk(base64PCM) {
    if (!this.playing || !this.ctx) return;
    try {
      const bin = atob(base64PCM);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      this.bytesReceived += bytes.length;
      // Raw PCM 16-bit mono → Float32 [-1, 1]
      const sampleCount = Math.floor(bytes.length / 2);
      const floats = new Float32Array(sampleCount);
      for (let i = 0; i < sampleCount; i++) {
        const s = bytes[i * 2] | (bytes[i * 2 + 1] << 8);
        floats[i] = s < 0x8000 ? s / 0x8000 : (s - 0x10000) / 0x8000;
      }
      // Resample if source rate differs from context rate (rare)
      let audioData = floats;
      if (this.sampleRate !== this.ctx.sampleRate) {
        const ratio = this.sampleRate / this.ctx.sampleRate;
        const outLen = Math.floor(sampleCount / ratio);
        const out = new Float32Array(outLen);
        for (let i = 0; i < outLen; i++) {
          out[i] = floats[Math.floor(i * ratio)];
        }
        audioData = out;
      }
      const buffer = this.ctx.createBuffer(1, audioData.length, this.ctx.sampleRate);
      buffer.copyToChannel(audioData, 0);
      const src = this.ctx.createBufferSource();
      src.buffer = buffer;
      src.connect(this.ctx.destination);
      const now = this.ctx.currentTime;
      if (this.nextTime < now) this.nextTime = now + 0.02; // start ASAP, tiny safety gap
      src.start(this.nextTime);
      this.nextTime += buffer.duration;
    } catch (e) {
      console.warn("[PCM Stream] chunk error:", e);
    }
  },

  stop() {
    this.playing = false;
    this.queue = [];
    if (this.onFinished) { const cb = this.onFinished; this.onFinished = null; cb(); }
  }
};
window._pcmStream = pcmStream;

// Called when streamed Gemini voice finishes — reopen mic (duplex conversation)
window._streamVoiceEnded = function (agentKey) {
  agentKey = (agentKey || "STONIC").toUpperCase();
  if (agentKey === "STONIC") updateCoreEmotion?.(state.currentEmotion?.emotion || "Calm");
  if (isDuplexConversationActive && agentKey === "STONIC") {
    setTimeout(() => {
      if (isDuplexConversationActive && !state.isListening) {
        updateAgentState("LISTENING");
        playSciFiSound("activate");
        showLiveVoiceTranscription("Listening to you...", false);
        updateVoiceButtonUI(true);
        if (recognition) {
          try {
            recognition.start();
            state.isListening = true;
          } catch (e) {
            console.warn("Speech recognition start warning:", e);
          }
        }
      }
    }, 300);
  }
};

function getAudioAnalyser(audioElement) {
  try {
    if (!audioContext) {
      audioContext = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioContext.state === "suspended") {
      audioContext.resume();
    }
    if (!audioAnalyser) {
      audioAnalyser = audioContext.createAnalyser();
      audioAnalyser.fftSize = 64;
      audioDataArray = new Uint8Array(audioAnalyser.frequencyBinCount);
    }
    if (audioElement && !audioElement._sourceNode) {
      const source = audioContext.createMediaElementSource(audioElement);
      source.connect(audioAnalyser);
      audioAnalyser.connect(audioContext.destination);
      audioElement._sourceNode = source;
    }
    return audioAnalyser;
  } catch (e) {
    return null;
  }
}

function animateCore() {
  requestAnimationFrame(animateCore);
  if (!coreParticles || !coreRenderer || !coreScene || !coreCamera) return;

  const palette =
    EMOTION_PALETTES[currentEmotionKey] || EMOTION_PALETTES["CALM"];

  // Real-time smooth particle color morphing toward active emotion palette
  if (coreParticles && particleRandomWeights) {
    const colorAttr = coreParticles.geometry.attributes.color;
    if (colorAttr) {
      const colors = colorAttr.array;
      let needsUpdate = false;
      const lerpRate = 0.05;
      for (let i = 0; i < particleRandomWeights.length; i++) {
        const rnd = particleRandomWeights[i];
        const targetC =
          rnd > 0.65
            ? palette.highlight
            : rnd > 0.3
              ? palette.secondary
              : palette.primary;
        const idx = i * 3;
        const dr = targetC.r - colors[idx];
        const dg = targetC.g - colors[idx + 1];
        const db = targetC.b - colors[idx + 2];
        if (
          Math.abs(dr) > 0.003 ||
          Math.abs(dg) > 0.003 ||
          Math.abs(db) > 0.003
        ) {
          colors[idx] += dr * lerpRate;
          colors[idx + 1] += dg * lerpRate;
          colors[idx + 2] += db * lerpRate;
          needsUpdate = true;
        }
      }
      if (needsUpdate) colorAttr.needsUpdate = true;
    }
  }

  if (coreNebulaMesh) {
    coreNebulaMesh.material.color.lerp(palette.nebula, 0.05);
  }

  // Real voice frequency amplitude
  let voicePulse = 0;
  if (audioAnalyser && audioDataArray) {
    audioAnalyser.getByteFrequencyData(audioDataArray);
    let sum = 0;
    for (let i = 0; i < audioDataArray.length; i++) sum += audioDataArray[i];
    voicePulse = sum / audioDataArray.length / 255.0;
  } else if (window.speechSynthesis && window.speechSynthesis.speaking) {
    voicePulse = 0.25 + Math.sin(Date.now() * 0.012) * 0.2;
  }

  const pulseScale = 1.0 + voicePulse * 0.75;
  coreParticles.scale.set(pulseScale, pulseScale, pulseScale);

  const speedMult = palette.speed || 1.0;
  if (state.currentAgentState === "THINKING") {
    coreParticles.rotation.y += (0.04 + voicePulse * 0.05) * speedMult;
    coreParticles.rotation.x += 0.02 * speedMult;
  } else if (state.currentAgentState === "EXECUTING") {
    coreParticles.rotation.y += (0.02 + voicePulse * 0.04) * speedMult;
  } else {
    coreParticles.rotation.y += (0.005 + voicePulse * 0.02) * speedMult;
  }

  coreRenderer.render(coreScene, coreCamera);
}

// =========================================================
// 3. SPEECH RECOGNITION & VOICE INPUT (DUPLEX & MIC SENSING)
// =========================================================
let isDuplexConversationActive = false;
let micAudioContext = null;
let micAnalyser = null;
let micDataArray = null;

export async function setupMicTelemetry() {
  if (micAnalyser) return;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    micAudioContext = new (window.AudioContext || window.webkitAudioContext)();
    // Also ensure main audioContext is ready (created on user gesture for autoplay policy)
    if (!audioContext) {
      audioContext = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioContext.state === "suspended") {
      audioContext.resume();
    }
    const source = micAudioContext.createMediaStreamSource(stream);
    micAnalyser = micAudioContext.createAnalyser();
    micAnalyser.fftSize = 256;
    source.connect(micAnalyser);
    micDataArray = new Uint8Array(micAnalyser.frequencyBinCount);
  } catch (e) {
    console.warn("Mic audio telemetry not available:", e);
  }
}

export function getMicTelemetry() {
  if (!micAnalyser || !micDataArray) {
    return { energy: 0.5, pitch_variance: 0.5 };
  }
  micAnalyser.getByteFrequencyData(micDataArray);
  let sum = 0;
  let nonZeroCount = 0;
  for (let i = 0; i < micDataArray.length; i++) {
    sum += micDataArray[i];
    if (micDataArray[i] > 12) nonZeroCount++;
  }
  const avg = sum / micDataArray.length;
  const normalizedEnergy = Math.min(1.0, Math.max(0.1, avg / 128.0));
  const pitchVar = Math.min(
    1.0,
    Math.max(0.1, nonZeroCount / micDataArray.length),
  );
  return {
    energy: Number(normalizedEnergy.toFixed(2)),
    pitch_variance: Number(pitchVar.toFixed(2)),
  };
}

// --- Mic diagnostics: surface real capture errors in the voice UI (not just console) ---
function showMicError(err) {
  const name = (err && err.name) || "Error";
  const message = (err && err.message) || String(err || "unknown error");
  console.error("[Voice] Mic error:", name, message);
  let hint = "";
  if (name === "NotAllowedError" || name === "SecurityError") {
    hint = " — mic permission was blocked. Restart the desktop app and try again.";
  } else if (
    name === "NotFoundError" ||
    name === "OverconstrainedError" ||
    name === "NotSupportedError"
  ) {
    hint = " — no microphone found. Check OS sound settings (Linux: pavucontrol → Input Devices).";
  } else if (name === "NotReadableError") {
    hint = " — mic is busy. Another app may be using it.";
  }
  showLiveVoiceTranscription(`Mic error [${name}]: ${message}${hint}`, false, true);
  updateVoiceButtonUI(false);
  updateAgentState("STANDBY");
  state.isListening = false;
  isDuplexConversationActive = false;
}

// Throttled mic-level meter drawn into the live-voice banner — visible proof the mic is live.
function updateMicLevelMeter(rms) {
  const banner = document.getElementById("live-voice-banner");
  const el = document.getElementById("live-voice-transcript");
  if (!banner || !el || banner.style.display === "none") return;
  const lvl = Math.max(0, Math.min(1, (rms || 0) * 10));
  const filled = Math.round(lvl * 8);
  el.textContent = `Listening… ${"▮".repeat(filled)}${"▯".repeat(8 - filled)} speak now`;
  el.style.color = "#ffffff";
}

export function initSpeechRecognition(onCommand) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  // In Electron, webkitSpeechRecognition EXISTS but is non-functional (Chromium ships no
  // Google speech-service API keys in Electron), so it fails forever with "network" errors.
  // Force the local Whisper fallback in the desktop app so the mic actually works.
  const isElectron =
    typeof navigator !== "undefined" && /electron/i.test(navigator.userAgent || "");
  if (!SpeechRec || isElectron) {
    // Electron / desktop app fallback — record audio → server Whisper transcription
    console.log("[Voice] Using local Whisper fallback (Electron desktop app)");
    recognition = {
      _active: false,
      _stream: null,
      _processor: null,
      _ctx: null,
      _sampleRate: 0,
      _levelTick: 0,
      _chunks: [],
      _vadThreshold: 0.02,
      _silenceFrames: 0,
      _maxSilenceFrames: 30,
      start() {
        this._active = true;
        this._chunks = [];
        this._silenceFrames = 0;
        this._levelTick = 0;
        // Fail fast with a clear UI error if the mic API itself is unavailable
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
          this._active = false;
          showMicError({ name: "NotSupportedError", message: "navigator.mediaDevices.getUserMedia is not available in this context." });
          return;
        }
        navigator.mediaDevices.getUserMedia({ audio: true }).then(stream => {
          if (!this._active) { stream.getTracks().forEach(t => t.stop()); return; }
          this._stream = stream;
          const ctx = new (window.AudioContext || window.webkitAudioContext)();
          this._ctx = ctx;
          this._sampleRate = ctx.sampleRate; // WAV header must match the real capture rate
          const source = ctx.createMediaStreamSource(stream);
          const processor = ctx.createScriptProcessor(4096, 1, 1);
          this._processor = processor;
          // Route through a zero-gain node: keeps onaudioprocess firing without
          // feeding the mic back into the speakers.
          const silent = ctx.createGain();
          silent.gain.value = 0;
          processor.onaudioprocess = (e) => {
            if (!this._active) return;
            const data = e.inputBuffer.getChannelData(0);
            // VAD: check audio energy
            let sum = 0;
            for (let i = 0; i < data.length; i++) sum += data[i] * data[i];
            const rms = Math.sqrt(sum / data.length);
            if (rms < this._vadThreshold) {
              this._silenceFrames++;
            } else {
              this._silenceFrames = 0;
            }
            // Only record if voice detected or recently detected
            if (this._silenceFrames < this._maxSilenceFrames) {
              this._chunks.push(new Float32Array(data));
            }
            // Live mic-level meter in the voice banner (throttled) — visible proof of capture
            this._levelTick++;
            if (this._levelTick % 12 === 0) updateMicLevelMeter(rms);
          };
          source.connect(processor);
          processor.connect(silent);
          silent.connect(ctx.destination);
          if (this.onstart) this.onstart();
        }).catch(err => {
          this._active = false;
          showMicError(err);
        });
      },
      stop() {
        this._active = false;
        try { if (this._processor) this._processor.disconnect(); } catch (e) {}
        try { if (this._stream) this._stream.getTracks().forEach(t => t.stop()); } catch (e) {}
        try { if (this._ctx && this._ctx.close) this._ctx.close(); } catch (e) {}
        this._processor = null; this._stream = null; this._ctx = null;
        // Merge chunks → WAV → send to server
        if (this._chunks.length === 0) {
          if (this.onend) this.onend();
          return;
        }
        const wavBlob = this._chunksToWav(this._chunks);
        this._chunks = []; // don't re-transcribe the same audio on a second stop()
        showLiveVoiceTranscription("Transcribing…", false);
        const reader = new FileReader();
        reader.onload = () => {
          const b64 = String(reader.result).split(",")[1];
          fetch("/api/voice/transcribe-audio", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ audio_base64: b64, mime_type: "audio/wav" })
          }).then(r => r.json()).then(res => {
            if (res && res.success && res.text) {
              if (this.onresult) this.onresult({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: res.text } }] });
            } else if (res && res.error) {
              showMicError({ name: "TranscribeError", message: res.error });
            } else {
              showLiveVoiceTranscription("Heard nothing — try speaking closer to the mic.", false, true);
            }
            if (this.onend) this.onend();
          }).catch(err => {
            showMicError({ name: "TranscribeError", message: "Could not reach the transcription server: " + (err && err.message ? err.message : err) });
            if (this.onend) this.onend();
          });
        };
        reader.onerror = () => {
          showMicError({ name: "TranscribeError", message: "Could not encode the recorded audio." });
          if (this.onend) this.onend();
        };
        reader.readAsDataURL(wavBlob);
      },
      _chunksToWav(chunks) {
        // NOTE: header sample rate MUST match the AudioContext capture rate (usually
        // 44100/48000). A wrong rate here plays back slowed-down and Whisper hears garbage.
        const numChannels = 1, sampleRate = this._sampleRate || 16000, bitsPerSample = 16;
        let length = 0;
        chunks.forEach(c => length += c.length);
        const buffer = new ArrayBuffer(44 + length * 2);
        const view = new DataView(buffer);
        const writeStr = (off, str) => { for (let i = 0; i < str.length; i++) view.setUint8(off + i, str.charCodeAt(i)); };
        writeStr(0, "RIFF");
        view.setUint32(4, 36 + length * 2, true);
        writeStr(8, "WAVE");
        writeStr(12, "fmt ");
        view.setUint32(16, 16, true);
        view.setUint16(20, 1, true);
        view.setUint16(22, numChannels, true);
        view.setUint32(24, sampleRate, true);
        view.setUint32(28, sampleRate * numChannels * bitsPerSample / 8, true);
        view.setUint16(32, numChannels * bitsPerSample / 8, true);
        view.setUint16(34, bitsPerSample, true);
        writeStr(36, "data");
        view.setUint32(40, length * 2, true);
        let offset = 44;
        chunks.forEach(chunk => {
          for (let i = 0; i < chunk.length; i++) {
            const s = Math.max(-1, Math.min(1, chunk[i]));
            view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
            offset += 2;
          }
        });
        return new Blob([buffer], { type: "audio/wav" });
      },
      onstart: null,
      onresult: null,
      onend: null,
      onerror: null
    };
  } else {
    recognition = new SpeechRec();
    recognition.continuous = false;
    recognition.interimResults = true;
    // Support Urdu, Hindi, and English based on stored preference
    const savedLang = localStorage.getItem("stonic_voice_lang") || "ur-PK";
    recognition.lang = savedLang;
  }

  recognition.onstart = () => {
    state.isListening = true;
    updateVoiceButtonUI(true);
    updateAgentState("LISTENING");
    showLiveVoiceTranscription("Listening...", false);
  };

  recognition.onresult = (event) => {
    let interimTranscript = "";
    let finalTranscript = "";

    for (let i = event.resultIndex; i < event.results.length; ++i) {
      if (event.results[i].isFinal) {
        finalTranscript += event.results[i][0].transcript;
      } else {
        interimTranscript += event.results[i][0].transcript;
      }
    }

    const isAgentsTab = state.activeConsoleTab === "agents";
    const activeInput = isAgentsTab
      ? document.getElementById("command-input-box-agents")
      : document.getElementById("command-input-box");

    // Real-time live display as the user speaks into microphone
    if (interimTranscript) {
      showLiveVoiceTranscription(interimTranscript, false);
      if (activeInput) {
        activeInput.value = interimTranscript;
      }
    }

    // When final speech result is confirmed
    if (finalTranscript) {
      const trimmed = finalTranscript.trim();
      const lowerTranscript = trimmed.toLowerCase();

      // Show final cyan badge briefly
      showLiveVoiceTranscription(trimmed, true);
      if (activeInput) {
        activeInput.value = trimmed;
      }

      // Check if user commanded to pause/stop listening
      if (
        [
          "stop",
          "pause",
          "chup",
          "ruko",
          "bye",
          "band karo",
          "stop listening",
          "chup ho jao",
        ].includes(lowerTranscript)
      ) {
        isDuplexConversationActive = false;
        stopAnyActiveSpeech();
        if (recognition) {
          try {
            recognition.stop();
          } catch (e) {}
        }
        state.isListening = false;
        updateAgentState("STANDBY");
        updateVoiceButtonUI(false);
        showLiveVoiceTranscription("Voice Standby", true);
        return;
      }

      // Check for wake word invocation
      if (
        !state.wakeWordActive &&
        (lowerTranscript === "hey jarvis" ||
          lowerTranscript === "hello jarvis" ||
          lowerTranscript === "hey stonic" ||
          lowerTranscript === "hello stonic")
      ) {
        isDuplexConversationActive = true;
        setupMicTelemetry();
        state.wakeWordActive = true;
        updateAgentState("LISTENING");
        updateVoiceButtonUI(true);
        playSciFiSound("activate");
        showLiveVoiceTranscription(
          "Stonic listening... speak your command",
          false,
        );

        state.wakeWordTimeout = setTimeout(() => {
          state.wakeWordActive = false;
          updateAgentState("STANDBY");
          updateVoiceButtonUI(false);
          showLiveVoiceTranscription("", true);
          state.wakeWordTimeout = null;
        }, 5000);
        return;
      }

      // Resolve destination agent based on tab and command
      const targetAgent = isAgentsTab
        ? state.selectedAgent || "ALICE"
        : "STONIC";

      if (state.wakeWordTimeout) {
        clearTimeout(state.wakeWordTimeout);
        state.wakeWordTimeout = null;
      }
      state.wakeWordActive = false;

      // Extract real-time audio telemetry (energy & pitch variance)
      const telemetry = getMicTelemetry();

      if (onCommand) {
        onCommand(trimmed, targetAgent, telemetry);
      }

      updateAgentState("THINKING");
      // Temporarily pause mic while AI generates and speaks response
      try {
        recognition.stop();
      } catch (e) {}
      state.isListening = false;
      updateVoiceButtonUI(false);
    }
  };

  recognition.onerror = (event) => {
    const err = event?.error;
    if (isDuplexConversationActive && err === "no-speech") {
      return;
    }
    // Auto-retry on transient errors
    if (err === "network" || err === "aborted" || err === "audio-capture") {
      console.warn(`[Voice] Transient error: ${err}, retrying in 1s...`);
      setTimeout(() => {
        if (isDuplexConversationActive && !state.isListening) {
          try { recognition.start(); state.isListening = true; } catch (e) {}
        }
      }, 1000);
      return;
    }
    state.isListening = false;
    if (!isDuplexConversationActive) {
      updateVoiceButtonUI(false);
      updateAgentState("STANDBY");
      showLiveVoiceTranscription("", true);
    }
  };

  recognition.onend = () => {
    state.isListening = false;
    if (isDuplexConversationActive && state.currentAgentState === "LISTENING") {
      // Hands-free loop: keep mic listening for user response
      setTimeout(() => {
        if (
          isDuplexConversationActive &&
          !state.isListening &&
          state.currentAgentState === "LISTENING"
        ) {
          try {
            recognition.start();
            state.isListening = true;
          } catch (e) {}
        }
      }, 250);
    } else if (!isDuplexConversationActive) {
      updateVoiceButtonUI(false);
      if (state.currentAgentState === "LISTENING") {
        updateAgentState("STANDBY");
      }
    }
  };
}

export function toggleVoiceInput() {
  stopAnyActiveSpeech();
  if (!recognition) return;
  if (state.isListening || isDuplexConversationActive) {
    isDuplexConversationActive = false;
    state.isListening = false;
    try {
      recognition.stop();
    } catch (e) {}
    updateVoiceButtonUI(false);
    updateAgentState("STANDBY");
  } else {
    isDuplexConversationActive = true;
    setupMicTelemetry();
    playSciFiSound("activate");
    updateVoiceButtonUI(true);
    updateAgentState("LISTENING");
    try {
      recognition.start();
      state.isListening = true;
    } catch (e) {
      console.warn("Speech recognition already active:", e);
    }
  }
}

// Push-to-Talk: hold mic button to talk, release to send
let _pttActive = false;
export function pushToTalkStart() {
  if (!recognition || state.isListening) return;
  _pttActive = true;
  isDuplexConversationActive = false;
  setupMicTelemetry();
  updateVoiceButtonUI(true);
  updateAgentState("LISTENING");
  try {
    recognition.start();
    state.isListening = true;
  } catch (e) {}
}

export function pushToTalkStop() {
  if (!_pttActive) return;
  _pttActive = false;
  if (state.isListening) {
    try {
      recognition.stop();
    } catch (e) {}
  }
}

function updateVoiceButtonUI(listening) {
  const startAiBtn = document.getElementById("start-ai-btn");
  const voiceToggle = document.getElementById("voice-input-toggle");
  const agentVoiceToggle = document.getElementById("agent-voice-input-btn");

  if (startAiBtn) {
    if (isDuplexConversationActive) {
      startAiBtn.classList.add("recording");
      startAiBtn.classList.add("ai-active-pulse");
      startAiBtn.innerHTML = `<span><i class="fas fa-stop-circle"></i> STOP AI</span>`;
      startAiBtn.style.borderColor = "#00e5ff";
      startAiBtn.style.color = "#00e5ff";
      startAiBtn.style.boxShadow = "0 0 20px rgba(0, 229, 255, 0.6)";
    } else {
      startAiBtn.classList.remove("recording");
      startAiBtn.classList.remove("ai-active-pulse");
      startAiBtn.innerHTML = `<span><i class="fas fa-power-off"></i> START AI</span>`;
      startAiBtn.style.borderColor = "#ff2a4b";
      startAiBtn.style.color = "#ff2a4b";
      startAiBtn.style.boxShadow = "";
    }
  }
  if (voiceToggle) {
    if (isDuplexConversationActive || listening) {
      voiceToggle.classList.add("recording");
    } else {
      voiceToggle.classList.remove("recording");
    }
  }
  if (agentVoiceToggle) {
    if (isDuplexConversationActive || listening) {
      agentVoiceToggle.classList.add("recording");
    } else {
      agentVoiceToggle.classList.remove("recording");
    }
  }
}

// =========================================================
// 4. NEURAL TEXT-TO-SPEECH
// =========================================================
export async function speakVoice(
  text,
  agent = "STONIC",
  onEnd = null,
  emotion = null,
  syncController = null,
  speechText = null,
  preloadedAudio = null,
) {
  // Normalize parameters
  const callback =
    typeof onEnd === "function"
      ? onEnd
      : typeof emotion === "function"
        ? emotion
        : null;
  const emoParam =
    typeof emotion === "string" || (emotion && emotion.emotion)
      ? emotion
      : typeof onEnd === "string"
        ? onEnd
        : null;
  const syncCandidate =
    syncController ||
    (onEnd && typeof onEnd.revealWordByWord === "function" ? onEnd : null) ||
    (emotion && typeof emotion.revealWordByWord === "function"
      ? emotion
      : null);
  const sync =
    syncCandidate && typeof syncCandidate.revealAll === "function"
      ? syncCandidate
      : null;

  if (!text && !preloadedAudio) {
    if (sync) sync.revealAll();
    if (callback) callback();
    return;
  }
  stopAnyActiveSpeech();

  const agentKey = (agent || "STONIC").toUpperCase();
  const emoKey =
    typeof emoParam === "string"
      ? emoParam
      : emoParam?.emotion || state.currentEmotion?.emotion || "Calm";

  if (agentKey === "STONIC") {
    updateCoreEmotion(emoKey);
  }

  // 1. Instant Audio Pipeline: Play pre-synthesized audio delivered directly via WebSocket
  if (preloadedAudio && preloadedAudio.audio_base64) {
    try {
      const audioUrl = `data:${preloadedAudio.mime_type || "audio/mpeg"};base64,${preloadedAudio.audio_base64}`;
      const audio = new Audio(audioUrl);
      state.activeNeuralAudio = audio;
      getAudioAnalyser(audio);

      audio.onplay = () => {
        if (sync) {
          const wordCount = text.split(/\s+/).filter(Boolean).length;
          const durationMs =
            audio.duration && !isNaN(audio.duration) && audio.duration > 0
              ? audio.duration * 1000
              : wordCount * 220;
          sync.revealWordByWord(durationMs);
        }
      };

      const handlePlaybackFinished = () => {
        if (sync) sync.revealAll();
        if (callback) callback();
        if (isDuplexConversationActive && agentKey === "STONIC") {
          setTimeout(() => {
            if (isDuplexConversationActive && !state.isListening) {
              updateAgentState("LISTENING");
              playSciFiSound("activate");
              showLiveVoiceTranscription("Listening to you...", false);
              updateVoiceButtonUI(true);
              if (recognition) {
                try {
                  recognition.start();
                  state.isListening = true;
                } catch (e) {
                  console.warn("Speech recognition start warning:", e);
                }
              }
            }
          }, 300);
        }
      };
      audio.onended = handlePlaybackFinished;
      audio.onerror = () => {
        if (sync) sync.revealAll();
        handlePlaybackFinished();
      };
      // Ensure AudioContext is running (browser autoplay policy)
      if (audioContext && audioContext.state === "suspended") {
        audioContext.resume();
      }
      await audio.play();
      return;
    } catch (instantErr) {
      console.warn(
        "[Instant Voice Pipeline] Direct playback notice, falling back to fetch:",
        instantErr,
      );
    }
  }

  // Fallback: Query Neural TTS API endpoint
  try {
    const res = await fetch("/api/voice/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text: text,
        speech_text: speechText || null,
        voice: agentKey.toLowerCase(),
        agent: agentKey,
        emotion: emoKey,
      }),
    });

    if (res.ok) {
      const data = await res.json();
      if (data.audio_base64) {
        const audioUrl = `data:${data.mime_type || "audio/mpeg"};base64,${data.audio_base64}`;
        const audio = new Audio(audioUrl);
        state.activeNeuralAudio = audio;
        getAudioAnalyser(audio);

        audio.onplay = () => {
          if (sync) {
            const wordCount = text.split(/\s+/).filter(Boolean).length;
            const durationMs =
              audio.duration && !isNaN(audio.duration) && audio.duration > 0
                ? audio.duration * 1000
                : wordCount * 220;
            sync.revealWordByWord(durationMs);
          }
        };

        const handlePlaybackFinished = () => {
          if (sync) sync.revealAll();
          if (callback) callback();
          if (isDuplexConversationActive && agentKey === "STONIC") {
            setTimeout(() => {
              if (isDuplexConversationActive && !state.isListening) {
                updateAgentState("LISTENING");
                playSciFiSound("activate");
                showLiveVoiceTranscription("Listening to you...", false);
                updateVoiceButtonUI(true);
                if (recognition) {
                  try {
                    recognition.start();
                    state.isListening = true;
                  } catch (e) {
                    console.warn("Speech recognition start warning:", e);
                  }
                }
              }
            }, 300);
          }
        };
        audio.onended = handlePlaybackFinished;
        audio.onerror = () => {
          if (sync) sync.revealAll();
          handlePlaybackFinished();
        };
        audio.play().catch(() => {
          // Gemini-only policy: no browser TTS fallback, silence on failure
          if (sync) sync.revealAll();
          handlePlaybackFinished();
        });
        return;
      }
      // Gemini unavailable — stay silent (no browser speechSynthesis)
      if (sync) sync.revealAll();
      handlePlaybackFinished();
      return;
    }
  } catch (e) {}

  fallbackBrowserTTS(text, agentKey, null, callback, emoKey, sync);
}

export function fallbackBrowserTTS(
  text,
  agent = "STONIC",
  params = null,
  onEnd = null,
  emotion = null,
  syncController = null,
) {
  if (!window.speechSynthesis) {
    if (syncController) syncController.revealAll();
    if (onEnd) onEnd();
    return;
  }
  window.speechSynthesis.cancel();
  const clean = text.replace(/[*#`_]/g, "");
  const utterance = new SpeechSynthesisUtterance(clean);

  const agentKey = (agent || "STONIC").toUpperCase();
  const voices = window.speechSynthesis.getVoices
    ? window.speechSynthesis.getVoices()
    : [];

  utterance.onstart = () => {
    if (syncController) {
      const wordCount = clean.split(/\s+/).filter(Boolean).length;
      const durationMs = wordCount * 220;
      syncController.revealWordByWord(durationMs);
    }
  };

  const handlePlaybackFinished = () => {
    if (syncController) syncController.revealAll();
    if (onEnd) onEnd();
    if (isDuplexConversationActive && agentKey === "STONIC") {
      setTimeout(() => {
        if (isDuplexConversationActive && !state.isListening) {
          updateAgentState("LISTENING");
          playSciFiSound("activate");
          showLiveVoiceTranscription("Listening to you...", false);
          updateVoiceButtonUI(true);
          if (recognition) {
            try {
              recognition.start();
              state.isListening = true;
            } catch (e) {
              console.warn("Speech recognition start warning:", e);
            }
          }
        }
      }, 300);
    }
  };
  utterance.onend = handlePlaybackFinished;
  utterance.onerror = () => {
    if (syncController) syncController.revealAll();
    handlePlaybackFinished();
  };

  // Persona pitch and rate defaults
  if (agentKey === "STONIC") {
    // Dynamic emotion modulation for Stonic
    const rawEmo =
      (typeof emotion === "string" && emotion) ||
      (emotion && typeof emotion.emotion === "string" && emotion.emotion) ||
      state.currentEmotion?.emotion ||
      "Calm";
    const normEmo = String(rawEmo).toUpperCase();
    if (normEmo === "HAPPY") {
      utterance.pitch = 1.2;
      utterance.rate = 1.06;
    } else if (normEmo === "EMPATHETIC") {
      utterance.pitch = 1.08;
      utterance.rate = 0.95;
    } else if (normEmo === "CURIOUS") {
      utterance.pitch = 1.16;
      utterance.rate = 1.02;
    } else if (normEmo === "URGENT") {
      utterance.pitch = 1.22;
      utterance.rate = 1.14;
    } else if (normEmo === "PLAYFUL") {
      utterance.pitch = 1.18;
      utterance.rate = 1.05;
    } else {
      // CALM
      utterance.pitch = 1.12;
      utterance.rate = 1.0;
    }
  } else if (agentKey === "BOB") {
    utterance.pitch = 0.94;
    utterance.rate = 1.1;
  } else if (agentKey === "CAROL") {
    utterance.pitch = 1.18;
    utterance.rate = 1.08;
  } else if (agentKey === "DAVE") {
    utterance.pitch = 0.82;
    utterance.rate = 0.94;
  } else {
    // ALICE
    utterance.pitch = 1.04;
    utterance.rate = 1.02;
  }

  if (params && params.pitch) utterance.pitch = params.pitch;
  if (params && params.rate) utterance.rate = params.rate;

  if (voices && voices.length > 0) {
    let matchedVoice = null;
    if (agentKey === "STONIC") {
      const isUrdu =
        /[\u0600-\u06FF]/.test(clean) ||
        /\b(aap|ap|main|mein|theek|thik|kya|kiya|kaisa|kaise|hoon|hun|hai|hain|bilkul|fikar|fikr|dost|bhai|salam|acha|achhi|shukriya|humein|apka|apki|apke|mera|meri|mere)\b/i.test(
          clean,
        );

      if (isUrdu) {
        matchedVoice = voices.find(
          (v) =>
            v.lang.includes("ur") ||
            v.name.includes("Urdu") ||
            v.name.includes("Uzma") ||
            v.name.includes("Asad") ||
            v.name.includes("Google اردو"),
        );
      }

      if (!matchedVoice) {
        matchedVoice = voices.find(
          (v) =>
            v.name.includes("Samantha") ||
            v.name.includes("Victoria") ||
            v.name.includes("Jenny") ||
            v.name.includes("Aria") ||
            v.name.includes("Zira") ||
            v.name.includes("Sonia") ||
            v.name.includes("Google UK English Female") ||
            v.name.includes("Google US English Female") ||
            (v.name.includes("Female") &&
              (v.lang.includes("en-US") || v.lang.includes("en-GB"))),
        );
      }
    } else if (agentKey === "ALICE") {
      matchedVoice = voices.find(
        (v) =>
          v.lang.includes("en-GB") ||
          v.name.includes("Female") ||
          v.name.includes("Sonia") ||
          v.name.includes("Victoria") ||
          v.name.includes("Samantha"),
      );
    } else if (agentKey === "BOB") {
      matchedVoice = voices.find(
        (v) =>
          v.name.includes("Guy") ||
          v.name.includes("David") ||
          (v.lang.includes("en-US") && v.name.includes("Male")),
      );
    } else if (agentKey === "CAROL") {
      matchedVoice = voices.find(
        (v) =>
          v.name.includes("Aria") ||
          v.name.includes("Zira") ||
          v.name.includes("Karen") ||
          (v.lang.includes("en-US") && v.name.includes("Female")),
      );
    } else if (agentKey === "DAVE") {
      matchedVoice = voices.find(
        (v) =>
          v.name.includes("Eric") ||
          v.name.includes("George") ||
          v.name.includes("Natural") ||
          v.name.includes("Male"),
      );
    }
    if (matchedVoice) utterance.voice = matchedVoice;
  }

  window.speechSynthesis.speak(utterance);
}

export async function startAiWithGreeting(customGreeting = null) {
  stopAnyActiveSpeech();

  // If already active in continuous duplex conversation, user clicked "STOP AI" -> Stop completely
  if (isDuplexConversationActive || state.isListening) {
    isDuplexConversationActive = false;
    state.isListening = false;
    if (recognition) {
      try {
        recognition.stop();
      } catch (e) {}
    }
    updateVoiceButtonUI(false);
    updateAgentState("STANDBY");
    showLiveVoiceTranscription("Stonic standby. Click START AI anytime.", true);
    playSciFiSound("deactivate");
    return;
  }

  // Ensure Voice / Stonic Core tab is active
  const tabVoiceBtn = document.getElementById("tab-btn-voice");
  if (tabVoiceBtn && !tabVoiceBtn.classList.contains("active")) {
    tabVoiceBtn.click();
  }

  isDuplexConversationActive = true;
  updateVoiceButtonUI(true);
  setupMicTelemetry();

  let greeting = customGreeting;
  let emotionName = "Happy";

  if (!greeting) {
    try {
      const res = await fetch("/api/stonic/greeting");
      if (res.ok) {
        const data = await res.json();
        if (data.greeting) {
          greeting = data.greeting;
          if (data.emotion) emotionName = data.emotion;
        }
      }
    } catch (e) {
      console.warn("Failed to fetch dynamic greeting, using time fallback:", e);
    }
  }

  if (!greeting) {
    const hour = new Date().getHours();
    if (hour >= 22 || hour < 5) {
      greeting =
        "Assalam-o-Alaikum! Lagta hai aaj bhi late-night session on hai! Kaisi chal rahi hai raat?";
      emotionName = "Calm";
    } else if (hour < 12) {
      greeting =
        "Good morning! Umeed hai aapki neend achi rahi hogi. Aaj kis task pe kaam karein?";
      emotionName = "Happy";
    } else {
      greeting =
        "Assalam-o-Alaikum! Main yahin hoon aapke sath. Kahiye, kaisa mood hai aapka?";
      emotionName = "Happy";
    }
  }

  const initialEmotion = {
    emotion: emotionName,
    color:
      emotionName === "Calm"
        ? "#06b6d4"
        : emotionName === "Empathetic"
          ? "#ec4899"
          : "#10b981",
    rate: 1.05,
    pitch: 1.18,
    icon: emotionName === "Calm" ? "fa-feather" : "fa-smile-beam",
    desc: "Spontaneous living companion state",
  };
  updateCoreEmotion(emotionName);
  updateEmotionIndicator(initialEmotion);

  // Append greeting message into Stonic's clean terminal stream
  appendChatMessage("Stonic", greeting, "msg-jarvis", "STONIC");

  // Show voice waveform feedback
  showLiveVoiceTranscription("Stonic speaking...", false);
  updateAgentState("EXECUTING");

  // Stonic speaks first in her sweet girl voice with dynamic emotion!
  speakVoice(
    greeting,
    "STONIC",
    () => {
      // When she finishes speaking, activate microphone so user can speak back
      if (isDuplexConversationActive) {
        updateAgentState("LISTENING");
        playSciFiSound("activate");
        showLiveVoiceTranscription("Listening to you...", false);
        updateVoiceButtonUI(true);

        if (recognition) {
          try {
            recognition.start();
            state.isListening = true;
          } catch (e) {
            console.warn("Speech recognition start warning:", e);
          }
        }
      }
    },
    initialEmotion,
  );
}
