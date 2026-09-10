// ==============================================================================
// STONIC SETTINGS SUITE (settings_panel.js)
// ==============================================================================
// 3-Zone Control Center:
//   Zone 1: Soul Insights   — evolution stage, relationship metrics, mood history
//   Zone 2: Memory Browser  — everything Stonic remembers, edit/delete (forget)
//   Zone 3: Skills Manager  — enable/disable/delete + dream-learned skills
//   Zone 4: Risk Level      — conservative / balanced / fearless selector
// ==============================================================================

import { showToast } from "./state.js";

let panelEl = null;
let overlayEl = null;

// ── Boot ───────────────────────────────────────────────────────────────────────

export function initSettingsPanel() {
  // Floating gear button (bottom-left, mirrors the wake orb bottom-right)
  const btn = document.createElement("div");
  btn.id = "settings-suite-btn";
  btn.className = "settings-suite-btn"
  btn.title = "Stonic Settings — Soul, Memory, Skills, Risk";
  btn.innerHTML = `<i class="fas fa-sliders"></i>`;
  btn.addEventListener("click", openPanel);
  document.body.appendChild(btn);

  // Overlay + panel
  overlayEl = document.createElement("div");
  overlayEl.id = "settings-overlay";
  overlayEl.className = "settings-overlay hidden";
  overlayEl.innerHTML = `
    <div class="settings-panel glass-strong" id="settings-panel">
      <div class="settings-header">
        <div class="settings-title"><i class="fas fa-sliders"></i> Stonic Control Center</div>
        <button class="settings-close" id="settings-close">✕</button>
      </div>
      <div class="settings-tabs">
        <button class="settings-tab active" data-tab="soul"><i class="fas fa-heart"></i> Soul</button>
        <button class="settings-tab" data-tab="memory"><i class="fas fa-brain"></i> Memory</button>
        <button class="settings-tab" data-tab="skills"><i class="fas fa-bolt"></i> Skills</button>
        <button class="settings-tab" data-tab="risk"><i class="fas fa-shield-halved"></i> Risk</button>
      </div>
      <div class="settings-body">
        <div class="settings-content active" id="tab-soul"></div>
        <div class="settings-content" id="tab-memory"></div>
        <div class="settings-content" id="tab-skills"></div>
        <div class="settings-content" id="tab-risk"></div>
      </div>
    </div>
  `;
  document.body.appendChild(overlayEl);

  overlayEl.addEventListener("click", (e) => {
    if (e.target === overlayEl) closePanel();
  });
  document.getElementById("settings-close")?.addEventListener("click", closePanel);

  // Tab switching
  overlayEl.querySelectorAll(".settings-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      overlayEl.querySelectorAll(".settings-tab").forEach(t => t.classList.remove("active"));
      overlayEl.querySelectorAll(".settings-content").forEach(c => c.classList.remove("active"));
      tab.classList.add("active");
      const id = `tab-${tab.dataset.tab}`;
      document.getElementById(id)?.classList.add("active");
      loadTab(tab.dataset.tab);
    });
  });
}

function openPanel() {
  overlayEl?.classList.remove("hidden");
  loadTab("soul"); // default tab
}

function closePanel() {
  overlayEl?.classList.add("hidden");
}

// ── Tab loaders ────────────────────────────────────────────────────────────────

async function loadTab(tab) {
  const host = document.getElementById(`tab-${tab}`);
  if (!host) return;
  host.innerHTML = `<div class="settings-loading"><i class="fas fa-circle-notch fa-spin"></i> Loading…</div>`;
  try {
    if (tab === "soul") await loadSoul(host);
    else if (tab === "memory") await loadMemory(host);
    else if (tab === "skills") await loadSkills(host);
    else if (tab === "risk") await loadRisk(host);
  } catch (e) {
    host.innerHTML = `<div class="settings-error">Could not load — server offline?</div>`;
  }
}

// ── SOUL ────────────────────────────────────────────────────────────────────────

async function loadSoul(host) {
  const [soulRes, memRes] = await Promise.all([
    fetch("/api/soul/status").then(r => r.json()).catch(() => null),
    fetch("/api/memory/overview").then(r => r.json()).catch(() => null),
  ]);
  if (!soulRes) { host.innerHTML = "<div class='settings-error'>Soul API unavailable</div>"; return; }

  const stage = soulRes.evolution || {};
  const metrics = stage.metrics || {};
  const depth = Math.round((stage.depth || 0) * 100);
  const stageNames = ["", "Acquaintance", "Friend", "Close", "Devoted", "Soulmate"];
  const mood = soulRes.mood || "Calm";

  // Memory tier counts
  const overview = memRes || {};
  const factsCount = (overview.facts || []).length || overview.fact_count || 0;

  host.innerHTML = `
    <div class="soul-stage-card">
      <div class="soul-stage-badge stage-${stage.stage || 1}">
        <i class="fas fa-heart"></i>
        <div>
          <div class="soul-stage-name">${stageNames[stage.stage || 1]}</div>
          <div class="soul-stage-sub">Evolution Stage ${stage.stage || 1} / 5</div>
        </div>
      </div>
      <div class="soul-depth-bar">
        <div class="soul-depth-fill" style="width:${depth}%"></div>
      </div>
      <div class="soul-depth-label">Bond Depth: ${depth}%</div>
      <div class="soul-traits">"${(stage.voice_traits || "").slice(0, 160)}…"</div>
    </div>
    <div class="soul-metrics-grid">
      ${soulMetric("Conversations", Math.round(metrics.total_conversations || 0), "fa-comments")}
      ${soulMetric("Trust", Math.round((metrics.trust_score || 0) * 100) + "%", "fa-handshake")}
      ${soulMetric("Intimacy", Math.round((metrics.emotional_intimacy || 0) * 100) + "%", "fa-fire")}
      ${soulMetric("Current Mood", mood, "fa-face-smile")}
      ${soulMetric("Facts Remembered", factsCount, "fa-brain")}
      ${soulMetric("Shared Experiences", Math.round(metrics.shared_experiences || 0), "fa-star")}
    </div>
  `;
}

function soulMetric(label, value, icon) {
  return `<div class="soul-metric">
    <i class="fas ${icon}"></i>
    <div><div class="soul-metric-val">${value}</div><div class="soul-metric-lbl">${label}</div></div>
  </div>`;
}

// ── MEMORY ─────────────────────────────────────────────────────────────────────

async function loadMemory(host) {
  const data = await fetch("/api/memory/facts").then(r => r.json()).catch(() => null);
  if (!data) { host.innerHTML = "<div class='settings-error'>Memory API unavailable</div>"; return; }

  const facts = data.facts || [];
  if (!facts.length) {
    host.innerHTML = `<div class="settings-empty"><i class="fas fa-brain"></i><p>Stonic hasn't learned any facts yet.</p></div>`;
    return;
  }

  // Group by category
  const byCat = {};
  facts.forEach(f => {
    const cat = f.category || "general";
    (byCat[cat] = byCat[cat] || []).push(f);
  });

  host.innerHTML = `
    <div class="memory-intro">Everything Stonic remembers about you. Delete anything and she <b>forgets it forever</b>.</div>
    ${Object.entries(byCat).map(([cat, items]) => `
      <div class="memory-category">
        <div class="memory-cat-title">${cat.replace(/_/g, " ").toUpperCase()} <span>(${items.length})</span></div>
        ${items.map(f => `
          <div class="memory-item" data-key="${esc(f.key)}">
            <div class="memory-text">
              <div class="memory-key">${esc(f.key.replace(/_/g, " "))}</div>
              <div class="memory-value">${esc(String(f.value).slice(0, 100))}</div>
            </div>
            <button class="memory-delete" data-key="${esc(f.key)}" title="Forget this">
              <i class="fas fa-trash"></i>
            </button>
          </div>
        `).join("")}
      </div>
    `).join("")}
  `;

  // Wire deletes
  host.querySelectorAll(".memory-delete").forEach(btn => {
    btn.addEventListener("click", async () => {
      const key = btn.dataset.key;
      if (!confirm(`Forget "${key}" permanently?`)) return;
      const res = await fetch(`/api/memory/fact/${encodeURIComponent(key)}`, { method: "DELETE" }).then(r => r.json());
      if (res.success) {
        showToast(`Forgot: ${key}`, "info");
        btn.closest(".memory-item")?.remove();
      } else showToast("Could not forget", "error");
    });
  });
}

// ── SKILLS ─────────────────────────────────────────────────────────────────────

async function loadSkills(host) {
  const data = await fetch("/api/system-control/tools").then(r => r.json()).catch(() => null);
  const skillsRes = await fetch("/api/skills").then(r => r.json()).catch(() => null);

  const skills = skillsRes?.skills || [];
  const tools = data ? (data.total_tools || 0) : "?";

  if (!skills.length) {
    host.innerHTML = `
      <div class="settings-empty"><i class="fas fa-bolt"></i>
      <p>No learned skills yet. Stonic auto-learns during her nightly dream cycle!</p></div>
      <div class="skills-tools-note">${tools} system tools active in the tool registry.</div>`;
    return;
  }

  host.innerHTML = `
    <div class="memory-intro">Skills Stonic has learned. Toggle or remove — dream-learned ones are marked ✨.</div>
    ${skills.map(s => `
      <div class="skill-item" data-name="${esc(s.name)}">
        <div class="skill-text">
          <div class="skill-name">${esc(s.name.replace(/_/g, " "))}
            ${s.source === "reflection" ? '<span class="skill-dream">✨ dream</span>' : ""}
            ${s.source === "user_taught" ? '<span class="skill-taught">👤 taught</span>' : ""}
          </div>
          <div class="skill-desc">${esc(String(s.description || "").slice(0, 110))}</div>
          <div class="skill-stats">✓ ${s.success_count || 0} · success ${rate(s)}%</div>
        </div>
        <div class="skill-actions">
          <button class="skill-toggle ${s.enabled ? "on" : ""}" data-name="${esc(s.name)}" data-next="${s.enabled ? 0 : 1}">
            ${s.enabled ? "ON" : "OFF"}
          </button>
          <button class="memory-delete" data-name="${esc(s.name)}"><i class="fas fa-trash"></i></button>
        </div>
      </div>
    `).join("")}
  `;

  host.querySelectorAll(".skill-toggle").forEach(btn => {
    btn.addEventListener("click", async () => {
      const res = await fetch(`/api/skills/${encodeURIComponent(btn.dataset.name)}/toggle`, { method: "POST" }).then(r => r.json());
      if (res.success) { loadSkills(host); }
    });
  });
  host.querySelectorAll(".memory-delete").forEach(btn => {
    btn.addEventListener("click", async () => {
      if (!confirm(`Delete skill "${btn.dataset.name}"?`)) return;
      const res = await fetch(`/api/skills/${encodeURIComponent(btn.dataset.name)}`, { method: "DELETE" }).then(r => r.json());
      if (res.success) { showToast("Skill removed", "info"); loadSkills(host); }
    });
  });
}

function rate(s) {
  return s.total_calls > 0 ? Math.round((s.success_count / s.total_calls) * 100) : 0;
}

// ── RISK ───────────────────────────────────────────────────────────────────────

async function loadRisk(host) {
  const data = await fetch("/api/risk-level").then(r => r.json()).catch(() => null);
  if (!data) { host.innerHTML = "<div class='settings-error'>Risk API unavailable</div>"; return; }

  const levels = [
    { id: "conservative", icon: "fa-shield", desc: "Ask before every write & change. Maximum safety." },
    { id: "balanced", icon: "fa-scale-balanced", desc: "Reads & opens run instantly; writes need a yes." },
    { id: "fearless", icon: "fa-bolt", desc: "Auto-run everything except hard-blocked dangers." },
  ];

  host.innerHTML = `
    <div class="memory-intro">How much freedom does Stonic have over your system? (Dangerous actions like <code>rm -rf /</code> are ALWAYS blocked.)</div>
    ${levels.map(l => `
      <div class="risk-option ${data.level === l.id ? "active" : ""}" data-level="${l.id}">
        <i class="fas ${l.icon}"></i>
        <div>
          <div class="risk-name">${l.id.charAt(0).toUpperCase() + l.id.slice(1)}</div>
          <div class="risk-desc">${l.desc}</div>
        </div>
        <div class="risk-check">${data.level === l.id ? '<i class="fas fa-circle-check"></i>' : ""}</div>
      </div>
    `).join("")}
  `;

  host.querySelectorAll(".risk-option").forEach(opt => {
    opt.addEventListener("click", async () => {
      const res = await fetch("/api/risk-level", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ level: opt.dataset.level }),
      }).then(r => r.json());
      if (res.success) {
        showToast(`Risk level: ${res.level}`, "success");
        loadRisk(host);
      } else showToast(res.error || "Failed", "error");
    });
  });
}

// ── utils ──────────────────────────────────────────────────────────────────────

function esc(s) {
  const d = document.createElement("div");
  d.textContent = String(s ?? "");
  return d.innerHTML;
}
