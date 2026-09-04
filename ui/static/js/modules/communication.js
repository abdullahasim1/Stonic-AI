// =========================================================
// COMMUNICATION HUB MODULE (communication.js)
// =========================================================

import { appendChatMessage } from "./chat_terminal.js";

export function initCommunicationHub(onSendCommand) {
  document.querySelectorAll(".comm-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.getAttribute("data-tab");
      document
        .querySelectorAll(".comm-tab")
        .forEach((t) => t.classList.remove("active"));
      document
        .querySelectorAll(".comm-tab-pane")
        .forEach((p) => (p.style.display = "none"));

      tab.classList.add("active");
      const pane = document.getElementById(`pane-${target}`);
      if (pane) pane.style.display = "flex";
    });
  });

  // WhatsApp
  document.getElementById("btn-send-wa")?.addEventListener("click", () => {
    const phone = document.getElementById("comm-wa-phone").value.trim();
    const msg = document.getElementById("comm-wa-msg").value.trim();
    if (phone && msg && onSendCommand) {
      onSendCommand(`send whatsapp to ${phone}: ${msg}`);
      const modal = document.getElementById("modal-comm-hub");
      if (modal) modal.style.display = "none";
      document.getElementById("comm-wa-msg").value = "";
    }
  });

  // SMS
  document.getElementById("btn-send-sms")?.addEventListener("click", () => {
    const phone = document.getElementById("comm-sms-phone").value.trim();
    const msg = document.getElementById("comm-sms-msg").value.trim();
    if (phone && msg && onSendCommand) {
      onSendCommand(`send sms to ${phone}: ${msg}`);
      const modal = document.getElementById("modal-comm-hub");
      if (modal) modal.style.display = "none";
    }
  });

  document.getElementById("btn-fetch-sms")?.addEventListener("click", () => {
    if (onSendCommand) onSendCommand("read sms inbox");
    const modal = document.getElementById("modal-comm-hub");
    if (modal) modal.style.display = "none";
  });

  // Email
  document
    .getElementById("btn-launch-email")
    ?.addEventListener("click", async () => {
      const to = document.getElementById("comm-email-to").value.trim();
      const subject = document
        .getElementById("comm-email-subject")
        .value.trim();
      const body = document.getElementById("comm-email-body").value.trim();

      try {
        const res = await fetch("/api/email/draft", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ to, subject, body }),
        });
        const data = await res.json();
        if (data.mailto) {
          window.open(data.mailto, "_blank");
          const modal = document.getElementById("modal-comm-hub");
          if (modal) modal.style.display = "none";
          appendChatMessage(
            "SYSTEM",
            `Email drafted to ${to}. Mail client triggered.`,
            "msg-system",
          );
        }
      } catch (e) {}
    });
}
