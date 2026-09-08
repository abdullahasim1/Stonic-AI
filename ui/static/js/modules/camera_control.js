// =========================================================
// CAMERA & SCREEN CONTROL MODULE (camera_control.js)
// =========================================================

import { state, showToast } from "./state.js";

let cameraActive = false;
let cameraPoll = null;
let screenPoll = null;

export function initCameraControl() {
  setupCameraModal();
  setupScreenControls();
  setupQuickAnalysis();
  setupMediaButtons();
}

// ==========================================
// CAMERA MODAL
// ==========================================

function setupCameraModal() {
  // Open camera modal
  document.getElementById("toggle-cam-btn")?.addEventListener("click", () => {
    document.getElementById("modal-camera").style.display = "flex";
    loadCameraStatus();
  });

  // Camera controls
  document.getElementById("camera-modal-start")?.addEventListener("click", startCamera);
  document.getElementById("camera-modal-stop")?.addEventListener("click", stopCamera);
  document.getElementById("camera-modal-capture")?.addEventListener("click", captureFromModal);
  document.getElementById("camera-modal-analyze")?.addEventListener("click", analyzeForStonic);

  // Media panel camera buttons
  document.getElementById("camera-capture-btn")?.addEventListener("click", captureFrame);
  document.getElementById("camera-detect-btn")?.addEventListener("click", detectFaces);
  document.getElementById("camera-analyze-btn")?.addEventListener("click", analyzeForStonic);
}

async function loadCameraStatus() {
  try {
    const res = await fetch("/api/camera/status");
    const data = await res.json();
    updateCameraUI(data);
  } catch (e) {
    // silently fail
  }
}

function updateCameraUI(status) {
  const badge = document.getElementById("camera-status-badge");
  const faceCount = document.getElementById("camera-face-count");
  const analysisStatus = document.getElementById("camera-analysis-status");

  if (badge) badge.textContent = status.available ? "CAMERA READY" : "NO CAMERA";
  if (faceCount) faceCount.textContent = status.face_count || 0;
  if (analysisStatus) {
    analysisStatus.textContent = status.last_mood || "--";
    analysisStatus.className = `phone-screen-badge ${status.last_mood !== "unknown" ? "on" : "off"}`;
  }
}

async function startCamera() {
  try {
    const res = await fetch("/api/camera/capture");
    const data = await res.json();

    if (data.success) {
      cameraActive = true;
      showCameraFrame(data.frame);
      document.getElementById("camera-modal-start")?.classList.add("hidden");
      document.getElementById("camera-modal-stop")?.classList.remove("hidden");
      document.getElementById("camera-modal-placeholder").style.display = "none";
      document.getElementById("camera-modal-img").style.display = "block";
      showToast("Camera activated", "success");
    } else {
      showToast(data.output || "Camera not available", "error");
    }
  } catch (e) {
    showToast("Camera start failed", "error");
  }
}

function stopCamera() {
  cameraActive = false;
  document.getElementById("camera-modal-start")?.classList.remove("hidden");
  document.getElementById("camera-modal-stop")?.classList.add("hidden");
  document.getElementById("camera-modal-placeholder").style.display = "flex";
  document.getElementById("camera-modal-img").style.display = "none";
  document.getElementById("camera-modal-img").src = "";
  showToast("Camera stopped", "info");
}

function showCameraFrame(frameBase64) {
  const img = document.getElementById("camera-modal-img");
  const panelImg = document.getElementById("camera-vision-img");
  if (img) {
    img.src = frameBase64;
    img.style.display = "block";
  }
  if (panelImg) panelImg.src = frameBase64;
}

async function captureFrame() {
  try {
    const res = await fetch("/api/camera/capture");
    const data = await res.json();
    if (data.success) {
      showCameraFrame(data.frame);
      showToast("Frame captured", "success");
    } else {
      showToast(data.output || "Capture failed", "error");
    }
  } catch (e) {
    showToast("Capture failed", "error");
  }
}

async function captureFromModal() {
  await captureFrame();
}

async function detectFaces() {
  try {
    const res = await fetch("/api/camera/detect-faces");
    const data = await res.json();
    if (data.success) {
      const faceCount = document.getElementById("camera-face-count");
      if (faceCount) faceCount.textContent = data.face_count;
      showToast(`${data.face_count} face(s) detected`, "success");
    } else {
      showToast(data.output || "Detection failed", "error");
    }
  } catch (e) {
    showToast("Face detection failed", "error");
  }
}

async function analyzeForStonic() {
  try {
    const res = await fetch("/api/stonic/see-camera");
    const data = await res.json();
    if (data.success) {
      const status = document.getElementById("camera-analysis-status");
      if (status) {
        status.textContent = "ANALYZING...";
        status.className = "phone-screen-badge on";
      }
      showToast("Sent to Stonic for analysis", "success");
    } else {
      showToast(data.output || "Analysis failed", "error");
    }
  } catch (e) {
    showToast("Analysis failed", "error");
  }
}

// ==========================================
// SCREEN CONTROLS
// ==========================================

function setupScreenControls() {
  document.getElementById("screen-capture-btn")?.addEventListener("click", captureScreen);
  document.getElementById("screen-analyze-btn")?.addEventListener("click", analyzeScreenForStonic);
  document.getElementById("screen-modal-capture")?.addEventListener("click", captureScreenModal);
  document.getElementById("screen-modal-analyze")?.addEventListener("click", analyzeScreenForStonic);
}

async function captureScreen() {
  try {
    const res = await fetch("/api/screen/capture");
    const data = await res.json();
    if (data.success) {
      showScreenFrame(data.frame);
      showToast("Screen captured", "success");
    } else {
      showToast(data.output || "Screen capture failed", "error");
    }
  } catch (e) {
    showToast("Screen capture failed", "error");
  }
}

async function captureScreenModal() {
  await captureScreen();
  // Update modal
  const img = document.getElementById("screen-modal-img");
  const placeholder = document.getElementById("screen-modal-placeholder");
  if (img && img.src) {
    placeholder.style.display = "none";
    img.style.display = "block";
  }
  // Get active window
  try {
    const res = await fetch("/api/screen/active-window");
    const data = await res.json();
    const windowBadge = document.getElementById("screen-active-window");
    if (windowBadge) windowBadge.textContent = data.title || "--";
  } catch (e) {}
}

function showScreenFrame(frameBase64) {
  const img = document.getElementById("screen-capture-img");
  const modalImg = document.getElementById("screen-modal-img");
  if (img) {
    img.src = frameBase64;
    img.style.display = "block";
  }
  if (modalImg) {
    modalImg.src = frameBase64;
    modalImg.style.display = "block";
    const placeholder = document.getElementById("screen-modal-placeholder");
    if (placeholder) placeholder.style.display = "none";
  }
}

async function analyzeScreenForStonic() {
  try {
    const res = await fetch("/api/stonic/see-screen");
    const data = await res.json();
    if (data.success) {
      showScreenFrame(data.frame);
      showToast("Screen sent to Stonic for analysis", "success");
    } else {
      showToast(data.output || "Analysis failed", "error");
    }
  } catch (e) {
    showToast("Screen analysis failed", "error");
  }
}

// ==========================================
// QUICK ANALYSIS CHIPS
// ==========================================

function setupQuickAnalysis() {
  document.getElementById("quick-mood-check")?.addEventListener("click", async () => {
    showToast("Capturing camera for mood check...", "info");
    try {
      const res = await fetch("/api/stonic/see-camera");
      const data = await res.json();
      if (data.success) {
        showToast("Mood analysis sent to Stonic", "success");
      }
    } catch (e) {}
  });

  document.getElementById("quick-screen-analyze")?.addEventListener("click", async () => {
    showToast("Capturing screen for analysis...", "info");
    try {
      const res = await fetch("/api/stonic/see-screen");
      const data = await res.json();
      if (data.success) {
        showToast("Screen analysis sent to Stonic", "success");
      }
    } catch (e) {}
  });

  document.getElementById("quick-work-check")?.addEventListener("click", async () => {
    showToast("Analyzing work status...", "info");
    try {
      const res = await fetch("/api/stonic/see-screen");
      const data = await res.json();
      if (data.success) {
        showToast("Work status sent to Stonic", "success");
      }
    } catch (e) {}
  });

  document.getElementById("quick-health-check")?.addEventListener("click", () => {
    showToast("Health reminder sent to Stonic", "info");
  });
}

// ==========================================
// MEDIA PANEL BUTTONS
// ==========================================

function setupMediaButtons() {
  // Camera button in media panel
  document.getElementById("btn-media-camera")?.addEventListener("click", () => {
    switchToCameraView();
  });
}

function switchToCameraView() {
  // Hide other containers
  document.getElementById("phone-mirror-container")?.classList.add("hidden");
  document.getElementById("screen-vision-container")?.classList.add("hidden");
  document.getElementById("camera-vision-container")?.classList.remove("hidden");

  // Update buttons
  document.querySelectorAll(".media-mode-selector .mode-btn").forEach(btn => {
    btn.classList.remove("active");
  });
  document.getElementById("btn-media-camera")?.classList.add("active");

  // Auto-capture
  captureFrame();
}
