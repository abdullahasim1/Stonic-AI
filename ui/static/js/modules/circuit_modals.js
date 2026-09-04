// =========================================================
// CIRCUIT MODALS MODULE (circuit_modals.js)
// =========================================================

import { state, escapeAndFormatHtml } from "./state.js";
import { appendChatMessage } from "./chat_terminal.js";

let sendCommandFn = null;
let syncCircuitsFn = null;

export function setupCircuitModals(onSendCommand, onSyncCircuits) {
  sendCommandFn = onSendCommand;
  syncCircuitsFn = onSyncCircuits;

  document.getElementById("pill-memory")?.addEventListener("click", () => {
    renderMemoryItems();
    document.getElementById("modal-memory").style.display = "flex";
  });

  document.getElementById("pill-skills")?.addEventListener("click", () => {
    renderSkillsMatrix();
    document.getElementById("modal-skills").style.display = "flex";
  });

  document.getElementById("pill-soul")?.addEventListener("click", () => {
    document.getElementById("modal-soul").style.display = "flex";
  });

  document.getElementById("pill-settings")?.addEventListener("click", () => {
    document.getElementById("modal-settings").style.display = "flex";
  });

  document
    .getElementById("btn-open-whiteboard")
    ?.addEventListener("click", () => {
      document.getElementById("modal-whiteboard").style.display = "flex";
    });

  document
    .getElementById("btn-open-comm-hub")
    ?.addEventListener("click", () => {
      document.getElementById("modal-comm-hub").style.display = "flex";
    });

  document
    .getElementById("whatsapp-quick-btn")
    ?.addEventListener("click", () => {
      document.getElementById("modal-comm-hub").style.display = "flex";
    });

  document.querySelectorAll(".modal-close-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-close");
      const el = document.getElementById(targetId);
      if (el) el.style.display = "none";
    });
  });

  document.querySelectorAll(".hud-modal-overlay").forEach((overlay) => {
    overlay.addEventListener("click", (e) => {
      if (e.target === overlay) overlay.style.display = "none";
    });
  });

  // Add Memory item
  document.getElementById("btn-add-memory")?.addEventListener("click", () => {
    const keyEl = document.getElementById("new-mem-key");
    const valEl = document.getElementById("new-mem-val");
    if (keyEl.value.trim() && valEl.value.trim()) {
      state.circuitsData.memory = state.circuitsData.memory || [];
      state.circuitsData.memory.push({
        id: Date.now(),
        key: keyEl.value.trim(),
        value: valEl.value.trim(),
      });
      renderMemoryItems();
      if (syncCircuitsFn) syncCircuitsFn("memory", state.circuitsData.memory);
      keyEl.value = "";
      valEl.value = "";
    }
  });

  // Save Soul
  document.getElementById("btn-save-soul")?.addEventListener("click", () => {
    const personality = document.getElementById(
      "soul-personality-select",
    ).value;
    const temp = parseFloat(document.getElementById("soul-temp-slider").value);
    const lang = document.getElementById("soul-lang-pref").value;

    state.circuitsData.soul = {
      personality,
      tone: personality,
      creativity_temperature: temp,
      language_preference: lang,
    };
    if (syncCircuitsFn) syncCircuitsFn("soul", state.circuitsData.soul);
    document.getElementById("modal-soul").style.display = "none";
    appendChatMessage("SYSTEM", "Soul configuration updated.", "msg-system");
  });

  document
    .getElementById("soul-temp-slider")
    ?.addEventListener("input", (e) => {
      document.getElementById("temp-val-label").textContent = e.target.value;
    });

  // Save Settings
  document
    .getElementById("btn-save-settings")
    ?.addEventListener("click", () => {
      const rate = parseFloat(
        document.getElementById("setting-speech-rate").value,
      );
      const pitch = parseFloat(
        document.getElementById("setting-speech-pitch").value,
      );
      state.circuitsData.settings = state.circuitsData.settings || {};
      state.circuitsData.settings.speech_rate = rate;
      state.circuitsData.settings.speech_pitch = pitch;

      if (syncCircuitsFn)
        syncCircuitsFn("settings", state.circuitsData.settings);
      document.getElementById("modal-settings").style.display = "none";
      appendChatMessage("SYSTEM", "System settings updated.", "msg-system");
    });

  document
    .getElementById("setting-speech-rate")
    ?.addEventListener("input", (e) => {
      document.getElementById("rate-val-label").textContent =
        `${e.target.value}x`;
    });
  document
    .getElementById("setting-speech-pitch")
    ?.addEventListener("input", (e) => {
      document.getElementById("pitch-val-label").textContent = e.target.value;
    });
}

export function renderMemoryItems() {
  const listEl = document.getElementById("memory-items-list");
  if (!listEl || !state.circuitsData.memory) return;
  listEl.innerHTML = "";
  state.circuitsData.memory.forEach((item) => {
    const row = document.createElement("div");
    row.className = "memory-item-card";
    row.innerHTML = `
      <div>
        <span class="memory-key">${escapeAndFormatHtml(item.key)}:</span>
        <span class="memory-val">${escapeAndFormatHtml(item.value)}</span>
      </div>
      <button class="memory-del-btn" title="Delete Memory"><i class="fas fa-times"></i></button>
    `;
    row.querySelector(".memory-del-btn").addEventListener("click", () => {
      state.circuitsData.memory = state.circuitsData.memory.filter(
        (m) => m.id !== item.id,
      );
      renderMemoryItems();
      if (syncCircuitsFn) syncCircuitsFn("memory", state.circuitsData.memory);
    });
    listEl.appendChild(row);
  });
}

export function renderSkillsMatrix() {
  const listEl = document.getElementById("skills-matrix-list");
  if (!listEl || !state.circuitsData.skills) return;
  listEl.innerHTML = "";
  state.circuitsData.skills.forEach((skill) => {
    const row = document.createElement("div");
    row.className = "skill-row";
    row.innerHTML = `
      <div>
        <span class="skill-name">${skill.name}</span>
        <div class="skill-desc">${skill.desc}</div>
      </div>
      <button class="modal-pill-btn" style="font-size:10px;">Test Tool</button>
    `;
    row.querySelector(".modal-pill-btn").addEventListener("click", () => {
      document.getElementById("modal-skills").style.display = "none";
      if (!sendCommandFn) return;
      if (skill.name === "get_system_info") sendCommandFn("system info");
      else if (skill.name === "check_connection") sendCommandFn("check phone");
      else if (skill.name === "list_directory") sendCommandFn("list files");
      else if (skill.name === "unlock_phone") sendCommandFn("unlock phone");
      else if (skill.name === "capture_screen") sendCommandFn("capture screen");
      else if (skill.name === "control_media") sendCommandFn("play music");
      else sendCommandFn(`Test tool: ${skill.name}`);
    });
    listEl.appendChild(row);
  });
}
