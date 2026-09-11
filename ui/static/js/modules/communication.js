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

  // ── WhatsApp Simple — Send directly via REST (no LLM) ──
  document.getElementById("btn-send-wa")?.addEventListener("click", async () => {
    const phone = document.getElementById("comm-wa-phone").value.trim();
    const msg = document.getElementById("comm-wa-msg").value.trim();
    const btn = document.getElementById("btn-send-wa");
    const statusEl = document.getElementById("whatsapp-status");

    if (!phone || !msg) {
      if (statusEl) statusEl.textContent = "⚠️ Phone aur message dono chahiye";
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
        appendChatMessage("SYSTEM", `WhatsApp sent to ${phone}: ${msg}`, "msg-system");
        document.getElementById("comm-wa-msg").value = "";
      } else {
        const err = data.error || "Send failed";
        if (statusEl) statusEl.textContent = "❌ " + err;
        appendChatMessage("SYSTEM", `WhatsApp failed: ${err}`, "msg-system");
      }
    } catch (e) {
      if (statusEl) statusEl.textContent = "❌ Network error";
      appendChatMessage("SYSTEM", "WhatsApp send failed: network error", "msg-system");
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
        if (whatsappStatus) whatsappStatus.textContent = "✅ WhatsApp Connected!";
        if (whatsappQR) whatsappQR.innerHTML = '<span style="color:#25D366; font-size:14px;">✅ Connected — chatting ready!</span>';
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
      if (whatsappStatus) whatsappStatus.textContent = "Starting WhatsApp Web...";
      whatsappStart.disabled = true;
      try {
        const res = await fetch("/api/whatsapp-simple/start", { method: "POST" });
        const data = await res.json();
        if (data.success) {
          if (whatsappStatus) whatsappStatus.textContent = "⏳ Waiting for QR code...";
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
      if (whatsappPollTimer) { clearTimeout(whatsappPollTimer); whatsappPollTimer = null; }
      await fetch("/api/whatsapp-simple/stop", { method: "POST" });
      if (whatsappStatus) whatsappStatus.textContent = "WhatsApp stopped";
      if (whatsappQR) whatsappQR.innerHTML = '<span style="color:var(--text-dim); font-size:12px;">Click "Start" to generate QR code</span>';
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
        if (whatsappStatus) whatsappStatus.textContent = "⏰ Timeout — click Start again";
        if (whatsappStart) whatsappStart.disabled = false;
        return;
      }
      elapsed += 2;
      try {
        const statusRes = await fetch("/api/whatsapp-simple/status");
        const statusData = await statusRes.json();
        if (statusData.connected) {
          if (whatsappStatus) whatsappStatus.textContent = "✅ WhatsApp Connected!";
          if (whatsappQR) whatsappQR.innerHTML = '<span style="color:#25D366; font-size:14px;">✅ Connected — chatting ready!</span>';
          if (whatsappStart) whatsappStart.disabled = true;
          if (whatsappStop) whatsappStop.disabled = false;
          loadWhatsAppContacts();
          return;
        }
        if (statusData.qr_available && !qrShown) {
          const qrRes = await fetch("/api/whatsapp-simple/qr");
          const qrData = await qrRes.json();
          if (qrData.qr) {
            if (whatsappStatus) whatsappStatus.textContent = "📱 Scan QR code from your phone";
            if (whatsappQR) whatsappQR.innerHTML = '';
            if (typeof QRCode !== 'undefined') {
              const canvas = document.createElement('canvas');
              QRCode.toCanvas(canvas, qrData.qr, {
                width: 220,
                margin: 2,
                color: { dark: '#000000', light: '#ffffff' }
              }, (err) => {
                if (!err && whatsappQR) whatsappQR.appendChild(canvas);
              });
            } else {
              const img = document.createElement('img');
              img.src = 'https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=' + encodeURIComponent(qrData.qr);
              img.style.borderRadius = '8px';
              if (whatsappQR) whatsappQR.appendChild(img);
            }
            qrShown = true;
          }
        }
        if (qrShown && !statusData.connected) {
          if (whatsappStatus) whatsappStatus.textContent = "⏳ Waiting for scan... (" + elapsed + "s)";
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
        container.innerHTML = data.contacts.slice(0, 20).map(c =>
          `<div style="padding:6px 8px; border-bottom:1px solid var(--border-color); cursor:pointer; font-size:12px;" onclick="document.getElementById('comm-wa-phone').value='${c.number || c.id}'">
            <strong>${c.name || 'Unknown'}</strong><br>
            <span style="color:var(--text-dim);">${c.number || c.id}</span>
          </div>`
        ).join('');
      }
    } catch (e) {}
  }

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
