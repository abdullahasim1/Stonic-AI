// ==============================================================================
// JARVIS AI COMMAND CENTER - ELECTRON DESKTOP RUNNER (electron/main.js)
// ==============================================================================

const {
  app,
  BrowserWindow,
  Tray,
  Menu,
  globalShortcut,
  shell,
  dialog,
  session,
} = require("electron");
const path = require("path");
const { spawn, spawnSync } = require("child_process");
const http = require("http");
const fs = require("fs");

// Silence cosmetic Electron security warnings in development
process.env.ELECTRON_DISABLE_SECURITY_WARNINGS = "true";

// Optimize Linux GPU rendering and silence harmless VSync / GL warnings
if (
  process.platform === "linux" &&
  typeof app !== "undefined" &&
  app &&
  app.commandLine
) {
  app.commandLine.appendSwitch("disable-gpu-vsync");
  app.commandLine.appendSwitch("enable-gpu-rasterization");
  app.commandLine.appendSwitch("enable-zero-copy");
  app.commandLine.appendSwitch("ignore-gpu-blocklist");
  app.commandLine.appendSwitch("log-level", "3");
  // Allow autoplay video (needed for camera preview without user gesture)
  app.commandLine.appendSwitch("autoplay-policy", "no-user-gesture-required");
  // Fix SUID sandbox error on Linux — allow launch without root-owned chrome-sandbox
  // Only apply --no-sandbox if explicitly opted in via env or CLI flag (avoids default SUID sandbox disablement)
  if (
    process.env.STONIC_ALLOW_NO_SANDBOX === "1" ||
    process.argv.includes("--no-sandbox")
  ) {
    app.commandLine.appendSwitch("no-sandbox");
  }
}

const PROJECT_ROOT = path.resolve(__dirname, "..");
const SERVER_PORT = process.env.PORT || 8000;
const SERVER_URL = `http://127.0.0.1:${SERVER_PORT}`;
const DASHBOARD_URL = `${SERVER_URL}/`;
const HEALTH_URL = `${SERVER_URL}/api/health`;

let mainWindow = null;
let splashWindow = null;
let tray = null;
let pythonProcess = null;
let isQuitting = false;
let weStartedServer = false;

// ------------------------------------------------------------------------------
// Helper: Check if Backend Server is Healthy
// ------------------------------------------------------------------------------
function checkServerHealth() {
  return new Promise((resolve) => {
    const req = http.get(HEALTH_URL, { timeout: 1500 }, (res) => {
      if (res.statusCode === 200) {
        resolve(true);
      } else {
        resolve(false);
      }
    });
    req.on("error", () => resolve(false));
    req.on("timeout", () => {
      req.destroy();
      resolve(false);
    });
  });
}

// ------------------------------------------------------------------------------
// Helper: Resolve Python Executable
// ------------------------------------------------------------------------------
function getPythonExecutable() {
  const venvPython = path.join(PROJECT_ROOT, "venv", "bin", "python");
  if (fs.existsSync(venvPython)) {
    return venvPython;
  }
  const venvPythonWin = path.join(
    PROJECT_ROOT,
    "venv",
    "Scripts",
    "python.exe",
  );
  if (fs.existsSync(venvPythonWin)) {
    return venvPythonWin;
  }
  return process.platform === "win32" ? "python" : "python3";
}

// ------------------------------------------------------------------------------
// Safe Auto-Update (runs BEFORE the backend boots)
// git stash -> pull --ff-only -> stash pop, so the app always starts on the
// latest main without ever touching uncommitted local work unsafely.
// Never blocks startup long (fetch timeout ~20s); offline / diverged /
// disabled -> skip silently and boot normally. See scripts/auto_update.py.
// ------------------------------------------------------------------------------
function runAutoUpdate() {
  try {
    if (process.env.STONIC_AUTO_UPDATE === "0") {
      console.log("[AutoUpdate] Disabled via STONIC_AUTO_UPDATE=0");
      return;
    }
    const script = path.join(PROJECT_ROOT, "scripts", "auto_update.py");
    if (!fs.existsSync(script)) return; // e.g. packaged builds don't ship scripts/
    const pythonBin = getPythonExecutable();
    const res = spawnSync(pythonBin, [script, "--timeout", "20"], {
      cwd: PROJECT_ROOT,
      timeout: 25000,
      encoding: "utf8",
    });
    const out = ((res.stdout || "") + "\n" + (res.stderr || "")).trim();
    if (out) console.log("[AutoUpdate] " + out.split("\n").join("\n[AutoUpdate] "));
    if (res.error) console.log("[AutoUpdate] Skipped:", res.error.message);
  } catch (err) {
    console.log("[AutoUpdate] Skipped:", err && err.message);
  }
}

// ------------------------------------------------------------------------------
// Packaged App Auto-Update (VS Code style, electron-updater)
// Two update paths, chosen by how the app runs:
//   - Source checkout (not packaged): git auto-pull in runAutoUpdate() above,
//     which runs BEFORE the backend boots so the backend starts on new code.
//   - Packaged build (AppImage / NSIS): electron-updater checks GitHub
//     Releases. The check runs in the BACKGROUND (after the backend is up)
//     so it never delays boot; the update downloads automatically and the
//     user is asked Restart now / Later (Later = install on next quit).
// The repo is private, so release downloads need a token in the app's
// environment: STONIC_UPDATE_TOKEN (falls back to GH_TOKEN) — a fine-grained
// PAT with Contents read-only on this repo only. Without it, the check fails
// logged-and-skipped; the app itself runs normally.
// ------------------------------------------------------------------------------
function runPackagedUpdate() {
  try {
    if (process.env.STONIC_AUTO_UPDATE === "0") {
      console.log("[PackagedUpdate] Disabled via STONIC_AUTO_UPDATE=0");
      return;
    }
    // Lazy require inside try/catch: a missing electron-updater (e.g. a dev
    // checkout without installed deps) must never crash startup.
    let autoUpdater;
    try {
      ({ autoUpdater } = require("electron-updater"));
    } catch (e) {
      console.log("[PackagedUpdate] electron-updater unavailable:", e.message);
      return;
    }

    const token = process.env.STONIC_UPDATE_TOKEN || process.env.GH_TOKEN;
    if (token) {
      autoUpdater.setFeedURL({
        provider: "github",
        owner: "abdullahasim1",
        repo: "Stonic-AI",
        token,
      });
    } else {
      console.log(
        "[PackagedUpdate] No STONIC_UPDATE_TOKEN/GH_TOKEN set - " +
          "private-repo update downloads need one; checks will fail until provided.",
      );
    }

    autoUpdater.autoDownload = true;
    autoUpdater.autoInstallOnAppQuit = true;
    autoUpdater.on("error", (err) => {
      console.log(
        "[PackagedUpdate] Check failed (continuing normally):",
        err && err.message,
      );
    });
    autoUpdater.on("update-available", (info) => {
      console.log("[PackagedUpdate] Update available:", info && info.version);
    });
    autoUpdater.on("update-downloaded", async (info) => {
      console.log("[PackagedUpdate] Update downloaded:", info && info.version);
      try {
        const { response } = await dialog.showMessageBox({
          type: "info",
          title: "Update ready",
          message: `Jarvis AI ${info && info.version} has been downloaded.`,
          detail:
            "Restart now to apply the update, or keep working - it will be installed automatically the next time you quit the app.",
          buttons: ["Restart now", "Later"],
          defaultId: 0,
          cancelId: 1,
        });
        if (response === 0) autoUpdater.quitAndInstall();
      } catch (e) {
        console.log("[PackagedUpdate] Restart prompt failed:", e.message);
      }
    });
    // Fire and forget: never awaited, never blocks startup.
    autoUpdater.checkForUpdates().catch((err) => {
      console.log(
        "[PackagedUpdate] Check failed (continuing normally):",
        err && err.message,
      );
    });
  } catch (err) {
    console.log("[PackagedUpdate] Skipped:", err && err.message);
  }
}

// ------------------------------------------------------------------------------
// Start Backend Server
// ------------------------------------------------------------------------------
async function ensureBackendServer() {
  const alreadyRunning = await checkServerHealth();
  if (alreadyRunning) {
    console.log(
      "[Electron] Backend server is already running on " + SERVER_URL,
    );
    return true;
  }

  const pythonBin = getPythonExecutable();
  console.log(`[Electron] Launching Python backend with: ${pythonBin}`);

  const env = { ...process.env, PYTHONUNBUFFERED: "1" };
  pythonProcess = spawn(pythonBin, ["server.py"], {
    cwd: PROJECT_ROOT,
    env,
    stdio: ["ignore", "pipe", "pipe"],
  });
  weStartedServer = true;

  pythonProcess.stdout.on("data", (data) => {
    const msg = data.toString().trim();
    if (msg) console.log(`[Backend stdout] ${msg}`);
  });

  pythonProcess.stderr.on("data", (data) => {
    const msg = data.toString().trim();
    if (msg) console.error(`[Backend stderr] ${msg}`);
  });

  pythonProcess.on("close", (code) => {
    console.log(`[Electron] Backend process exited with code ${code}`);
    pythonProcess = null;
  });

  // Poll until healthy or timeout (30 seconds)
  const startTime = Date.now();
  while (Date.now() - startTime < 30000) {
    await new Promise((r) => setTimeout(r, 400));
    const isHealthy = await checkServerHealth();
    if (isHealthy) {
      console.log("[Electron] Backend server is online and healthy!");
      return true;
    }
  }

  console.error("[Electron] Timed out waiting for backend server to start.");
  return false;
}

// ------------------------------------------------------------------------------
// Create Splash Window
// ------------------------------------------------------------------------------
function createSplashWindow() {
  splashWindow = new BrowserWindow({
    width: 480,
    height: 380,
    frame: false,
    transparent: true,
    resizable: false,
    center: true,
    alwaysOnTop: true,
    skipTaskbar: false,
    icon: path.join(PROJECT_ROOT, "ui/static/assets/icon.png"),
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
    },
  });

  splashWindow.loadFile(path.join(__dirname, "splash.html"));
}

// ------------------------------------------------------------------------------
// Media permissions: grant mic/camera to the local dashboard BEFORE any window
// loads. Chromium denies getUserMedia by default in Electron unless the main
// process grants it — without this the mic silently never works.
// Registered once at app-ready (not per-window) so splash + main windows share it.
// ------------------------------------------------------------------------------
function registerMediaPermissionHandlers() {
  const { session } = require("electron");
  const allowed = [
    "media",
    "camera",
    "microphone",
    "audioCapture",
    "videoCapture",
    "notifications",
  ];
  // Null-safe: a missing/unparseable origin denies (fail closed).
  const isLocalOrigin = (origin) =>
    typeof origin === "string" && origin.startsWith(SERVER_URL);

  session.defaultSession.setPermissionRequestHandler(
    (webContents, permission, callback, details) => {
      // details.requestingUrl is the most reliable origin for media requests;
      // fall back to the webContents URL.
      const origin =
        (details && details.requestingUrl) ||
        (webContents && webContents.getURL()) ||
        "";
      if (allowed.includes(permission) && isLocalOrigin(origin)) {
        console.log(
          `[Electron] Granting permission: ${permission} to ${origin}`,
        );
        callback(true);
      } else {
        console.log(
          `[Electron] Denying permission: ${permission} to ${origin}`,
        );
        callback(false);
      }
    },
  );

  // Permission checks run before requests on newer Electron — grant mic/camera
  // checks for our local server here too.
  session.defaultSession.setPermissionCheckHandler(
    (webContents, permission, requestingOrigin) => {
      return allowed.includes(permission) && isLocalOrigin(requestingOrigin);
    },
  );
}

// ------------------------------------------------------------------------------
// Create Main Window
// ------------------------------------------------------------------------------
function createMainWindow() {
  const iconPath = path.join(PROJECT_ROOT, "ui/static/assets/icon.png");

  // Set secure Content Security Policy header for renderer
  session.defaultSession.webRequest.onHeadersReceived((details, callback) => {
    callback({
      responseHeaders: {
        ...details.responseHeaders,
        "Content-Security-Policy": [
          "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob: http://127.0.0.1:* http://localhost:* ws://127.0.0.1:* ws://localhost:* wss:; script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com; font-src 'self' data: https://fonts.gstatic.com https://cdnjs.cloudflare.com; img-src 'self' data: blob: https:; media-src 'self' data: blob:; connect-src 'self' http://127.0.0.1:* http://localhost:* ws://127.0.0.1:* ws://localhost:* wss:;",
        ],
      },
    });
  });

  mainWindow = new BrowserWindow({
    width: 1480,
    height: 940,
    minWidth: 1024,
    minHeight: 700,
    show: false,
    backgroundColor: "#030712",
    icon: iconPath,
    autoHideMenuBar: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      spellcheck: false,
    },
  });

  // Clear cache only in development to allow fast cached startups in production
  if (process.env.NODE_ENV === "development") {
    mainWindow.webContents.session.clearCache();
  }

  // Forward frontend browser console messages to CLI for immediate visibility
  mainWindow.webContents.on(
    "console-message",
    (event, level, message, line, sourceId) => {
      const filename = sourceId ? path.basename(sourceId) : "app";
      const levelStr =
        level === 3
          ? "❌ [UI Error]"
          : level === 2
            ? "⚠️ [UI Warn]"
            : "💬 [UI]";
      console.log(`${levelStr} ${message} (${filename}:${line})`);
    },
  );

  // Load Dashboard URL
  mainWindow.loadURL(DASHBOARD_URL);

  // Show window once ready-to-show
  mainWindow.once("ready-to-show", () => {
    if (splashWindow && !splashWindow.isDestroyed()) {
      splashWindow.close();
      splashWindow = null;
    }
    mainWindow.show();
    mainWindow.focus();
  });

  // Intercept close to minimize to tray instead of quitting directly
  mainWindow.on("close", (e) => {
    if (!isQuitting) {
      e.preventDefault();
      mainWindow.hide();
    }
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });

  // Open external links in default browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (!url.startsWith(SERVER_URL)) {
      shell.openExternal(url);
      return { action: "deny" };
    }
    return { action: "allow" };
  });
}

// ------------------------------------------------------------------------------
// System Tray Setup
// ------------------------------------------------------------------------------
function createSystemTray() {
  const trayIconPath = path.join(
    PROJECT_ROOT,
    "ui/static/assets/tray-icon.png",
  );
  const fallbackIcon = path.join(PROJECT_ROOT, "ui/static/assets/icon.png");
  const iconToUse = fs.existsSync(trayIconPath) ? trayIconPath : fallbackIcon;

  tray = new Tray(iconToUse);
  tray.setToolTip("Jarvis AI Command Center (Online)");

  const contextMenu = Menu.buildFromTemplate([
    {
      label: "Show Dashboard",
      click: () => {
        if (mainWindow) {
          mainWindow.show();
          mainWindow.focus();
        }
      },
    },
    {
      label: "Hide Dashboard",
      click: () => {
        if (mainWindow) mainWindow.hide();
      },
    },
    { type: "separator" },
    {
      label: "Open in Browser",
      click: () => {
        shell.openExternal(DASHBOARD_URL);
      },
    },
    {
      label: "Toggle Fullscreen (F11)",
      click: () => {
        if (mainWindow) {
          mainWindow.setFullScreen(!mainWindow.isFullScreen());
        }
      },
    },
    { type: "separator" },
    {
      label: "Quit Jarvis AI",
      click: () => {
        isQuitting = true;
        app.quit();
      },
    },
  ]);

  tray.setContextMenu(contextMenu);

  tray.on("click", () => {
    if (mainWindow) {
      if (mainWindow.isVisible()) {
        mainWindow.hide();
      } else {
        mainWindow.show();
        mainWindow.focus();
      }
    }
  });
}

// ------------------------------------------------------------------------------
// Global App Menu
// ------------------------------------------------------------------------------
function setupAppMenu() {
  const isMac = process.platform === "darwin";
  const template = [
    ...(isMac ? [{ role: "appMenu" }] : []),
    { role: "editMenu" },
    {
      label: "Command Center",
      submenu: [
        {
          label: "Reload Dashboard",
          accelerator: "CmdOrCtrl+R",
          click: () => mainWindow && mainWindow.reload(),
        },
        {
          label: "Hard Reload (Ignore Cache)",
          accelerator: "CmdOrCtrl+Shift+R",
          click: () =>
            mainWindow && mainWindow.webContents.reloadIgnoringCache(),
        },
        {
          label: "Toggle Fullscreen",
          accelerator: "F11",
          click: () =>
            mainWindow && mainWindow.setFullScreen(!mainWindow.isFullScreen()),
        },
        {
          label: "Toggle Developer Tools",
          accelerator: "F12",
          click: () => mainWindow && mainWindow.webContents.toggleDevTools(),
        },
        {
          label: "Toggle Developer Tools (Alt)",
          accelerator: "CmdOrCtrl+Shift+I",
          click: () => mainWindow && mainWindow.webContents.toggleDevTools(),
        },
        { type: "separator" },
        {
          label: "Quit Jarvis AI",
          accelerator: "CmdOrCtrl+Q",
          click: () => {
            isQuitting = true;
            app.quit();
          },
        },
      ],
    },
    {
      label: "View",
      submenu: [
        { role: "resetZoom" },
        { role: "zoomIn" },
        { role: "zoomOut" },
        { type: "separator" },
        { role: "togglefullscreen" },
      ],
    },
  ];

  const menu = Menu.buildFromTemplate(template);
  Menu.setApplicationMenu(menu);
}

// ------------------------------------------------------------------------------
// App Lifecycle
// ------------------------------------------------------------------------------
app.whenReady().then(async () => {
  registerMediaPermissionHandlers();
  createSplashWindow();
  setupAppMenu();

  // Update path split: a source checkout git-pulls BEFORE the backend boots
  // (safe: stash -> ff-only pull -> pop, so the backend starts on the newest
  // code). A packaged build has no git checkout - it checks GitHub Releases
  // in the background after the backend is up (see runPackagedUpdate below).
  if (!app.isPackaged) {
    runAutoUpdate();
  }

  // Register Global Hotkey: Ctrl+Alt+J to summon Jarvis
  try {
    globalShortcut.register("CommandOrControl+Alt+J", () => {
      if (mainWindow) {
        if (mainWindow.isVisible() && mainWindow.isFocused()) {
          mainWindow.hide();
        } else {
          mainWindow.show();
          mainWindow.focus();
        }
      }
    });
  } catch (err) {
    console.warn("[Electron] Failed to register global shortcut:", err);
  }

  // Ensure backend is running
  let serverReady = await ensureBackendServer();
  if (!serverReady) {
    console.error("[Electron] Failed to initialize backend server.");
    const choice = dialog.showMessageBoxSync({
      type: "error",
      title: "Backend Server Initialization Failed",
      message: `Stonic / Jarvis AI backend server failed to respond on port ${SERVER_PORT}.\n\nWould you like to retry starting the server, or exit?`,
      buttons: ["Retry", "Exit"],
      defaultId: 0,
      cancelId: 1,
    });
    if (choice === 1) {
      app.quit();
      return;
    }
    serverReady = await ensureBackendServer();
    if (!serverReady) {
      dialog.showErrorBox(
        "Connection Error",
        "Could not connect to backend server. Please run './venv/bin/python server.py' manually and restart the application.",
      );
      app.quit();
      return;
    }
  }

  // Packaged builds only: background GitHub Releases update check.
  // Runs after the backend is healthy and is never awaited - boot is not delayed.
  if (app.isPackaged) {
    runPackagedUpdate();
  }

  createMainWindow();
  createSystemTray();

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createMainWindow();
    } else if (mainWindow) {
      mainWindow.show();
    }
  });
});

// Clean up background server on quit
app.on("before-quit", () => {
  isQuitting = true;
  globalShortcut.unregisterAll();

  if (weStartedServer && pythonProcess) {
    console.log("[Electron] Terminating managed backend server...");
    try {
      pythonProcess.kill("SIGTERM");
      setTimeout(() => {
        if (pythonProcess) {
          pythonProcess.kill("SIGKILL");
        }
      }, 2000);
    } catch (e) {
      console.error("[Electron] Error terminating backend:", e);
    }
  }
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    // Keep running in system tray unless user explicitly selected Quit
    if (isQuitting) {
      app.quit();
    }
  }
});
