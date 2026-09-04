# ⚡ JARVIS AI — Autonomous Multi-Agent Command Center & Neural OS

<p align="center">
  <img src="ui/static/assets/icon.png" width="160" height="160" alt="Jarvis AI Arc Reactor Logo" />
</p>

<p align="center">
  <b>Iron-Man Level Autonomous Command Center, 2D Living "Agent Town" Simulation, and Multi-Agent Persona Engine with Android ADB & Linux OS Automation.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.104%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Electron-Desktop%20App-47848F?style=for-the-badge&logo=electron&logoColor=white" alt="Electron" />
  <img src="https://img.shields.io/badge/Ubuntu-GNOME%20Ready-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Ubuntu" />
  <img src="https://img.shields.io/badge/Android-ADB%20Bridge-3DDC84?style=for-the-badge&logo=android&logoColor=white" alt="Android" />
  <img src="https://img.shields.io/badge/Three.js-3D%20Hologram-black?style=for-the-badge&logo=three.js&logoColor=white" alt="Three.js" />
</p>

---

## 🌌 Overview

**Jarvis AI** is a next-generation, cyberpunk-styled autonomous desktop command center. It bridges natural language reasoning (Google Gemini / Anthropic Claude) directly with **hardware automation**, **Linux kernel orchestration**, and a **living, simulated 2D pixel world ("Agent Town")**.

Whether controlling your connected Android phone over wireless ADB, diagnosing rogue system processes, conducting live cyber-threat intelligence sweeps, or watching resident AI agents walk, chat, and drink coffee in their virtual office, Jarvis delivers a true sci-fi AI partner experience.

---

## ✨ Key Features

### 1. 🏢 2D Living "Agent Town" Simulation

- **Autonomous Navigation & Pathfinding**: Agents walk around the office using procedural A\*-like waypoint navigation (`getPathTo`), moving between desks, doorways, and breakroom spots without clipping.
- **Realistic Kinematics**: Sinusoidal leg swings, body bobbing, arm stride cycles, and directional eye pupil tracking.
- **Interactive Points of Interest (POIs)**:
  - ☕ **Espresso Bar**: Steaming coffee mug puffs with status LEDs.
  - 💧 **Water Cooler**: Animated rising bubble physics inside a translucent cooler.
  - 🛋️ **Plush Sofa**: Executive reflection and energy recovery.
  - 📚 **Tech Library**: Architecture manual and documentation reading.
  - 🔬 **Tech Lab Workbench**: Real-time oscillating green sine-wave oscilloscope.
  - 🖥️ **Enterprise Server Rack**: Blinking telemetry activity LEDs.
- **Pixel Emote Bubbles**: Dynamic retro speech bubbles (`⚡` Task Sprint, `☕` Coffee Break, `💧` Hydration, `💡` Idea, `🐛` Bug Hunting, `✨` Mission Victory, `😴` Power Saving).
- **Inter-Agent Dialogues**: When agents meet, they turn to each other and exchange contextual voice lines in Roman Urdu and English.
- **Instant Task Sprint**: Dispatched tasks trigger the assigned agent to sprint to their desk at **2.8x speed**, flash keyboard typing animations, and celebrate upon completion.

---

### 2. 🎭 Dynamic Named Agent Personas

Mention any agent by name (`Bob`, `Carol`, `Dave`, `Alice`, `@bob`, `@carol`, etc.) to route commands directly to that specialist with custom character voices, styles, and neon chat cards:

|   Agent   |                Specialty                |     Color & Badge      |       Icon       | Authentic Tone & Focus                                                                                     |
| :-------: | :-------------------------------------: | :--------------------: | :--------------: | :--------------------------------------------------------------------------------------------------------- |
| **ALICE** |    **Executive Strategy & AI Lead**     |  `#38bdf8` Royal Cyan  | `fa-chess-queen` | Central orchestrator, high-level architecture, persistent memory synthesis, multi-agent teamwork.          |
|  **BOB**  |        **Linux Dev & OS Healer**        | `#f97316` Neon Orange  |  `fa-terminal`   | Terminal hacker, bash automation, top processes, memory killer, daemon healer, diagnostics.                |
| **CAROL** |  **Mobile ADB & Hardware Specialist**   |  `#ef4444` Coral Red   | `fa-mobile-alt`  | High-energy Android engineer, ADB bridge, WhatsApp automation, screen wake/unlock, battery telemetry.      |
| **DAVE**  | **Cyber Threat & Global Intel Analyst** | `#a855f7` Cyber Purple | `fa-shield-alt`  | Tactical military-grade intel officer, cyber threat radar, satellite tracking (ISS), live internet search. |

---

### 3. 🖥️ Standalone Native Desktop Application

- **Zero-Friction Launch**: Runs as a true desktop application (powered by Electron) with no browser address bar or tabs.
- **Managed Backend Lifecycle**: Electron automatically checks, spawns, and cleans up the Python FastAPI server process (`server.py`).
- **Ubuntu Desktop & App Menu Shortcuts**: Registered directly in `~/Desktop/Jarvis AI.desktop` and `~/.local/share/applications/`.
- **System Tray Integration**: Persistent Ubuntu top-bar tray icon with Quick Show/Hide and status menu.
- **Global Summon Shortcut**: Press **`Ctrl + Alt + J`** from any application to toggle Jarvis on/off screen.
- **Holographic Boot Splash**: Animated Arc Reactor boot sequence while the neural matrix initializes.

---

### 4. 🎛️ Tactical Sci-Fi HUD & Telemetry

- **Telemetry Gauges**: Real-time circular liquid gauges tracking CPU load, RAM usage, active Agent Town nodes, and ADB connectivity.
- **Spotlight Command Palette (`Ctrl + K`)**: Instant keyboard search and quick action trigger across all tools, agents, and system controls.
- **Adaptive Emotion Theme ("Neural Flow")**: The interface ambiance (glow borders, scanlines, accents) dynamically shifts colors based on AI sentiment:
  - 🔵 **Calm / Nominal**: Cyber Cyan
  - 🟢 **Focus / Executing**: Matrix Emerald
  - 🔴 **Urgent / Warning**: Crimson Alert
  - 🟣 **Curious / Reasoning**: Violet Pulse
- **Interactive Code Runner**: Code execution inspector with syntax highlighting, memory usage stats, and duration counters.
- **Three.js Holographic Matrix Core**: Real-time 3D particle orb reacting to voice and command processing.

---

### 5. 📱 Android ADB Bridge & Linux Control

- **Android Phone Automation**:
  - `check phone`: Battery level, Wi-Fi status, charging state, device model.
  - `unlock phone`: Wakes screen and performs automated swipe unlock.
  - `send whatsapp to <number>`: Formats number, launches WhatsApp, and queues automated message.
  - `read sms`: Fetches incoming SMS inbox notifications.
  - `screen mirror`: High-framerate wireless screen mirroring via Scrcpy/ADB.
- **Linux System Control**:
  - `system info`: CPU, RAM, disk space, OS uptime, network sockets.
  - `top processes`: Lists resource-heavy processes sorted by memory and CPU.
  - `kill <process>`: Terminates rogue or frozen tasks.
  - `take screenshot`: Captures current screen display with thumbnail preview.
  - `run <shell command>`: Executes safe bash commands with stdout/stderr capture.

---

## 📁 Repository Structure

```
Jarvis AI/
├── agents/                  # Resident Agent Personas, Logic & Memory
│   ├── jarvis_agent.py      # Core Agent Orchestrator & Persona Engine
│   └── memory_db.py         # SQLite Persistent Memory & Profile Knowledge Base
├── electron/                # Desktop Application Core
│   ├── main.js              # Electron Main Process & Lifecycle Manager
│   └── splash.html          # Holographic Boot Splash Screen
├── plugins/                 # Extensible Circuit Plugins (e.g. Weather Expert)
├── services/                # Specialized Microservices
│   ├── llm_gateway.py       # Multi-Model AI Gateway (Gemini, Claude)
│   └── tts_engine.py        # Natural Text-to-Speech Audio Synthesis
├── tools/                   # Autonomous Tool Libraries
│   ├── adb_bridge.py        # Android Debug Bridge Automation
│   └── system_tools.py      # Linux OS Kernel & File System Tools
├── ui/                      # Frontend Command Center Interface
│   ├── static/
│   │   ├── assets/          # High-Res Arc Reactor Icons (PNG & SVG)
│   │   ├── css/style.css    # Sci-Fi Cyberpunk HUD Stylesheet
│   │   └── js/              # Modular ES6 JavaScript Architecture
│   │       ├── modules/
│   │       │   ├── agent_town.js     # 2D Canvas Living Simulation Engine
│   │       │   ├── chat_terminal.js  # Persona Streaming Chat & Badges
│   │       │   ├── websocket.js      # WebSocket Pipeline & Intent Router
│   │       │   └── telemetry.js      # System Metrics & Circular Gauges
│   │       └── dashboard.js          # Main UI Initializer
│   └── templates/
│       └── dashboard.html   # Command Center HTML Template
├── jarvis-ai.desktop        # Linux FreeDesktop Application Shortcut
├── package.json             # Desktop App Dependencies & Build Scripts
├── requirements.txt         # Python Backend Dependencies
├── run_desktop.sh           # One-Click Executable Desktop Launcher
└── server.py                # FastAPI Web & WebSocket Server
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites

- **Operating System**: Linux (Ubuntu 20.04+ recommended)
- **Python**: 3.10 or higher
- **Node.js**: v18 or higher (Node.js v24 recommended)
- **ADB (Optional, for Android features)**:
  ```bash
  sudo apt update && sudo apt install -y android-tools-adb
  ```

### 2. Installation & Setup

1. **Clone the repository**:

   ```bash
   git clone https://github.com/abdullahasim1/Jarvis-AI.git
   cd "Jarvis AI"
   ```

2. **Set up Python Virtual Environment**:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Install Desktop Dependencies**:

   ```bash
   npm install
   ```

4. **Configure Environment Variables**:
   Create a `.env` file in the root directory:

   ```env
   # LLM API Keys (At least one required for full reasoning)
   GEMINI_API_KEY=your_gemini_api_key_here
   ANTHROPIC_API_KEY=your_anthropic_api_key_here

   # Optional Settings
   PORT=8000
   HOST=0.0.0.0
   ```

---

## 🖥️ Running the Application

### Option A: As a Standalone Desktop App (Recommended)

Run the desktop launcher:

```bash
./run_desktop.sh
# or
npm start
```

_Or simply double-click the **"Jarvis AI"** shortcut on your Ubuntu Desktop!_

### Option B: In Headless / Web Browser Mode

Start only the Python backend:

```bash
source venv/bin/activate
python server.py
```

Then open your browser and navigate to:

```
http://127.0.0.1:8000/
```

---

## ⌨️ Example Commands

You can interact via the **Chat Input**, the **Spotlight Palette (`Ctrl + K`)**, or voice:

- **Agent Addressing**:
  - `"Bob, check CPU load and list top processes"`
  - `"Carol, unlock my phone and check battery status"`
  - `"Dave, what is the latest global cyber security news?"`
  - `"Alice, what is our strategic roadmap today?"`
- **System OS & Shell**:
  - `"take a screenshot"`
  - `"kill firefox"`
  - `"system info"`
  - `"run ls -la"`
- **Android Phone**:
  - `"check phone"`
  - `"unlock phone"`
  - `"send whatsapp to +923001234567 saying Meeting in 10 minutes"`
- **Global Intel**:
  - `"weather in Karachi"`
  - `"where is the ISS right now?"`
  - `"search web for quantum computing breakthroughs"`

---

## ⌨️ Desktop Shortcuts Cheatsheet

| Shortcut               | Action                                                 |
| ---------------------- | ------------------------------------------------------ |
| **`Ctrl + Alt + J`**   | Global Summon / Hide Jarvis Window anywhere on desktop |
| **`Ctrl + K`**         | Open Spotlight Command Palette                         |
| **`F11`**              | Toggle Fullscreen Command Center mode                  |
| **`Ctrl + R`**         | Reload Interface                                       |
| **`Ctrl + Shift + I`** | Toggle Developer DevTools                              |

---

## 🛡️ Privacy & Security

- **Local Execution**: Tools, ADB commands, shell processes, and memory SQLite databases run strictly on your local machine.
- **Protected Environment**: Environment variables and API keys in `.env` are protected by `.gitignore` and never committed or broadcasted.
- **Process Boundaries**: All shell commands executed by Bob or system tools require explicit local execution permissions.

---

## 📜 License

This project is licensed under the **MIT License** — see the `LICENSE` file for details.

---

<p align="center">
  <b>Built with ❤️ by Abdullah Asim</b><br/>
  <i>"Sometimes you gotta run before you can walk." — Tony Stark</i>
</p>
