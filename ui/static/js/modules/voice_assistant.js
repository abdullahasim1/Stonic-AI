// =========================================================
// VOICE ASSISTANT MODULE (voice_assistant.js)
// =========================================================

import { state, playSciFiSound, stopAnyActiveSpeech } from "./state.js";
import { updateAgentState } from "./chat_terminal.js";

let coreScene, coreCamera, coreRenderer, coreParticles;
let recognition = null;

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
  const cWhite = new THREE.Color(0xf8fafc);
  const cRed = new THREE.Color(0xd9233f);
  const cSilver = new THREE.Color(0x94a3b8);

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

    const rnd = Math.random();
    const color = rnd > 0.65 ? cWhite : rnd > 0.3 ? cSilver : cRed;
    colors[i * 3] = color.r;
    colors[i * 3 + 1] = color.g;
    colors[i * 3 + 2] = color.b;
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

  // Warm crimson ambient nebula core
  const innerGeom = new THREE.SphereGeometry(22, 24, 24);
  const innerMat = new THREE.MeshBasicMaterial({
    color: 0x4a0a14,
    transparent: true,
    opacity: 0.45,
    blending: THREE.AdditiveBlending,
  });
  const innerCore = new THREE.Mesh(innerGeom, innerMat);
  coreScene.add(innerCore);

  animateCore();
}

function animateCore() {
  requestAnimationFrame(animateCore);
  if (!coreParticles || !coreRenderer || !coreScene || !coreCamera) return;

  if (state.currentAgentState === "THINKING") {
    coreParticles.rotation.y += 0.04;
    coreParticles.rotation.x += 0.02;
  } else if (state.currentAgentState === "EXECUTING") {
    coreParticles.rotation.y += 0.02;
  } else {
    coreParticles.rotation.y += 0.005;
  }

  coreRenderer.render(coreScene, coreCamera);
}

// =========================================================
// 3. SPEECH RECOGNITION & VOICE INPUT
// =========================================================
export function initSpeechRecognition(onCommand) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) return;

  recognition = new SpeechRec();
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.lang = "en-US";

  recognition.onstart = () => {
    state.isListening = true;
    updateVoiceButtonUI(true);
    updateAgentState("LISTENING");
  };

  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    if (transcript && onCommand) {
      onCommand(transcript);
    }
  };

  recognition.onerror = () => {
    state.isListening = false;
    updateVoiceButtonUI(false);
    updateAgentState("STANDBY");
  };

  recognition.onend = () => {
    state.isListening = false;
    updateVoiceButtonUI(false);
    if (state.currentAgentState === "LISTENING") {
      updateAgentState("STANDBY");
    }
  };
}

export function toggleVoiceInput() {
  stopAnyActiveSpeech();
  if (!recognition) return;
  if (state.isListening) {
    recognition.stop();
  } else {
    playSciFiSound("activate");
    recognition.start();
  }
}

function updateVoiceButtonUI(listening) {
  const startAiBtn = document.getElementById("start-ai-btn");
  const voiceToggle = document.getElementById("voice-input-toggle");
  if (startAiBtn) {
    if (listening) {
      startAiBtn.classList.add("recording");
      startAiBtn.style.borderColor = "#00e5ff";
      startAiBtn.style.color = "#00e5ff";
    } else {
      startAiBtn.classList.remove("recording");
      startAiBtn.style.borderColor = "#ff2a4b";
      startAiBtn.style.color = "#ff2a4b";
    }
  }
  if (voiceToggle) {
    if (listening) {
      voiceToggle.classList.add("recording");
    } else {
      voiceToggle.classList.remove("recording");
    }
  }
}

// =========================================================
// 4. NEURAL TEXT-TO-SPEECH
// =========================================================
export async function speakVoice(text) {
  if (!text) return;
  stopAnyActiveSpeech();

  // Try Neural TTS API endpoint
  try {
    const res = await fetch("/api/voice/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text }),
    });

    if (res.ok) {
      const blob = await res.blob();
      const audioUrl = URL.createObjectURL(blob);
      const audio = new Audio(audioUrl);
      state.activeNeuralAudio = audio;
      audio.play().catch(() => {
        fallbackBrowserTTS(text);
      });
      return;
    }
  } catch (e) {}

  fallbackBrowserTTS(text);
}

function fallbackBrowserTTS(text) {
  if (!window.speechSynthesis) return;
  const clean = text.replace(/[*#`_]/g, "");
  const utterance = new SpeechSynthesisUtterance(clean);
  utterance.rate = state.currentEmotion.rate || 1.0;
  utterance.pitch = state.currentEmotion.pitch || 0.95;
  window.speechSynthesis.speak(utterance);
}
