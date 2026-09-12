// =========================================================
// CIRCUIT MODALS MODULE (circuit_modals.js)
// =========================================================

import {
  state,
  escapeAndFormatHtml,
  playSciFiSound,
  showToast,
} from "./state.js";
import { appendChatMessage } from "./chat_terminal.js";
import { speakVoice } from "./voice_assistant.js";

let sendCommandFn = null;
let syncCircuitsFn = null;

export function setupCircuitModals(onSendCommand, onSyncCircuits) {
  sendCommandFn = onSendCommand;
  syncCircuitsFn = onSyncCircuits;

  document.getElementById("pill-memory")?.addEventListener("click", () => {
    renderMemoryItems();
    document.getElementById("modal-memory").style.display = "flex";
    setTimeout(() => document.getElementById("biodata-input")?.focus(), 100);
  });

  document.getElementById("pill-skills")?.addEventListener("click", () => {
    renderSkillsMatrix();
    document.getElementById("modal-skills").style.display = "flex";
  });

  document.getElementById("pill-soul")?.addEventListener("click", () => {
    document.getElementById("modal-soul").style.display = "flex";
    // Fetch live soul metrics
    fetch("/api/soul/status").then(r => r.json()).then(data => {
      const m = data.evolution?.metrics || {};
      const stageNames = ["", "Acquaintance", "Friend", "Close", "Devoted", "Soulmate"];
      const stage = data.evolution?.stage || 1;
      const depth = Math.round((data.evolution?.depth || 0) * 100);
      const grid = document.getElementById("soul-metrics-grid");
      if (grid) {
        grid.innerHTML = `
          <div style="padding:6px 0;"><span style="color:#10b981;font-weight:600;">${stageNames[stage]}</span><br><span style="color:#8892a4;font-size:11px;">Stage ${stage}/5 · Depth ${depth}%</span></div>
          <div style="padding:6px 0;"><span style="color:#10b981;font-weight:600;">${data.mood || "Calm"}</span><br><span style="color:#8892a4;font-size:11px;">Current Mood</span></div>
          <div style="padding:6px 0;"><span style="color:#10b981;font-weight:600;">${Math.round(m.total_conversations || 0)}</span><br><span style="color:#8892a4;font-size:11px;">Conversations</span></div>
          <div style="padding:6px 0;"><span style="color:#10b981;font-weight:600;">${Math.round((m.trust_score || 0) * 100)}%</span><br><span style="color:#8892a4;font-size:11px;">Trust</span></div>
          <div style="padding:6px 0;"><span style="color:#10b981;font-weight:600;">${Math.round((m.emotional_intimacy || 0) * 100)}%</span><br><span style="color:#8892a4;font-size:11px;">Intimacy</span></div>
          <div style="padding:6px 0;"><span style="color:#10b981;font-weight:600;">${Math.round(m.shared_experiences || 0)}</span><br><span style="color:#8892a4;font-size:11px;">Experiences</span></div>
        `;
      }
    }).catch(() => {});
  });

  document.getElementById("pill-settings")?.addEventListener("click", () => {
    document.getElementById("modal-settings").style.display = "flex";
  });

  document.getElementById("btn-open-phone-tb")?.addEventListener("click", () => {
    document.getElementById("modal-phone").style.display = "flex";
  });

  document.getElementById("toggle-cam-btn")?.addEventListener("click", () => {
    document.getElementById("modal-camera").style.display = "flex";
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

  // Refresh Memory Button
  document
    .getElementById("btn-refresh-memory")
    ?.addEventListener("click", () => {
      playSciFiSound("activate");
      renderMemoryItems();
    });

  // 🔒 AES-256 Offline Vault Backup Button
  const exportVaultBtn = document.getElementById("btn-export-vault");
  if (exportVaultBtn) {
    exportVaultBtn.addEventListener("click", async () => {
      playSciFiSound("activate");
      exportVaultBtn.disabled = true;
      exportVaultBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Encrypting...`;
      try {
        const res = await fetch("/api/memory/vault/export", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        });
        const data = await res.json();
        if (data.success) {
          playSciFiSound("response");
          showToast(`🔒 AES-256 Vault Backup Created! (${data.filename}, ${data.size_kb} KB)`, "success");
        } else {
          showToast(`Vault backup failed: ${data.error}`, "error");
        }
      } catch (err) {
        showToast(`Vault backup error: ${err.message}`, "error");
      } finally {
        exportVaultBtn.disabled = false;
        exportVaultBtn.innerHTML = `<i class="fas fa-shield-alt"></i> Vault Backup`;
      }
    });
  }

  // Clear All Memory Button (Clean Slate)
  const clearAllBtn = document.getElementById("btn-clear-all-memory");
  if (clearAllBtn) {
    clearAllBtn.addEventListener("click", async () => {
      const confirmWipe = window.confirm("Kya aap Stonic ki tamam notebook aur memories khali (clean slate) karna chahte hain?");
      if (!confirmWipe) return;
      playSciFiSound("deactivate");
      clearAllBtn.disabled = true;
      clearAllBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Clearing...`;
      try {
        const res = await fetch("/api/memory/clear", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ include_conversations: true }),
        });
        const data = await res.json();
        if (data.success) {
          showToast("Stonic ki notebook mukammal khali kar di gayi hai (Clean Slate)!", "success");
          renderMemoryItems();
        } else {
          showToast("Memory wipe error", "error");
        }
      } catch (err) {
        showToast(`Memory wipe error: ${err.message}`, "error");
      } finally {
        clearAllBtn.disabled = false;
        clearAllBtn.innerHTML = `<i class="fas fa-trash-alt"></i> Clear All`;
      }
    });
  }

  const weeklyRecapBtn = document.getElementById("btn-weekly-recap");
  if (weeklyRecapBtn) {
    weeklyRecapBtn.addEventListener("click", () => {
      openWeeklyStoryModal();
    });
  }

  const consolidateBtn = document.getElementById("btn-consolidate-memory");
  if (consolidateBtn) {
    consolidateBtn.addEventListener("click", async () => {
      playSciFiSound("activate");
      consolidateBtn.disabled = true;
      consolidateBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Dream Consolidation...`;
      try {
        const res = await fetch("/api/memory/consolidate", { method: "POST" });
        const data = await res.json();
        playSciFiSound("response");
        const health = data.memory_health || {};
        const healthGrade = health.health_grade || "?";
        const healthScore = health.overall_score || 0;
        showToast(
          `🌙 Dream Cycle Complete! Decay: ${data.decayed_count || 0}, Fragile: ${data.fragile_memories || 0}, ` +
          `Spaced Rep Due: ${data.spaced_repetition_due || 0}, Health: ${healthGrade} (${healthScore}/100)`,
          "memory"
        );
        renderMemoryItems();
      } catch (err) {
        showToast(`Consolidation error: ${err.message}`, "error");
      } finally {
        consolidateBtn.disabled = false;
        consolidateBtn.innerHTML = `<i class="fas fa-moon"></i> Sleep Consolidation`;
      }
    });
  }

  // Add Memory item to Live 5-Tier Database
  // --- Conversational Bio-Data Absorption & Inspiration Chips ---
  const absorbBtn = document.getElementById("btn-absorb-biodata");
  const bioInput = document.getElementById("biodata-input");
  const bioFeedback = document.getElementById("biodata-feedback");

  // Inspiration Chips
  document.querySelectorAll(".bio-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      playSciFiSound("keystroke");
      const tmpl = chip.getAttribute("data-template");
      if (tmpl && bioInput) {
        bioInput.value = bioInput.value
          ? `${bioInput.value.trim()} ${tmpl}`
          : tmpl;
        bioInput.focus();
      }
    });
  });

  // Bio-Data Voice Dictation
  const micBtn = document.getElementById("btn-biodata-mic");
  let dictationRecognition = null;
  let isDictating = false;

  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (SpeechRecognition && micBtn) {
    dictationRecognition = new SpeechRecognition();
    dictationRecognition.continuous = true;
    dictationRecognition.interimResults = true;
    dictationRecognition.lang = "ur-PK";

    dictationRecognition.onresult = (event) => {
      let finalTranscript = "";
      for (let i = event.resultIndex; i < event.results.length; ++i) {
        if (event.results[i].isFinal) {
          finalTranscript += event.results[i][0].transcript + " ";
        }
      }
      if (finalTranscript && bioInput) {
        bioInput.value = (bioInput.value + " " + finalTranscript).trim();
      }
    };

    const stopDictation = () => {
      isDictating = false;
      micBtn.classList.remove("recording");
      const label = micBtn.querySelector(".mic-label");
      if (label) label.textContent = "Dictate";
    };

    dictationRecognition.onerror = stopDictation;
    dictationRecognition.onend = stopDictation;

    micBtn.addEventListener("click", () => {
      if (isDictating) {
        try {
          dictationRecognition.stop();
        } catch (e) {}
        stopDictation();
      } else {
        isDictating = true;
        micBtn.classList.add("recording");
        const label = micBtn.querySelector(".mic-label");
        if (label) label.textContent = "Listening...";
        playSciFiSound("activate");
        try {
          dictationRecognition.start();
        } catch (e) {}
      }
    });
  }

  // Absorb Bio-Data Button
  absorbBtn?.addEventListener("click", async () => {
    const text = bioInput?.value.trim();
    if (!text) {
      showToast(
        "Pehle apna bio-data ya routine likhein ya mic se bolen!",
        "warning",
      );
      bioInput?.focus();
      return;
    }

    const originalBtnHtml = absorbBtn.innerHTML;
    absorbBtn.disabled = true;
    absorbBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> <span>Absorbing into Brain...</span>`;

    try {
      playSciFiSound("warp_sprint");
      const res = await fetch("/api/memory/absorb-biodata", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });

      if (res.ok) {
        const data = await res.json();
        playSciFiSound("complete");

        if (bioFeedback) {
          bioFeedback.style.display = "block";
          bioFeedback.innerHTML = `
            <div class="bio-feedback-box">
              <i class="fas fa-check-circle text-emerald"></i>
              <span><strong>Absorbed into Brain:</strong> ${data.facts_learned || 0} Facts, ${data.habits_learned || 0} Habits, ${data.episodes_learned || 0} Milestones.</span>
            </div>
          `;
          setTimeout(() => {
            bioFeedback.style.display = "none";
          }, 6000);
        }

        showToast(
          `Stonic absorbed ${data.facts_learned || 0} facts & ${data.habits_learned || 0} habits!`,
          "success",
        );
        bioInput.value = "";
        renderMemoryItems();

        if (data.companion_reply) {
          appendChatMessage(
            "STONIC AI",
            data.companion_reply,
            "msg-jarvis",
            "STONIC",
          );
          speakVoice(data.companion_reply, "STONIC", null, null, "Happy");
        }
      } else {
        showToast("Memory absorption request failed.", "error");
      }
    } catch (err) {
      console.error("Bio-data absorption error:", err);
      showToast("Error connecting to neural memory server.", "error");
    } finally {
      absorbBtn.disabled = false;
      absorbBtn.innerHTML = originalBtnHtml;
    }
  });

  // Add Memory item to Live 5-Tier Database (Advanced Manual Mode)
  document
    .getElementById("btn-add-memory")
    ?.addEventListener("click", async () => {
      const keyEl = document.getElementById("new-mem-key");
      const valEl = document.getElementById("new-mem-val");
      const catEl = document.getElementById("new-mem-category");
      const key = keyEl?.value.trim();
      const val = valEl?.value.trim();
      const cat = catEl?.value || "identity";

      if (!key || !val) return;

      try {
        if (cat === "habit") {
          await fetch("/api/memory/habit", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              key,
              description: val,
              category: "lifestyle",
            }),
          });
        } else if (cat === "milestone") {
          await fetch("/api/memory/journal", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              summary: `${key}: ${val}`,
              key_events: [key],
            }),
          });
        } else {
          await fetch("/api/memory/facts", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ key, value: val, category: cat }),
          });
        }
        keyEl.value = "";
        valEl.value = "";
        renderMemoryItems();
      } catch (err) {
        console.error("Failed to add memory item:", err);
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

function formatKeyLabel(rawKey) {
  if (!rawKey) return "";
  const keyMap = {
    user_name: "Name",
    name: "Name",
    user_city: "City",
    city: "City",
    location: "Location",
    current_city: "City",
    user_profession: "Profession",
    profession: "Profession",
    work: "Work",
    role: "Role",
    tech_stack: "Tech Stack",
    skills: "Skills",
    favorite_beverage: "Favorite Beverage",
    beverage: "Beverage",
    coffee_pref: "Coffee Preference",
    night_routine: "Night Routine",
    sleep_schedule: "Sleep Schedule",
    operating_system: "Operating System",
    hobbies: "Hobbies",
    interests: "Interests",
  };
  const lower = rawKey.toLowerCase();
  if (keyMap[lower]) return keyMap[lower];
  return rawKey.replace(/[_-]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export async function renderMemoryItems() {
  const listEl = document.getElementById("memory-items-list");
  if (!listEl) return;

  try {
    const res = await fetch("/api/memory/overview");
    if (!res.ok) throw new Error("Failed to load memory overview");
    const data = await res.json();

    const facts = data.facts || [];
    const relationships = data.relationships || [];
    const techStacks = data.tech_stacks || [];
    const dislikes = data.dislikes || [];
    const episodes = data.episodes || [];
    const habits = data.habits || [];
    const trend = data.emotional_trend || "Attuned";
    const total =
      data.total_memories !== undefined
        ? data.total_memories
        : facts.length + relationships.length + techStacks.length + dislikes.length + habits.length + episodes.length;

    // Update Header Stats
    const countEl = document.getElementById("mem-count-total");
    if (countEl) countEl.textContent = total;

    const trendEl = document.getElementById("mem-affective-trend");
    if (trendEl) {
      trendEl.innerHTML = `<i class="fas fa-heart-pulse"></i> ${escapeAndFormatHtml(trend.split(".")[0])}`;
    }

    // Memory Brain 4.0: Health Score Display
    try {
      const healthRes = await fetch("/api/memory/health");
      if (healthRes.ok) {
        const health = await healthRes.json();
        const healthEl = document.getElementById("mem-health-score");
        if (healthEl) {
          const score = health.overall_score || 0;
          const grade = health.health_grade || "D";
          const gradeColor = score >= 80 ? "var(--neon-green)" : (score >= 60 ? "var(--neon-cyan)" : (score >= 40 ? "var(--neon-amber)" : "var(--neon-red)"));
          healthEl.innerHTML = `<i class="fas fa-brain"></i> Health: <span style="color:${gradeColor};font-weight:700">${grade}</span> (${score}/100)`;
        }
      }
    } catch (e) { /* Health score is optional */ }

    listEl.innerHTML = "";

    const hasAnyMemory =
      facts.length > 0 || relationships.length > 0 || techStacks.length > 0 || dislikes.length > 0 || habits.length > 0 || episodes.length > 0;

    if (!hasAnyMemory) {
      listEl.innerHTML = `
        <div class="memory-empty-state">
          <i class="fas fa-feather-alt text-cyan"></i>
          <div class="memory-empty-title">Stonic ki Notebook Saaf Hai</div>
          <div class="memory-empty-desc">
            Neeche text box mein apna bio-data, daily routine ya pasandeeda cheezein type karein ya mic se bolein aur <strong>"Save to Memory"</strong> par click karein. Stonic foran seekh kar aapko companion ki tarah yaad rakhegi!
          </div>
        </div>
      `;
      return;
    }

    // 1. Profile & Bio-Data Section
    if (facts.length > 0) {
      const sec = document.createElement("div");
      sec.className = "memory-notebook-section";
      sec.innerHTML = `
        <div class="memory-section-title">
          <i class="fas fa-user-circle text-cyan"></i>
          <span>Personal Profile &amp; Bio-Data</span>
          <span class="memory-section-count">${facts.length}</span>
        </div>
        <div class="memory-section-items"></div>
      `;
      const itemsContainer = sec.querySelector(".memory-section-items");

      facts.forEach((f) => {
        const row = document.createElement("div");
        row.className = "memory-text-row";
        const conflictHtml = f.conflict_note
          ? `<span class="memory-update-badge" title="Contradiction resolved"><i class="fas fa-history"></i> ${escapeAndFormatHtml(f.conflict_note)}</span>`
          : "";
        const coreHtml = f.is_core
          ? `<span class="memory-core-badge" title="Permanent Core Memory"><i class="fas fa-star"></i> Core</span>`
          : "";

        row.innerHTML = `
          <span class="memory-bullet text-cyan">•</span>
          <div class="memory-row-body">
            <span class="memory-field-label">${escapeAndFormatHtml(formatKeyLabel(f.key))}:</span>
            <span class="memory-field-value">${escapeAndFormatHtml(f.value)}</span>
            ${coreHtml}
            ${conflictHtml}
          </div>
          <button class="memory-del-btn" title="Delete this fact" data-type="fact" data-key="${escapeAndFormatHtml(f.key)}">✕</button>
        `;
        itemsContainer.appendChild(row);
      });
      listEl.appendChild(sec);
    }

    // 2. People & Relationships (Social Graph)
    if (relationships.length > 0) {
      const sec = document.createElement("div");
      sec.className = "memory-notebook-section";
      sec.innerHTML = `
        <div class="memory-section-title">
          <i class="fas fa-users text-pink"></i>
          <span>People &amp; Relationships (Social Graph)</span>
          <span class="memory-section-count">${relationships.length}</span>
        </div>
        <div class="memory-section-items"></div>
      `;
      const itemsContainer = sec.querySelector(".memory-section-items");

      relationships.forEach((r) => {
        const row = document.createElement("div");
        row.className = "memory-text-row";
        row.innerHTML = `
          <span class="memory-bullet text-pink">•</span>
          <div class="memory-row-body">
            <span class="memory-field-label">${escapeAndFormatHtml(formatKeyLabel(r.key))}:</span>
            <span class="memory-field-value">${escapeAndFormatHtml(r.value)}</span>
            <span class="memory-relation-badge"><i class="fas fa-user-friends"></i> Network</span>
          </div>
          <button class="memory-del-btn" title="Delete relationship" data-type="fact" data-key="${escapeAndFormatHtml(r.key)}">✕</button>
        `;
        itemsContainer.appendChild(row);
      });
      listEl.appendChild(sec);
    }

    // 3. Tech Stack & Dev Arsenal
    if (techStacks.length > 0) {
      const sec = document.createElement("div");
      sec.className = "memory-notebook-section";
      sec.innerHTML = `
        <div class="memory-section-title">
          <i class="fas fa-laptop-code text-cyan"></i>
          <span>Tech Stack &amp; Dev Arsenal</span>
          <span class="memory-section-count">${techStacks.length}</span>
        </div>
        <div class="memory-section-items"></div>
      `;
      const itemsContainer = sec.querySelector(".memory-section-items");

      techStacks.forEach((t) => {
        const row = document.createElement("div");
        row.className = "memory-text-row";
        row.innerHTML = `
          <span class="memory-bullet text-cyan">•</span>
          <div class="memory-row-body">
            <span class="memory-field-label">${escapeAndFormatHtml(formatKeyLabel(t.key))}:</span>
            <span class="memory-field-value">${escapeAndFormatHtml(t.value)}</span>
            <span class="memory-tech-badge"><i class="fas fa-code"></i> Tech</span>
          </div>
          <button class="memory-del-btn" title="Delete tech stack" data-type="fact" data-key="${escapeAndFormatHtml(t.key)}">✕</button>
        `;
        itemsContainer.appendChild(row);
      });
      listEl.appendChild(sec);
    }

    // 4. Dislikes & Avoidances
    if (dislikes.length > 0) {
      const sec = document.createElement("div");
      sec.className = "memory-notebook-section";
      sec.innerHTML = `
        <div class="memory-section-title">
          <i class="fas fa-ban text-rose"></i>
          <span>Dislikes &amp; Things to Avoid</span>
          <span class="memory-section-count">${dislikes.length}</span>
        </div>
        <div class="memory-section-items"></div>
      `;
      const itemsContainer = sec.querySelector(".memory-section-items");

      dislikes.forEach((d) => {
        const row = document.createElement("div");
        row.className = "memory-text-row";
        row.innerHTML = `
          <span class="memory-bullet text-rose">•</span>
          <div class="memory-row-body">
            <span class="memory-field-label">${escapeAndFormatHtml(formatKeyLabel(d.key))}:</span>
            <span class="memory-field-value">${escapeAndFormatHtml(d.value)}</span>
            <span class="memory-dislike-badge"><i class="fas fa-thumbs-down"></i> Avoid</span>
          </div>
          <button class="memory-del-btn" title="Delete dislike" data-type="fact" data-key="${escapeAndFormatHtml(d.key)}">✕</button>
        `;
        itemsContainer.appendChild(row);
      });
      listEl.appendChild(sec);
    }

    // 2. Routines & Observed Habits Section
    if (habits.length > 0) {
      const sec = document.createElement("div");
      sec.className = "memory-notebook-section";
      sec.innerHTML = `
        <div class="memory-section-title">
          <i class="fas fa-bolt text-amber"></i>
          <span>Daily Routines &amp; Observed Habits</span>
          <span class="memory-section-count">${habits.length}</span>
        </div>
        <div class="memory-section-items"></div>
      `;
      const itemsContainer = sec.querySelector(".memory-section-items");

      habits.forEach((h) => {
        const row = document.createElement("div");
        row.className = "memory-text-row";
        const countHtml =
          h.frequency > 1
            ? `<span class="memory-count-badge">Observed ${h.frequency}x</span>`
            : `<span class="memory-count-badge">Habit</span>`;

        row.innerHTML = `
          <span class="memory-bullet text-amber">•</span>
          <div class="memory-row-body">
            <span class="memory-field-label">${escapeAndFormatHtml(formatKeyLabel(h.habit_key))}:</span>
            <span class="memory-field-value">${escapeAndFormatHtml(h.description)}</span>
            ${countHtml}
          </div>
          <button class="memory-del-btn" title="Delete habit" data-type="habit" data-key="${escapeAndFormatHtml(h.habit_key)}">✕</button>
        `;
        itemsContainer.appendChild(row);
      });
      listEl.appendChild(sec);
    }

    // 3. Life Milestones & Timeline Section
    if (episodes.length > 0) {
      const sec = document.createElement("div");
      sec.className = "memory-notebook-section";
      sec.innerHTML = `
        <div class="memory-section-title">
          <i class="fas fa-calendar-alt text-purple"></i>
          <span>Life Milestones &amp; Timeline</span>
          <span class="memory-section-count">${episodes.length}</span>
        </div>
        <div class="memory-section-items"></div>
      `;
      const itemsContainer = sec.querySelector(".memory-section-items");

      episodes.forEach((ep) => {
        const row = document.createElement("div");
        row.className = "memory-text-row";
        row.innerHTML = `
          <span class="memory-bullet text-purple">•</span>
          <div class="memory-row-body">
            <span class="memory-date-badge">${escapeAndFormatHtml(ep.date || "Event")}</span>
            <span class="memory-field-value">${escapeAndFormatHtml(ep.summary)}</span>
          </div>
          <button class="memory-del-btn" title="Delete milestone" data-type="episode" data-id="${ep.id}">✕</button>
        `;
        itemsContainer.appendChild(row);
      });
      listEl.appendChild(sec);
    }

    // 7. Memory Brain 2.0: Associative Knowledge Graph Connections
    const entityLinks = data.entity_links || [];
    if (entityLinks.length > 0) {
      const sec = document.createElement("div");
      sec.className = "memory-notebook-section";
      sec.innerHTML = `
        <div class="memory-section-title">
          <i class="fas fa-project-diagram text-purple"></i>
          <span>Associative Knowledge Graph Links</span>
          <span class="memory-section-count">${entityLinks.length}</span>
        </div>
        <div class="memory-section-items"></div>
      `;
      const itemsContainer = sec.querySelector(".memory-section-items");
      entityLinks.forEach((l) => {
        const row = document.createElement("div");
        row.className = "memory-text-row";
        row.innerHTML = `
          <span class="memory-bullet text-purple">•</span>
          <div class="memory-row-body">
            <span class="memory-field-label">${escapeAndFormatHtml(formatKeyLabel(l.source_key))}</span>
            <span class="memory-relation-badge" style="margin: 0 4px;"><i class="fas fa-arrow-right"></i> ${escapeAndFormatHtml(l.relation_type)}</span>
            <span class="memory-field-value">${escapeAndFormatHtml(formatKeyLabel(l.target_key))}</span>
          </div>
        `;
        itemsContainer.appendChild(row);
      });
      listEl.appendChild(sec);
    }

    // Attach delete listeners
    listEl.querySelectorAll(".memory-del-btn").forEach((btn) => {
      btn.addEventListener("click", async (e) => {
        e.stopPropagation();
        const type = btn.getAttribute("data-type");
        const key = btn.getAttribute("data-key");
        const id = btn.getAttribute("data-id");

        btn.disabled = true;
        btn.innerHTML = `<i class="fas fa-spinner fa-spin"></i>`;

        try {
          if (type === "fact" && key) {
            await fetch(`/api/memory/fact/${encodeURIComponent(key)}`, {
              method: "DELETE",
            });
          } else if (type === "habit" && key) {
            await fetch(`/api/memory/habit/${encodeURIComponent(key)}`, {
              method: "DELETE",
            });
          } else if (type === "episode" && id) {
            await fetch(`/api/memory/journal/${id}`, {
              method: "DELETE",
            });
          }
          playSciFiSound("keystroke");
          renderMemoryItems();
        } catch (delErr) {
          console.error("Delete failed:", delErr);
          btn.disabled = false;
          btn.innerHTML = "✕";
        }
      });
    });
  } catch (err) {
    console.error("renderMemoryItems error:", err);
    listEl.innerHTML = `<div style="color:var(--neon-red); font-size: 11px; padding: 12px; text-align: center;">Neural memory connection issue: ${escapeAndFormatHtml(err.message)}</div>`;
  }
}
window.renderMemoryItems = renderMemoryItems;

export async function openWeeklyStoryModal() {
  const modal = document.getElementById("modal-weekly-story");
  const body = document.getElementById("weekly-story-body");
  if (!modal || !body) return;

  modal.style.display = "flex";
  playSciFiSound("activate");
  body.innerHTML = `
    <div style="text-align: center; color: var(--text-muted); padding: 32px 0;">
      <i class="fas fa-spinner fa-spin fa-2x text-purple"></i>
      <div style="margin-top: 12px; font-size: 13px;">Stonic is synthesizing your weekly life journey &amp; technical achievements...</div>
    </div>
  `;

  try {
    const res = await fetch("/api/stonic/weekly_recap");
    const data = await res.json();
    playSciFiSound("response");

    const highlightsHtml = (data.highlights || [])
      .map((h) => `<li style="margin-bottom: 6px;"><i class="fas fa-check-circle text-purple" style="margin-right: 6px;"></i> ${escapeAndFormatHtml(h)}</li>`)
      .join("");

    body.innerHTML = `
      <div style="background: rgba(168, 85, 247, 0.08); border: 1px solid rgba(168, 85, 247, 0.25); border-radius: 8px; padding: 14px; margin-bottom: 16px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <span style="font-family: var(--font-heading); font-size: 12px; font-weight: 700; color: #c084fc;">
            <i class="fas fa-calendar-check"></i> ${escapeAndFormatHtml(data.period || "Past 7 Days")}
          </span>
          <span class="memory-count-badge" style="color: #c084fc; border-color: rgba(192, 132, 252, 0.4); background: rgba(168, 85, 247, 0.15);">
            <i class="fas fa-heart"></i> ${escapeAndFormatHtml(data.focus_sentiment || "Steady & Focused")}
          </span>
        </div>
        <div style="font-size: 13px; color: #f1f5f9; white-space: pre-line; line-height: 1.6;">
          ${escapeAndFormatHtml(data.recap || "")}
        </div>
      </div>
      ${
        data.highlights && data.highlights.length > 0
          ? `<div style="font-family: var(--font-heading); font-size: 11px; font-weight: 700; color: var(--text-primary); margin-bottom: 8px;">
               <i class="fas fa-star text-amber"></i> KEY WEEKLY HIGHLIGHTS:
             </div>
             <ul style="list-style: none; padding: 0; margin: 0; font-size: 12px; color: #cbd5e1;">
               ${highlightsHtml}
             </ul>`
          : ""
      }
    `;
  } catch (err) {
    body.innerHTML = `<div style="color: var(--neon-red); text-align: center; padding: 20px;">Recap synthesis error: ${escapeAndFormatHtml(err.message)}</div>`;
  }
}
window.openWeeklyStoryModal = openWeeklyStoryModal;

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
