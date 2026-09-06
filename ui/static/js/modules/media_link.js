// =========================================================
// MEDIA LINK & SCREEN VISION MODULE (media_link.js)
// =========================================================

import { state, playSciFiSound } from "./state.js";
import { appendChatMessage } from "./chat_terminal.js";

let mediaCtx = null;
let radarAngle = 0;
let phonePollTimer = null;

// --- System Load Aware Radar/Task Switch ---
let loadPollTimer = null;
const LOAD_THRESHOLD = 80; // Percent
let isTaskQueueActive = false;
let systemLoadValues = { cpu: 0, ram: 0 };

async function fetchSystemLoad() {
  try {
    const res = await fetch("/api/status");
    const data = await res.json();
    if (data.agent && data.agent.metrics) {
      systemLoadValues.cpu = data.agent.metrics.cpu_usage || 0;
      systemLoadValues.ram = data.agent.metrics.ram_usage || 0;
      updateLoadAwareView();
      updateTaskQueueDisplay();
    }
  } catch (e) {
    // Silently fail
  }
}

function updateLoadAwareView() {
  const maxLoad = Math.max(systemLoadValues.cpu, systemLoadValues.ram);
  const radarCanvas = document.getElementById("media-canvas");
  const taskQueueOverlay = document.getElementById("task-queue-overlay");

  if (!radarCanvas || !taskQueueOverlay) return;

  if (maxLoad > LOAD_THRESHOLD && !isTaskQueueActive) {
    // Switch to task queue view
    isTaskQueueActive = true;
    radarCanvas.style.display = "none";
    taskQueueOverlay.classList.remove("hidden");
  } else if (maxLoad <= LOAD_THRESHOLD && isTaskQueueActive) {
    // Switch back to radar view
    isTaskQueueActive = false;
    taskQueueOverlay.classList.add("hidden");
    radarCanvas.style.display = "block";
  }
}

function updateTaskQueueDisplay() {
  const loadLabel = document.getElementById("queue-system-load");
  if (loadLabel) {
    const maxLoad = Math.max(systemLoadValues.cpu, systemLoadValues.ram);
    loadLabel.textContent = `${maxLoad.toFixed(0)}%`;
  }
}

function startLoadPolling() {
  if (loadPollTimer) clearInterval(loadPollTimer);
  loadPollTimer = setInterval(fetchSystemLoad, 3000);
  // Fetch immediately on start
  fetchSystemLoad();
}

export function initMediaLink(onSendCommand) {
  const mediaCanvas = document.getElementById("media-canvas");
  if (!mediaCanvas) return;
  mediaCtx = mediaCanvas.getContext("2d");
  mediaCanvas.width = mediaCanvas.clientWidth || 280;
  mediaCanvas.height = mediaCanvas.clientHeight || 140;

  renderRadarSweep();
  startLoadPolling(); // NEW: Poll system load for radar/task queue switching

  document.getElementById("btn-media-radar")?.addEventListener("click", () => {
    switchMediaMode("radar");
    resetTaskQueue();
  });
  document.getElementById("btn-media-phone")?.addEventListener("click", () => {
    switchMediaMode("phone");
    resetTaskQueue();
  });
  document.getElementById("btn-media-screen")?.addEventListener("click", () => {
    switchMediaMode("screen");
    resetTaskQueue();
  });
  document
    .getElementById("toggle-cam-btn")
    ?.addEventListener("click", toggleWebcamFeed);

  document
    .getElementById("screen-refresh-btn")
    ?.addEventListener("click", captureScreenVision);
  document
    .getElementById("screen-eye-quick-btn")
    ?.addEventListener("click", () => {
      switchMediaMode("screen");
      captureScreenVision();
    });

  setupPhoneMirrorInteraction(onSendCommand);
  initWebRTCShare();
}

function resetTaskQueue() {
  isTaskQueueActive = false;
  const taskQueueOverlay = document.getElementById("task-queue-overlay");
  if (taskQueueOverlay) taskQueueOverlay.classList.add("hidden");
  const radarCanvas = document.getElementById("media-canvas");
  if (radarCanvas) radarCanvas.style.display = "block";
}

export function initWebRTCShare() {
  const webrtcVideo = document.getElementById("webrtc-video");
  const btnWebrtc = document.getElementById("btn-media-webrtc");
  const btnStopShare = document.getElementById("btn-stop-share");

  btnWebrtc?.addEventListener("click", async () => {
    if (!state.isScreenSharing) {
      try {
        state.screenStream = await navigator.mediaDevices.getDisplayMedia({
          video: true,
          audio: false,
        });
        if (webrtcVideo) webrtcVideo.srcObject = state.screenStream;
        state.isScreenSharing = true;

        switchMediaMode("webrtc");
        playSciFiSound("activate");
        appendChatMessage(
          "SYSTEM",
          "WebRTC Desktop Screen Share active for remote assistance.",
          "msg-system",
        );

        state.screenStream.getVideoTracks()[0].onended = () => {
          stopScreenShare();
        };
      } catch (err) {
        appendChatMessage(
          "SYSTEM",
          "Screen sharing cancelled or unavailable.",
          "msg-system",
        );
      }
    } else {
      stopScreenShare();
    }
  });

  btnStopShare?.addEventListener("click", stopScreenShare);
}

export function stopScreenShare() {
  if (state.screenStream) {
    state.screenStream.getTracks().forEach((t) => t.stop());
    state.screenStream = null;
  }
  state.isScreenSharing = false;
  switchMediaMode("radar");
  appendChatMessage("SYSTEM", "Screen sharing stopped.", "msg-system");
}

export function switchMediaMode(mode) {
  state.mediaViewMode = mode;
  const mediaCanvas = document.getElementById("media-canvas");
  const phoneMirrorContainer = document.getElementById(
    "phone-mirror-container",
  );
  const screenVisionContainer = document.getElementById(
    "screen-vision-container",
  );
  const webrtcContainer = document.getElementById("webrtc-stream-container");
  const mediaOfflineOverlay = document.getElementById("media-offline-overlay");

  [
    "btn-media-radar",
    "btn-media-phone",
    "btn-media-screen",
    "btn-media-webrtc",
  ].forEach((id) => {
    document.getElementById(id)?.classList.remove("active");
  });

  if (mediaCanvas) mediaCanvas.style.display = "none";
  if (phoneMirrorContainer) phoneMirrorContainer.style.display = "none";
  if (screenVisionContainer) screenVisionContainer.style.display = "none";
  if (webrtcContainer) webrtcContainer.style.display = "none";
  if (mediaOfflineOverlay) mediaOfflineOverlay.style.display = "none";
  clearInterval(phonePollTimer);

  if (mode === "radar") {
    document.getElementById("btn-media-radar")?.classList.add("active");
    if (mediaCanvas) mediaCanvas.style.display = "block";
    if (mediaOfflineOverlay) mediaOfflineOverlay.style.display = "flex";
  } else if (mode === "phone") {
    document.getElementById("btn-media-phone")?.classList.add("active");
    if (phoneMirrorContainer) phoneMirrorContainer.style.display = "flex";
    pollPhoneFrame();
    phonePollTimer = setInterval(pollPhoneFrame, 2000);
  } else if (mode === "screen") {
    document.getElementById("btn-media-screen")?.classList.add("active");
    if (screenVisionContainer) screenVisionContainer.style.display = "flex";
    captureScreenVision();
  } else if (mode === "webrtc") {
    document.getElementById("btn-media-webrtc")?.classList.add("active");
    if (webrtcContainer) webrtcContainer.style.display = "flex";
  }
}

async function pollPhoneFrame() {
  const phoneMirrorCanvas = document.getElementById("phone-mirror-canvas");
  try {
    const res = await fetch("/api/phone/frame");
    const data = await res.json();
    if (data.success && data.frame && phoneMirrorCanvas) {
      const img = new Image();
      img.onload = () => {
        const pCtx = phoneMirrorCanvas.getContext("2d");
        pCtx.drawImage(
          img,
          0,
          0,
          phoneMirrorCanvas.width,
          phoneMirrorCanvas.height,
        );
      };
      img.src = data.frame;
      const appGrid = document.getElementById("phone-app-grid");
      if (appGrid) appGrid.style.display = "none";
    } else {
      renderVirtualPhoneScreen();
    }
  } catch (e) {
    renderVirtualPhoneScreen();
  }
}

function renderVirtualPhoneScreen() {
  const phoneMirrorCanvas = document.getElementById("phone-mirror-canvas");
  if (!phoneMirrorCanvas) return;
  const pCtx = phoneMirrorCanvas.getContext("2d");
  const w = phoneMirrorCanvas.width;
  const h = phoneMirrorCanvas.height;

  pCtx.fillStyle = "#0b1320";
  pCtx.fillRect(0, 0, w, h);
  pCtx.strokeStyle = "rgba(99, 102, 241, 0.2)";
  pCtx.strokeRect(4, 4, w - 8, h - 8);

  pCtx.fillStyle = "#38bdf8";
  pCtx.font = "10px monospace";
  pCtx.fillText("ANDROID ADB VIRTUAL MIRROR", 20, 35);
  const appGrid = document.getElementById("phone-app-grid");
  if (appGrid) appGrid.style.display = "grid";
}

function setupPhoneMirrorInteraction(onSendCommand) {
  const viewport = document.getElementById("phone-mirror-viewport");
  if (!viewport) return;

  let isPointerDown = false;
  let startX = 0;
  let startY = 0;
  let startTime = 0;

  viewport.addEventListener("mousedown", (e) => {
    // Ignore clicks on buttons/icons
    if (
      e.target.closest(".phone-app-icon") ||
      e.target.closest(".phone-nav-btn")
    )
      return;
    isPointerDown = true;
    startX = e.clientX;
    startY = e.clientY;
    startTime = Date.now();
  });

  viewport.addEventListener("mouseup", async (e) => {
    if (!isPointerDown) return;
    isPointerDown = false;

    // Ignore clicks on buttons/icons
    if (
      e.target.closest(".phone-app-icon") ||
      e.target.closest(".phone-nav-btn")
    )
      return;

    const rect = viewport.getBoundingClientRect();
    const endX = e.clientX;
    const endY = e.clientY;
    const duration = Math.min(800, Math.max(150, Date.now() - startTime));
    const dist = Math.hypot(endX - startX, endY - startY);

    if (dist > 15) {
      // Swipe gesture
      const x1_pct = Math.max(
        0,
        Math.min(1, (startX - rect.left) / rect.width),
      ).toFixed(2);
      const y1_pct = Math.max(
        0,
        Math.min(1, (startY - rect.top) / rect.height),
      ).toFixed(2);
      const x2_pct = Math.max(
        0,
        Math.min(1, (endX - rect.left) / rect.width),
      ).toFixed(2);
      const y2_pct = Math.max(
        0,
        Math.min(1, (endY - rect.top) / rect.height),
      ).toFixed(2);

      showSwipeFeedback(
        viewport,
        startX - rect.left,
        startY - rect.top,
        endX - rect.left,
        endY - rect.top,
      );
      playSciFiSound("activate");

      try {
        await fetch("/api/phone/swipe", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            x1_pct: parseFloat(x1_pct),
            y1_pct: parseFloat(y1_pct),
            x2_pct: parseFloat(x2_pct),
            y2_pct: parseFloat(y2_pct),
            duration,
          }),
        });
        setTimeout(pollPhoneFrame, 350);
      } catch (err) {}
    } else {
      // Tap gesture
      const x_pct = Math.max(
        0,
        Math.min(1, (endX - rect.left) / rect.width),
      ).toFixed(2);
      const y_pct = Math.max(
        0,
        Math.min(1, (endY - rect.top) / rect.height),
      ).toFixed(2);

      showTouchFeedback(viewport, endX - rect.left, endY - rect.top);
      playSciFiSound("activate");

      try {
        await fetch("/api/phone/touch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            x_pct: parseFloat(x_pct),
            y_pct: parseFloat(y_pct),
          }),
        });
        setTimeout(pollPhoneFrame, 300);
      } catch (err) {}
    }
  });

  document.querySelectorAll(".phone-app-icon").forEach((icon) => {
    icon.addEventListener("click", (e) => {
      e.stopPropagation();
      const app = icon.getAttribute("data-app");
      if (!onSendCommand) return;
      if (app === "whatsapp") onSendCommand("unlock phone");
      else onSendCommand(`open ${app}`);
    });
  });

  document.getElementById("phone-btn-back")?.addEventListener("click", (e) => {
    e.stopPropagation();
    if (onSendCommand) onSendCommand("run adb shell input keyevent 4");
    setTimeout(pollPhoneFrame, 300);
  });
  document.getElementById("phone-btn-home")?.addEventListener("click", (e) => {
    e.stopPropagation();
    if (onSendCommand) onSendCommand("run adb shell input keyevent 3");
    setTimeout(pollPhoneFrame, 300);
  });
  document.getElementById("phone-btn-tasks")?.addEventListener("click", (e) => {
    e.stopPropagation();
    if (onSendCommand) onSendCommand("run adb shell input keyevent 187");
    setTimeout(pollPhoneFrame, 300);
  });
}

function showTouchFeedback(parent, x, y) {
  const ripple = document.createElement("div");
  ripple.className = "phone-touch-ripple";
  ripple.style.left = `${x}px`;
  ripple.style.top = `${y}px`;
  parent.appendChild(ripple);
  setTimeout(() => ripple.remove(), 600);
}

function showSwipeFeedback(parent, x1, y1, x2, y2) {
  const line = document.createElement("div");
  line.className = "phone-swipe-trail";
  const length = Math.hypot(x2 - x1, y2 - y1);
  const angle = (Math.atan2(y2 - y1, x2 - x1) * 180) / Math.PI;
  line.style.width = `${length}px`;
  line.style.left = `${x1}px`;
  line.style.top = `${y1}px`;
  line.style.transform = `rotate(${angle}deg)`;
  parent.appendChild(line);
  setTimeout(() => line.remove(), 600);
}

async function captureScreenVision() {
  const screenVisionImg = document.getElementById("screen-vision-img");
  try {
    playSciFiSound("activate");
    if (typeof window.showToast === "function") {
      window.showToast(
        "👁️ Inspecting screen with Multimodal Vision...",
        "info",
      );
    }
    appendChatMessage(
      "SYSTEM",
      "🔍 Stonic is inspecting the desktop screen for open windows, code, and errors...",
      "msg-system",
    );

    const res = await fetch("/api/screen/inspect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        instruction:
          "Identify active windows, pinpoint any errors or bugs, and give direct solution.",
      }),
    });
    const data = await res.json();
    if (data.success && data.analysis) {
      playSciFiSound("response");
      appendChatMessage("STONIC", data.analysis, "msg-jarvis", "STONIC");
      if (typeof window.showToast === "function") {
        window.showToast("Screen inspection complete", "success");
      }
    } else {
      appendChatMessage(
        "SYSTEM",
        "Screen analysis note: " + (data.error || "Unable to inspect"),
        "msg-system",
      );
    }
  } catch (e) {
    appendChatMessage("SYSTEM", "Screen vision error: " + e, "msg-system");
  }
}

function renderRadarSweep() {
  const mediaCanvas = document.getElementById("media-canvas");
  if (
    !state.isCameraActive &&
    mediaCtx &&
    state.mediaViewMode === "radar" &&
    mediaCanvas
  ) {
    const w = mediaCanvas.width;
    const h = mediaCanvas.height;
    const cx = w / 2;
    const cy = h / 2;

    mediaCtx.fillStyle = "rgba(2, 5, 11, 0.18)";
    mediaCtx.fillRect(0, 0, w, h);

    mediaCtx.strokeStyle = "rgba(99, 102, 241, 0.15)";
    mediaCtx.lineWidth = 1;
    mediaCtx.beginPath();
    mediaCtx.moveTo(cx, 0);
    mediaCtx.lineTo(cx, h);
    mediaCtx.moveTo(0, cy);
    mediaCtx.lineTo(w, cy);
    mediaCtx.stroke();

    mediaCtx.beginPath();
    mediaCtx.arc(cx, cy, 30, 0, Math.PI * 2);
    mediaCtx.arc(cx, cy, 55, 0, Math.PI * 2);
    mediaCtx.stroke();

    radarAngle += 0.035;
    mediaCtx.strokeStyle = "rgba(99, 102, 241, 0.75)";
    mediaCtx.lineWidth = 1.5;
    mediaCtx.beginPath();
    mediaCtx.moveTo(cx, cy);
    mediaCtx.lineTo(
      cx + Math.cos(radarAngle) * 65,
      cy + Math.sin(radarAngle) * 65,
    );
    mediaCtx.stroke();
  }

  requestAnimationFrame(renderRadarSweep);
}

async function toggleWebcamFeed() {
  const webcamVideo = document.getElementById("webcam-video");
  const mediaCanvas = document.getElementById("media-canvas");
  const mediaOfflineOverlay = document.getElementById("media-offline-overlay");

  if (!state.isCameraActive) {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 320, height: 240 },
      });
      if (webcamVideo) {
        webcamVideo.srcObject = stream;
        webcamVideo.style.display = "block";
      }
      if (mediaCanvas) mediaCanvas.style.display = "none";
      if (mediaOfflineOverlay) mediaOfflineOverlay.style.display = "none";
      state.isCameraActive = true;
    } catch (err) {
      appendChatMessage(
        "SYSTEM",
        "Camera feed unavailable or access denied.",
        "msg-system",
      );
    }
  } else {
    if (webcamVideo && webcamVideo.srcObject) {
      webcamVideo.srcObject.getTracks().forEach((track) => track.stop());
      webcamVideo.style.display = "none";
    }
    if (mediaCanvas) mediaCanvas.style.display = "block";
    if (mediaOfflineOverlay) mediaOfflineOverlay.style.display = "flex";
    state.isCameraActive = false;
  }
}
