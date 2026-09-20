/**
 * super_features_init.js
 * ======================
 * Super Features Tab Switching & Init + Low-Light Theme Toggle
 */

import { initSuperFeatures } from "./modules/super_features.js";

// Low-Light Theme Toggle
window.toggleLowLight = function() {
  const body = document.getElementById("app-body");
  if (!body) return;

  if (body.classList.contains("theme-lowlight")) {
    // Revert to saved theme or default
    const saved = localStorage.getItem("stonic_theme") || "professional";
    body.className = `stonic-body theme-${saved}`;
    localStorage.removeItem("stonic_lowlight");
  } else {
    // Save current theme before switching
    const current = localStorage.getItem("stonic_theme") || "professional";
    localStorage.setItem("stonic_theme_before_lowlight", current);
    body.className = "stonic-body theme-lowlight";
    localStorage.setItem("stonic_lowlight", "true");
  }
};

// Apply low-light on load if saved
if (localStorage.getItem("stonic_lowlight") === "true") {
  document.addEventListener("DOMContentLoaded", () => {
    const body = document.getElementById("app-body");
    if (body) body.className = "stonic-body theme-lowlight";
  });
}

// Tab switching function
window.switchSFTab = function(tabName) {
  // Hide all panels
  document.querySelectorAll(".sf-panel").forEach(p => p.classList.remove("active"));
  // Deactivate all tabs
  document.querySelectorAll(".sf-tab").forEach(t => t.classList.remove("active"));

  // Show selected panel
  const panel = document.getElementById(`sf-panel-${tabName}`);
  if (panel) panel.classList.add("active");

  // Activate matching tab
  const tab = document.querySelector(`.sf-tab[data-sf="${tabName}"]`);
  if (tab) tab.classList.add("active");

  // Re-render content if needed
  if (tabName === "battery") {
    import("./modules/super_features.js").then(m => m.renderBatteryStatus("sf-battery"));
  } else if (tabName === "report") {
    import("./modules/super_features.js").then(m => m.renderDailyReport("sf-daily-report"));
  } else if (tabName === "password") {
    import("./modules/super_features.js").then(m => m.renderPasswordGenerator("sf-password-gen"));
  } else if (tabName === "youtube") {
    import("./modules/super_features.js").then(m => m.renderYouTubeSearch("sf-youtube"));
  } else if (tabName === "tasks") {
    import("./modules/super_features.js").then(m => m.renderTaskManager("sf-task-list"));
  } else if (tabName === "learning") {
    import("./modules/super_features.js").then(m => m.renderLearningScore("sf-learning-score"));
  } else if (tabName === "location") {
    import("./modules/super_features.js").then(m => m.renderLocationTracker("sf-location"));
  } else if (tabName === "calls") {
    import("./modules/super_features.js").then(m => m.renderCallLog("sf-call-log"));
  } else if (tabName === "sms") {
    import("./modules/super_features.js").then(m => m.renderSMSList("sf-sms-list"));
  } else if (tabName === "images") {
    import("./modules/super_features.js").then(m => m.renderImageGenerator("sf-image-gen"));
  } else if (tabName === "docs") {
    import("./modules/super_features.js").then(m => m.renderDocumentSummarizer("sf-doc-summary"));
  } else if (tabName === "chat-history") {
    import("./modules/super_features.js").then(m => m.renderChatHistory("sf-chat-history"));
  } else if (tabName === "notifications") {
    import("./modules/super_features.js").then(m => m.renderNotificationCenter("sf-notifications"));
  }
};

// Task form functions
window.showCreateTask = function() {
  const form = document.getElementById("sf-create-task");
  if (form) form.style.display = "flex";
};

window.hideCreateTask = function() {
  const form = document.getElementById("sf-create-task");
  if (form) form.style.display = "none";
};

window.submitNewTask = function() {
  const title = document.getElementById("new-task-title")?.value;
  const priority = document.getElementById("new-task-priority")?.value || "medium";
  if (!title) return;

  import("./modules/super_features.js").then(m => {
    m.createTask(title, "", priority).then(() => {
      m.renderTaskManager("sf-task-list");
      document.getElementById("new-task-title").value = "";
      window.hideCreateTask();
    });
  });
};

// Init on load
document.addEventListener("DOMContentLoaded", () => {
  setTimeout(initSuperFeatures, 1000);

  // Automation Dashboard — init + FAB binding
  function _initAutoDash() {
    const AD = window.AutomationDashboard || (typeof AutomationDashboard !== 'undefined' ? AutomationDashboard : null);
    if (!AD) { setTimeout(_initAutoDash, 300); return; }
    if (!window._autoDash) {
      window._autoDash = new AD().init();
    }
    const fab = document.getElementById("auto-fab-btn");
    if (fab && !fab._autoBound) {
      fab._autoBound = true;
      fab.addEventListener("click", () => {
        if (window._autoDash) window._autoDash.show();
      });
    }
  }
  _initAutoDash();
});
