// =========================================================
// AGENT TOWN MODULE (agent_town.js)
// Retro Pixel-Art 2.5D Office Simulation
// =========================================================

import { playSciFiSound } from "./state.js";
import { sendCommand } from "./websocket.js";
import { AGENTS, ROOMS, POI_TRIGGER_POINTS, AGENT_DIALOGUES } from "./agent_town_data.js";
import { getPathTo, updateAgentWalking, updateAllAgents } from "./agent_town_engine.js";

let canvas, ctx;
let animationFrameId = null;
let activeAgentKey = "ALICE";
let simTime = 0;

const DIALOGUE_STATE = {
  lastGlobalUpdate: Date.now(),
  recentTopics: [],
  agentConversations: {},
};

// =========================================================
// EXPORTED FUNCTIONS
// =========================================================

export function initAgentTown() {
  canvas = document.getElementById("town-pixel-canvas");
  if (!canvas) return;
  ctx = canvas.getContext("2d");
  canvas.width = 700;
  canvas.height = 380;
  ctx.imageSmoothingEnabled = false;
  setupTopPillsInteraction();
  setupKeyboardInteraction();
  initAgentHoverTooltip();
  renderLoop();
}

export function updateTownBadges(subAgents) {
  const countTag = document.getElementById("resident-count-tag");
  if (countTag && subAgents) {
    const len = Object.keys(subAgents).length || 4;
    countTag.textContent = `${len}/7 seat`;
  }
}

export function setTownCameraTarget() {}

export function triggerTeamCollaborationWorkflow(goal) {
  playSciFiSound("chime");
  const CONF_SEATS = {
    ALICE: { x: 361, y: 240 },
    BOB: { x: 305, y: 283 },
    CAROL: { x: 417, y: 283 },
    DAVE: { x: 361, y: 326 },
  };
  const meetingDuration = 12500;
  const now = Date.now();

  Object.keys(CONF_SEATS).forEach((agentKey) => {
    const agent = AGENTS[agentKey];
    if (!agent) return;
    agent.isSleeping = false;
    agent.currentState = "working";
    agent.status = "collaborating";
    const seat = CONF_SEATS[agentKey];
    const waypoints = getPathTo(agent.x, agent.y, seat.x, seat.y);
    const nextWp = waypoints.shift();
    if (nextWp) { agent.targetX = nextWp.x; agent.targetY = nextWp.y; }
    agent.waypointQueue = waypoints;
    agent.isWalking = true;
    agent.walkSpeed = 1.35;
    agent.poiWaitTimer = now + meetingDuration;
    agent.currentEmote = "⚡";
    agent.emoteTimer = now + 3500;
  });

  triggerTownSpeech("ALICE", `War Room active: "${(goal || "Cluster Sync").substring(0, 32)}..."`, "collaborative");

  setTimeout(() => {
    if (AGENTS.BOB) { AGENTS.BOB.currentEmote = "💻"; AGENTS.BOB.emoteTimer = Date.now() + 3000; }
    playSciFiSound("keystroke");
    triggerTownSpeech("BOB", "Linux kernel and architecture ready. All sub-processes staged.", "collaborative");
  }, 2200);

  setTimeout(() => {
    if (AGENTS.CAROL) { AGENTS.CAROL.currentEmote = "☕"; AGENTS.CAROL.emoteTimer = Date.now() + 3000; }
    playSciFiSound("espresso");
    triggerTownSpeech("CAROL", "Mobile bridge synchronized. Device telemetry streaming nominal.", "collaborative");
  }, 4600);

  setTimeout(() => {
    if (AGENTS.DAVE) { AGENTS.DAVE.currentEmote = "🛡️"; AGENTS.DAVE.emoteTimer = Date.now() + 3000; }
    playSciFiSound("sentry_alert");
    triggerTownSpeech("DAVE", "Perimeter locked. Zero intrusion threats detected. Cleared to execute.", "collaborative");
  }, 7000);

  setTimeout(() => {
    if (AGENTS.ALICE) { AGENTS.ALICE.currentEmote = "💡"; AGENTS.ALICE.emoteTimer = Date.now() + 3500; }
    playSciFiSound("warp_sprint");
    triggerTownSpeech("ALICE", "All nodes synchronized! Commencing mission execution.", "collaborative");
  }, 9500);

  setTimeout(() => {
    Object.keys(CONF_SEATS).forEach((agentKey) => {
      const agent = AGENTS[agentKey];
      if (agent) { agent.status = "idle"; agent.currentEmote = "✨"; agent.emoteTimer = Date.now() + 3000; }
    });
  }, meetingDuration);
}

// =========================================================
// TRIGGER SPEECH
// =========================================================

function triggerTownSpeech(agentKey, speech, type = "normal") {
  const event = new CustomEvent("agent-town-speech", {
    detail: { agentKey, speech, type, timestamp: Date.now() }
  });
  document.dispatchEvent(event);
}

// =========================================================
// BEHAVIOR UPDATE
// =========================================================

function updateAgentBehaviors() {
  for (const [key, agent] of Object.entries(AGENTS)) {
    updateAgentWalking(agent);
    agent.stateTimer += 0.035;
    if (agent.stateTimer > getStateDuration(agent)) {
      transitionToNextState(agent);
      agent.stateTimer = 0;
    }
    updateAgentMood(agent);
  }
  updateAmbientDialogue();
}

function getStateDuration(agent) {
  const baseDuration = 5.0;
  const focusFactor = 1.0 - agent.personality.focus * 0.5;
  const intensityFactor = 0.5 + agent.personality.intensity * 0.5;
  return baseDuration * focusFactor * (0.5 + Math.random() * intensityFactor);
}

function transitionToNextState(agent) {
  const currentIndex = agent.states.indexOf(agent.currentState);
  const nextIndex = (currentIndex + 1 + Math.floor(Math.random() * 2)) % agent.states.length;
  agent.currentState = agent.states[nextIndex];
  agent.state = agent.currentState;
}

function updateAgentMood(agent) {
  if (Math.random() < 0.001) {
    const moods = ["focused", "energetic", "thoughtful", "tired", "vigilant", "playful"];
    const currentIndex = moods.indexOf(agent.mood);
    if (Math.random() < 0.3) {
      const shift = Math.random() < 0.5 ? -1 : 1;
      agent.mood = moods[(currentIndex + shift + moods.length) % moods.length];
    }
  }
}

function updateAmbientDialogue() {
  if (Date.now() - DIALOGUE_STATE.lastGlobalUpdate > 15000) {
    DIALOGUE_STATE.lastGlobalUpdate = Date.now();
    const agentKeys = Object.keys(AGENTS);
    const randomAgentKey = agentKeys[Math.floor(Math.random() * agentKeys.length)];
    if (Math.random() < 0.3) {
      const agent = AGENTS[randomAgentKey];
      triggerTownSpeech(randomAgentKey, agent.speechPool[Math.floor(Math.random() * agent.speechPool.length)], "ambient");
    }
  }
}

function getTimeOfDayContext() {
  const hour = new Date().getHours();
  if (hour < 12) return "morning";
  if (hour < 17) return "afternoon";
  return "evening";
}

function getContextualSpeech(agent, timeContext) {
  return agent.speechPool[Math.floor(Math.random() * agent.speechPool.length)];
}

// =========================================================
// RENDER LOOP
// =========================================================

function renderLoop() {
  simTime += 0.035;
  if (ctx) {
    updateAgentBehaviors();
    drawOfficeFloor();
    drawFurniture();
    drawCharacters();
    drawInteractiveHUD();
    drawAmbientLightingAndWeather();
  }
  animationFrameId = requestAnimationFrame(renderLoop);
}

function drawOfficeFloor() {
  ctx.fillStyle = "#0a0f1a";
  ctx.fillRect(0, 0, 700, 380);
  ctx.fillStyle = "#0e1624";
  ctx.fillRect(30, 130, 640, 2);

  Object.values(ROOMS).forEach(room => {
    ctx.fillStyle = "rgba(15, 23, 42, 0.6)";
    ctx.fillRect(room.x, room.y, room.w, room.h);
    ctx.strokeStyle = "rgba(99, 102, 241, 0.15)";
    ctx.strokeRect(room.x, room.y, room.w, room.h);
    ctx.fillStyle = "rgba(148, 163, 184, 0.4)";
    ctx.font = "8px monospace";
    ctx.fillText(room.label, room.x + 5, room.y + 12);
  });
}

function drawFurniture() {
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(80, 60, 50, 30);
  ctx.fillRect(140, 60, 50, 30);
  ctx.fillRect(170, 240, 50, 30);
  ctx.fillRect(490, 260, 50, 30);
  ctx.fillRect(300, 300, 50, 30);
}

function drawCharacters() {
  Object.values(AGENTS).forEach(agent => {
    drawPixelHuman(agent);
  });
}

function drawPixelHuman(agent) {
  const x = Math.round(agent.x);
  const y = Math.round(agent.y);
  const facing = agent.facing || 1;

  ctx.fillStyle = agent.skinColor;
  ctx.fillRect(x - 3, y - 12, 6, 6);
  ctx.fillStyle = agent.hairColor;
  ctx.fillRect(x - 3, y - 14, 6, 3);
  ctx.fillStyle = agent.shirtColor;
  ctx.fillRect(x - 4, y - 6, 8, 8);
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(x - 4, y + 2, 3, 6);
  ctx.fillRect(x + 1, y + 2, 3, 6);

  if (agent.isWalking) {
    const legOffset = Math.sin(agent.walkCycle * 2) * 2;
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(x - 4, y + 2 + legOffset, 3, 6 - legOffset);
    ctx.fillRect(x + 1, y + 2 - legOffset, 3, 6 + legOffset);
  }

  drawPixelEmoteBubble(agent, x, y);
}

function drawPixelEmoteBubble(agent, x, y) {
  let emote = null;
  const now = Date.now();

  if (agent.status === "executing") emote = "⚡";
  else if (agent.currentEmote && (!agent.emoteTimer || now < agent.emoteTimer)) emote = agent.currentEmote;
  else if (agent.currentState === "sleeping" && agent.isSleeping) emote = "😴";
  else if (agent.currentState === "thinking") emote = "💡";
  else if (agent.currentState === "debugging") emote = "🐛";
  else if (agent.currentState === "collaborating") emote = "💬";

  if (!emote) return;

  const floatY = y + Math.sin(simTime * 4.5) * 2;
  ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
  ctx.beginPath();
  ctx.arc(x, floatY - 20, 10, 0, Math.PI * 2);
  ctx.fill();
  ctx.font = "10px serif";
  ctx.textAlign = "center";
  ctx.fillText(emote, x, floatY - 17);
  ctx.textAlign = "left";
}

function drawInteractiveHUD() {
  ctx.fillStyle = "rgba(99, 102, 241, 0.7)";
  ctx.font = "bold 9px monospace";
  ctx.fillText(`[ Active: ${activeAgentKey} ]`, 10, 375);
}

function drawAmbientLightingAndWeather() {
  const hour = new Date().getHours();
  if (hour >= 20 || hour < 6) {
    ctx.fillStyle = "rgba(4, 9, 26, 0.45)";
    ctx.fillRect(0, 0, 700, 380);
  }
}

// =========================================================
// INTERACTION SETUP
// =========================================================

function setupTopPillsInteraction() {
  document.querySelectorAll(".pixel-face-card").forEach(card => {
    card.addEventListener("click", () => {
      const key = card.getAttribute("data-agent");
      if (AGENTS[key]) {
        activeAgentKey = key;
        document.querySelectorAll(".pixel-face-card").forEach(c => {
          c.classList.toggle("active", c.getAttribute("data-agent") === key);
        });
        interactWithActiveAgent();
      }
    });
  });
}

function setupKeyboardInteraction() {
  document.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && document.activeElement?.id === "town-chat-input") {
      const input = document.getElementById("town-chat-input");
      if (input?.value.trim()) {
        triggerTownSpeech(activeAgentKey, input.value.trim());
        input.value = "";
      }
    }
  });
}

function initAgentHoverTooltip() {
  if (!canvas) return;
  canvas.addEventListener("click", (e) => {
    const rect = canvas.getBoundingClientRect();
    const scaleX = canvas.width / rect.width;
    const scaleY = canvas.height / rect.height;
    const clickX = (e.clientX - rect.left) * scaleX;
    const clickY = (e.clientY - rect.top) * scaleY;

    for (const [key, agent] of Object.entries(AGENTS)) {
      if (Math.hypot(clickX - agent.x, clickY - agent.y) < 25) {
        activeAgentKey = key;
        document.querySelectorAll(".pixel-face-card").forEach(c => {
          c.classList.toggle("active", c.getAttribute("data-agent") === key);
        });
        interactWithActiveAgent();
        return;
      }
    }
  });
}

function interactWithActiveAgent() {
  playSciFiSound("activate");
  const greetings = [
    "Ready for command, sir. What task should I execute?",
    "Autonomous thread online. All systems nominal.",
    "Awaiting next system instruction.",
  ];
  triggerTownSpeech(activeAgentKey, greetings[Math.floor(Math.random() * greetings.length)]);
}
