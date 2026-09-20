// =========================================================
// STONIC AI / JARVIS OS - ENTERPRISE COMMAND CENTER v4.0
// MODULAR COMPONENT ORCHESTRATOR
// =========================================================

import {
  state,
  playSciFiSound,
  stopAnyActiveSpeech,
  toggleSFX,
} from "./modules/state.js";
import {
  appendChatMessage,
  initConsoleTabs,
  initAgentSwitcher,
} from "./modules/chat_terminal.js";
import { connectWS, sendCommand, syncCircuits } from "./modules/websocket.js";
import {
  drawMindCircuits,
  initCoreVisualizer,
  initSpeechRecognition,
  toggleVoiceInput,
  pushToTalkStart,
  pushToTalkStop,
  speakVoice,
  fallbackBrowserTTS,
  startAiWithGreeting,
} from "./modules/voice_assistant.js";
import {
  setupCircuitModals,
  renderMemoryItems,
  renderSkillsMatrix,
} from "./modules/circuit_modals.js";
import { initGlobe, initNewsOverlay } from "./modules/globe.js";
import {
  initAgentTown,
  triggerTownSpeech,
  updateTownBadges,
  triggerTeamCollaborationWorkflow,
  openAgentMissionDrawer,
  closeAgentMissionDrawer,
} from "./modules/agent_town.js";
import { initWhiteboard } from "./modules/whiteboard.js";
import {
  initPhoneControl,
  setupPhoneTapHandler,
} from "./modules/phone_control.js";
import { initCameraControl } from "./modules/camera_control.js";
import { initCodeRunner } from "./modules/code_runner.js";
import { initCommunicationHub } from "./modules/communication.js";
import { initMediaLink } from "./modules/media_link.js";
import {
  initAnalyticsDashboard,
  initReportsGenerator,
} from "./modules/analytics_reports.js";
import { setupProcessManager } from "./modules/process_manager.js";
import {
  initCommandPalette,
  openCommandPalette,
} from "./modules/command_palette.js";
import { initThemeAndAccessibility, applyTheme } from "./modules/theme.js";
import { initLayoutManager } from "./modules/layout_manager.js";
import { initHudFx } from "./modules/hud_fx.js";
import { initSettingsPanel } from "./modules/settings_panel.js";

const COMMAND_SUGGESTIONS = [
  "system info",
  "check phone",
  "unlock phone",
  "open firefox",
  "open code",
  "list files",
  "run ",
  "send whatsapp to ",
  "take screenshot",
  "play music",
  "pause music",
  "organize downloads",
  "check processes",
  "show tasks",
];

const THEMES = [
  "theme-professional",
  "theme-cyberpunk",
  "theme-light",
  "theme-dark",
];
const EMOJIS = [
  "😊",
  "😂",
  "❤️",
  "👍",
  "🎵",
  "🎮",
  "📱",
  "💻",
  "☕",
  "🔥",
  "✨",
  "📁",
  "📸",
  "💬",
];

let commandHistory = [];
let historyIndex = -1;
let wsConnected = false;
let heartbeatInterval = null;
let statusBadgeInterval = null;

function showToast(message, type = "info") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.style.cssText =
      "position:fixed;top:20px;right:20px;z-index:9999;display:flex;flex-direction:column;gap:10px;";
    document.body.appendChild(container);
  }

  const bgColors = {
    success: "#10b981",
    error: "#ef4444",
    info: "#3b82f6",
    warning: "#f59e0b",
    memory:
      "linear-gradient(135deg, rgba(2, 132, 199, 0.95), rgba(13, 148, 136, 0.95))",
  };
  const borderStyle =
    type === "memory"
      ? "border: 1px solid #38bdf8; box-shadow: 0 0 16px rgba(56, 189, 248, 0.4);"
      : "box-shadow: 0 4px 12px rgba(0,0,0,0.3);";
  const toast = document.createElement("div");
  toast.style.cssText = `background:${bgColors[type] || bgColors.info};color:#fff;padding:12px 20px;border-radius:8px;${borderStyle}font-family:system-ui,sans-serif;font-size:13px;font-weight:500;min-width:260px;max-width:420px;animation:slideInRight 0.3s ease-out;cursor:pointer;transition:opacity 0.3s,transform 0.3s;`;
  toast.textContent = message;
  toast.title = "Click to dismiss";

  toast.addEventListener("click", () => dismissToast(toast));
  container.appendChild(toast);

  setTimeout(() => dismissToast(toast), 4000);
}

function dismissToast(toast) {
  if (toast && toast.parentNode) {
    toast.style.opacity = "0";
    toast.style.transform = "translateX(100%)";
    setTimeout(() => toast.parentNode?.removeChild(toast), 300);
  }
}

function initLiveClock() {
  const clockEl = document.getElementById("live-clock");
  if (!clockEl) return;

  function updateClock() {
    const now = new Date();
    clockEl.textContent = now.toLocaleTimeString("en-US", { hour12: false });
  }
  updateClock();
  setInterval(updateClock, 1000);
}

function initThemeToggle() {
  const savedTheme = localStorage.getItem("jarvis-theme");
  if (savedTheme && THEMES.includes(savedTheme)) {
    document.body.classList.remove(...THEMES);
    document.body.classList.add(savedTheme);
  }

  const themeBtn =
    document.getElementById("theme-toggle-btn") ||
    document.getElementById("theme-toggle");
  if (!themeBtn) return;

  themeBtn.addEventListener("click", () => {
    const currentTheme =
      THEMES.find((t) => document.body.classList.contains(t)) || THEMES[0];
    const currentIndex = THEMES.indexOf(currentTheme);
    const nextIndex = (currentIndex + 1) % THEMES.length;
    const nextTheme = THEMES[nextIndex];

    document.body.classList.remove(...THEMES);
    document.body.classList.add(nextTheme);
    localStorage.setItem("jarvis-theme", nextTheme);
    showToast(`Theme: ${nextTheme.replace("theme-", "")}`, "info");
  });
}

function initOnlineStatus() {
  const statusBadge = document.getElementById("connection-status");
  if (!statusBadge) return { updateStatus: () => {} };

  function updateStatus(online) {
    if (statusBadge) {
      wsConnected = online;
      if (online) {
        statusBadge.innerHTML = "● ONLINE";
        statusBadge.style.background = "rgba(16, 185, 129, 0.2)";
        statusBadge.style.color = "#10b981";
      } else {
        statusBadge.innerHTML = "● OFFLINE";
        statusBadge.style.background = "rgba(239, 68, 68, 0.2)";
        statusBadge.style.color = "#ef4444";
      }
    }
  }

  window.wsConnectionChange = (connected) => {
    updateStatus(connected);
    if (connected) {
      showToast("Connected to server", "success");
    } else {
      showToast("Connection lost", "error");
    }
  };

  updateStatus(false);

  heartbeatInterval = setInterval(() => {
    if (window.ws && window.ws.readyState === WebSocket.OPEN) {
      try {
        window.ws.send(JSON.stringify({ type: "ping" }));
      } catch (e) {
        updateStatus(false);
      }
    } else {
      updateStatus(false);
    }
  }, 30000);

  return { updateStatus };
}

function initAgentBadgeClicks() {
  const badges = [
    {
      id: "badge-alice",
      agent: "ALICE",
      taskPrompt: "alice: start the project planning workflow",
    },
    {
      id: "badge-bob",
      agent: "BOB",
      taskPrompt: "bob: run system diagnostics",
    },
    {
      id: "badge-carol",
      agent: "CAROL",
      taskPrompt: "carol: generate the weekly report",
    },
    {
      id: "badge-dave",
      agent: "DAVE",
      taskPrompt: "dave: check all system logs",
    },
  ];

  badges.forEach(({ id, agent, taskPrompt }) => {
    const badge = document.getElementById(id);
    if (badge) {
      badge.style.cursor = "pointer";
      badge.addEventListener("click", () => {
        // Automatically activate Agents Tab
        const tabAgentsBtn = document.getElementById("tab-btn-agents");
        if (tabAgentsBtn) tabAgentsBtn.click();

        // Select the specific agent chip
        const chip = document.querySelector(
          `.agent-chip[data-agent="${agent}"]`,
        );
        if (chip) chip.click();

        const agentInput = document.getElementById("command-input-box-agents");
        if (agentInput) {
          agentInput.value = taskPrompt;
          agentInput.focus();
        }
        showToast(`Agent ${agent} selected & prompt staged`, "info");
      });
    }
  });
}

function initCommandAutocomplete() {
  const commandInputBox =
    document.getElementById("command-input-box") ||
    document.getElementById("command-input");
  if (!commandInputBox) return;

  let dropdown = document.getElementById("autocomplete-dropdown");
  if (!dropdown) {
    dropdown = document.createElement("div");
    dropdown.id = "autocomplete-dropdown";
    dropdown.style.cssText =
      "position:absolute;bottom:100%;left:0;right:0;background:#1e293b;border:1px solid #334155;border-radius:8px;max-height:200px;overflow-y:auto;display:none;z-index:1000;box-shadow:0 4px 12px rgba(0,0,0,0.4);";
    commandInputBox.parentElement.style.position = "relative";
    commandInputBox.parentElement.appendChild(dropdown);
  }

  let selectedIndex = -1;

  function showSuggestions(text) {
    if (text.length < 2) {
      dropdown.style.display = "none";
      return;
    }

    const matches = COMMAND_SUGGESTIONS.filter((cmd) =>
      cmd.toLowerCase().startsWith(text.toLowerCase()),
    );

    if (matches.length === 0) {
      dropdown.style.display = "none";
      return;
    }

    dropdown.innerHTML = matches
      .map(
        (cmd, i) =>
          `<div class="autocomplete-item" data-index="${i}" style="padding:10px 15px;cursor:pointer;font-family:system-ui,sans-serif;font-size:14px;color:#e2e8f0;${i === selectedIndex ? "background:#3b82f6;" : ""}">${cmd}</div>`,
      )
      .join("");

    dropdown.querySelectorAll(".autocomplete-item").forEach((item) => {
      item.addEventListener("click", () => {
        commandInputBox.value = item.textContent;
        dropdown.style.display = "none";
        commandInputBox.focus();
      });
      item.addEventListener("mouseenter", () => {
        dropdown.querySelectorAll(".autocomplete-item").forEach((el, idx) => {
          el.style.background =
            idx === parseInt(item.dataset.index) ? "#3b82f6" : "";
        });
      });
    });

    dropdown.style.display = "block";
  }

  commandInputBox.addEventListener("input", (e) => {
    showSuggestions(e.target.value);
    selectedIndex = -1;
  });

  commandInputBox.addEventListener("keydown", (e) => {
    const items = dropdown.querySelectorAll(".autocomplete-item");
    if (dropdown.style.display === "block" && items.length > 0) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        selectedIndex = Math.min(selectedIndex + 1, items.length - 1);
        items.forEach(
          (el, i) =>
            (el.style.background = i === selectedIndex ? "#3b82f6" : ""),
        );
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        selectedIndex = Math.max(selectedIndex - 1, 0);
        items.forEach(
          (el, i) =>
            (el.style.background = i === selectedIndex ? "#3b82f6" : ""),
        );
      } else if (e.key === "Enter" && selectedIndex >= 0) {
        e.preventDefault();
        commandInputBox.value = items[selectedIndex].textContent;
        dropdown.style.display = "none";
      } else if (e.key === "Enter") {
        dropdown.style.display = "none";
      } else if (e.key === "Escape") {
        dropdown.style.display = "none";
      }
    }
  });

  commandInputBox.addEventListener("blur", () => {
    setTimeout(() => {
      dropdown.style.display = "none";
    }, 200);
  });
}

function initEmojiPicker() {
  const commandInputBox =
    document.getElementById("command-input-box") ||
    document.getElementById("command-input");
  if (!commandInputBox) return;

  let emojiBtn = document.getElementById("emoji-picker-btn");
  if (!emojiBtn) {
    const inputWrapper = document.querySelector(
      ".input-wrapper, .command-input-wrapper, #command-input",
    )?.parentElement;
    if (inputWrapper) {
      emojiBtn = document.createElement("button");
      emojiBtn.id = "emoji-picker-btn";
      emojiBtn.innerHTML = "😀";
      emojiBtn.title = "Insert Emoji";
      emojiBtn.type = "button";
      emojiBtn.style.cssText =
        "background:none;border:none;font-size:18px;cursor:pointer;padding:5px;";
      inputWrapper.appendChild(emojiBtn);
    }
  }

  let emojiPopup = document.getElementById("emoji-popup");

  function showEmojiPopup() {
    if (!emojiPopup) {
      emojiPopup = document.createElement("div");
      emojiPopup.id = "emoji-popup";
      emojiPopup.style.cssText =
        "position:absolute;bottom:100%;left:0;background:#1e293b;border:1px solid #334155;border-radius:8px;padding:10px;display:grid;grid-template-columns:repeat(7,1fr);gap:5px;z-index:1001;box-shadow:0 4px 12px rgba(0,0,0,0.4);";
      emojiPopup.innerHTML = EMOJIS.map(
        (emoji) =>
          `<button class="emoji-item" style="background:none;border:none;font-size:20px;cursor:pointer;padding:5px;border-radius:4px;" title="${emoji}">${emoji}</button>`,
      ).join("");
      emojiBtn.parentElement.style.position = "relative";
      emojiBtn.parentElement.appendChild(emojiPopup);

      emojiPopup.querySelectorAll(".emoji-item").forEach((btn) => {
        btn.addEventListener("click", () => {
          const emoji = btn.textContent;
          const start = commandInputBox.selectionStart;
          const end = commandInputBox.selectionEnd;
          commandInputBox.value =
            commandInputBox.value.slice(0, start) +
            emoji +
            commandInputBox.value.slice(end);
          commandInputBox.selectionStart = commandInputBox.selectionEnd =
            start + emoji.length;
          commandInputBox.focus();
          emojiPopup.style.display = "none";
        });
      });
    }
    emojiPopup.style.display =
      emojiPopup.style.display === "none" ? "grid" : "none";
  }

  emojiBtn?.addEventListener("click", (e) => {
    e.preventDefault();
    showEmojiPopup();
  });

  document.addEventListener("click", (e) => {
    if (
      emojiPopup &&
      !emojiBtn.contains(e.target) &&
      !emojiPopup.contains(e.target)
    ) {
      emojiPopup.style.display = "none";
    }
  });
}

function initKeyboardShortcuts() {
  const commandInputBox =
    document.getElementById("command-input-box") ||
    document.getElementById("command-input");

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && commandInputBox) {
      commandInputBox.value = "";
      commandInputBox.blur();
    }

    if (e.ctrlKey && e.key === "k") {
      e.preventDefault();
      if (commandInputBox) {
        commandInputBox.focus();
        commandInputBox.select();
      }
    }
  });

  if (commandInputBox) {
    commandInputBox.addEventListener("keydown", (e) => {
      if (e.key === "ArrowUp" && !e.shiftKey && !e.ctrlKey) {
        e.preventDefault();
        if (commandHistory.length > 0) {
          if (historyIndex === -1) {
            historyIndex = commandHistory.length - 1;
          } else if (historyIndex > 0) {
            historyIndex--;
          }
          commandInputBox.value = commandHistory[historyIndex] || "";
          commandInputBox.selectionStart = commandInputBox.selectionEnd =
            commandInputBox.value.length;
        }
      }

      if (e.key === "ArrowDown" && !e.shiftKey && !e.ctrlKey) {
        e.preventDefault();
        if (historyIndex !== -1 && historyIndex < commandHistory.length - 1) {
          historyIndex++;
          commandInputBox.value = commandHistory[historyIndex] || "";
        } else {
          historyIndex = commandHistory.length;
          commandInputBox.value = "";
        }
      }
    });

    const originalKeydown = commandInputBox.onkeydown;
    commandInputBox.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        const cmd = commandInputBox.value.trim();
        if (cmd && !commandHistory.includes(cmd)) {
          commandHistory.push(cmd);
          if (commandHistory.length > 50) commandHistory.shift();
        }
        historyIndex = commandHistory.length;
      }
    });
  }
}

function addStyles() {
  if (document.getElementById("dashboard-ui-styles")) return;
  const style = document.createElement("style");
  style.id = "dashboard-ui-styles";
  style.textContent = `
    @keyframes slideInRight {
      from { opacity: 0; transform: translateX(100%); }
      to { opacity: 1; transform: translateX(0); }
    }
    #autocomplete-dropdown::-webkit-scrollbar { width: 6px; }
    #autocomplete-dropdown::-webkit-scrollbar-track { background: #1e293b; }
    #autocomplete-dropdown::-webkit-scrollbar-thumb { background: #475569; border-radius: 3px; }
    #autocomplete-dropdown::-webkit-scrollbar-thumb:hover { background: #64748b; }
  `;
  document.head.appendChild(style);
}

function init() {
  console.log(
    "Jarvis OS Command Center v4.0: Initializing Modular Architecture...",
  );

  addStyles();
  const safeRun = (name, fn) => {
    try {
      fn();
    } catch (err) {
      console.error(`[Init Warning] ${name} initialization failed:`, err);
    }
  };

  safeRun("Styles", addStyles);

  const callbacks = {
    onSpeakVoice: speakVoice,
    onFallbackTTS: fallbackBrowserTTS,
    onTownSpeech: triggerTownSpeech,
    onCircuitsUpdated: (circuits) => {
      renderMemoryItems();
      renderSkillsMatrix();
    },
    onSubAgentsUpdated: updateTownBadges,
    onTeamCollaboration: triggerTeamCollaborationWorkflow,
  };

  // 1. Core State & Theme
  safeRun("Theme & Accessibility", initThemeAndAccessibility);

  // 2. Real-time WebSocket Connectivity
  safeRun("WebSocket Connectivity", () => connectWS(callbacks));

  // 3. Voice Assistant & Exact HUD Mockup
  safeRun("Core Visualizer", initCoreVisualizer);
  safeRun("Mind Circuits", drawMindCircuits);
  safeRun("Speech Recognition", () => {
    initSpeechRecognition((cmd, targetAgent, audioTelemetry) => {
      sendCommand(cmd, callbacks, targetAgent, audioTelemetry);
    });
  });

  // 4. 3D Headquarters & Satellite Earth
  safeRun("Agent Town", initAgentTown);
  safeRun("3D Globe", initGlobe);
  safeRun("News Overlay", initNewsOverlay);

  // 5. Collaborative Canvas & Execution Tools
  safeRun("Whiteboard", initWhiteboard);
  safeRun("Code Runner", () => initCodeRunner(triggerTownSpeech));
  safeRun("Comm Hub", () =>
    initCommunicationHub((cmd) => sendCommand(cmd, callbacks)),
  );
  safeRun("Media Link", () =>
    initMediaLink((cmd) => sendCommand(cmd, callbacks)),
  );
  safeRun("Phone Control", () => initPhoneControl());
  safeRun("Camera Control", () => initCameraControl());

  // 6. Analytics, Reports & Task Monitoring
  safeRun("Analytics", initAnalyticsDashboard);
  safeRun("Reports", initReportsGenerator);
  safeRun("Process Manager", setupProcessManager);
  safeRun("Circuit Modals", () =>
    setupCircuitModals((cmd) => sendCommand(cmd, callbacks), syncCircuits),
  );

  // 7. UI Enhancements
  safeRun("Live Clock", initLiveClock);
  safeRun("Theme Toggle", initThemeToggle);
  safeRun("Online Status", initOnlineStatus);
  safeRun("Agent Badges", initAgentBadgeClicks);
  safeRun("Command Autocomplete", initCommandAutocomplete);
  safeRun("Emoji Picker", initEmojiPicker);
  safeRun("Keyboard Shortcuts", initKeyboardShortcuts);

  // Next-Gen Sci-Fi HUD FX Layer (Level 3: waveform, wake-word orb, timeline, ripples)
  safeRun("HUD FX", initHudFx);

  // Settings Suite — Soul evolution, Memory browser, Skills manager, Risk levels
  safeRun("Settings Suite", initSettingsPanel);

  // Next-Gen Sci-Fi Systems (v5.0)
  safeRun("Command Palette", () => initCommandPalette(sendCommand));
  safeRun("Telemetry Gauges", initTelemetryGauges);
  safeRun("Fullscreen Panels", setupFullscreenPanels);
  safeRun("SFX Toggle", setupSFXToggle);
  safeRun("Mission Drawer", () => setupAgentMissionDrawerHandlers(sendCommand));

  document
    .getElementById("btn-open-palette")
    ?.addEventListener("click", openCommandPalette);

  // Next-Gen Sci-Fi Cockpit Modes & Dynamic Telemetry
  safeRun("Layout Manager", initLayoutManager);

  // Top Titlebar Quick Omnibar Actions
  document
    .getElementById("btn-open-palette-tb")
    ?.addEventListener("click", openCommandPalette);
  document
    .getElementById("btn-open-memory-tb")
    ?.addEventListener("click", () => {
      renderMemoryItems();
      const m = document.getElementById("modal-memory");
      if (m) m.style.display = "flex";
    });
  document
    .getElementById("btn-open-whiteboard-tb")
    ?.addEventListener("click", () => {
      const m = document.getElementById("modal-whiteboard");
      if (m) m.style.display = "flex";
    });

  // 8. Console Dual-Tab System & Dedicated Agent Switcher
  safeRun("Console Tabs", initConsoleTabs);
  safeRun("Agent Switcher", () => {
    initAgentSwitcher((prompt, agent) => {
      sendCommand(prompt, callbacks, agent);
    });
  });

  // 9. Command Input & Voice Event Handlers (Voice Tab - Stonic Core)
  const commandInputBox = document.getElementById("command-input-box");
  const sendCommandBtn = document.getElementById("send-command-btn");
  const startAiBtn = document.getElementById("start-ai-btn");
  const voiceInputToggle = document.getElementById("voice-input-toggle");

  // Window controls (titlebar)
  document.querySelector(".win-min")?.addEventListener("click", () => {
    document.querySelector(".main-grid")?.scrollIntoView({ behavior: "smooth" });
  });
  document.querySelector(".win-max")?.addEventListener("click", () => {
    document.documentElement.requestFullscreen?.().catch(() => {});
  });
  document.querySelector(".win-close")?.addEventListener("click", () => {
    if (document.fullscreenElement) document.exitFullscreen?.();
    else window.close();
  });

  function handleVoiceSend() {
    if (!commandInputBox) return;
    const text = commandInputBox.value.trim();
    if (text) {
      sendCommand(text, callbacks, "STONIC");
      commandInputBox.value = "";
    }
  }

  sendCommandBtn?.addEventListener("click", (e) => {
    e.preventDefault();
    handleVoiceSend();
  });

  commandInputBox?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleVoiceSend();
    }
  });

  startAiBtn?.addEventListener("click", () => {
    state.activeConsoleTab = "voice";
    startAiWithGreeting();
  });
  voiceInputToggle?.addEventListener("click", () => {
    state.activeConsoleTab = "voice";
    toggleVoiceInput();
  });
  // Push-to-Talk: hold mic button to talk
  voiceInputToggle?.addEventListener("mousedown", (e) => {
    e.preventDefault();
    state.activeConsoleTab = "voice";
    pushToTalkStart();
  });
  voiceInputToggle?.addEventListener("mouseup", () => pushToTalkStop());
  voiceInputToggle?.addEventListener("mouseleave", () => pushToTalkStop());

  // 10. Agent Direct Messaging Handlers (Agents Tab)
  const agentInputBox = document.getElementById("command-input-box-agents");
  const sendAgentBtn = document.getElementById("send-agent-command-btn");
  const agentVoiceBtn = document.getElementById("agent-voice-input-btn");

  function handleAgentSend() {
    if (!agentInputBox) return;
    const text = agentInputBox.value.trim();
    if (text) {
      sendCommand(text, callbacks, state.selectedAgent || "ALICE");
      agentInputBox.value = "";
    }
  }

  sendAgentBtn?.addEventListener("click", (e) => {
    e.preventDefault();
    handleAgentSend();
  });

  agentInputBox?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleAgentSend();
    }
  });

  agentVoiceBtn?.addEventListener("click", () => {
    state.activeConsoleTab = "agents";
    toggleVoiceInput();
  });

  document
    .getElementById("media-play-quick-btn")
    ?.addEventListener("click", () => {
      sendCommand("play media", callbacks, "STONIC");
    });

  // Responsive Layout Resizing
  window.addEventListener("resize", () => {
    drawMindCircuits();
  });

  // Initial draw safety delay to ensure DOM dimensions are ready
  setTimeout(drawMindCircuits, 500);
}

function initTelemetryGauges() {
  const updateGauges = async () => {
    try {
      const res = await fetch("/api/status");
      const data = await res.json();
      if (!data || !data.agent) return;

      const metrics = data.agent.metrics || {};
      const cpu = Math.round(metrics.cpu_usage || 24);
      const ram = Math.round(metrics.ram_usage || 48);
      const activeNodes =
        metrics.active_nodes ||
        (data.sub_agents ? Object.keys(data.sub_agents).length : 4);

      const cpuOffset = 251.2 * (1 - Math.min(100, Math.max(0, cpu)) / 100);
      const svgCpu = document.getElementById("svg-cpu-fill");
      const valCpu = document.getElementById("telemetry-cpu-val");
      if (svgCpu) svgCpu.style.strokeDashoffset = cpuOffset;
      if (valCpu) valCpu.textContent = `${cpu}%`;

      const ramOffset = 251.2 * (1 - Math.min(100, Math.max(0, ram)) / 100);
      const svgRam = document.getElementById("svg-ram-fill");
      const valRam = document.getElementById("telemetry-ram-val");
      const subRam = document.getElementById("telemetry-ram-sub");
      if (svgRam) svgRam.style.strokeDashoffset = ramOffset;
      if (valRam) valRam.textContent = `${ram}%`;
      if (subRam) subRam.textContent = `${ram}% Utilized // Nominal`;

      const svgNodes = document.getElementById("svg-nodes-fill");
      const valNodes = document.getElementById("telemetry-nodes-val");
      if (svgNodes) svgNodes.style.strokeDashoffset = 0;
      if (valNodes) valNodes.textContent = `${activeNodes} / 4`;

      const valLatency = document.getElementById("telemetry-latency-val");
      const svgLatency = document.getElementById("svg-latency-fill");
      const lat = Math.floor(Math.random() * 6) + 8;
      if (valLatency) valLatency.textContent = `${lat} ms`;
      if (svgLatency)
        svgLatency.style.strokeDashoffset = 251.2 * (1 - lat / 100);
    } catch (e) {}
  };

  updateGauges();
  setInterval(updateGauges, 4000);
}

function setupFullscreenPanels() {
  document.querySelectorAll(".btn-card-fullscreen").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const card = btn.closest(".hud-card");
      if (!card) return;

      const isFs = card.classList.toggle("card-fullscreen");
      const icon = btn.querySelector("i");
      if (icon) {
        icon.className = isFs ? "fas fa-compress" : "fas fa-expand";
      }
      playSciFiSound(isFs ? "activate" : "response");
    });
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      document.querySelectorAll(".hud-card.card-fullscreen").forEach((card) => {
        card.classList.remove("card-fullscreen");
        const btn = card.querySelector(".btn-card-fullscreen i");
        if (btn) btn.className = "fas fa-expand";
      });
    }
  });
}

function setupSFXToggle() {
  const btn = document.getElementById("btn-sfx-toggle");
  if (!btn) return;

  const updateBtn = () => {
    btn.innerHTML = state.sfxEnabled
      ? '<i class="fas fa-volume-up"></i> SFX'
      : '<i class="fas fa-volume-mute"></i> MUTE';
    btn.style.opacity = state.sfxEnabled ? "1" : "0.5";
  };

  updateBtn();

  btn.addEventListener("click", () => {
    const enabled = toggleSFX();
    updateBtn();
    if (enabled) playSciFiSound("activate");
    showToast(enabled ? "Sci-Fi Sound FX Enabled" : "Audio Muted", "info");
  });
}

function setupAgentMissionDrawerHandlers(onSendCommand) {
  const btnClose = document.getElementById("btn-close-mission-drawer");
  const btnDispatch = document.getElementById("btn-dispatch-mission");
  const taskInput = document.getElementById("drawer-task-input");
  const nameEl = document.getElementById("drawer-agent-name");

  btnClose?.addEventListener("click", closeAgentMissionDrawer);

  btnDispatch?.addEventListener("click", () => {
    const task = taskInput?.value.trim();
    const agentName = (nameEl?.textContent || "ALICE").toUpperCase();
    if (!task) {
      showToast("Please enter a mission directive.", "error");
      return;
    }
    closeAgentMissionDrawer();
    playSciFiSound("response");

    // Automatically activate Agents Tab and select the specific agent
    const tabAgentsBtn = document.getElementById("tab-btn-agents");
    if (tabAgentsBtn) tabAgentsBtn.click();
    const chip = document.querySelector(
      `.agent-chip[data-agent="${agentName}"]`,
    );
    if (chip) chip.click();

    showToast(`Mission dispatched to ${agentName}`, "success");
    onSendCommand(`${agentName}: ${task}`, {}, agentName);
  });
}

window.addEventListener("DOMContentLoaded", init);

window.showToast = showToast;
