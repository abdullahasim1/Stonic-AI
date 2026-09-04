// =========================================================
// COLLABORATIVE WHITEBOARD MODULE (whiteboard.js)
// =========================================================

const whiteboardCanvas = document.getElementById("whiteboard-canvas");
let wbCtx = null;
let isDrawing = false;
let currentWbTool = "pen";
let currentWbColor = "#00f0ff";
let currentBrushSize = 3;
let prevX = 0;
let prevY = 0;

export function initWhiteboard() {
  if (!whiteboardCanvas) return;
  wbCtx = whiteboardCanvas.getContext("2d");
  wbCtx.lineCap = "round";
  wbCtx.lineJoin = "round";

  // Tool buttons
  document
    .getElementById("wb-tool-pen")
    ?.addEventListener("click", function () {
      setWbTool("pen", this);
    });
  document
    .getElementById("wb-tool-highlighter")
    ?.addEventListener("click", function () {
      setWbTool("highlighter", this);
    });
  document
    .getElementById("wb-tool-eraser")
    ?.addEventListener("click", function () {
      setWbTool("eraser", this);
    });

  // Colors
  document.querySelectorAll(".wb-color-dot").forEach((dot) => {
    dot.addEventListener("click", () => {
      document
        .querySelectorAll(".wb-color-dot")
        .forEach((d) => d.classList.remove("active"));
      dot.classList.add("active");
      currentWbColor = dot.getAttribute("data-color");
    });
  });

  // Brush size
  document.getElementById("wb-brush-size")?.addEventListener("input", (e) => {
    currentBrushSize = parseInt(e.target.value);
  });

  // Clear button
  document
    .getElementById("wb-clear-btn")
    ?.addEventListener("click", async () => {
      wbCtx.clearRect(0, 0, whiteboardCanvas.width, whiteboardCanvas.height);
      try {
        await fetch("/api/collaboration/whiteboard", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "clear" }),
        });
      } catch (e) {}
    });

  // Save PNG button
  document.getElementById("wb-download-btn")?.addEventListener("click", () => {
    const link = document.createElement("a");
    link.download = `stonic_whiteboard_${Date.now()}.png`;
    link.href = whiteboardCanvas.toDataURL();
    link.click();
  });

  // Mouse drawing listeners
  whiteboardCanvas.addEventListener("mousedown", startDrawing);
  whiteboardCanvas.addEventListener("mousemove", drawStroke);
  window.addEventListener("mouseup", stopDrawing);

  // Touch listeners for mobile/tablets
  whiteboardCanvas.addEventListener("touchstart", (e) => {
    const touch = e.touches[0];
    startDrawing({ clientX: touch.clientX, clientY: touch.clientY });
  });
  whiteboardCanvas.addEventListener("touchmove", (e) => {
    const touch = e.touches[0];
    drawStroke({ clientX: touch.clientX, clientY: touch.clientY });
    e.preventDefault();
  });
  window.addEventListener("touchend", stopDrawing);

  loadWhiteboardPaths();
}

function setWbTool(tool, btnEl) {
  currentWbTool = tool;
  document
    .querySelectorAll(".wb-tool-btn")
    .forEach((b) => b.classList.remove("active"));
  btnEl?.classList.add("active");
}

function startDrawing(e) {
  if (!whiteboardCanvas) return;
  isDrawing = true;
  const rect = whiteboardCanvas.getBoundingClientRect();
  prevX = (e.clientX - rect.left) * (whiteboardCanvas.width / rect.width);
  prevY = (e.clientY - rect.top) * (whiteboardCanvas.height / rect.height);
}

function drawStroke(e) {
  if (!isDrawing || !wbCtx || !whiteboardCanvas) return;
  const rect = whiteboardCanvas.getBoundingClientRect();
  const currX = (e.clientX - rect.left) * (whiteboardCanvas.width / rect.width);
  const currY =
    (e.clientY - rect.top) * (whiteboardCanvas.height / rect.height);

  wbCtx.beginPath();
  wbCtx.moveTo(prevX, prevY);
  wbCtx.lineTo(currX, currY);

  if (currentWbTool === "eraser") {
    wbCtx.strokeStyle = "#070c18";
    wbCtx.lineWidth = currentBrushSize * 4;
  } else if (currentWbTool === "highlighter") {
    wbCtx.strokeStyle = currentWbColor + "66";
    wbCtx.lineWidth = currentBrushSize * 3;
  } else {
    wbCtx.strokeStyle = currentWbColor;
    wbCtx.lineWidth = currentBrushSize;
  }

  wbCtx.stroke();
  prevX = currX;
  prevY = currY;
}

function stopDrawing() {
  isDrawing = false;
}

async function loadWhiteboardPaths() {
  try {
    const res = await fetch("/api/collaboration/whiteboard");
    await res.json();
  } catch (e) {}
}
