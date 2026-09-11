/**
 * super_features.js
 * =================
 * 50 Super Features Frontend Logic
 */

// ==========================================
// API Helper
// ==========================================

async function api(endpoint, method = "GET", body = null) {
  try {
    const opts = { method, headers: { "Content-Type": "application/json" } };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(endpoint, opts);
    return await res.json();
  } catch (e) {
    console.error(`API Error [${endpoint}]:`, e);
    return { success: false, error: e.message };
  }
}

// ==========================================
// 1. CHAT MEMORY
// ==========================================

async function saveChatMessage(role, content) {
  return api("/api/chat/save", "POST", { role, content });
}

async function getChatHistory(limit = 50) {
  return api(`/api/chat/history?limit=${limit}`);
}

async function searchChats(query) {
  return api("/api/chat/search", "POST", { query });
}

async function getChatStats() {
  return api("/api/chat/stats");
}

// ==========================================
// 2. SMART REPLIES
// ==========================================

async function getSmartReplies(context) {
  return api("/api/smart-replies", "POST", { context });
}

// ==========================================
// 3. VOICE HISTORY
// ==========================================

async function saveVoiceCommand(command, response, duration_ms, success) {
  return api("/api/voice/history/save", "POST", { command, response, duration_ms, success });
}

async function getVoiceHistory(limit = 20) {
  return api(`/api/voice/history?limit=${limit}`);
}

async function getFrequentCommands() {
  return api("/api/voice/frequent");
}

// ==========================================
// 4. LEARNING DASHBOARD
// ==========================================

async function getLearningScore() {
  return api("/api/learning/score");
}

async function getLearningMetrics(days = 7) {
  return api(`/api/learning/metrics?days=${days}`);
}

// ==========================================
// 5-10. PHONE FEATURES
// ==========================================

async function getAppUsage() {
  return api("/api/phone/app-usage");
}

async function getCallLog(limit = 10) {
  return api(`/api/phone/calls?limit=${limit}`);
}

async function sendSMS(number, message) {
  return api("/api/phone/sms", "POST", { number, message });
}

async function getSMS(limit = 10) {
  return api(`/api/phone/sms/history?limit=${limit}`);
}

async function getBatteryStatus() {
  return api("/api/phone/battery");
}

async function getPhonePhotos(limit = 10) {
  return api(`/api/phone/photos?limit=${limit}`);
}

async function pullPhoto(filename) {
  return api("/api/phone/photo/pull", "POST", { filename });
}

async function getPhoneLocation() {
  return api("/api/phone/location");
}

// ==========================================
// 11-15. BROWSER FEATURES
// ==========================================

async function getBrowserTabs() {
  return api("/api/browser/tabs");
}

// ==========================================
// 16. YOUTUBE CONTROL
// ==========================================

async function youtubeSearch(query) {
  return api("/api/youtube/play", "POST", { query });
}

async function youtubeChannel(channel) {
  return api("/api/youtube/play", "POST", { query: channel });
}

async function youtubeControl(control) {
  return api("/api/youtube/control", "POST", { control });
}

// ==========================================
// 21. DAILY REPORT
// ==========================================

async function getDailyReport() {
  return api("/api/reports/daily");
}

// ==========================================
// 27. PASSWORD GENERATOR
// ==========================================

async function generatePassword(length = 16, symbols = true) {
  return api("/api/passwords/generate", "POST", { length, include_symbols: symbols });
}

async function savePassword(site, username, password, notes = "") {
  return api("/api/passwords/save", "POST", { site, username, password, notes });
}

async function getSavedSites() {
  return api("/api/passwords/sites");
}

// ==========================================
// 31. IMAGE GENERATION
// ==========================================

async function generateImagePrompt(description) {
  return api("/api/image/generate", "POST", { description });
}

async function getImageSuggestions(style = "general") {
  return api(`/api/image/suggestions?style=${style}`);
}

// ==========================================
// 32. DOCUMENT SUMMARY
// ==========================================

async function summarizeDocument(text, maxLength = 200) {
  return api("/api/docs/summarize", "POST", { text, max_length: maxLength });
}

// ==========================================
// 35. TASK MANAGER
// ==========================================

async function createTask(title, description = "", priority = "medium", dueDate = "") {
  return api("/api/tasks/create", "POST", { title, description, priority, due_date: dueDate });
}

async function getTasks(status = null, priority = null) {
  let url = "/api/tasks?";
  if (status) url += `status=${status}&`;
  if (priority) url += `priority=${priority}`;
  return api(url);
}

async function completeTask(taskId) {
  return api(`/api/tasks/complete/${taskId}`, "POST");
}

async function deleteTask(taskId) {
  return api(`/api/tasks/${taskId}`, "DELETE");
}

async function getTaskStats() {
  return api("/api/tasks/stats");
}

// ==========================================
// 38. NOTIFICATION CENTER
// ==========================================

async function addNotification(title, message, category = "info") {
  return api("/api/notifications", "POST", { title, message, category });
}

async function getNotifications(unreadOnly = false) {
  return api(`/api/notifications?unread_only=${unreadOnly}`);
}

// ==========================================
// 29. ACTIVITY MONITOR
// ==========================================

async function logActivity(type, details = "", duration = 0) {
  return api("/api/activity/log", "POST", { activity_type: type, details, duration });
}

async function getTodayActivity() {
  return api("/api/activity/today");
}

// ==========================================
// UI RENDERERS
// ==========================================

function renderChatHistory(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getChatHistory(20).then(data => {
    if (!data.success || !data.messages.length) {
      el.innerHTML = '<div class="sf-empty">No chat history yet</div>';
      return;
    }
    el.innerHTML = data.messages.map(m => `
      <div class="sf-chat-msg sf-role-${m.role}">
        <span class="sf-role-badge">${m.role === 'user' ? 'You' : 'AI'}</span>
        <span class="sf-msg-text">${escapeHtml(m.content).substring(0, 100)}</span>
        <span class="sf-msg-time">${formatTime(m.timestamp)}</span>
      </div>
    `).join('');
  });
}

function renderTaskManager(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getTasks().then(data => {
    if (!data.success || !data.tasks.length) {
      el.innerHTML = '<div class="sf-empty">No tasks yet. Create one!</div>';
      return;
    }
    el.innerHTML = data.tasks.map(t => `
      <div class="sf-task-item sf-priority-${t.priority}">
        <div class="sf-task-header">
          <span class="sf-task-title">${escapeHtml(t.title)}</span>
          <span class="sf-task-badge ${t.status}">${t.status}</span>
        </div>
        ${t.description ? `<div class="sf-task-desc">${escapeHtml(t.description).substring(0, 60)}</div>` : ''}
        <div class="sf-task-actions">
          ${t.status === 'pending' ? `<button onclick="completeTask(${t.id}).then(() => renderTaskManager('${containerId}'))" class="sf-btn sf-btn-success">Done</button>` : ''}
          <button onclick="deleteTask(${t.id}).then(() => renderTaskManager('${containerId}'))" class="sf-btn sf-btn-danger">Delete</button>
        </div>
      </div>
    `).join('');
  });
}

function renderNotificationCenter(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getNotifications().then(data => {
    if (!data.success || !data.notifications.length) {
      el.innerHTML = '<div class="sf-empty">No notifications</div>';
      return;
    }
    el.innerHTML = data.notifications.map(n => `
      <div class="sf-notif-item ${n.read ? 'read' : 'unread'}">
        <div class="sf-notif-title">${escapeHtml(n.title)}</div>
        <div class="sf-notif-msg">${escapeHtml(n.message)}</div>
        <div class="sf-notif-time">${formatTime(n.timestamp)}</div>
      </div>
    `).join('');
  });
}

function renderBatteryStatus(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getBatteryStatus().then(data => {
    if (!data.success) {
      el.innerHTML = '<div class="sf-empty">Phone not connected</div>';
      return;
    }
    const level = data.level || 0;
    const color = level > 50 ? '#00ff64' : level > 20 ? '#ffc800' : '#ff0040';
    el.innerHTML = `
      <div class="sf-battery">
        <div class="sf-battery-bar" style="width:${level}%;background:${color}"></div>
        <span class="sf-battery-text">${level}%</span>
      </div>
      <div class="sf-battery-info">Status: ${data.status || 'Unknown'}</div>
      ${data.tips?.length ? `<div class="sf-tips">${data.tips.map(t => `<div class="sf-tip">💡 ${t}</div>`).join('')}</div>` : ''}
    `;
  });
}

function renderLocationTracker(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getPhoneLocation().then(data => {
    if (!data.success || !data.lat) {
      el.innerHTML = '<div class="sf-empty">Location not available</div>';
      return;
    }
    el.innerHTML = `
      <div class="sf-location">
        <div class="sf-loc-coords">
          <span>Lat: ${data.lat.toFixed(6)}</span>
          <span>Lng: ${data.lng.toFixed(6)}</span>
        </div>
        <a href="https://maps.google.com/?q=${data.lat},${data.lng}" target="_blank" class="sf-btn sf-btn-cyan">Open in Maps</a>
      </div>
    `;
  });
}

function renderPasswordGenerator(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div class="sf-pwd-gen">
      <div class="sf-pwd-row">
        <input type="number" id="pwd-length" value="16" min="8" max="64" class="sf-input">
        <label class="sf-checkbox"><input type="checkbox" id="pwd-symbols" checked> Symbols</label>
        <button onclick="generateAndShowPassword()" class="sf-btn sf-btn-cyan">Generate</button>
      </div>
      <div id="pwd-output" class="sf-pwd-output"></div>
    </div>
  `;
}

function generateAndShowPassword() {
  const length = parseInt(document.getElementById("pwd-length")?.value || 16);
  const symbols = document.getElementById("pwd-symbols")?.checked ?? true;
  generatePassword(length, symbols).then(data => {
    const out = document.getElementById("pwd-output");
    if (out && data.success) {
      out.innerHTML = `
        <div class="sf-pwd-result">
          <code>${data.password}</code>
          <span class="sf-pwd-strength">${data.strength}</span>
        </div>
      `;
    }
  });
}

function renderDailyReport(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getDailyReport().then(data => {
    if (!data.success) {
      el.innerHTML = '<div class="sf-empty">No data for today</div>';
      return;
    }
    const r = data.report;
    el.innerHTML = `
      <div class="sf-report">
        <div class="sf-report-date">${r.date}</div>
        <div class="sf-report-grid">
          <div class="sf-stat"><span class="sf-stat-val">${r.summary.chat_messages}</span><span class="sf-stat-lbl">Chats</span></div>
          <div class="sf-stat"><span class="sf-stat-val">${r.summary.voice_commands}</span><span class="sf-stat-lbl">Voice</span></div>
          <div class="sf-stat"><span class="sf-stat-val">${r.summary.tasks_completed}</span><span class="sf-stat-lbl">Tasks Done</span></div>
          <div class="sf-stat"><span class="sf-stat-val">${r.productivity_score}</span><span class="sf-stat-lbl">Score</span></div>
        </div>
        ${r.highlights?.length ? `<div class="sf-highlights">${r.highlights.map(h => `<div>✅ ${h}</div>`).join('')}</div>` : ''}
      </div>
    `;
  });
}

function renderLearningScore(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getLearningScore().then(data => {
    if (!data.success) {
      el.innerHTML = '<div class="sf-empty">No learning data</div>';
      return;
    }
    el.innerHTML = `
      <div class="sf-learning">
        <div class="sf-score-circle">
          <span class="sf-score-val">${data.score}</span>
          <span class="sf-score-lbl">${data.level}</span>
        </div>
        <div class="sf-learning-stats">
          <div>💬 ${data.total_chats} chats</div>
          <div>🎤 ${data.total_voice_commands} voice cmds</div>
          <div>✅ ${data.completed_tasks} tasks done</div>
        </div>
      </div>
    `;
  });
}

function renderImageGenerator(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div class="sf-img-gen">
      <textarea id="img-prompt" class="sf-textarea" placeholder="Describe the image you want..." rows="2"></textarea>
      <div class="sf-img-actions">
        <select id="img-style" class="sf-select">
          <option value="general">General</option>
          <option value="photo">Photo</option>
          <option value="art">Art</option>
        </select>
        <button onclick="generateImage()" class="sf-btn sf-btn-cyan">Generate Prompt</button>
      </div>
      <div id="img-output" class="sf-img-output"></div>
    </div>
  `;
}

function generateImage() {
  const prompt = document.getElementById("img-prompt")?.value || "";
  if (!prompt) return;
  generateImagePrompt(prompt).then(data => {
    const out = document.getElementById("img-output");
    if (out && data.success) {
      out.innerHTML = `<div class="sf-img-prompt"><strong>Enhanced Prompt:</strong> ${data.prompt}</div>`;
    }
  });
}

function renderDocumentSummarizer(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div class="sf-doc-sum">
      <textarea id="doc-text" class="sf-textarea" placeholder="Paste document text here..." rows="3"></textarea>
      <button onclick="summarizeDoc()" class="sf-btn sf-btn-cyan">Summarize</button>
      <div id="doc-output" class="sf-doc-output"></div>
    </div>
  `;
}

function summarizeDoc() {
  const text = document.getElementById("doc-text")?.value || "";
  if (!text) return;
  summarizeDocument(text).then(data => {
    const out = document.getElementById("doc-output");
    if (out && data.success) {
      out.innerHTML = `
        <div class="sf-summary">
          <p>${data.summary}</p>
          <small>${data.original_words} words → ${data.summary_words} words</small>
        </div>
      `;
    }
  });
}

function renderCallLog(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getCallLog(5).then(data => {
    if (!data.success || !data.calls?.length) {
      el.innerHTML = '<div class="sf-empty">No recent calls (phone may not be connected)</div>';
      return;
    }
    el.innerHTML = data.calls.map(c => `
      <div class="sf-call-item">${c.raw?.substring(0, 80) || 'Call'}</div>
    `).join('');
  });
}

function renderSMSList(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  getSMS(5).then(data => {
    if (!data.success || !data.messages?.length) {
      el.innerHTML = '<div class="sf-empty">No SMS found</div>';
      return;
    }
    el.innerHTML = data.messages.map(m => `
      <div class="sf-sms-item">${m.raw?.substring(0, 80) || 'Message'}</div>
    `).join('');
  });
}

function renderYouTubeSearch(containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  el.innerHTML = `
    <div class="sf-yt">
      <div class="sf-yt-row">
        <input type="text" id="yt-query" class="sf-input" placeholder="Search YouTube...">
        <button id="yt-play-btn" class="sf-btn sf-btn-red">▶ Play</button>
      </div>
      <div class="sf-yt-controls" style="display:flex; gap:6px; margin-top:8px; flex-wrap:wrap;">
        <button data-yt-ctrl="pause" class="sf-btn" style="padding:4px 10px; font-size:11px;">⏸ Pause</button>
        <button data-yt-ctrl="play" class="sf-btn" style="padding:4px 10px; font-size:11px;">▶ Resume</button>
        <button data-yt-ctrl="next" class="sf-btn" style="padding:4px 10px; font-size:11px;">⏭ Next</button>
        <button data-yt-ctrl="previous" class="sf-btn" style="padding:4px 10px; font-size:11px;">⏮ Prev</button>
        <button data-yt-ctrl="volume_down" class="sf-btn" style="padding:4px 10px; font-size:11px;">🔉-</button>
        <button data-yt-ctrl="volume_up" class="sf-btn" style="padding:4px 10px; font-size:11px;">🔊+</button>
        <button data-yt-ctrl="mute" class="sf-btn" style="padding:4px 10px; font-size:11px;">🔇 Mute</button>
        <button data-yt-ctrl="fullscreen" class="sf-btn" style="padding:4px 10px; font-size:11px;">⛶ Full</button>
      </div>
    </div>
  `;

  document.getElementById("yt-play-btn")?.addEventListener("click", () => {
    const q = document.getElementById("yt-query")?.value || "";
    if (!q) return;
    youtubeSearch(q).then(data => {
      if (data.success) {
        showNotification("YouTube", `Opening: ${q}`, "info");
      } else {
        showNotification("YouTube", data.error || "Failed", "error");
      }
    });
  });

  el.querySelectorAll("[data-yt-ctrl]").forEach(btn => {
    btn.addEventListener("click", () => {
      const control = btn.getAttribute("data-yt-ctrl");
      youtubeControl(control).then(data => {
        if (data.success) {
          showNotification("YouTube", `Player: ${data.state || control}`, "info");
        } else {
          showNotification("YouTube", data.error || "Failed", "error");
        }
      });
    });
  });
}

// ==========================================
// HELPER FUNCTIONS
// ==========================================

function escapeHtml(text) {
  if (!text) return "";
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function formatTime(ts) {
  if (!ts) return "";
  try {
    const d = new Date(ts);
    const now = new Date();
    const diff = now - d;
    if (diff < 60000) return "Just now";
    if (diff < 3600000) return `${Math.floor(diff/60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff/3600000)}h ago`;
    return d.toLocaleDateString();
  } catch { return ""; }
}

function showNotification(title, msg, type = "info") {
  addNotification(title, msg, type);
}

// ==========================================
// INIT SUPER FEATURES
// ==========================================

function initSuperFeatures() {
  // Render all feature panels
  renderChatHistory("sf-chat-history");
  renderTaskManager("sf-task-list");
  renderNotificationCenter("sf-notifications");
  renderBatteryStatus("sf-battery");
  renderLocationTracker("sf-location");
  renderPasswordGenerator("sf-password-gen");
  renderDailyReport("sf-daily-report");
  renderLearningScore("sf-learning-score");
  renderImageGenerator("sf-image-gen");
  renderDocumentSummarizer("sf-doc-summary");
  renderCallLog("sf-call-log");
  renderSMSList("sf-sms-list");
  renderYouTubeSearch("sf-youtube");

  // Auto-refresh battery every 60s
  setInterval(() => renderBatteryStatus("sf-battery"), 60000);
}

export {
  initSuperFeatures,
  renderChatHistory,
  renderTaskManager,
  renderNotificationCenter,
  renderBatteryStatus,
  renderLocationTracker,
  renderPasswordGenerator,
  renderDailyReport,
  renderLearningScore,
  renderImageGenerator,
  renderDocumentSummarizer,
  renderCallLog,
  renderSMSList,
  renderYouTubeSearch,
  saveChatMessage,
  getSmartReplies,
  createTask,
  completeTask,
  deleteTask,
  generatePassword,
  savePassword
};
