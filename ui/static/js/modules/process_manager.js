// =========================================================
// PROCESS MANAGER MODULE (process_manager.js)
// =========================================================

import { appendChatMessage } from "./chat_terminal.js";

export function setupProcessManager() {
  document
    .getElementById("open-process-btn")
    ?.addEventListener("click", openProcessModal);
  document
    .getElementById("btn-refresh-procs")
    ?.addEventListener("click", loadProcesses);
}

export async function openProcessModal() {
  const modal = document.getElementById("modal-processes");
  if (modal) modal.style.display = "flex";
  await loadProcesses();
}

export async function loadProcesses() {
  const body = document.getElementById("processes-table-body");
  if (!body) return;
  body.innerHTML =
    '<div style="color:var(--text-muted);font-size:11px;">Querying system processes...</div>';

  try {
    const res = await fetch("/api/processes");
    const data = await res.json();
    if (data.success && data.processes) {
      body.innerHTML = "";
      data.processes.forEach((p) => {
        const row = document.createElement("div");
        row.className = "memory-item-card";
        row.innerHTML = `
          <div>
            <span class="memory-key">${p.name}</span>
            <span class="memory-val">PID: ${p.pid} | CPU: ${p.cpu}% | RAM: ${p.memory}%</span>
          </div>
          <button class="modal-pill-btn" style="background:rgba(239,68,68,0.2);border-color:var(--neon-red);color:var(--neon-red);">Kill</button>
        `;
        row.querySelector("button").addEventListener("click", async () => {
          try {
            await fetch("/api/processes/terminate", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ target: p.pid }),
            });
            row.remove();
            appendChatMessage(
              "SYSTEM",
              `Terminated process ${p.name} (${p.pid}).`,
              "msg-system",
            );
          } catch (err) {}
        });
        body.appendChild(row);
      });
    }
  } catch (e) {
    body.innerHTML = "Error loading processes: " + e;
  }
}
