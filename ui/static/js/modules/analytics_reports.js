// =========================================================
// ANALYTICS & REPORTS MODULE (analytics_reports.js)
// =========================================================

import { playSciFiSound, escapeAndFormatHtml } from "./state.js";
import { playSciFiSound, escapeAndFormatHtml, escapeHtml } from "./state.js";
import { appendChatMessage } from "./chat_terminal.js";

let currentReportContent = "";

export function initAnalyticsDashboard() {
  document
    .getElementById("btn-open-analytics")
    ?.addEventListener("click", async () => {
      const modal = document.getElementById("modal-analytics");
      if (modal) modal.style.display = "flex";
      await loadAnalyticsData();
    });
}

export async function loadAnalyticsData() {
  try {
    const res = await fetch("/api/analytics");
    const data = await res.json();

    const totalCmds = document.getElementById("kpi-total-cmds");
    const meanLatency = document.getElementById("kpi-mean-latency");
    const successRate = document.getElementById("kpi-success-rate");
    const healthScore = document.getElementById("kpi-health-score");

    if (totalCmds) totalCmds.textContent = data.total_commands || 0;
    if (meanLatency) meanLatency.textContent = `${data.avg_latency_ms || 0} ms`;
    if (successRate) successRate.textContent = `${data.success_rate || 100}%`;
    if (healthScore)
      healthScore.textContent = `${data.system_health_score || 98}/100`;

    // Distribution bars
    const barsContainer = document.getElementById(
      "distribution-bars-container",
    );
    if (barsContainer && data.agent_distribution) {
      barsContainer.innerHTML = "";
      const total = Math.max(1, data.total_commands);
      for (const [agentName, count] of Object.entries(
        data.agent_distribution,
      )) {
        const pct = Math.round((count / total) * 100);
        const row = document.createElement("div");
        row.className = "dist-row";
        row.innerHTML = `
          <span style="width:55px;">${agentName}</span>
          <span style="width:55px;">${escapeHtml(agentName)}</span>
          <div class="dist-bar-track">
            <div class="dist-bar-fill" style="width:${pct}%;"></div>
          </div>
          <span style="width:40px; text-align:right;">${pct}% (${count})</span>
        `;
        barsContainer.appendChild(row);
      }
    }

    // Recent tasks log
    const logContainer = document.getElementById("tasks-log-list");
    if (logContainer && data.recent_tasks) {
      logContainer.innerHTML = "";
      data.recent_tasks.reverse().forEach((task) => {
        const item = document.createElement("div");
        item.className = "task-log-item";
        item.innerHTML = `
          <span><b>${task.agent}</b>: ${escapeAndFormatHtml(task.command)}</span>
          <span><b>${escapeHtml(task.agent)}</b>: ${escapeAndFormatHtml(task.command)}</span>
          <span style="color:var(--neon-green);">${task.latency_ms}ms</span>
        `;
        logContainer.appendChild(item);
      });
    }
  } catch (e) {
    console.error("Analytics fetch error:", e);
  }
}

export function initReportsGenerator() {
  document.getElementById("btn-open-reports")?.addEventListener("click", () => {
    const modal = document.getElementById("modal-reports");
    if (modal) modal.style.display = "flex";
    generateReport("system");
  });

  document.querySelectorAll(".report-type-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document
        .querySelectorAll(".report-type-btn")
        .forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const type = btn.getAttribute("data-type");
      generateReport(type);
    });
  });

  document
    .getElementById("btn-generate-report")
    ?.addEventListener("click", () => {
      const activeBtn = document.querySelector(".report-type-btn.active");
      const type = activeBtn ? activeBtn.getAttribute("data-type") : "system";
      generateReport(type);
    });

  document.getElementById("btn-copy-report")?.addEventListener("click", () => {
    if (currentReportContent) {
      navigator.clipboard.writeText(currentReportContent);
      appendChatMessage(
        "SYSTEM",
        "Executive Report copied to clipboard in Markdown format.",
        "msg-system",
      );
    }
  });
}

async function generateReport(type) {
  const preview = document.getElementById("report-preview-content");
  if (preview) preview.textContent = "Generating live audit telemetry...";

  try {
    const res = await fetch("/api/reports/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ type }),
    });
    const data = await res.json();
    currentReportContent = data.content;
    if (preview) preview.textContent = data.content;
    playSciFiSound("response");
  } catch (e) {
    if (preview) preview.textContent = "Error generating report: " + e;
  }
}
