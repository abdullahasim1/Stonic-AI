// =========================================================
// COMMUNICATION HUB MODULE (communication.js)
// =========================================================

import { appendChatMessage } from "./chat_terminal.js";
import { escapeHtml } from "./state.js";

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

  // ── WhatsApp Simple — Send directly via REST (no LLM) ──
  document
    .getElementById("btn-send-wa")
    ?.addEventListener("click", async () => {
      const phone = document.getElementById("comm-wa-phone").value.trim();
      const msg = document.getElementById("comm-wa-msg").value.trim();
      const btn = document.getElementById("btn-send-wa");
      const statusEl = document.getElementById("whatsapp-status");

      if (!phone || !msg) {
        if (statusEl)
          statusEl.textContent = "⚠️ Phone aur message dono chahiye";
        return;
      }

      btn.disabled = true;
      btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Sending...';
      if (statusEl) statusEl.textContent = "📤 Message bhej rahe hain...";

      try {
        const res = await fetch("/api/whatsapp-simple/send", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ phone, message: msg }),
        });
        const data = await res.json();

        if (data.success) {
          if (statusEl) statusEl.textContent = "✅ Message bhej diya!";
          appendChatMessage(
            "SYSTEM",
            `WhatsApp sent to ${phone}: ${msg}`,
            "msg-system",
          );
          document.getElementById("comm-wa-msg").value = "";
        } else {
          const err = data.error || "Send failed";
          if (statusEl) statusEl.textContent = "❌ " + err;
          appendChatMessage("SYSTEM", `WhatsApp failed: ${err}`, "msg-system");
        }
      } catch (e) {
        if (statusEl) statusEl.textContent = "❌ Network error";
        appendChatMessage(
          "SYSTEM",
          "WhatsApp send failed: network error",
          "msg-system",
        );
      }

      btn.disabled = false;
      btn.innerHTML = '<i class="fab fa-whatsapp"></i> Send WhatsApp Message';
    });

  // ── WhatsApp Simple — QR Code Connect ──
  const whatsappStart = document.getElementById("btn-whatsapp-start");
  const whatsappStop = document.getElementById("btn-whatsapp-stop");
  const whatsappQR = document.getElementById("whatsapp-qr-container");
  const whatsappStatus = document.getElementById("whatsapp-status");
  let whatsappPollTimer = null;

  async function checkWhatsAppStatus() {
    try {
      const res = await fetch("/api/whatsapp-simple/status");
      const data = await res.json();
      if (data.connected) {
        if (whatsappStatus)
          whatsappStatus.textContent = "✅ WhatsApp Connected!";
        if (whatsappQR)
          whatsappQR.innerHTML =
            '<span style="color:#25D366; font-size:14px;">✅ Connected — chatting ready!</span>';
        if (whatsappStart) whatsappStart.disabled = true;
        if (whatsappStop) whatsappStop.disabled = false;
        loadWhatsAppContacts();
        return true;
      }
      return false;
    } catch (e) {
      return false;
    }
  }

  if (whatsappStart) {
    whatsappStart.addEventListener("click", async () => {
      if (whatsappStatus)
        whatsappStatus.textContent = "Starting WhatsApp Web...";
      whatsappStart.disabled = true;
      try {
        const res = await fetch("/api/whatsapp-simple/start", {
          method: "POST",
        });
        const data = await res.json();
        if (data.success) {
          if (whatsappStatus)
            whatsappStatus.textContent = "⏳ Waiting for QR code...";
          pollWhatsAppQR();
        } else {
          if (whatsappStatus) whatsappStatus.textContent = "❌ " + data.error;
          whatsappStart.disabled = false;
        }
      } catch (e) {
        if (whatsappStatus) whatsappStatus.textContent = "❌ Connection error";
        whatsappStart.disabled = false;
      }
    });
  }

  if (whatsappStop) {
    whatsappStop.addEventListener("click", async () => {
      if (whatsappPollTimer) {
        clearTimeout(whatsappPollTimer);
        whatsappPollTimer = null;
      }
      await fetch("/api/whatsapp-simple/stop", { method: "POST" });
      if (whatsappStatus) whatsappStatus.textContent = "WhatsApp stopped";
      if (whatsappQR)
        whatsappQR.innerHTML =
          '<span style="color:var(--text-dim); font-size:12px;">Click "Start" to generate QR code</span>';
      if (whatsappStart) whatsappStart.disabled = false;
      if (whatsappStop) whatsappStop.disabled = true;
    });
  }

  async function pollWhatsAppQR() {
    let qrShown = false;
    let elapsed = 0;
    const maxWait = 180;

    async function tick() {
      if (elapsed >= maxWait) {
        if (whatsappStatus)
          whatsappStatus.textContent = "⏰ Timeout — click Start again";
        if (whatsappStart) whatsappStart.disabled = false;
        return;
      }
      elapsed += 2;
      try {
        const statusRes = await fetch("/api/whatsapp-simple/status");
        const statusData = await statusRes.json();
        if (statusData.connected) {
          if (whatsappStatus)
            whatsappStatus.textContent = "✅ WhatsApp Connected!";
          if (whatsappQR)
            whatsappQR.innerHTML =
              '<span style="color:#25D366; font-size:14px;">✅ Connected — chatting ready!</span>';
          if (whatsappStart) whatsappStart.disabled = true;
          if (whatsappStop) whatsappStop.disabled = false;
          loadWhatsAppContacts();
          return;
        }
        if (statusData.qr_available && !qrShown) {
          const qrRes = await fetch("/api/whatsapp-simple/qr");
          const qrData = await qrRes.json();
          if (qrData.qr) {
            if (whatsappStatus)
              whatsappStatus.textContent = "📱 Scan QR code from your phone";
            if (whatsappQR) whatsappQR.innerHTML = "";
            if (typeof QRCode !== "undefined") {
              const canvas = document.createElement("canvas");
              QRCode.toCanvas(
                canvas,
                qrData.qr,
                {
                  width: 220,
                  margin: 2,
                  color: { dark: "#000000", light: "#ffffff" },
                },
                (err) => {
                  if (!err && whatsappQR) whatsappQR.appendChild(canvas);
                },
              );
            } else {
              const img = document.createElement("img");
              img.src =
                "https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=" +
                encodeURIComponent(qrData.qr);
              img.style.borderRadius = "8px";
              if (whatsappQR) whatsappQR.appendChild(img);
            }
            qrShown = true;
          }
        }
        if (qrShown && !statusData.connected) {
          if (whatsappStatus)
            whatsappStatus.textContent =
              "⏳ Waiting for scan... (" + elapsed + "s)";
        }
      } catch (e) {}
      whatsappPollTimer = setTimeout(tick, 2000);
    }
    tick();
  }

  async function loadWhatsAppContacts() {
    try {
      const res = await fetch("/api/whatsapp-simple/contacts");
      const data = await res.json();
      const container = document.getElementById("whatsapp-contacts");
      if (container && data.contacts) {
        container.innerHTML = data.contacts
          .slice(0, 20)
          .map((c) => {
            const rawNum = String(c.number || c.id || "");
            const safeNum = escapeHtml(rawNum);
            const safeName = escapeHtml(c.name || "Unknown");
            return `<div class="wa-contact-item" style="padding:6px 8px; border-bottom:1px solid var(--border-color); cursor:pointer; font-size:12px;" data-phone="${safeNum}">
            <strong>${safeName}</strong><br>
            <span style="color:var(--text-dim);">${safeNum}</span>
          </div>`;
          })
          .join("");

        container.querySelectorAll(".wa-contact-item").forEach((item) => {
          item.addEventListener("click", () => {
            const phoneInput = document.getElementById("comm-wa-phone");
            if (phoneInput)
              phoneInput.value = item.getAttribute("data-phone") || "";
          });
        });
      }
    } catch (e) {}
  }

  // ── Instagram (personal, browser-based) ──
  const igStatus = document.getElementById("ig-status");
  const igResults = document.getElementById("ig-results");

  function renderIgResults(items, label) {
    if (!igResults) return;
    if (!items || !items.length) {
      igResults.innerHTML = `<em style="color:var(--text-dim);">${escapeHtml(label)}: nothing found</em>`;
      return;
    }
    igResults.innerHTML =
      `<strong>${escapeHtml(label)}</strong><br>` +
      items
        .slice(0, 15)
        .map((t) =>
          typeof t === "string"
            ? `<div style="padding:4px 0; border-bottom:1px solid var(--border-color);">${escapeHtml(t.slice(0, 150))}</div>`
            : `<div style="padding:4px 0; border-bottom:1px solid var(--border-color);"><strong>${escapeHtml(t.user || "")}</strong> ${escapeHtml(t.caption || "")}</div>`,
        )
        .join("");
  }

  document
    .getElementById("btn-ig-login")
    ?.addEventListener("click", async () => {
      if (igStatus)
        igStatus.textContent = "Opening Instagram in browser — login there...";
      try {
        const res = await fetch("/api/instagram/login", { method: "POST" });
        const data = await res.json();
        if (igStatus)
          igStatus.textContent =
            data.message || "Browser opened — login manually";
      } catch (e) {
        if (igStatus) igStatus.textContent = "❌ Failed to open browser";
      }
    });

  document
    .getElementById("btn-ig-status")
    ?.addEventListener("click", async () => {
      if (igStatus) igStatus.textContent = "Checking...";
      try {
        const res = await fetch("/api/instagram/status");
        const data = await res.json();
        const state = data.logged_in
          ? "✅ Logged in"
          : data.profile_exists
            ? "⏳ Session exists — verify with an action"
            : "❌ Not logged in";
        if (igStatus)
          igStatus.textContent = `${state} (browser: ${data.running ? "running" : "stopped"})`;
      } catch (e) {
        if (igStatus) igStatus.textContent = "❌ Status check failed";
      }
    });

  document
    .getElementById("btn-send-ig-dm")
    ?.addEventListener("click", async () => {
      const target = document
        .getElementById("comm-ig-target")
        .value.trim()
        .replace(/^@/, "");
      const msg = document.getElementById("comm-ig-msg").value.trim();
      const btn = document.getElementById("btn-send-ig-dm");
      if (!target || !msg) {
        if (igStatus)
          igStatus.textContent = "⚠️ Username aur message dono chahiye";
        return;
      }
      btn.disabled = true;
      btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Sending...';
      try {
        const res = await fetch("/api/instagram/dm", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ target, message: msg }),
        });
        const data = await res.json();
        if (data.success) {
          if (igStatus) igStatus.textContent = "✅ DM sent!";
          appendChatMessage(
            "SYSTEM",
            `Instagram DM sent to ${target}`,
            "msg-system",
          );
          document.getElementById("comm-ig-msg").value = "";
        } else if (data.needs_login) {
          if (igStatus)
            igStatus.textContent =
              "❌ Login required — click 'Open Browser Login'";
        } else {
          if (igStatus)
            igStatus.textContent = "❌ " + (data.error || "Send failed");
        }
      } catch (e) {
        if (igStatus) igStatus.textContent = "❌ Network error";
      }
      btn.disabled = false;
      btn.innerHTML = '<i class="fab fa-instagram"></i> Send Instagram DM';
    });

  document
    .getElementById("btn-ig-notifs")
    ?.addEventListener("click", async () => {
      if (igStatus) igStatus.textContent = "Fetching notifications...";
      try {
        const res = await fetch("/api/instagram/notifications");
        const data = await res.json();
        if (data.success) {
          renderIgResults(data.notifications, "Notifications");
          if (igStatus) igStatus.textContent = "";
        } else if (igStatus)
          igStatus.textContent = data.needs_login
            ? "❌ Login required"
            : "❌ " + (data.error || "Failed");
      } catch (e) {
        if (igStatus) igStatus.textContent = "❌ Network error";
      }
    });

  document
    .getElementById("btn-ig-feed")
    ?.addEventListener("click", async () => {
      if (igStatus) igStatus.textContent = "Fetching feed...";
      try {
        const res = await fetch("/api/instagram/feed");
        const data = await res.json();
        if (data.success) {
          renderIgResults(data.feed, "Feed");
          if (igStatus) igStatus.textContent = "";
        } else if (igStatus)
          igStatus.textContent = data.needs_login
            ? "❌ Login required"
            : "❌ " + (data.error || "Failed");
      } catch (e) {
        if (igStatus) igStatus.textContent = "❌ Network error";
      }
    });

  // ── Facebook (personal, browser-based) ──
  const fbStatus = document.getElementById("fb-status");
  const fbResults = document.getElementById("fb-results");

  function renderFbResults(items, label) {
    if (!fbResults) return;
    if (!items || !items.length) {
      fbResults.innerHTML = `<em style="color:var(--text-dim);">${label}: nothing found</em>`;
      return;
    }
    fbResults.innerHTML =
      `<strong>${label}</strong><br>` +
      items
        .slice(0, 15)
        .map(
          (t) =>
            `<div style="padding:4px 0; border-bottom:1px solid var(--border-color);">${String(t).slice(0, 200)}</div>`,
        )
        .join("");
  }

  document
    .getElementById("btn-fb-login")
    ?.addEventListener("click", async () => {
      if (fbStatus)
        fbStatus.textContent = "Opening Facebook in browser — login there...";
      try {
        const res = await fetch("/api/facebook/login", { method: "POST" });
        const data = await res.json();
        if (fbStatus)
          fbStatus.textContent =
            data.message || "Browser opened — login manually";
      } catch (e) {
        if (fbStatus) fbStatus.textContent = "❌ Failed to open browser";
      }
    });

  document
    .getElementById("btn-fb-status")
    ?.addEventListener("click", async () => {
      if (fbStatus) fbStatus.textContent = "Checking...";
      try {
        const res = await fetch("/api/facebook/status");
        const data = await res.json();
        const state = data.logged_in
          ? "✅ Logged in"
          : data.profile_exists
            ? "⏳ Session exists — verify with an action"
            : "❌ Not logged in";
        if (fbStatus)
          fbStatus.textContent = `${state} (browser: ${data.running ? "running" : "stopped"})`;
      } catch (e) {
        if (fbStatus) fbStatus.textContent = "❌ Status check failed";
      }
    });

  document
    .getElementById("btn-send-fb-dm")
    ?.addEventListener("click", async () => {
      const target = document.getElementById("comm-fb-target").value.trim();
      const msg = document.getElementById("comm-fb-msg").value.trim();
      const btn = document.getElementById("btn-send-fb-dm");
      if (!target || !msg) {
        if (fbStatus)
          fbStatus.textContent = "⚠️ Target aur message dono chahiye";
        return;
      }
      btn.disabled = true;
      btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Sending...';
      try {
        const res = await fetch("/api/facebook/dm", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ target, message: msg }),
        });
        const data = await res.json();
        if (data.success) {
          if (fbStatus) fbStatus.textContent = "✅ Message sent!";
          appendChatMessage(
            "SYSTEM",
            `Facebook message sent to ${target}`,
            "msg-system",
          );
          document.getElementById("comm-fb-msg").value = "";
        } else if (data.needs_login) {
          if (fbStatus)
            fbStatus.textContent =
              "❌ Login required — click 'Open Browser Login'";
        } else {
          if (fbStatus)
            fbStatus.textContent = "❌ " + (data.error || "Send failed");
        }
      } catch (e) {
        if (fbStatus) fbStatus.textContent = "❌ Network error";
      }
      btn.disabled = false;
      btn.innerHTML =
        '<i class="fab fa-facebook-messenger"></i> Send Facebook Message';
    });

  document
    .getElementById("btn-fb-notifs")
    ?.addEventListener("click", async () => {
      if (fbStatus) fbStatus.textContent = "Fetching notifications...";
      try {
        const res = await fetch("/api/facebook/notifications");
        const data = await res.json();
        if (data.success) {
          renderFbResults(data.notifications, "Notifications");
          if (fbStatus) fbStatus.textContent = "";
        } else if (fbStatus)
          fbStatus.textContent = data.needs_login
            ? "❌ Login required"
            : "❌ " + (data.error || "Failed");
      } catch (e) {
        if (fbStatus) fbStatus.textContent = "❌ Network error";
      }
    });

  document
    .getElementById("btn-fb-feed")
    ?.addEventListener("click", async () => {
      if (fbStatus) fbStatus.textContent = "Fetching feed...";
      try {
        const res = await fetch("/api/facebook/feed");
        const data = await res.json();
        if (data.success) {
          renderFbResults(data.feed, "Feed");
          if (fbStatus) fbStatus.textContent = "";
        } else if (fbStatus)
          fbStatus.textContent = data.needs_login
            ? "❌ Login required"
            : "❌ " + (data.error || "Failed");
      } catch (e) {
        if (fbStatus) fbStatus.textContent = "❌ Network error";
      }
    });

  // Auto-check on page load
  checkWhatsAppStatus();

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
