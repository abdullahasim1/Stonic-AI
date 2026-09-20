// =========================================================
// CAMERA & SCREEN CONTROL MODULE (camera_control.js)
// =========================================================

import { state, showToast } from "./state.js";

let cameraActive = false;
let cameraPoll = null;
let screenPoll = null;
let browserStream = null;
let browserVideoElement = null;
let browserMode = false;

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

  if (badge) {
    if (status.browser_mode) {
      badge.textContent = "BROWSER CAMERA";
    } else {
      badge.textContent = status.available ? "CAMERA READY" : "NO CAMERA";
    }
  }
  if (faceCount) faceCount.textContent = status.face_count || 0;
  if (analysisStatus) {
    analysisStatus.textContent = status.last_mood || "--";
    analysisStatus.className = `phone-screen-badge ${status.last_mood !== "unknown" ? "on" : "off"}`;
  }
}

async function startCamera() {
  try {
    // First try server camera
    const res = await fetch("/api/camera/capture", { method: "POST" });
    const data = await res.json();

    if (data.success) {
      cameraActive = true;
      showCameraFrame(data.frame);
      document.getElementById("camera-modal-start")?.classList.add("hidden");
      document.getElementById("camera-modal-stop")?.classList.remove("hidden");
      document.getElementById("camera-modal-placeholder").style.display = "none";
      document.getElementById("camera-modal-img").style.display = "block";
      showToast("Camera activated", "success");
      // Start continuous polling for server camera
      startCameraPoll();
      return;
    }

    // Server camera not available — try browser camera
    showToast("Trying browser camera...", "info");
    await startBrowserCamera();
  } catch (e) {
    console.warn("Server camera failed:", e);
    showToast("Trying browser camera...", "info");
    try {
      await startBrowserCamera();
    } catch (browserError) {
      console.error("Browser camera also failed:", browserError);
      showToast("Camera not available: " + (browserError.message || "unknown error"), "error");
    }
  }
}

function startCameraPoll() {
  stopCameraPoll();
  cameraPoll = setInterval(async () => {
    if (!cameraActive) { stopCameraPoll(); return; }
    try {
      const res = await fetch("/api/camera/capture", { method: "POST" });
      const data = await res.json();
      if (data.success) showCameraFrame(data.frame);
    } catch {}
  }, 1000);
}

function stopCameraPoll() {
  if (cameraPoll) { clearInterval(cameraPoll); cameraPoll = null; }
}

async function startBrowserCamera() {
  // Check if browser supports getUserMedia
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    throw new Error("Camera API not available (use HTTPS or localhost)");
  }

  try {
    // Request camera access from browser
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { 
        facingMode: 'user',
        width: { ideal: 1280 },
        height: { ideal: 720 }
      }
    });
    
    browserStream = stream;
    browserMode = true;
    cameraActive = true;

    // Show live video directly in the modal
    const img = document.getElementById("camera-modal-img");
    if (img) {
      img.style.display = "none";
    }

    let videoEl = document.getElementById("camera-modal-video");
    if (!videoEl) {
      videoEl = document.createElement("video");
      videoEl.id = "camera-modal-video";
      videoEl.autoplay = true;
      videoEl.playsInline = true;
      videoEl.muted = true;
      videoEl.style.cssText = "width:100%;height:100%;object-fit:contain;display:block;border-radius:6px;";
      img?.parentNode?.appendChild(videoEl);
    }
    videoEl.srcObject = stream;
    await videoEl.play();

    document.getElementById("camera-modal-start")?.classList.add("hidden");
    document.getElementById("camera-modal-stop")?.classList.remove("hidden");
    document.getElementById("camera-modal-placeholder").style.display = "none";
    
    const badge = document.getElementById("camera-status-badge");
    if (badge) badge.textContent = "BROWSER CAMERA";
    
    showToast("Browser camera activated", "success");
    
  } catch (err) {
    console.error("Browser camera error:", err);
    if (err.name === 'NotAllowedError') {
      showToast("Camera permission denied. Please allow camera access.", "error");
    } else if (err.name === 'NotFoundError') {
      showToast("No camera found on this device", "error");
    } else {
      showToast("Camera not available: " + err.message, "error");
    }
    throw err;
  }
}

function stopCamera() {
  cameraActive = false;
  browserMode = false;
  stopCameraPoll();

  // Stop browser stream if active
  if (browserStream) {
    browserStream.getTracks().forEach(track => track.stop());
    browserStream = null;
  }
  
  // Remove live video element
  const videoEl = document.getElementById("camera-modal-video");
  if (videoEl) { videoEl.srcObject = null; videoEl.remove(); }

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

async function captureBrowserFrame() {
  if (!browserVideoElement || !browserStream) {
    showToast("Browser camera not active", "error");
    return;
  }

  try {
    // Capture frame from video
    const canvas = document.createElement('canvas');
    canvas.width = browserVideoElement.videoWidth || 640;
    canvas.height = browserVideoElement.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(browserVideoElement, 0, 0);
    
    // Convert to base64
    const imageData = canvas.toDataURL('image/jpeg', 0.8);
    
    // Send to server
    const res = await fetch("/api/camera/browser-capture", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: imageData })
    });
    
    const data = await res.json();
    if (data.success) {
      showCameraFrame(data.frame);
      showToast("Frame captured", "success");
    } else {
      showToast(data.output || "Capture failed", "error");
    }
  } catch (e) {
    showToast("Browser capture failed", "error");
  }
}

async function captureFrame() {
  // Try browser camera first if active
  if (browserStream && browserVideoElement) {
    await captureBrowserFrame();
    return;
  }
  
  try {
    const res = await fetch("/api/camera/capture", { method: "POST" });
    const data = await res.json();
    if (data.success) {
      showCameraFrame(data.frame);
      showToast("Frame captured", "success");
    } else {
      // Try browser camera as fallback
      showToast("Server capture failed, trying browser...", "info");
      try {
        await startBrowserCamera();
        await captureBrowserFrame();
      } catch (e) {
        showToast(data.output || "Capture failed", "error");
      }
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
    let imageB64 = null;

    // If browser camera is active, capture frame from it
    if (browserStream && browserVideoElement) {
      const canvas = document.createElement("canvas");
      canvas.width = browserVideoElement.videoWidth || 640;
      canvas.height = browserVideoElement.videoHeight || 480;
      canvas.getContext("2d").drawImage(browserVideoElement, 0, 0);
      imageB64 = canvas.toDataURL("image/jpeg", 0.8);
    }

    const status = document.getElementById("camera-analysis-status");
    if (status) {
      status.textContent = "ANALYZING...";
      status.className = "phone-screen-badge on";
    }

    let res;
    if (imageB64) {
      // Send browser camera frame to server for analysis
      res = await fetch("/api/stonic/see-camera", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image: imageB64 }),
      });
    } else {
      // Fallback: let server capture from its own camera
      res = await fetch("/api/stonic/see-camera", { method: "POST" });
    }

    const data = await res.json();
    if (data.success) {
      if (status) {
        status.textContent = data.output || "ANALYZED";
        status.className = "phone-screen-badge on";
      }
      showToast(data.output || "Stonic analyzed the image", "success");
    } else {
      if (status) {
        status.textContent = "FAILED";
        status.className = "phone-screen-badge off";
      }
      showToast(data.output || "Analysis failed", "error");
    }
  } catch (e) {
    showToast("Analysis failed: " + e.message, "error");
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
    const res = await fetch("/api/stonic/see-camera", { method: "POST" });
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
