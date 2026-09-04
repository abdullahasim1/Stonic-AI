// =========================================================
// SPOTLIGHT COMMAND PALETTE MODULE (command_palette.js)
// Ctrl + K / Cmd + K Instant Futuristic Launcher
// =========================================================

import { playSciFiSound } from "./state.js";

let isPaletteOpen = false;
let selectedIndex = 0;
let filteredItems = [];
let sendCommandFn = null;

const PALETTE_ACTIONS = [
  {
    id: "sys-info",
    title: "System Hardware & Network Telemetry",
    category: "System",
    icon: "fa-server",
    badge: "Info",
    action: () => sendCommandFn?.("system info"),
  },
  {
    id: "phone-unlock",
    title: "Unlock Android Device",
    category: "Phone",
    icon: "fa-unlock",
    badge: "ADB",
    action: () => sendCommandFn?.("unlock phone"),
  },
  {
    id: "phone-check",
    title: "Check Phone Notifications & Battery",
    category: "Phone",
    icon: "fa-mobile-alt",
    badge: "ADB",
    action: () => sendCommandFn?.("check phone"),
  },
  {
    id: "screen-shot",
    title: "Capture Screen Vision Analysis",
    category: "Vision",
    icon: "fa-camera",
    badge: "Screen",
    action: () => sendCommandFn?.("take screenshot"),
  },
  {
    id: "task-manager",
    title: "Task Manager & Process Killer",
    category: "System",
    icon: "fa-microchip",
    badge: "Processes",
    action: () => document.getElementById("open-process-btn")?.click(),
  },
  {
    id: "skills-matrix",
    title: "View Active Neural Skills Matrix",
    category: "AI Tools",
    icon: "fa-brain",
    badge: "Skills",
    action: () => document.getElementById("btn-open-skills")?.click(),
  },
  {
    id: "memory-viewer",
    title: "Neural Long-Term Memory Bank",
    category: "AI Memory",
    icon: "fa-database",
    badge: "Memory",
    action: () => document.getElementById("btn-open-memory")?.click(),
  },
  {
    id: "code-runner",
    title: "Execute Python / Script in Code Runner",
    category: "Developer",
    icon: "fa-code",
    badge: "Terminal",
    action: () => {
      document.getElementById("btn-open-code")?.click();
    },
  },
  {
    id: "whiteboard",
    title: "Open Interactive Architectural Whiteboard",
    category: "Canvas",
    icon: "fa-pen-nib",
    badge: "Draw",
    action: () => document.getElementById("btn-open-whiteboard")?.click(),
  },
  {
    id: "comm-hub",
    title: "Communication Hub (WhatsApp, SMS, Dispatch)",
    category: "Connect",
    icon: "fa-comments",
    badge: "Comm",
    action: () => document.getElementById("btn-open-comm-hub")?.click(),
  },
  {
    id: "analytics-reports",
    title: "Executive Audit & Performance Reports",
    category: "Analytics",
    icon: "fa-file-alt",
    badge: "Audit",
    action: () => document.getElementById("btn-open-reports")?.click(),
  },
  {
    id: "agent-alice",
    title: "Assign Workflow Goal to Alice (Orchestrator)",
    category: "Agent Town",
    icon: "fa-robot",
    badge: "Alice",
    action: () => window.openAgentMissionDrawer?.("ALICE"),
  },
  {
    id: "agent-bob",
    title: "Assign Security / Debug Mission to Bob",
    category: "Agent Town",
    icon: "fa-shield-halved",
    badge: "Bob",
    action: () => window.openAgentMissionDrawer?.("BOB"),
  },
  {
    id: "agent-carol",
    title: "Assign Web / Document Research to Carol",
    category: "Agent Town",
    icon: "fa-magnifying-glass",
    badge: "Carol",
    action: () => window.openAgentMissionDrawer?.("CAROL"),
  },
  {
    id: "agent-dave",
    title: "Assign Fullstack Coding Mission to Dave",
    category: "Agent Town",
    icon: "fa-laptop-code",
    badge: "Dave",
    action: () => window.openAgentMissionDrawer?.("DAVE"),
  },
];

export function initCommandPalette(onSendCommand) {
  sendCommandFn = onSendCommand;
  const modal = document.getElementById("command-palette-modal");
  const input = document.getElementById("command-palette-input");
  const resultsContainer = document.getElementById("command-palette-results");
  if (!modal || !input || !resultsContainer) return;

  // Global keydown for Ctrl+K / Cmd+K
  window.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) {
      e.preventDefault();
      toggleCommandPalette();
    } else if (e.key === "Escape" && isPaletteOpen) {
      closeCommandPalette();
    }
  });

  // Close on backdrop click
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeCommandPalette();
  });

  // Filter items as user types
  input.addEventListener("input", () => {
    selectedIndex = 0;
    renderPaletteResults(input.value.trim());
  });

  // Keyboard navigation inside input
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || (e.key === "Tab" && !e.shiftKey)) {
      e.preventDefault();
      if (filteredItems.length > 0) {
        selectedIndex = (selectedIndex + 1) % filteredItems.length;
        updateSelectedHighlight();
      }
    } else if (e.key === "ArrowUp" || (e.key === "Tab" && e.shiftKey)) {
      e.preventDefault();
      if (filteredItems.length > 0) {
        selectedIndex =
          (selectedIndex - 1 + filteredItems.length) % filteredItems.length;
        updateSelectedHighlight();
      }
    } else if (e.key === "Enter") {
      e.preventDefault();
      executeSelectedItem();
    }
  });

  // Initial render
  filteredItems = [...PALETTE_ACTIONS];
}

export function toggleCommandPalette() {
  if (isPaletteOpen) {
    closeCommandPalette();
  } else {
    openCommandPalette();
  }
}

export function openCommandPalette() {
  const modal = document.getElementById("command-palette-modal");
  const input = document.getElementById("command-palette-input");
  if (!modal || !input) return;

  isPaletteOpen = true;
  modal.classList.remove("hidden");
  input.value = "";
  selectedIndex = 0;
  playSciFiSound("activate");
  renderPaletteResults("");
  setTimeout(() => input.focus(), 50);
}

export function closeCommandPalette() {
  const modal = document.getElementById("command-palette-modal");
  if (!modal) return;
  modal.classList.add("hidden");
  isPaletteOpen = false;
}

function renderPaletteResults(query) {
  const container = document.getElementById("command-palette-results");
  if (!container) return;

  if (!query) {
    filteredItems = [...PALETTE_ACTIONS];
  } else {
    const q = query.toLowerCase();
    filteredItems = PALETTE_ACTIONS.filter(
      (item) =>
        item.title.toLowerCase().includes(q) ||
        item.category.toLowerCase().includes(q) ||
        item.badge.toLowerCase().includes(q),
    );

    // If query exists, prepend a custom "Send prompt to Jarvis" action
    filteredItems.unshift({
      id: "custom-prompt",
      title: `Send to Jarvis: "${query}"`,
      category: "Prompt",
      icon: "fa-paper-plane",
      badge: "Direct Run",
      action: () => sendCommandFn?.(query),
    });
  }

  if (filteredItems.length === 0) {
    container.innerHTML = `
      <div class="palette-empty-state">
        <i class="fas fa-radar text-slate-500 text-2xl mb-2"></i>
        <div>No matching tools found. Press Enter to ask Jarvis directly.</div>
      </div>
    `;
    return;
  }

  container.innerHTML = filteredItems
    .map(
      (item, idx) => `
      <div class="palette-item ${idx === selectedIndex ? "selected" : ""}" data-index="${idx}">
        <div class="palette-item-left">
          <div class="palette-icon"><i class="fas ${item.icon}"></i></div>
          <div class="palette-info">
            <div class="palette-title">${escapePalette(item.title)}</div>
            <div class="palette-sub">${item.category}</div>
          </div>
        </div>
        <div class="palette-badge">${item.badge}</div>
      </div>
    `,
    )
    .join("");

  // Attach click listeners to rows
  container.querySelectorAll(".palette-item").forEach((el) => {
    el.addEventListener("click", () => {
      const idx = parseInt(el.getAttribute("data-index"), 10);
      if (!isNaN(idx) && filteredItems[idx]) {
        selectedIndex = idx;
        executeSelectedItem();
      }
    });
  });

  scrollSelectedIntoView();
}

function updateSelectedHighlight() {
  const container = document.getElementById("command-palette-results");
  if (!container) return;
  const items = container.querySelectorAll(".palette-item");
  items.forEach((item, idx) => {
    if (idx === selectedIndex) {
      item.classList.add("selected");
    } else {
      item.classList.remove("selected");
    }
  });
  scrollSelectedIntoView();
}

function scrollSelectedIntoView() {
  const container = document.getElementById("command-palette-results");
  const selectedEl = container?.querySelector(".palette-item.selected");
  if (selectedEl) {
    selectedEl.scrollIntoView({ block: "nearest" });
  }
}

function executeSelectedItem() {
  if (filteredItems.length === 0 || selectedIndex >= filteredItems.length)
    return;
  const selected = filteredItems[selectedIndex];
  closeCommandPalette();
  playSciFiSound("response");
  if (selected && typeof selected.action === "function") {
    selected.action();
  }
}

function escapePalette(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
