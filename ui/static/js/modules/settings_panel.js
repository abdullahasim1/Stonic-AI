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
        <button class="settings-tab" data-tab="voiceprint"><i class="fas fa-fingerprint"></i> Voice</button>
      </div>
      <div class="settings-body">
        <div class="settings-content active" id="tab-soul"></div>
        <div class="settings-content" id="tab-memory"></div>
        <div class="settings-content" id="tab-skills"></div>
        <div class="settings-content" id="tab-risk"></div>
        <div class="settings-content" id="tab-voiceprint"></div>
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
    else if (tab === "voiceprint") await loadVoiceprint(host);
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

// ── VOICEPRINT (voice biometrics — "kaun bol raha hai?") ───────────────────────

async function loadVoiceprint(host) {
  const st = await fetch("/api/voiceprint/status").then(r => r.json()).catch(() => null);
  if (!st) { host.innerHTML = "<div class='settings-error'>Voiceprint API unavailable</div>"; return; }

  const enrolled = st.enrolled;
  const samples = st.sample_count || 0;
  const savedLang = localStorage.getItem("stonic_voice_lang") || "ur-PK";

  host.innerHTML = `
    <div style="padding:16px;background:rgba(0,229,255,0.06);border:1px solid rgba(0,229,255,0.25);border-radius:12px;margin-bottom:16px;">
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:10px;">
        <i class="fas fa-language" style="font-size:24px;color:#00e5ff;"></i>
        <div>
          <div style="font-weight:600;color:#e4e8f1;font-size:15px;">Voice Language</div>
          <div style="font-size:12px;color:#8892a4;">Speech recognition language select karo</div>
        </div>
      </div>
      <select id="vp-lang-select" style="width:100%;padding:10px;background:rgba(255,255,255,0.06);border:1px solid rgba(0,229,255,0.3);border-radius:8px;color:#e4e8f1;font-size:13px;">
        <option value="ur-PK" ${savedLang === "ur-PK" ? "selected" : ""}>Urdu (اردو)</option>
        <option value="hi-IN" ${savedLang === "hi-IN" ? "selected" : ""}>Hindi (हिन्दी)</option>
        <option value="en-US" ${savedLang === "en-US" ? "selected" : ""}>English (US)</option>
        <option value="en-GB" ${savedLang === "en-GB" ? "selected" : ""}>English (UK)</option>
      </select>
    </div>
    <div class="voiceprint-card" style="padding:16px;background:rgba(16,185,129,0.06);border:1px solid rgba(16,185,129,0.25);border-radius:12px;margin-bottom:16px;">
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:10px;">
        <i class="fas fa-fingerprint" style="font-size:28px;color:#10b981;"></i>
        <div>
          <div style="font-weight:600;color:#e4e8f1;font-size:15px;">Voice Biometrics</div>
          <div style="font-size:12px;color:#8892a4;">${enrolled ? `Enrolled (${samples} samples) — Stonic tumhari awaaz pehchanti hai ✅` : "Stonic ko apni awaaz pehchana do — 5 samples"}</div>
        </div>
      </div>
      <div style="display:flex;gap:6px;margin:12px 0;">
        ${[1,2,3,4,5].map(i => `<div style="flex:1;height:6px;border-radius:3px;background:${i <= samples ? '#10b981' : 'rgba(255,255,255,0.1)'};"></div>`).join("")}
      </div>
      ${enrolled ? `
        <div style="display:flex;gap:8px;">
          <button class="voiceprint-btn" id="vp-reset-btn" style="flex:1;padding:10px;background:rgba(255,71,87,0.15);border:1px solid rgba(255,71,87,0.4);color:#ff4757;border-radius:8px;cursor:pointer;font-size:13px;">🗑 Reset Voiceprint</button>
          <button class="voiceprint-btn" id="vp-test-btn" style="flex:1;padding:10px;background:rgba(0,229,255,0.1);border:1px solid rgba(0,229,255,0.35);color:#00e5ff;border-radius:8px;cursor:pointer;font-size:13px;">🎤 Test Recognition</button>
        </div>
      ` : `
        <button id="vp-enroll-btn" style="width:100%;padding:12px;background:rgba(16,185,129,0.15);border:1px solid rgba(16,185,129,0.4);color:#10b981;border-radius:8px;cursor:pointer;font-size:14px;font-weight:600;">🎤 Start Enrollment</button>
      `}
    </div>
    <div id="vp-feedback" style="min-height:80px;"></div>
  `;

  const feedback = host.querySelector("#vp-feedback");

  // Language selector
  host.querySelector("#vp-lang-select")?.addEventListener("change", (e) => {
    localStorage.setItem("stonic_voice_lang", e.target.value);
    showToast("Voice language updated: " + e.target.value, "success");
  });

  // ENROLLMENT WIZARD — record 3s phrase per sample via MediaRecorder
  async function recordSample() {
    return new Promise((resolve) => {
      navigator.mediaDevices.getUserMedia({ audio: true }).then(stream => {
        const rec = new MediaRecorder(stream, { mimeType: "audio/webm" });
        const chunks = [];
        rec.ondataavailable = e => chunks.push(e.data);
        rec.onstop = async () => {
          stream.getTracks().forEach(t => t.stop());
          const blob = new Blob(chunks, { type: "audio/webm" });
          const b64 = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result.split(",")[1]); fr.readAsDataURL(blob); });
          resolve(b64);
        };
        rec.start();
        setTimeout(() => rec.stop(), 3000); // 3s per sample
      }).catch(() => resolve(null));
    });
  }

  host.querySelector("#vp-enroll-btn")?.addEventListener("click", async () => {
    const btn = host.querySelector("#vp-enroll-btn");
    btn.disabled = true;
    const phrases = st.phrases || [];
    let done = samples;
    for (let i = done; i < 5; i++) {
      const phrase = phrases[Math.min(i, phrases.length - 1)] || "Hello Stonic";
      feedback.innerHTML = `<div style="padding:16px;text-align:center;color:#e4e8f1;">
        <i class="fas fa-microphone" style="font-size:32px;color:#10b981;animation:pulse 1s infinite;"></i>
        <p style="margin:12px 0 4px;font-weight:600;">Sample ${i + 1}/5 — bolo:</p>
        <p style="color:#00e5ff;font-style:italic;">"${phrase}"</p>
        <p style="font-size:11px;color:#8892a4;">Recording 3 seconds...</p>
      </div>`;
      const b64 = await recordSample();
      if (!b64) { feedback.innerHTML = "<div class='settings-error'>Mic access nahi mila</div>"; btn.disabled = false; return; }
      const res = await fetch("/api/voiceprint/enroll", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audio_base64: b64, mime_type: "audio/webm" })
      }).then(r => r.json()).catch(() => null);
      if (!res?.success) {
        feedback.innerHTML = `<div class='settings-error'>${res?.error || "Sample failed — dobara try karo"}</div>`;
        btn.disabled = false; return;
      }
      done = res.sample_count;
    }
    feedback.innerHTML = `<div style="padding:16px;text-align:center;color:#10b981;font-weight:600;">
      🎉 Voiceprint complete! Ab Stonic sirf TUMHARI awaaz pehchanti hai.
    </div>`;
    loadVoiceprint(host); // re-render enrolled state
  });

  // RESET
  host.querySelector("#vp-reset-btn")?.addEventListener("click", async () => {
    await fetch("/api/voiceprint/reset", { method: "POST" });
    loadVoiceprint(host);
  });

  // TEST — bolo aur dekho Stonic pehchan ke dikhati hai
  host.querySelector("#vp-test-btn")?.addEventListener("click", async () => {
    feedback.innerHTML = `<div style="padding:16px;text-align:center;color:#e4e8f1;">
      <i class="fas fa-microphone" style="font-size:32px;color:#00e5ff;"></i>
      <p>Kuch bhi 3 second bolo — Stonic guess karegi kaun ho...</p>
    </div>`;
    const b64 = await recordSample();
    if (!b64) { feedback.innerHTML = "<div class='settings-error'>Mic access nahi mila</div>"; return; }
    const res = await fetch("/api/voiceprint/verify", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audio_base64: b64, mime_type: "audio/webm" })
    }).then(r => r.json()).catch(() => null);
    if (res?.verified === true) {
      feedback.innerHTML = `<div style="padding:16px;text-align:center;color:#10b981;font-weight:600;font-size:15px;">
        ✅ "Ye to mera Abdullah hai!" (${Math.round((res.score || 0) * 100)}% match)
      </div>`;
    } else if (res?.verified === false) {
      feedback.innerHTML = `<div style="padding:16px;text-align:center;color:#ff4757;font-weight:600;font-size:15px;">
        🚫 "Tum Abdullah nahi ho!" (${Math.round((res.score || 0) * 100)}% match — stranger detected)
      </div>`;
    } else {
      feedback.innerHTML = `<div class='settings-error'>${res?.error || "Audio clear nahi thi — dobara try karo"}</div>`;
    }
  });

  // ── VOICE CLONING (XTTS-v2 local — apni awaaz mein bolo) ──────────
  const vcStatus = await fetch("/api/voiceclone/status").then(r => r.json()).catch(() => null);
  const vcHost = document.createElement("div");
  vcHost.innerHTML = `
    <div class="voiceclone-card" style="padding:16px;background:rgba(168,85,247,0.06);border:1px solid rgba(168,85,247,0.25);border-radius:12px;margin-top:20px;">
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:8px;">
        <i class="fas fa-headphones" style="font-size:24px;color:#a855f7;"></i>
        <div>
          <div style="font-weight:600;color:#e4e8f1;font-size:15px;">Voice Cloning (Local XTTS)</div>
          <div style="font-size:12px;color:#8892a4;">${vcStatus?.reference_set ? "Reference set ✅ — Stonic tumhari awaaz mein bol sakti hai" : "Apni awaaz ka 6-sec sample do → Stonic usi awaaz mein bolegi"}</div>
        </div>
      </div>
      ${vcStatus?.reference_set ? `
        <div style="display:flex;gap:6px;margin-bottom:10px;">
          <input id="vc-text-input" placeholder="Kuch likho jo Stonic tumhari awaaz mein bole..." style="flex:1;padding:9px;background:rgba(255,255,255,0.06);border:1px solid rgba(168,85,247,0.3);border-radius:8px;color:#e4e8f1;font-size:13px;outline:none;" />
          <button id="vc-speak-btn" style="padding:9px 14px;background:rgba(168,85,247,0.2);border:1px solid rgba(168,85,247,0.45);color:#a855f7;border-radius:8px;cursor:pointer;font-size:13px;">🔊 Bolo</button>
        </div>
        <button id="vc-reset-btn" style="padding:8px;background:rgba(255,71,87,0.12);border:1px solid rgba(255,71,87,0.35);color:#ff4757;border-radius:8px;cursor:pointer;font-size:12px;width:100%;">🗑 Reference Delete</button>
      ` : `
        <button id="vc-record-btn" style="width:100%;padding:12px;background:rgba(168,85,247,0.15);border:1px solid rgba(168,85,247,0.4);color:#a855f7;border-radius:8px;cursor:pointer;font-size:14px;font-weight:600;">🎙 Awaz Ka Sample Do (6 sec)</button>
      `}
      <div id="vc-feedback" style="margin-top:10px;min-height:40px;font-size:12px;color:#8892a4;"></div>
    </div>
  `;
  host.appendChild(vcHost);
  const vcFeedback = vcHost.querySelector("#vc-feedback");

  // Record reference — custom 6s recorder
  async function recordReference() {
    return new Promise((resolve) => {
      navigator.mediaDevices.getUserMedia({ audio: true }).then(stream => {
        const rec = new MediaRecorder(stream, { mimeType: "audio/webm" });
        const chunks = [];
        rec.ondataavailable = e => chunks.push(e.data);
        rec.onstop = async () => {
          stream.getTracks().forEach(t => t.stop());
          const blob = new Blob(chunks, { type: "audio/webm" });
          const b64 = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(fr.result.split(",")[1]); fr.readAsDataURL(blob); });
          resolve(b64);
        };
        rec.start();
        setTimeout(() => rec.stop(), 6000);
      }).catch(() => resolve(null));
    });
  }
  const vcRecordBtn = vcHost.querySelector("#vc-record-btn");
  if (vcRecordBtn) {
    vcRecordBtn.addEventListener("click", async () => {
      vcRecordBtn.disabled = true;
      vcFeedback.innerHTML = "🎙 6 second record ho raha hai — normally bolo jaise kisi se baat kar rahe ho...";
      const b64 = await recordReference();
      if (!b64) { vcFeedback.innerHTML = "<span style='color:#ff4757;'>Mic access nahi mila</span>"; vcRecordBtn.disabled = false; return; }
      vcFeedback.innerHTML = "⏳ Saving reference...";
      const res = await fetch("/api/voiceclone/reference", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audio_base64: b64, mime_type: "audio/webm" })
      }).then(r => r.json()).catch(() => null);
      if (res?.success) {
        vcFeedback.innerHTML = "<span style='color:#10b981;'>✅ Reference saved! Ab 'Bolo' se test karo (pehli baar model load hoga — 1-2 min)</span>";
        setTimeout(() => loadVoiceprint(host), 1500);
      } else {
        vcFeedback.innerHTML = `<span style='color:#ff4757;'>${res?.error || "Save failed"}</span>`;
        vcRecordBtn.disabled = false;
      }
    });
  }
  // Speak in cloned voice
  vcHost.querySelector("#vc-speak-btn")?.addEventListener("click", async () => {
    const text = vcHost.querySelector("#vc-text-input")?.value?.trim();
    if (!text) { vcFeedback.innerHTML = "Pehle kuch likho"; return; }
    vcFeedback.innerHTML = "⏳ XTTS generate kar raha hai (CPU: 30-60s)...";
    const res = await fetch("/api/voiceclone/speak", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, language: "ur" })
    }).then(r => r.json()).catch(() => null);
    if (res?.success) {
      const audio = new Audio(`data:audio/wav;base64,${res.audio_base64}`);
      audio.play();
      vcFeedback.innerHTML = `<span style='color:#10b981;'>🔊 ${res.duration_sec}s audio (${res.took_sec}s mein bana)</span>`;
    } else {
      vcFeedback.innerHTML = `<span style='color:#ff4757;'>${res?.error || "Clone failed"}</span>`;
    }
  });
  // Reset reference
  vcHost.querySelector("#vc-reset-btn")?.addEventListener("click", async () => {
    await fetch("/api/voiceclone/reset", { method: "POST" });
    loadVoiceprint(host);
  });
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
