// =========================================================
// STONIC AI / JARVIS OS - ENTERPRISE COMMAND CENTER v4.0
// MODULAR COMPONENT ORCHESTRATOR
// =========================================================

import { state, playSciFiSound, stopAnyActiveSpeech } from "./modules/state.js";
import { initThemeAndAccessibility } from "./modules/theme.js";
import { appendChatMessage } from "./modules/chat_terminal.js";
import { connectWS, sendCommand, syncCircuits } from "./modules/websocket.js";
import {
  drawMindCircuits,
  initCoreVisualizer,
  initSpeechRecognition,
  toggleVoiceInput,
  speakVoice,
} from "./modules/voice_assistant.js";
import {
  setupCircuitModals,
  renderMemoryItems,
  renderSkillsMatrix,
} from "./modules/circuit_modals.js";
import { initGlobe } from "./modules/globe.js";
import {
  initAgentTown,
  triggerTownSpeech,
  updateTownBadges,
  triggerTeamCollaborationWorkflow,
} from "./modules/agent_town.js?v=4.2";
import { initWhiteboard } from "./modules/whiteboard.js";
import { initCodeRunner } from "./modules/code_runner.js";
import { initCommunicationHub } from "./modules/communication.js";
import { initMediaLink } from "./modules/media_link.js";
import {
  initAnalyticsDashboard,
  initReportsGenerator,
} from "./modules/analytics_reports.js";
import { setupProcessManager } from "./modules/process_manager.js";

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

  const toast = document.createElement("div");
  const bgColors = {
    success: "#10b981",
    error: "#ef4444",
    info: "#3b82f6",
    warning: "#f59e0b",
  };
  toast.style.cssText = `background:${bgColors[type] || bgColors.info};color:#fff;padding:12px 20px;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,0.3);font-family:system-ui,sans-serif;font-size:14px;min-width:250px;max-width:350px;animation:slideInRight 0.3s ease-out;cursor:pointer;transition:opacity 0.3s,transform 0.3s;`;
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
  let clockEl = document.getElementById("live-clock");
  if (!clockEl) {
    const titlebar = document.querySelector(
      ".titlebar, .jarvis-titlebar, header",
    );
    if (titlebar) {
      clockEl = document.createElement("span");
      clockEl.id = "live-clock";
      clockEl.style.cssText =
        "margin-left:auto;font-family:monospace;font-size:14px;opacity:0.8;padding:0 15px;";
      titlebar.appendChild(clockEl);
    }
  }

  function updateClock() {
    if (clockEl) {
      const now = new Date();
      clockEl.textContent = now.toLocaleTimeString("en-US", { hour12: false });
    }
  }
  updateClock();
  setInterval(updateClock, 1000);
}

function initThemeToggle() {
  let themeBtn = document.getElementById("theme-toggle-btn");
  if (!themeBtn) {
    const titlebar = document.querySelector(
      ".titlebar, .jarvis-titlebar, header",
    );
    if (titlebar) {
      themeBtn = document.createElement("button");
      themeBtn.id = "theme-toggle-btn";
      themeBtn.innerHTML = "🎨";
      themeBtn.title = "Toggle Theme";
      themeBtn.style.cssText =
        "background:none;border:none;color:inherit;font-size:18px;cursor:pointer;padding:5px 10px;border-radius:4px;transition:background 0.2s;";
      const existingClock = document.getElementById("live-clock");
      if (existingClock) {
        existingClock.parentNode.insertBefore(
          themeBtn,
          existingClock.nextSibling,
        );
      } else {
        titlebar.appendChild(themeBtn);
      }
    }
  }

  const savedTheme = localStorage.getItem("jarvis-theme");
  if (savedTheme && THEMES.includes(savedTheme)) {
    document.body.classList.remove(...THEMES);
    document.body.classList.add(savedTheme);
  }

  themeBtn?.addEventListener("click", () => {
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
  let statusBadge = document.getElementById("connection-status");
  if (!statusBadge) {
    const titlebar = document.querySelector(
      ".titlebar, .jarvis-titlebar, header",
    );
    if (titlebar) {
      statusBadge = document.createElement("span");
      statusBadge.id = "connection-status";
      statusBadge.style.cssText =
        "display:inline-flex;align-items:center;gap:5px;padding:4px 10px;border-radius:12px;font-size:12px;font-weight:600;margin-left:10px;";
      titlebar.insertBefore(statusBadge, titlebar.firstChild);
    }
  }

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
      taskPrompt: "alice: start the project planning workflow",
    },
    { id: "badge-bob", taskPrompt: "bob: run system diagnostics" },
    { id: "badge-carol", taskPrompt: "carol: generate the weekly report" },
    { id: "badge-dave", taskPrompt: "dave: check all system logs" },
  ];

  badges.forEach(({ id, taskPrompt }) => {
    const badge = document.getElementById(id);
    if (badge) {
      badge.style.cursor = "pointer";
      badge.addEventListener("click", () => {
        const commandInputBox =
          document.getElementById("command-input-box") ||
          document.getElementById("command-input");
        if (commandInputBox) {
          commandInputBox.value = taskPrompt;
          commandInputBox.focus();
          showToast(
            `Agent ${id.replace("badge-", "").toUpperCase()} task loaded`,
            "info",
          );
        }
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

  const callbacks = {
    onSpeakVoice: speakVoice,
    onTownSpeech: triggerTownSpeech,
    onCircuitsUpdated: (circuits) => {
      renderMemoryItems();
      renderSkillsMatrix();
    },
    onSubAgentsUpdated: updateTownBadges,
    onTeamCollaboration: triggerTeamCollaborationWorkflow,
  };

  // 1. Core State & Theme
  initThemeAndAccessibility();

  // 2. Real-time WebSocket Connectivity
  connectWS(callbacks);

  // 3. Voice Assistant & Exact HUD Mockup
  initCoreVisualizer();
  drawMindCircuits();
  initSpeechRecognition((cmd) => sendCommand(cmd, callbacks));

  // 4. 3D Headquarters & Satellite Earth
  initAgentTown();
  initGlobe();

  // 5. Collaborative Canvas & Execution Tools
  initWhiteboard();
  initCodeRunner(triggerTownSpeech);
  initCommunicationHub((cmd) => sendCommand(cmd, callbacks));
  initMediaLink((cmd) => sendCommand(cmd, callbacks));

  // 6. Analytics, Reports & Task Monitoring
  initAnalyticsDashboard();
  initReportsGenerator();
  setupProcessManager();
  setupCircuitModals((cmd) => sendCommand(cmd, callbacks), syncCircuits);

  // 7. UI Enhancements
  initLiveClock();
  initThemeToggle();
  const { updateStatus } = initOnlineStatus();
  initAgentBadgeClicks();
  initCommandAutocomplete();
  initEmojiPicker();
  initKeyboardShortcuts();

  // 8. Command Input & Voice Event Handlers
  const commandInputBox =
    document.getElementById("command-input-box") ||
    document.getElementById("command-input");
  const sendCommandBtn =
    document.getElementById("send-command-btn") ||
    document.getElementById("btn-send-cmd");
  const startAiBtn = document.getElementById("start-ai-btn");
  const voiceInputToggle = document.getElementById("voice-input-toggle");

  function handleSend() {
    if (!commandInputBox) return;
    const text = commandInputBox.value.trim();
    if (text) {
      sendCommand(text, callbacks);
      commandInputBox.value = "";
    }
  }

  sendCommandBtn?.addEventListener("click", (e) => {
    e.preventDefault();
    handleSend();
  });

  commandInputBox?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      handleSend();
    }
  });

  startAiBtn?.addEventListener("click", toggleVoiceInput);
  voiceInputToggle?.addEventListener("click", toggleVoiceInput);

  document
    .getElementById("media-play-quick-btn")
    ?.addEventListener("click", () => {
      sendCommand("play media", callbacks);
    });

  // Responsive Layout Resizing
  window.addEventListener("resize", () => {
    drawMindCircuits();
  });

  // Initial draw safety delay to ensure DOM dimensions are ready
  setTimeout(drawMindCircuits, 500);
}

window.addEventListener("DOMContentLoaded", init);

window.showToast = showToast;
