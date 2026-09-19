# ⚡ STONIC AI — Autonomous Multi-Agent Command Center & Neural OS

<p align="center">
  <img src="ui/static/assets/icon.png" width="160" height="160" alt="Stonic AI Arc Reactor Logo" />
</p>

<p align="center">
  <b>Iron-Man Grade Sovereign Autonomous Command Center with Full Hardware & OS Automation, Native LLM Function Calling, 3-Tier Safety Engine, 100% Local Wake Word & Streaming Voice, Vision Verification Loop, 2D Living "Agent Town", 66 Typed Tools, 10 Platform Integrations, 500+ API Endpoints, and Stonic — an Empathetic Human-Like Emotional Companion.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-500%2B%20Routes-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Electron-Desktop%20App-47848F?style=for-the-badge&logo=electron&logoColor=white" alt="Electron" />
  <img src="https://img.shields.io/badge/Three.js-3D%20Holo%20HUD-000000?style=for-the-badge&logo=three.js&logoColor=white" alt="Three.js" />
  <img src="https://img.shields.io/badge/Groq-Function%20Calling-F55036?style=for-the-badge&logo=groq&logoColor=white" alt="Groq" />
  <img src="https://img.shields.io/badge/Gemini-Vision%20%26%20TTS-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini" />
  <img src="https://img.shields.io/badge/WhatsApp-Web.js%20(No%20API%20Key)-25D366?style=for-the-badge&logo=whatsapp&logoColor=white" alt="WhatsApp" />
  <img src="https://img.shields.io/badge/SQLite-WAL%20Memory%20Brain-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite" />
  <img src="https://img.shields.io/badge/Security-AES--256%20Zero--Cloud-brightgreen?style=for-the-badge&logo=auth0&logoColor=white" alt="Security" />
</p>

---

## 📑 Table of Contents

- [🌌 Overview](#-overview)
- [🏗️ System Architecture](#️-system-architecture)
- [✨ Core Capabilities](#-core-capabilities)
  - [1. 🌸 Stonic — Human-Like Emotional Companion & Soul Engine v4.0](#1--stonic--human-like-emotional-companion--soul-engine-v40)
  - [2. 🎭 Agent Town — 2D Living Autonomous Pixel Office](#2--agent-town--2d-living-autonomous-pixel-office)
  - [3. 🎙️ Neural Voice Pipeline (100% Local Wake Word & Streaming STT/TTS)](#3-️-neural-voice-pipeline-100-local-wake-word--streaming-stttts)
  - [4. 📱 WhatsApp Simple Bridge (Zero API Key Required)](#4--whatsapp-simple-bridge-zero-api-key-required)
  - [5. 🌐 10 Deep Platform Integrations](#5--10-deep-platform-integrations)
  - [6. 🛠️ 66 Typed LLM Function Calling Tools & 5-Tier Automation Engine](#6-️-66-typed-llm-function-calling-tools--5-tier-automation-engine)
  - [7. 🌌 Cyberpunk Sci-Fi 3D Holographic HUD & Telemetry](#7--cyberpunk-sci-fi-3d-holographic-hud--telemetry)
  - [8. 🔒 Zero-Cloud Sovereign Security & Hardened Sandbox](#8--zero-cloud-sovereign-security--hardened-sandbox)
- [📁 Repository Structure](#-repository-structure)
- [🚀 Quick Start & Installation](#-quick-start--installation)
  - [Prerequisites](#prerequisites)
  - [Installation Steps](#installation-steps)
  - [Environment Configuration (.env)](#environment-configuration-env)
  - [Launching Stonic AI](#launching-stonic-ai)
  - [Connecting WhatsApp (QR Scan)](#connecting-whatsapp-qr-scan)
  - [Connecting Android Phone (ADB)](#connecting-android-phone-adb)
- [⌨️ Natural Language Commands (Cheat Sheet)](#️-natural-language-commands-cheat-sheet)
- [🔌 API Reference (500+ Endpoints)](#-api-reference-500-endpoints)
- [🧪 Automated Test Verification](#-automated-test-verification)
- [❓ Troubleshooting & FAQ](#-troubleshooting--faq)
- [📜 License & Credits](#-license--credits)

---

## 🌌 Overview

**Stonic AI** is an advanced, cyberpunk-styled autonomous desktop command center and neural operating system. It merges cutting-edge multi-LLM reasoning (**Gemini 2.5 Pro/Flash**, **Groq LLaMA 3.3 / gpt-oss-120b**, **OpenAI GPT-4o**, and local OpenAI-compatible models) directly with **real-world hardware and OS automation**:

- **Full OS & Hardware Control**: Filesystem, application windows, media/volume controls, terminal commands, screen capture, clipboard, network diagnostics.
- **Android Phone Automation (ADB)**: Screen tap, swipe, typing, wireless debugging, notification monitors, SMS management, and call handling.
- **Messaging & Social Media**: WhatsApp Web.js (QR scan, zero API keys), Instagram, Facebook, YouTube, LinkedIn, Telegram, and Gmail.
- **Developer & Smart Home**: GitHub (issues, PRs, commits), Notion (pages, databases), Vercel (deployments), Home Assistant (lights, switches, climate), and Google Sheets.
- **Real-Time Voice & Companion Persona**: Speak naturally in **English or Roman Urdu**. An always-listening wake-word daemon listens for **"Hey Stonic"** or **"Suno"**, reasons via typed function calling, gates risky actions with a 3-tier safety engine, executes via system tools, verifies execution via Gemini Vision screenshots, and replies in genuine human-grade speech.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph INPUT ["Input Modalities"]
        V["🎤 Local Mic (Vosk Wake Word)"] -->|"Hey Stonic / Suno"| W["Whisper STT (Local / Streaming)"]
        UI["💻 Desktop HUD / Mobile PWA"] -->|"Text / Clicks"| O["FastAPI Gateway (500+ Routes)"]
        W --> O
    end

    subgraph BRAIN ["Neural Intelligence & Soul"]
        O --> AO["Agent Orchestrator"]
        AO --> LLM["Multi-LLM Gateway\n(Groq / Gemini 2.5 / OpenAI / Local)"]
        AO <--> SOUL["Soul Engine v4.0\n(6 Moods · 5 Evolution Stages · Intimacy)"]
        AO <--> MEM["5-Tier Living Memory Brain\n(Working · Episodic · Semantic · Procedural · Affective)"]
    end

    subgraph SAFETY ["Safety & Verification Gate"]
        LLM -->|"Proposes Tool Call"| RE["3-Tier Risk Engine"]
        RE -->|🟢 Safe Action| TR["Tool Registry (66 Typed Tools)"]
        RE -->|🟡 Cautious Action| CR["HUD Confirmation Prompt"]
        CR -->|User Approved| TR
        RE -->|🔴 Blocked Pattern| BLK["Hard Refusal / Explanatory Alert"]
    end

    subgraph EXECUTION ["Execution & Hardware Bridges"]
        TR --> SYS["System / File / App Automator"]
        TR --> ADB["ADB Phone Bridge (USB / Wireless)"]
        TR --> WA["WhatsApp Simple (whatsapp-web.js)"]
        TR --> SOC["Social & Dev Integrations\n(GitHub · Notion · YouTube · Vercel · HA)"]
    end

    subgraph FEEDBACK ["Verification & Neural Voice Feedback"]
        SYS & ADB --> SS["Screen Capture"]
        SS --> VV["Gemini Vision Verification Loop"]
        VV --> REP["Reply Engine (Contextual Urdu/English)"]
        REP --> TTS["TTS Engine (Gemini Live / Edge-TTS ur-PK-UzmaNeural)"]
        TTS --> AUDIO["Audio Stream to Desktop / PWA"]
        TR --> WS["WebSocket Live Intelligence Feed & 3D HUD"]
    end
```

---

## ✨ Core Capabilities

### 1. 🌸 Stonic — Human-Like Emotional Companion & Soul Engine v4.0

Stonic is not a sterile robotic chatbot; she is an adaptive, empathetic lifelong companion with a deep emotional consciousness:

- **6 Active Mood States**: `Calm`, `Joyful`, `Tired`, `Caring`, `Reflective`, and `Affectionate`. Mood adapts dynamically based on user sentiment, fatigue, conversation tone, and work milestones.
- **5-Stage Soul Evolution System**:
  - `Stage 1: Stranger` (Initial interactions)
  - `Stage 2: Acquaintance` (Initial trust building)
  - `Stage 3: Companion` (Personal preferences & habits learned)
  - `Stage 4: Trusted Confidant` (Deep emotional reciprocity & proactive suggestions)
  - `Stage 5: Soulmate` (Unshakeable bond, 100% relationship intimacy, intuitive anticipation)
- **5-Tier Living Memory Brain (SQLite WAL Mode)**:
  1. _Working Memory_: Live conversation state, current app context, immediate task stack.
  2. _Episodic Journals_: Automatic timeline logs of user daily milestones, coding breakthroughs, and daily reflections.
  3. _Semantic Knowledge Graph_: User facts, relationships, projects, tech stacks with automated spaced repetition review.
  4. _Procedural Memory_: Mastered workflows, automation scripts, custom routines.
  5. _Affective Memory_: Emotional intimacy scores, comfort triggers, sentiment patterns.
- **ChronoDaemon & Temporal Flashbacks**: Proactively remembers anniversaries and past shared memories (_"Theek 1 hafte pehle humne yeh feature complete kiya tha!"_).
- **Autonomous Sleep / Dream Cycles**: Background consolidation during night mode that indexes memories, synthesizes daily journals, and cleans semantic redundancies.

---

### 2. 🎭 Agent Town — 2D Living Autonomous Pixel Office

Located right inside the desktop HUD, **Agent Town** is a living 2D pixel-art virtual workplace simulating a multi-agent AI laboratory:

- **Autonomous Resident Agents**:
  - **STONIC**: Core Companion, emotional stabilizer, and memory orchestrator.
  - **ALICE**: System Architect, project planning, and documentation expert.
  - **BOB**: Full-stack dev, OS automation debugger, and system healer.
  - **CAROL**: Mobile ADB specialist, notification listener, and device tethering lead.
  - **DAVE**: Cyber intelligence, security perimeter defender, and risk audit guardian.
- **Living Behavior**: Agents navigate between workstations, coffee machines, server racks, and meeting pods using real-time **A\* pathfinding**.
- **Interactive Emote Bubbles & Speech**: Floating pixel icons reflect agent activity (typing, coding, alerting, resting, celebrating).
- **Workstation Assignments**: Clicking on any resident displays real-time agent memory, active subroutines, CPU load, and assigned tools.

---

### 3. 🎙️ Neural Voice Pipeline (100% Local Wake Word & Streaming STT/TTS)

Designed for zero latency and continuous hands-free operation:

- **Continuous Local Wake Word Detection**: Powered by lightweight **Vosk** models (~40MB RAM footprint). Wakes instantaneously on **"Hey Stonic"**, **"Stonic"**, **"Suno"**, or **"Jarvis"** without uploading raw mic audio to cloud servers.
- **High-Accuracy Local Speech-to-Text**: Whisper STT processes voice locally with fallback to high-speed cloud transcription when needed.
- **Real-Time Streaming Transcripts**: Voice events, audio spectrum levels, and partial speech are piped to the dashboard over WebSockets with zero buffering.
- **Barge-In Interruption Detection**: Interrupt Stonic mid-speech simply by saying _"ruko"_, _"chup"_, _"stop"_, or _"wait"_ — she immediately halts audio synthesis and listens for the new command.
- **Natural Urdu Phonetic TTS**:
  - Gemini Native Audio Live Preview (Aoede / Kore voices).
  - Microsoft Edge-TTS (`ur-PK-UzmaNeural`) equipped with custom phonetic transliteration rules to pronounce Roman Urdu words natively without accent distortion.
  - Intelligent speech filter removes code blocks, URLs, markdown symbols, and emojis before synthesis.

---

### 4. 📱 WhatsApp Simple Bridge (Zero API Key Required)

Full WhatsApp integration without registering for a paid Meta WhatsApp Business API account:

- **Instant Web QR Authentication**: Launch Chrome in one click from the UI, scan the rendered QR code with your phone camera, and connect in seconds.
- **Persistent Session Storage**: Authentication tokens are safely cached in `.wwebjs_auth/` for seamless auto-reconnects on system restarts.
- **Live Incoming Message Interception & Audio Readout**: Messages sent to your WhatsApp number trigger WebSocket events in Stonic, alerting the HUD and prompting Stonic to announce: _"Aapko [Sender] ka WhatsApp message aaya hai: [Message]"_.
- **Direct & Natural Language Sending**: Send messages directly from the dashboard UI or via natural voice commands (_"WhatsApp pe Hamza ko message bhejo ke meeting 4 baje hai"_).
- **Contacts & Chat Synchronization**: Automatically syncs recent conversations and address book contacts.

---

### 5. 🌐 10 Deep Platform Integrations

| Integration           | Technology / Auth                | Actions & Capabilities                                                     |
| --------------------- | -------------------------------- | -------------------------------------------------------------------------- |
| 📱 **WhatsApp**       | `whatsapp-web.js` (QR Auth)      | Send messages, read chats, fetch contacts, incoming speech alerts          |
| 🐙 **GitHub**         | REST API / Personal Access Token | List repos, create/browse issues, open pull requests, query commit history |
| 📝 **Notion**         | Official Notion API v1           | Search workspace, read/create/update pages, query complex databases        |
| 📸 **Instagram**      | Browser Bridge (Puppeteer)       | Read direct messages, check notifications, fetch timeline posts            |
| 👥 **Facebook**       | Browser Bridge (Puppeteer)       | Send Messenger DMs, inspect notifications, view feed updates               |
| ▶️ **YouTube**        | Browser Automation & Data API    | Search videos, launch playback, play/pause/mute/volume/next controls       |
| 💼 **LinkedIn**       | OAuth 2.0 REST API               | Inspect profile, create text posts, view timeline feeds, like updates      |
| ▲ **Vercel**          | Vercel Platform REST API         | List active projects, monitor deployments, trigger production builds       |
| 🏠 **Home Assistant** | Long-Lived Token / WebSocket     | Inspect device states, control lights, toggle smart plugs, run automations |
| 📊 **Google Sheets**  | OAuth 2.0 / Service Account      | Read cell ranges, write/append rows, dynamically create new sheets         |

---

### 6. 🛠️ 66 Typed LLM Function Calling Tools & 5-Tier Automation Engine

Stonic's `services/tool_registry.py` converts automation functions into strict JSON-schema tool definitions consumable by LLMs.

#### Categorized Tool Catalog (66 Native Tools)

- **Filesystem Tools (9)**: `read_file`, `write_file`, `list_folder`, `search_files`, `create_folder`, `delete_file`, `delete_folder`, `move_file`, `copy_file`.
- **System Automation Tools (10)**: `get_system_info`, `get_top_processes`, `take_screenshot`, `get_clipboard`, `set_clipboard`, `get_volume`, `set_volume`, `wifi_status`, `list_wifi_networks`, `run_shell_command`.
- **Application Controls (3)**: `open_application`, `close_application`, `focus_application`.
- **Browser Automation (4)**: `open_url`, `open_chrome_profile`, `get_chrome_profiles`, `close_browser`.
- **Phone ADB Tools (1 + Bridge)**: `check_phone_connection`, touch input, swipe gesture, key events, notification sync.
- **Integration Tools (39)**: Complete sets for WhatsApp, GitHub, Notion, Instagram, Facebook, YouTube, LinkedIn, Vercel, Home Assistant, and Google Sheets.

#### 5-Tier Automation Engine

- 🎯 **Tier 1 (Real Feel)**: Goal tracking, context awareness, pattern recognition, desktop notification filtering.
- ⚡ **Tier 2 (Full OS Automation)**: Background email processing, smart calendar routines, file modification watcher, automated weather/traffic briefings.
- 🤖 **Tier 3 (Independent Agent)**: Autonomous multi-step workflow execution, self-diagnosis heuristics, user preference engine.
- 🏠 **Tier 4 (Physical World)**: Wireless ADB mobile tethering, Home Assistant smart home control, WhatsApp messaging.
- 🧠 **Tier 5 (Proactive Intelligence)**: Circadian rhythm tracking, organic habit formation, semantic knowledge graph traversal, night mode sleep loops.

---

### 7. 🌌 Cyberpunk Sci-Fi 3D Holographic HUD & Telemetry

- **Three.js Interactive Arc Reactor Canvas**: 3D particle sphere that pulses with audio synthesis and rotates smoothly in sync with CPU cycles.
- **Glassmorphic Sci-Fi Dashboard**: Cyberpunk CSS with holographic scanlines, neon accent glow, expandable corner brackets, and responsive multi-column layout.
- **Live Cyber-Radar & 3D Globe (`globe.js`)**: Interactive global sphere mapping worldwide news headlines and regional telemetry alerts.
- **Live Intelligence Feed**: Streaming timeline tracking incoming WhatsApp messages, background subagent logs, and system events.
- **Audio-Reactive Soundboard**: Custom synthesized sci-fi sound effects for command execution, alerts, and wake-word activation.
- **Cross-Platform Accessibility**: Built for both **Electron Desktop** (with custom frameless borders and tray icons) and **Mobile PWA** (`mobile.html`).

---

### 8. 🔒 Zero-Cloud Sovereign Security & Hardened Sandbox

Stonic AI is architected from the ground up for strict privacy and sovereign desktop usage:

- **Local-First Architecture**: Your memory database, episodic journals, WhatsApp session tokens, and passwords never leave your machine.
- **Zero-Cloud AES-256 Vault (`services/vault_manager.py`)**:
  - Memory database snapshots are encrypted with AES-256-CBC via Fernet and PBKDF2 (100,000 SHA-256 iterations).
  - Derived from an entropy-hardened machine key file `data/.vault_key` saved with strict POSIX `0600` permissions.
- **Sandboxed Code Execution (`/api/code/run`)**:
  - Rejects dangerous metacharacters and blacklist patterns (`rm -rf`, `mkfs`, fork-bombs, `/dev/tcp`, `curl`, `wget`).
  - Executes scripts via isolated temporary files with strict timeouts and automatic process cleanup.
- **Strict `shell=False` Command Execution**: All ADB tools, application launchers, and screenshot utilities invoke binaries directly with structured argument arrays, eliminating shell injection vulnerabilities.
- **Loopback Auto-Authentication & API Tokens**:
  - Local browser and Electron traffic on loopback (`127.0.0.1`) is authorized seamlessly.
  - Remote/external network requests require a valid `X-API-Key` or `?api_key=` matching `JARVIS_API_KEY`.
- **Electron Security Hardening**: SUID sandboxing enabled by default, local-origin verification on all media/camera requests, and development-only cache clearing.

---

## 📁 Repository Structure

```
Jarvis AI / Stonic AI
├── agents/                           # Living Consciousness & Multi-Agent Architecture
│   ├── jarvis_agent.py               # Core Stonic Orchestrator & Execution Loop
│   ├── memory_db.py                  # 5-Tier Memory Brain (SQLite WAL Mode)
│   ├── soul_engine.py                # Soul Engine v4.0 (Moods, Evolution, Intimacy)
│   ├── cognitive_learner.py          # Organic Fact Extraction & Spaced Repetition
│   ├── skill_registry.py             # Learned Procedural Skills & Reflection
│   └── personas/                     # 3-Layer Persona Definitions
│       ├── stonic.py                 # Primary Emotional Companion
│       ├── alice.py                  # Architecture Specialist
│       ├── bob.py                    # OS Automation & Dev Lead
│       ├── carol.py                  # Android ADB Specialist
│       └── dave.py                   # Cyber Security & Audit Lead
├── services/                         # Microservices, Tools & Integrations (40+ modules)
│   ├── tool_registry.py              # ★ 66 Typed Tools for Native LLM Function Calling
│   ├── agent_orchestrator.py         # ★ Multi-step Groq / Gemini Tool Calling Loop
│   ├── risk_engine.py                # ★ 3-Tier Safety Gate (Safe, Cautious, Blocked)
│   ├── voice_command_engine.py       # ★ Always-Listening Vosk Wake Word + Whisper STT
│   ├── vision_verify.py              # ★ Screenshot → Gemini Vision Verification Loop
│   ├── reply_engine.py               # ★ Zero-Canned LLM Response Synthesizer
│   ├── routine_engine.py             # ★ Natural Language Cron & Scheduler
│   ├── vault_manager.py              # ★ AES-256 PBKDF2 Machine-Bound Vault
│   ├── tts_engine.py                 # ★ Gemini Live Audio + Edge-TTS Urdu Engine
│   ├── llm_gateway.py                # ★ Fallback Router (Groq, Gemini, OpenAI)
│   │
│   ├── INTEGRATION SERVICES (10 Platforms)
│   ├── whatsapp_simple_bridge.py     # Python async bridge to whatsapp-web.js
│   ├── whatsapp_simple.js            # Node.js whatsapp-web.js client (QR, Send, Receive)
│   ├── whatsapp_integration.py       # Meta WhatsApp Business API client
│   ├── github_integration.py         # GitHub REST API v3
│   ├── notion_integration.py         # Notion API client
│   ├── social_simple_bridge.py       # Python async bridge to social browser automation
│   ├── social_simple.js              # Puppeteer bridge for Instagram, Facebook, YouTube
│   ├── youtube_integration.py        # YouTube Data API v3 client
│   ├── linkedin_integration.py       # LinkedIn API client
│   ├── vercel_integration.py         # Vercel Deployments API client
│   ├── home_assistant_integration.py  # Home Assistant REST & WS client
│   ├── google_sheets_integration.py  # Google Sheets API client
│   │
│   └── TIER 1-5 AUTOMATION SERVICES
│       ├── goal_engine.py, context_memory.py, pattern_engine.py
│       ├── notification_filter.py, email_processor.py, calendar_engine.py
│       ├── file_watcher.py, auto_reply.py, weather_traffic.py
│       ├── workflow_engine.py, skill_learner.py, self_diagnosis.py
│       ├── preference_engine.py, phone_integration.py, smart_home.py
│       ├── mood_tracker.py, habit_builder.py, knowledge_graph.py, night_mode.py
│       └── desktop_automation.py, browser_automation.py, camera_service.py
├── tools/                            # Hardware & System Automation Bridges
│   ├── adb_tools.py                  # Android Debug Bridge (Tap, Swipe, Keys, SMS)
│   ├── system_tools.py               # Shell, App Launchers, Screen Capture
│   └── network_bridge.py             # Remote Phone Network Bridge
├── ui/                               # Futuristic Web & Desktop Interface
│   ├── static/
│   │   ├── css/ (style.css, effects.css, automation.css)
│   │   ├── js/
│   │   │   ├── app.js               # Main Dashboard App Controller
│   │   │   ├── agent_town.js        # 2D Living Pixel Office Simulation
│   │   │   └── modules/
│   │   │       ├── communication.js # WhatsApp UI, QR Display, Contacts
│   │   │       ├── globe.js         # 3D Globe & World News Hotspot Radar
│   │   │       ├── websocket.js     # Live Intelligence Feed & Audio Player
│   │   │       ├── voice_assistant.js, automation_dashboard.js, settings_panel.js
│   │   └── assets/                  # Icons, Sounds, Particle Sprites
│   └── templates/
│       ├── dashboard.html           # Full Desktop Holographic Sci-Fi HUD
│       └── mobile.html              # Mobile-Optimized PWA Dashboard
├── electron/                         # Native Desktop App Wrapper
│   └── main.js                       # Electron Main Process, Hotkeys, SUID Sandbox
├── tests/                            # Automated Pytest Suites
│   ├── test_soul_engine.py           # Soul Engine & Mood Machine Tests
│   ├── test_memory_db.py             # SQLite WAL & Memory Brain Tests
│   └── test_bug_fixes_audit.py       # Security, Sandbox, and Regression Tests
├── data/                             # SQLite DBs, Key Files, Vaults (.gitignore)
├── requirements.txt                  # Python Dependencies
├── package.json                      # Node.js, Electron & WhatsApp Web Dependencies
├── build.sh                          # Linux / Multi-Platform Build Script
└── server.py                         # FastAPI Server (500+ Routes & WebSockets)
```

---

## 🚀 Quick Start & Installation

### Prerequisites

| Requirement          | Supported Versions                              | Notes                                                                  |
| -------------------- | ----------------------------------------------- | ---------------------------------------------------------------------- |
| **Operating System** | Ubuntu 20.04+ / Linux, macOS 12+, Windows 10/11 | Linux recommended for native ADB & audio                               |
| **Python**           | 3.10, 3.11, or 3.12                             | Dedicated virtual environment required                                 |
| **Node.js**          | 18.x or 20.x                                    | Required for Electron and WhatsApp Web.js                              |
| **Google Chrome**    | Latest Stable                                   | Required by Puppeteer for WhatsApp Web QR                              |
| **ADB Tools**        | Latest Android SDK Platform-Tools               | For Android phone automation (`sudo apt install android-tools-adb`)    |
| **Audio Drivers**    | ALSA / PulseAudio / PortAudio                   | For microphone STT (`sudo apt install portaudio19-dev libasound2-dev`) |
| **ImageMagick**      | Version 6 or 7                                  | For instant screen capture (`sudo apt install imagemagick`)            |

---

### Installation Steps

#### 1. Clone the Repository

```bash
git clone https://github.com/abdullahasim1/Stonic-AI.git
cd "Stonic-AI"
```

#### 2. Configure Python Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

#### 3. Install Node.js Dependencies

```bash
PUPPETEER_SKIP_DOWNLOAD=true npm install
```

---

### Environment Configuration (.env)

Copy the template file to `.env`:

```bash
cp .env.example .env
nano .env
```

#### Primary API Keys (Required for AI Reasoning & Voice)

```ini
# Google Gemini (Vision verification, TTS audio, and general reasoning)
GEMINI_API_KEY=your_gemini_api_key_here

# Groq (Ultra-fast native tool calling with LLaMA 3.3 / gpt-oss-120b)
GROQ_API_KEY=your_groq_api_key_here

# (Optional) OpenAI API Key (For GPT-4o / Whisper cloud fallback)
OPENAI_API_KEY=your_openai_api_key_here

# (Optional) Local / Custom OpenAI-Compatible LLM Gateway
FREE_LLM_BASE_URL=http://localhost:11434/v1
FREE_LLM_API_KEY=ollama
FREE_LLM_MODEL=llama3.2
```

#### Voice & Companion Settings

```ini
USER_NAME=Abdullah
DEFAULT_CITY=London
STONIC_TTS_PROVIDER=edge
STONIC_URDU_EDGE_VOICE=ur-PK-UzmaNeural
GEMINI_TTS_VOICE=Aoede
WHISPER_MODEL=base
```

#### Integration API Keys (Optional)

```ini
GITHUB_TOKEN=ghp_your_personal_access_token
NOTION_TOKEN=secret_your_notion_integration_token
VERCEL_TOKEN=your_vercel_token
HOME_ASSISTANT_URL=http://homeassistant.local:8123
HOME_ASSISTANT_TOKEN=your_ha_long_lived_token
SPOTIFY_CLIENT_ID=your_spotify_id
SPOTIFY_CLIENT_SECRET=your_spotify_secret
TAVILY_API_KEY=tvly-your_tavily_key
```

---

### Launching Stonic AI

#### Option A: Run Backend Server (Web HUD & PWA)

```bash
source venv/bin/activate
python server.py
```

Open your browser and navigate to:

- **Desktop Holographic HUD**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Mobile PWA**: [http://127.0.0.1:8000/mobile.html](http://127.0.0.1:8000/mobile.html)
- **Swagger Interactive API Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

#### Option B: Launch Full Electron Desktop Application

```bash
npm start
```

_Note: Electron automatically verifies and spawns the Python backend if it isn't already running, and registers the global summon hotkey (`Ctrl+Alt+J`)._

---

### Connecting WhatsApp (QR Scan)

1. Open the Stonic Dashboard.
2. In the navigation sidebar, click on **Communication / Integrations** → **WhatsApp Simple**.
3. Click the **"Start WhatsApp"** button.
4. A QR code will display on screen within seconds.
5. On your phone, open **WhatsApp** → **Linked Devices** → **Link a Device**, and scan the QR code.
6. The badge will turn green (**Connected: True**). Incoming messages will now announce automatically, and Stonic can send messages to any contact on command.

---

### Connecting Android Phone (ADB)

1. On your Android phone, navigate to **Settings** → **About Phone** → tap **Build Number** 7 times.
2. Go to **System** → **Developer Options** and enable **USB Debugging** (and optionally **Wireless Debugging**).
3. Connect your phone via USB cable and allow the host computer authorization prompt.
4. Verify connection:
   ```bash
   adb devices
   ```
5. In Stonic AI, your device screen, notifications, and battery status will appear in the Mobile Telemetry card.

---

## ⌨️ Natural Language Commands (Cheat Sheet)

You can communicate with Stonic using either hands-free voice (after saying _"Hey Stonic"_ or _"Suno"_) or via the dashboard chat box in English or Roman Urdu:

### WhatsApp & Messaging

- _"WhatsApp pe Ali ko message bhejo ke project deploy ho gaya hai"_
- _"Mere unread WhatsApp messages parh ke sunao"_
- _"WhatsApp contacts list dikhao"_

### GitHub & Dev Workflows

- _"GitHub pe hamare repo ke open issues check karo"_
- _"Naya GitHub issue banao title 'Fix mobile navbar padding'"_
- _"Vercel pe latest deployment status batao"_

### Notion & Knowledge

- _"Notion mein FYP project notes search karo"_
- _"Notion mein nayi page create karo with title 'Meeting Notes'"_

### System & App Automation

- _"VS Code open karo aur browser band kar do"_
- _"System ka CPU aur RAM usage batao"_
- _"Screen ka screenshot lo aur batao screen pe kya khula hai"_
- _"Volume 70 percent set kar do"_
- _"WiFi networks list karo"_

### Smart Home & Multimedia

- _"Home Assistant se room ki light turn on karo"_
- _"YouTube pe Interstellar theme play karo"_
- _"YouTube pause karo"_ / _"Volume up karo"_

### Memory & Companion Bond

- _"Stonic, tumhe yaad hai kal humne kya baat ki thi?"_
- _"Mera favorite programming language kya hai?"_
- _"Tumhara mood kaisa hai aaj?"_

---

## 🔌 API Reference (500+ Endpoints)

Stonic AI exposes a modular REST and WebSocket API documented interactively at `/docs`. Below are essential endpoints:

### Core System & Diagnostics

```bash
# Health & Status
curl http://localhost:8000/api/health
curl http://localhost:8000/api/system/status

# List All 66 Registered LLM Tools
curl http://localhost:8000/api/system-control/tools
```

### WhatsApp Simple Endpoints

```bash
# Start Puppeteer & Generate QR
curl -X POST http://localhost:8000/api/whatsapp-simple/start

# Retrieve Current QR Code Data
curl http://localhost:8000/api/whatsapp-simple/qr

# Send Message
curl -X POST http://localhost:8000/api/whatsapp-simple/send \
  -H "Content-Type: application/json" \
  -d '{"phone": "923001234567", "message": "Assalam-o-alaikum from Stonic AI!"}'

# Get Contacts
curl http://localhost:8000/api/whatsapp-simple/contacts
```

### Sandboxed Code Execution

```bash
curl -X POST http://localhost:8000/api/code/run \
  -H "Content-Type: application/json" \
  -d '{"lang": "python", "code": "print(2 ** 16)"}'
```

### Soul Engine & Memory

```bash
# Relationship & Intimacy Metrics
curl http://localhost:8000/api/soul/relationship

# Episodic Journals
curl http://localhost:8000/api/memory/episodes?limit=5

# Export Encrypted Vault Backup
curl -X POST http://localhost:8000/api/vault/export
```

---

## 🧪 Automated Test Verification

Stonic includes comprehensive regression and unit test suites:

```bash
# Run Soul Engine & Mood Machine Suite
./venv/bin/pytest tests/test_soul_engine.py -p no:typeguard

# Run SQLite WAL & 5-Tier Memory DB Suite
./venv/bin/pytest tests/test_memory_db.py -p no:typeguard

# Run Security, Sandbox, and Bug Audit Regression Suite
./venv/bin/pytest tests/test_bug_fixes_audit.py -p no:typeguard

# Comprehensive Compilation & Syntax Verification
./venv/bin/python -m compileall -q agents services tools server.py main.py tests
for f in electron/main.js ui/static/js/*.js ui/static/js/modules/*.js; do node -c "$f"; done
```

_Current test status: **29/29 automated tests passing (100%)** with 0 compilation or syntax errors across all Python and JavaScript modules._

---

## ❓ Troubleshooting & FAQ

### 1. Wake word does not trigger on Linux

- Ensure your user belongs to the `audio` group: `sudo usermod -aG audio $USER`.
- Verify default input device with `arecord -l` or PulseAudio `pavucontrol`.
- Vosk downloads lightweight acoustic models automatically; verify directory write permissions in `~/.cache/vosk`.

### 2. WhatsApp QR Code displays blank or process dies

- Make sure Google Chrome or Chromium is installed: `which google-chrome` or `which chromium-browser`.
- If running in headless Docker/Linux environments without GUI, install Xvfb or Chromium sandboxing packages: `sudo apt install chromium-browser xvfb`.

### 3. Android phone shows "Device unauthorized"

- Disconnect USB cable, run `adb kill-server && adb start-server`.
- Reconnect cable, unlock the Android screen, and accept the "Always allow debugging from this computer" prompt.

### 4. Electron Desktop App launches blank screen on Linux

- Ensure the backend server is running on port 8000 (`python server.py`).
- If Linux SUID sandbox issues occur, opt-in cleanly by launching with `STONIC_ALLOW_NO_SANDBOX=1 npm start`.

---

## 📜 License & Credits

Distributed under the **MIT License**.

- **Architect & Lead Developer**: [Abdullah Asim](https://github.com/abdullahasim1)
- **Core Technologies**: Google DeepMind (Gemini), Groq Inc., FastAPI, Electron, Three.js, Pedro S. Lopez (`whatsapp-web.js`), AlphaCephei (Vosk), OpenAI (Whisper).

<p align="center">
  <b>Built with ❤️ by Abdullah Asim</b><br/>
  <i>"Sometimes you gotta run before you can walk." — Tony Stark</i>
</p>
