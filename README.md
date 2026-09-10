# ⚡ STONIC AI — Autonomous Multi-Agent Command Center & Neural OS

<p align="center">
  <img src="ui/static/assets/icon.png" width="160" height="160" alt="Stonic AI Arc Reactor Logo" />
</p>

<p align="center">
  <b>Iron-Man Level Autonomous Command Center with Full Voice-Controlled System Access, Native LLM Function Calling, 3-Tier Safety Engine, Always-Listening Wake Word, Vision Verification Loop, 2D Living "Agent Town", and Stonic — a Human-Like Emotional AI Companion with a 5-Tier Living Memory Brain.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.104%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Electron-Desktop%20App-47848F?style=for-the-badge&logo=electron&logoColor=white" alt="Electron" />
  <img src="https://img.shields.io/badge/Linux-macOS-000?style=for-the-badge&logo=linux&logoColor=white" alt="Cross-Platform" />
  <img src="https://img.shields.io/badge/Android-ADB%20Bridge-3DDC84?style=for-the-badge&logo=android&logoColor=white" alt="Android" />
  <img src="https://img.shields.io/badge/Groq-Function%20Calling-F55036?style=for-the-badge&logo=groq&logoColor=white" alt="Groq" />
  <img src="https://img.shields.io/badge/Gemini-Vision%20Verify-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini" />
  <img src="https://img.shields.io/badge/Whisper-Local%20STT-10A37F?style=for-the-badge&logo=openai&logoColor=white" alt="Whisper" />
</p>

---

## 🌌 Overview

**Stonic AI** is a next-generation, cyberpunk-styled autonomous desktop command center. It bridges natural language reasoning (Gemini / Groq native function calling) directly with **full hardware & OS automation** — files, apps, browser, shell, phone (ADB), camera — all controllable by **voice or text**, guarded by a **3-tier safety engine**, and verified by a **screenshot-based vision loop** so Stonic *sees* that her actions actually worked.

Say **"Hey Stonic"** or **"Suno"** anywhere near the mic and she wakes up, listens, plans with function calling, asks before risky actions (*"Jaan, ye file delete karun?"*), executes, then shows you proof.

---

## ✨ Key Features

### 1. 🧠 Full System Control — Voice/Text → Function Calling → Verified Execution

The flagship stack. Every action Stonic takes flows through this pipeline:

```
Voice ("Hey Stonic") / Text
   → Wake word (Vosk, always-listening)
   → Whisper (local CPU transcription)
   → LLM native function calling (Groq gpt-oss-120b, Gemini fallback)
   → Risk gate (safe / confirm / blocked)
   → Tool execution (27 typed tools)
   → Screenshot → Gemini Vision verify ("did it work?")
   → Warm Roman Urdu reply + spoken TTS
```

| Component | File | What it does |
|-----------|------|--------------|
| **Tool Registry** | `services/tool_registry.py` | 27 typed tools with JSON schemas — files (9), system (10), apps (3), browser (4), phone (1+) |
| **Agent Orchestrator** | `services/agent_orchestrator.py` | Multi-step Groq `tool_use` loop (up to 5 chained tools per command), Gemini fallback |
| **Risk Tier Engine** | `services/risk_engine.py` | 🟢 safe auto-execute · 🟡 cautious needs confirmation · 🔴 blocked hard-refuse (`rm -rf`, `mkfs`, shutdown…) |
| **Voice Command Engine** | `services/voice_command_engine.py` | Always-listening wake word (Vosk) + Whisper command STT — 100% local, no audio leaves the machine |
| **Vision Verify Loop** | `services/vision_verify.py` | After visual actions: screenshot → Gemini 2.5 Flash verdict → Stonic honestly reports success/failure |
| **Reply Engine** | `services/reply_engine.py` | Pure LLM/learned replies — zero canned text anywhere |

#### Safety Model (Risk Tiers)

| Tier | Examples | Behavior |
|------|----------|----------|
| 🟢 **Safe** | read/list/screenshot/open app/wifi status | Auto-executes instantly |
| 🟡 **Cautious** | write/delete files, shell commands, WhatsApp send, kill process, volume | Stonic asks first — answer by voice (*"haan kar do"* / *"nahi"*) or click HAAN/NAHI buttons |
| 🔴 **Blocked** | `rm -rf /`, `mkfs`, `dd if=`, fork bombs, shutdown | Refused outright, LLM told to suggest a safer alternative |

**Example voice session:**
```
You:  "Hey Stonic"
Stonic: 🎤 (orb flashes — recording)
You:  "Downloads folder saaf kar do aur firefox kholo"
Stonic: "Jaan, ~/Downloads mein 47 files hain. Purani PDF aur images
         delete karun? Ye wapas nahi aayengi — confirm?"   ← risk gate
You:  "haan kar do"
Stonic: [deletes] [opens firefox] [screenshot → vision: "Firefox visible"]
       "Ho gaya jaan! 12 files delete ho gayin aur Firefox khul gaya. ✨"
```

---

### 2. 🌸 Stonic — Human-Like Emotional Companion

- **Empathetic Persona**: Warm, affectionate companion speaking natural Roman Urdu + English. Calls you *jaan*.
- **Soul Engine (v4.0)**: 6-state mood machine (Calm/Empathetic/Happy/Curious/Playful/Urgent), relationship depth meter, personality drift tracking, emotional memory binding.
- **5-Tier Living Memory Brain**:
  - **Tier 1** Working memory — live conversation state
  - **Tier 2** Episodic timeline — daily journals & milestones
  - **Tier 3** Semantic graph — bio-data, identity, contradiction resolution
  - **Tier 4** Procedural habits — night-owl coding, chai preferences
  - **Tier 5** Affective tracking — mood trajectory adapts her tone
  - **Memory Brain 4.0**: SM-2 spaced repetition, emotional context binding, smart decay, associative multi-hop recall, A–F health grading
- **Dream Consolidation**: Autonomous sleep cycles purge decay and organize memories.
- **ZERO Hardcoded Responses**: Every line Stonic speaks comes from the **live LLM** or the **adaptive engine** (learned from real conversations). No canned templates anywhere — when both are down you get an honest `[LLM unavailable]` marker instead of fake personality.
- **Training Pipeline** (runs on every reply): Hallucination Guard → Calm Core (panic scrubber) → Consistency Engine (contradiction fixer) → Episodic Memory recording.
- **Streaming TTS**: Reply text appears instantly; Gemini Live Audio (Kore voice) streams in seconds later. ElevenLabs / Edge-TTS fallbacks.

---

### 3. 🎤 Always-Listening Voice Pipeline

- **Wake Words**: *"Hey Stonic"*, *"Stonic"*, *"Suno"*, *"Jarvis"* (configurable via `WAKE_WORDS`)
- **Fully Local**: Vosk small model (~40 MB) for wake detection, Whisper `small` for command transcription — runs on CPU, zero audio cloud uploads
- **Hands-Free Loop**: wake → auto-record until silence → transcribe → execute → Stonic replies by voice
- **HUD Voice Orb**: bottom-right mic orb breathes while listening, pulses pink when it hears you, ripples while recording — click it to toggle on/off
- **Voice Waveform**: canvas visualizer animates cyan-pink bars while Stonic speaks or listens

---

### 4. 🎨 Level 3 Sci-Fi HUD (Next-Gen FX Layer)

- **Glassmorphism**: frosted-glass cards with backdrop blur, hover lift & light refraction
- **HUD Corner Brackets**: sci-fi frames that expand on hover
- **Action Replay Timeline**: every tool execution logged live with success dots + timestamps
- **Risk Confirmation Card**: pops up for cautious actions — voice or click HAAN/NAHI
- **Ripple Micro-Interactions**: every button click ripples
- **Staggered Panel Entrances**: fluid `cubic-bezier` panel animations, cockpit-mode flash
- **Full theme compatibility**: professional, cyberpunk, and light themes all supported

---

### 5. 🎭 Agent Town & Personas

2D living pixel office with autonomous agents, A* pathfinding, POIs (espresso bar, water cooler, tech lab…), emote bubbles, task sprints.

| Agent | Specialty | Focus |
|:-----:|:---------:|:------|
| **STONIC** | Companion & Memory | Loving companion, 5-tier brain, system control voice |
| **ALICE** | Strategy & Architecture | Orchestration, planning |
| **BOB** | Linux Dev & OS Healer | Shell automation, diagnostics |
| **CAROL** | Mobile ADB Specialist | Android bridge, phone control |
| **DAVE** | Cyber Threat Analyst | Global intel, security radar |

---

### 6. 🌐 API Integrations (10 Services)

| Service | Status | Features |
|---------|--------|----------|
| **Gmail** | OAuth | Read/send/reply emails |
| **Calendar** | OAuth | Events, reminders |
| **WhatsApp Business** | Optional | Template messages |
| **Spotify** | Premium | Playback control |
| **Weather** | ✅ | City forecasts |
| **News** | ✅ | Global headlines → globe hotspots |
| **Google Maps** | ✅ | Geocoding, routes |
| **Telegram** | ✅ | 24/7 mobile sync bridge |
| **Notion** | ✅ | Pages, databases |
| **GitHub** | ✅ | Repos, issues, automation |

---

### 7. ⚙️ Centralized Configuration (Single Source of Truth)

All 300+ settings live in `.env` and load through one typed config system:

```python
from services.config import config

config.api_keys.GEMINI_API_KEY      # keys
config.ai_models.GROQ_TOOL_MODEL     # models
config.timeouts.GROQ_API_TIMEOUT     # timeouts
config.limits.MAX_COMMAND_HISTORY   # limits
config.voice.VOICE_IDS              # voices
config.features.USE_REAL_AI         # feature flags
config.risk_tiers.BLOCKED_PATTERNS  # safety lists
config.wake_word.WHISPER_MODEL      # wake word
config.function_calling.MAX_EXECUTION_STEPS
# ...and 14 config categories total
```

Setup is just: `cp .env.example .env` — every variable documented with defaults.

---

### 8. 🖥️ Desktop App, Mobile PWA & Remote Phone

- **Electron Desktop App**: auto-spawns backend, global **Ctrl+Alt+J** summon, tray, dev tools, media/camera permissions pre-granted
- **Mobile PWA**: installable dashboard (`/mobile`) with voice input, camera, chat
- **Remote Phone Control**: WiFi / Tailscale VPN / USB — tap, swipe, type, screenshot, scrcpy mirror, notifications, WhatsApp automation
- **Camera System**: multi-device detection (index 0–4) with automatic browser-camera fallback (`getUserMedia`)
- **Super Features**: task manager, reminders, daily reports, image generation, doc summarizer, activity monitor, call log, SMS automation, tab manager, YouTube control, and more

---

## 🔌 System Control API

```bash
# Text command → orchestrator (function calling + risk gate)
curl -X POST http://localhost:8000/api/system-command \
  -H "Content-Type: application/json" \
  -d '{"command": "wifi ka status batao"}'

# List all 27 tools
curl http://localhost:8000/api/system-control/tools

# Full stack status
curl http://localhost:8000/api/system-control/status

# Always-listening voice engine
curl -X POST http://localhost:8000/api/voice-command/start   # say "Hey Stonic"
curl -X POST http://localhost:8000/api/voice-command/stop
curl http://localhost:8000/api/voice-command/status

# Download the Vosk wake model (~40MB, one time)
curl -X POST http://localhost:8000/api/voice-command/download-vosk

# Pending risk confirmation (when Stonic asked "karun?")
curl http://localhost:8000/api/system-command/confirmation
```

---

## 📁 Repository Structure

```
Stonic AI/
├── agents/                          # Agent Personas, Logic & Memory
│   ├── jarvis_agent.py              # Core Orchestrator + System Control wiring
│   ├── memory_db.py                 # 5-Tier Persistent Memory DB (v4.0)
│   ├── soul_engine.py               # Living Emotional Consciousness
│   ├── skill_registry.py            # User-Taught Skills & Chains
│   ├── episodic_memory.py           # Episode Recording & Recall
│   ├── cognitive_learner.py         # Organic Fact Learner
│   └── activity_logger.py           # Action Logging
├── data/                            # SQLite DBs, configs, backups (gitignored)
├── electron/                        # Desktop App (main.js, splash)
├── services/                        # Microservices
│   ├── config.py                    # ★ Centralized config (300+ env vars)
│   ├── tool_registry.py             # ★ 27 typed tools for LLM function calling
│   ├── agent_orchestrator.py        # ★ Groq tool_use multi-step loop
│   ├── risk_engine.py               # ★ 3-tier safety gate + voice confirm
│   ├── voice_command_engine.py      # ★ Wake word (Vosk) + Whisper STT
│   ├── vision_verify.py             # ★ Screenshot → Gemini verify loop
│   ├── reply_engine.py              # ★ Pure LLM reply generation
│   ├── llm_gateway.py               # Multi-Model Gateway (Gemini, Groq)
│   ├── tts_engine.py                # Gemini Live Audio TTS (+fallbacks)
│   ├── camera_service.py            # Multi-cam + browser fallback
│   ├── desktop_automation.py        # Files, apps, input, shell, system
│   ├── browser_automation.py        # Chrome profiles, tabs
│   ├── api_integrations.py          # 10 external APIs
│   ├── local_ai/                    # Adaptive engine, emotion NN, profiler
│   ├── chrono_daemon.py             # Proactive care & consolidation
│   ├── hallucination_guard.py       # Confidence scoring
│   ├── calm_core.py                 # Panic/robotic phrase scrubber
│   ├── consistency_engine.py        # Contradiction prevention
│   └── ...                          # vault, reminders, telegram, etc.
├── tools/                           # adb_tools, system_tools
├── ui/
│   ├── static/
│   │   ├── css/style.css            # Core HUD stylesheet
│   │   ├── css/effects.css          # ★ Level 3 FX (glass, orbs, timeline)
│   │   └── js/modules/              # 20 ES6 modules
│   │       ├── hud_fx.js            # ★ Waveform, wake orb, timeline, ripples
│   │       ├── voice_assistant.js   # Mic & duplex loop
│   │       ├── websocket.js         # WS pipeline (streams tool events)
│   │       └── ...
│   └── templates/                   # dashboard.html, mobile.html
├── tests/                           # 60+ automated tests
├── .env.example                     # ★ Full documented config template
├── requirements.txt
└── server.py                        # FastAPI + WebSocket server
```

---

## 🚀 Quick Start

### 1. Prerequisites

- **OS**: Linux (Ubuntu 20.04+ recommended), macOS 12+, Windows 10+
- **Python** 3.10+, **Node.js** 18+
- **ADB** (optional, phone control): `sudo apt install android-tools-adb`
- **Audio stack** (voice): `sudo apt install portaudio19-dev` then `pip install pyaudio`

### 2. Install

```bash
git clone https://github.com/abdullahasim1/Stonic-AI.git
cd "Stonic AI"

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

npm install                    # desktop app deps
```

### 3. Configure

```bash
cp .env.example .env
nano .env                      # add your API keys (see below)
```

**Minimum required keys:**

```env
GEMINI_API_KEY=...             # companion chat + vision verify + TTS
GROQ_API_KEY=...               # function calling (gpt-oss-120b)
# Optional but recommended:
ELEVENLABS_API_KEY=...         # premium voice (Gemini used otherwise)
JARVIS_API_KEY=...             # protect sensitive endpoints
```

### 4. Download Wake Model (one time)

```bash
curl -X POST http://localhost:8000/api/voice-command/download-vosk
# or: models/ folder auto-downloads on first voice start
```

### 5. Run

```bash
# Desktop app (recommended)
./run_desktop.sh               # or: npm start

# Or web only
source venv/bin/activate
python server.py               # → http://127.0.0.1:8000
```

Then click the **mic orb** (bottom-right) and say **"Hey Stonic"**.

---

## ⌨️ Example Commands

### Voice (after "Hey Stonic")
- *"wifi ka status batao"* — safe, instant
- *"firefox kholo aur GitHub pe jao"* — multi-step + vision verify
- *"Downloads folder ke purani files delete karo"* — asks confirmation first
- *"volume 50 percent kar do"* — cautious tier
- *"rm -rf slash kar do"* — **blocked**, offers safer path

### Text Chat
- *"Stonic, aaj mera din kaisa raha?"* — memory recall
- *"meri routine yaad hai?"* — habits tier
- *"Bob, top processes dikhao"* — agent addressing

### API
```bash
# System command via REST
curl -X POST localhost:8000/api/system-command \
  -d '{"command":"battery aur disk status batao"}' \
  -H "Content-Type: application/json"

# Phone connect
curl -X POST localhost:8000/api/phone/connect \
  -d '{"mode":"wifi","ip":"192.168.1.100"}' \
  -H "Content-Type: application/json"
```

---

## ⌨️ Shortcuts

| Shortcut | Action |
|----------|--------|
| **Ctrl + Alt + J** | Global summon/hide |
| **Ctrl + K** | Spotlight command palette |
| **F11** | Fullscreen |
| **F12** | DevTools |
| **Ctrl + Shift + R** | Hard reload |

---

## 🛡️ Privacy & Security

- **Local-First**: audio, memory DBs, tools, screenshots — all on your machine
- **Risk Gate**: dangerous actions hard-blocked regardless of LLM output; confirmation data is deterministically templated so no generation layer can soften it
- **API Key Auth**: `JARVIS_API_KEY` protects sensitive endpoints
- **AES-256 Vault**: encrypted memory backups
- **`.env` gitignored** — keys never committed (rotate any previously exposed keys!)

---

## 🧪 Tests

```bash
python -m pytest tests/ -v
```

---

## 📜 License

**MIT License** — see `LICENSE`.

---

<p align="center">
  <b>Built with ❤️ by Abdullah Asim</b><br/>
  <i>"Sometimes you gotta run before you can walk." — Tony Stark</i>
</p>
