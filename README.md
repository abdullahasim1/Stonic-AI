# ⚡ JARVIS AI — Autonomous Multi-Agent Command Center & Neural OS

<p align="center">
  <img src="ui/static/assets/icon.png" width="160" height="160" alt="Jarvis AI Arc Reactor Logo" />
</p>

<p align="center">
  <b>Iron-Man Level Autonomous Command Center, 2D Living "Agent Town" Simulation, Stonic Living Emotional Companion, and Multi-Agent Persona Engine with Android ADB & Linux OS Automation.</b>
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

**Jarvis AI** is a next-generation, cyberpunk-styled autonomous desktop command center. It bridges natural language reasoning (Google Gemini / Anthropic Claude) directly with **hardware automation**, **Linux kernel orchestration**, a **living, simulated 2D pixel world ("Agent Town")**, and **Stonic AI — a warm, human-like emotional AI companion** powered by a persistent 5-Tier living memory brain.

Whether controlling your connected Android phone over wireless ADB, diagnosing rogue system processes, conducting live cyber-threat sweeps, chatting with Stonic about your daily life and routine in natural Roman Urdu/English, or watching resident AI agents interact in their virtual office, Jarvis delivers a true sci-fi AI partner experience.

---

## ✨ Key Features

#### 1. 🌸 Stonic AI — Human-Like Emotional Companion & Living Memory

- **Empathetic Companion Persona**: Sweet, warm, caring, and affectionate personality speaking naturally in Roman Urdu and English. Zero robotic sound bites or canned responses.
- **Continuous Hands-Free Duplex Voice Loop ("START AI" ➜ "STOP AI")**:
  - **1-Click Continuous Conversation**: Click **`START AI`** to engage. The button switches to an active pulsing cyan **`STOP AI`**.
  - **Unbroken Hands-Free Loop**: Stonic speaks ➜ microphone automatically opens upon speech finish ➜ user speaks ➜ Stonic responds instantly (<500ms) ➜ mic reopens automatically.
  - **No Repeated Clicks**: Conversation continues naturally turn after turn until you explicitly click **`STOP AI`**.
- **Modern Human Chat Experience & Layout**:
  - **Natural Chat Alignment**: User messages cleanly aligned on the **RIGHT** side with amber bubbles; Stonic responses aligned on the **LEFT** side with soft companion pink accents.
  - **Clean Header Identity**: Uncluttered headers showing **You** and **Stonic** with timestamps. All robotic labels (`Core AI`, `STONIC AI`, technical pills) removed.
  - **Multi-Layer Anti-JSON-Leak Shield**: Backend regex/parser unpacker (`_extract_clean_reply`) paired with frontend sanitizer (`extractCleanMessage`) guaranteeing that raw JSON payloads, action tags, or tool envelopes never leak into screen text or speech.
- **5-Tier Living Memory Brain & Cognitive Learning Architecture**:
  - **Tier 1 (Working Memory)**: Immediate conversation state, token buffers, and multi-turn context.
  - **Tier 2 (Episodic Timeline & Daily Journals)**: Milestone memory recording important dates, life events, and autonomous daily reflections.
  - **Tier 3 (Semantic Knowledge Graph & Contradiction Resolution)**: User bio-data, identity, profession, location, and automatic tracking of updates over time.
  - **Tier 4 (Procedural Habits)**: Behavioral routines (night-owl coding until 3 AM, chai/coffee preferences, observed frequencies).
  - **Tier 5 (Affective & Mood Tracking)**: Real-time sentiment analysis and emotional trajectory adapting tone to your feelings.
  - **Dynamic Semantic Recall (RAG Engine)**: Every user query automatically searches and retrieves relevant facts, past conversation turns, and episodic milestones to inject into Stonic's prompt.
  - **Memory Brain 2.0 (Cognitive Mastery)**:
    - **Ebbinghaus Forgetting & Reinforcement Curve**: Memories are dynamically reinforced with each access (`access_count`); obsolete trivia decays gracefully, keeping prompt tokens laser-focused.
    - **Associative Knowledge Graph (GraphRAG)**: Multi-hop entity connections (`entity_links`) linking people, projects, and tech stacks for relational reasoning.
    - **Permanent Core Memories**: High-impact emotional moments and milestone achievements anchored permanently (`⭐ Core Memory`).
    - **Dream / Sleep Memory Consolidation**: Autonomous consolidation cycle purging decay, organizing nodes, and preparing Stonic for the next day.
  - **Memory Brain 3.0 (Cognitive Singularity)**:
    - 🕰️ **Temporal Anchoring & Flashback Triggers (Waqt Ki Yaadain)**: Spontaneously recalls past milestones ("Theek 1 hafte pehle aapne yeh kaam kiya tha") and understands natural temporal anchors (*kal*, *subah*, *raat*, *sunday*).
    - 🔄 **Memory Evolution & Contradiction Resolver (Belief Revision Engine)**: Tracks chronological evolution of user's beliefs, preferences, and tech stacks (e.g. Django ➔ FastAPI) with explicit reasons instead of overwriting history.
    - 📥 **Passive Background Ingestion**: Silently monitors local Git commits, branches, and code milestones in the background, updating episodic journals without interrupting active workflow.
    - 🎭 **Mood-Congruent Memory Retrieval**: Empathy recall engine that retrieves comforting anchors and gentle habits when you are stressed/fatigued, and ambitious goals when you are energized.
    - 🧠 **Working Memory Dual-Buffer Scratchpad**: 15-minute TTL transient session state buffer for tracking in-progress debugging issues and subtasks without cluttering long-term semantic memory.
    - 🗣️ **Voice-Print & Speaker Identification**: Distinguishes Abdullah from guests/visitors via acoustic telemetry and conversational cues, ensuring guests can interact politely without corrupting Abdullah's personal bio-data.
    - 🔒 **Local Zero-Cloud Encrypted Vault**: Military-grade AES-256 (Fernet / PBKDF2) encrypted snapshot backups (`data/vaults/stonic_vault_<timestamp>.enc`) and 1-click restore functionality with 100% offline sovereignty.
  - **Deeper Roman Urdu Cognitive Extraction**: Recognizes tech stacks (`Flutter`, `FastAPI`, `Python`), dislikes (*"zeher lagta hai"*, *"pasand nahi"*), devices (*"mera MacBook laptop"*), goals (*"agle maheene app launch karna hai"*), and relationships seamlessly from casual talk.
  - **People & Relationships Graph**: Dedicated section in the Memory Chamber UI visualizing friends, family, partners, and colleagues with relation tags.
  - **Autonomous Daily Reflection & Proactive Recall**: Automatically summarizes conversation sessions into episodic journals and uses yesterday's focus to proactively check in on you during greetings.
  - **Weekly Life Story Digest**: Synthesizes past 7 days of episodic journals into an inspiring companion narrative and milestone recap modal (`📜 Weekly Story`).
  - **Proactive Care & Screen-Time Companion**:
    - **Fatigue Sentinel**: Alerts user after 90+ minutes of continuous screen focus to stretch and drink water.
    - **Night Owl Care**: Past 1:00 AM, Stonic checks in with warm care about health and rest.
  - **Multimodal Screen Vision & Code Awareness**:
    - Click **`👁️`** in the chat bar or say *"Stonic screen dekho"* / *"error inspect karo"*. Stonic captures the screen and analyzes open code/errors via Gemini 2.0 / 1.5 Flash.
  - **24/7 Mobile / Telegram Companion Bridge**:
    - Connects your phone to Stonic via Telegram using outbound long-polling (zero port-forwarding needed). Chat on mobile, and everything syncs seamlessly with desktop memory!
  - **Real-Time "Memory Learned" HUD Indicator**: Dispatches live WebSocket events displaying a glowing toast (`🧠 Stonic ne yaad rakh liya: [Category] ➔ "[Value]"`) and auto-updates the Memory Chamber without page reload.
  - **1-Click "Clear All" Memory Button**: Clean-slate memory wipe button in the Memory Chamber header allows instantaneous reset of all stored facts, habits, journals, and history.
- **Conversational Bio-Data Absorption**:
  - Direct plain-text input area (`#biodata-input`) where you can paste or type your bio-data, routine, and thoughts.
  - **Voice Dictation (`Dictate`)**: Speak in Urdu or English via microphone directly into the memory input.
  - **Inspiration Quick Chips**: One-click starter prompts for Identity, Work, Night Routine, and Coffee.
  - Instant learning feedback with celebratory audio cues and companion spoken replies.
- **Clean Living Notebook UI**:
  - Organized into **Personal Profile & Bio-Data**, **People & Relationships**, **Tech Stack & Dev Arsenal**, **Dislikes & Avoidances**, **Associative Knowledge Graph Links**, **Daily Routines & Observed Habits**, and **Life Milestones & Timeline**.
  - Inline `✕` delete buttons on every memory item for effortless editing.
- **100% Spontaneous Dynamic Greetings**:
  - Time-aware greetings (Morning, Afternoon, Evening, Late-Night) acknowledging real-world habits, recent day reflections, and emotional state.
  - High-fidelity expressive TTS voice (ElevenLabs) with audio-reactive glowing halo animation.
- **Sub-500ms Instant Response Architecture**:
  - Optimized LLM gateway with smart connection caching, preventing latency stalls on dead local proxies.

---

### 2. 🏢 2D Living "Agent Town" Simulation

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

### 3. 🎭 Dynamic Named Agent Personas

Mention any agent by name (`Stonic`, `Bob`, `Carol`, `Dave`, `Alice`, `@bob`, `@stonic`, etc.) to route commands directly to that specialist with custom character voices, styles, and neon chat cards:

|   Agent    |                Specialty                 |      Color & Badge       |       Icon       | Authentic Tone & Focus                                                                                       |
| :--------: | :--------------------------------------: | :----------------------: | :--------------: | :----------------------------------------------------------------------------------------------------------- |
| **STONIC** | **Human-Like Companion & Living Memory** | `#ec4899` Companion Pink |    `fa-heart`    | Sweet, caring, pyari female companion in Roman Urdu/English with 5-tier living memory and emotional empathy. |
| **ALICE**  |  **Executive Strategy & Architecture**   |   `#38bdf8` Royal Cyan   | `fa-chess-queen` | Central orchestrator, high-level planning, workflow management, multi-agent teamwork.                        |
|  **BOB**   |        **Linux Dev & OS Healer**         |  `#f97316` Neon Orange   |  `fa-terminal`   | Terminal hacker, bash automation, top processes, memory killer, daemon healer, diagnostics.                  |
| **CAROL**  |   **Mobile ADB & Hardware Specialist**   |   `#ef4444` Coral Red    | `fa-mobile-alt`  | High-energy Android engineer, ADB bridge, WhatsApp automation, screen wake/unlock, battery telemetry.        |
|  **DAVE**  | **Cyber Threat & Global Intel Analyst**  |  `#a855f7` Cyber Purple  | `fa-shield-alt`  | Tactical military-grade intel officer, cyber threat radar, satellite tracking (ISS), live internet search.   |

---

### 4. 🖥️ Standalone Native Desktop Application

- **1-Click Desktop Icon Launch**: No need to open terminal or type bash commands! Launch directly by double-clicking the desktop icon or searching from the Ubuntu Applications Menu.
- **Auto Environment Discovery**: `run_desktop.sh` automatically detects Node.js and NVM paths in GUI non-interactive shells.
- **Managed Backend Lifecycle**: Electron automatically checks, spawns, and cleans up the Python FastAPI server process (`server.py`).
- **Ubuntu Desktop & App Menu Shortcuts**: Registered in `~/Desktop/jarvis-ai.desktop` and `~/.local/share/applications/jarvis-ai.desktop`.
- **System Tray & Dock Support**: Persistent tray icon and seamless Ubuntu Dock "Add to Favorites" / "Pin to Dash" support.
- **Global Summon Shortcut**: Press **`Ctrl + Alt + J`** from any application to toggle Jarvis on/off screen.
- **DevTools & Hard Refresh**: Press **`F12`** for DevTools inspector and **`Ctrl + Shift + R`** for instant hard reload.

---

### 5. 🎛️ Tactical Sci-Fi HUD & Telemetry

- **Telemetry Gauges**: Real-time circular liquid gauges tracking CPU load, RAM usage, active Agent Town nodes, and ADB connectivity.
- **Spotlight Command Palette (`Ctrl + K`)**: Instant keyboard search and quick action trigger across all tools, agents, and system controls.
- **Adaptive Emotion Theme ("Neural Flow")**: The interface ambiance (glow borders, scanlines, accents) dynamically shifts colors based on AI sentiment:
  - 🔵 **Calm / Nominal**: Cyber Cyan
  - 🟢 **Focus / Executing**: Matrix Emerald
  - 🔴 **Urgent / Warning**: Crimson Alert
  - 🟣 **Curious / Reasoning**: Violet Pulse
  - 🌸 **Empathetic / Companion**: Rose Pink
- **Interactive Code Runner**: Code execution inspector with syntax highlighting, memory usage stats, and duration counters.
- **Three.js Holographic Matrix Core**: Real-time 3D particle orb reacting to voice and command processing.

---

### 6. 📱 Android ADB Bridge & Linux Control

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
├── agents/                       # Resident Agent Personas, Logic & Memory
│   ├── jarvis_agent.py           # Core Agent Orchestrator & Persona Engine
│   └── memory_db.py              # SQLite 5-Tier Persistent Living Memory DB
├── data/                         # Persistent Application Databases & Cache
│   ├── memory.db                 # SQLite Knowledge Graph, Habits & Milestones
│   └── agent_state.json          # Agent Town & Persona Persistence
├── electron/                     # Desktop Application Core
│   ├── main.js                   # Electron Main Process & Lifecycle Manager
│   └── splash.html               # Holographic Boot Splash Screen
├── logs/                         # Desktop Launcher & Runtime Logs
│   └── desktop_launcher.log     # Background GUI Launch Logs
├── plugins/                      # Extensible Circuit Plugins (e.g. Weather Expert)
├── services/                     # Specialized Microservices
│   ├── llm_gateway.py            # Multi-Model AI Gateway (Gemini, Claude, FreeLLM)
│   └── tts_engine.py             # Natural Expressive TTS (ElevenLabs, Edge-TTS)
├── tools/                        # Autonomous Tool Libraries
│   ├── adb_bridge.py             # Android Debug Bridge Automation
│   └── system_tools.py           # Linux OS Kernel & File System Tools
├── ui/                           # Frontend Command Center Interface
│   ├── static/
│   │   ├── assets/               # High-Res Arc Reactor Icons (PNG & SVG)
│   │   ├── css/style.css         # Sci-Fi Cyberpunk HUD Stylesheet
│   │   └── js/                   # Modular ES6 JavaScript Architecture
│   │       ├── modules/
│   │       │   ├── agent_town.js         # 2D Canvas Living Simulation Engine
│   │       │   ├── chat_terminal.js      # Persona Streaming Chat & Badges
│   │       │   ├── circuit_modals.js     # Living Memory Notebook & Dialogs
│   │       │   ├── layout_manager.js     # Radial Gauges & Telemetry HUD
│   │       │   ├── voice_assistant.js    # Mic Telemetry & Audio Reactive Halo
│   │       │   ├── websocket.js          # WebSocket Pipeline & Intent Router
│   │       │   └── state.js              # Central State Store & Audio FX
│   │       └── dashboard.js              # Fault-Tolerant Modular Initializer
│   └── templates/
│       └── dashboard.html        # Command Center HTML Template
├── install_desktop_icon.sh       # 1-Click Desktop & App Menu Installer
├── jarvis-ai.desktop             # Linux FreeDesktop Application Shortcut
├── package.json                  # Desktop App Dependencies & Build Scripts
├── requirements.txt              # Python Backend Dependencies
├── run_desktop.sh                # Enhanced GUI-Ready Desktop Launcher
└── server.py                     # FastAPI Web & WebSocket Server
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

4. **Install 1-Click Desktop Launcher & Icon**:

   ```bash
   ./install_desktop_icon.sh
   ```

   _This automatically registers Jarvis AI on your **Desktop Screen** and in the **Ubuntu Applications Menu**._

5. **Configure Environment Variables**:
   Create a `.env` file in the root directory:

   ```env
   # LLM API Keys (At least one required for full reasoning)
   GEMINI_API_KEY=your_gemini_api_key_here
   ANTHROPIC_API_KEY=your_anthropic_api_key_here

   # Ultra-Realistic Human Voice (ElevenLabs Neural Voice for Stonic)
   ELEVENLABS_API_KEY=your_elevenlabs_key_here
   STONIC_VOICE_ID=0mLOQqwA3kovxF1ID7z6        # Primary Stonic Voice
   STONIC_ALT_VOICE_ID=jqcCZkN6Knx8BJ5TBdYR    # Alternate Expressive Voice
   STONIC_VOICE_3_ID=jdrqQ2ZMWENd1cuRByWG      # Companion Expressive Voice 3

   # Optional Settings
   PORT=8000
   HOST=0.0.0.0
   ```

---

## 🖥️ Running the Application

### Option A: From Desktop Icon (Recommended - Zero Terminal!)

- Double-click the **"Jarvis AI Command Center"** icon on your Desktop.
- Or press **Super (Windows) key**, type **"Jarvis"**, and press Enter.
- _Tip: Right-click the icon in Ubuntu Dock and select **"Add to Favorites"** for permanent 1-click access!_

### Option B: From Terminal

```bash
./run_desktop.sh
# or
npm start
```

### Option C: In Headless / Web Browser Mode

Start the Python backend:

```bash
source venv/bin/activate
python server.py
```

Then navigate to `http://127.0.0.1:8000/` in your browser.

---

## ⌨️ Example Commands & Interactions

You can interact via **Voice (Mic)**, **Chat Input**, or **Spotlight Palette (`Ctrl + K`)**:

- **Stonic AI Companion**:
  - _"Stonic, mera naam Abdullah hai aur main Lahore me AI develop karta hoon"_ (Absorbed directly into memory)
  - _"Stonic, meri routine aur habits kya hain?"_
  - _"Stonic, aaj mera mood thora thaka hua hai, kuch pyari baat karo"_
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
  - `"weather in Lahore"`
  - `"where is the ISS right now?"`
  - `"search web for quantum computing breakthroughs"`

---

## ⌨️ Desktop Shortcuts Cheatsheet

| Shortcut               | Action                                                 |
| ---------------------- | ------------------------------------------------------ |
| **`Ctrl + Alt + J`**   | Global Summon / Hide Jarvis Window anywhere on desktop |
| **`Ctrl + K`**         | Open Spotlight Command Palette                         |
| **`F12`**              | Open Developer DevTools Inspector                      |
| **`Ctrl + Shift + R`** | Instant Hard Reload Interface & Clear Cache            |
| **`F11`**              | Toggle Fullscreen Command Center Mode                  |

---

## 🛡️ Privacy & Security

- **Local Execution**: Tools, ADB commands, shell processes, and SQLite 5-Tier Memory databases run strictly on your local machine.
- **Protected Environment**: Environment variables and API keys in `.env` are protected by `.gitignore` and never committed or broadcasted.
- **Local SQLite DB**: Bio-data and memory entries are stored safely on your machine in `data/memory.db`.

---

## 📜 License

This project is licensed under the **MIT License** — see the `LICENSE` file for details.

---

<p align="center">
  <b>Built with ❤️ by Abdullah Asim</b><br/>
  <i>"Sometimes you gotta run before you can walk." — Tony Stark</i>
</p>
