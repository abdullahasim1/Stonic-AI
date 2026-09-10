# ⚡ STONIC AI — Autonomous Multi-Agent Command Center & Neural OS

<p align="center">
  <img src="ui/static/assets/icon.png" width="160" height="160" alt="Stonic AI Arc Reactor Logo" />
</p>

<p align="center">
  <b>Iron-Man Level Autonomous Command Center with Full Voice-Controlled System Access, Native LLM Function Calling, 3-Tier Safety Engine, Always-Listening Wake Word, Vision Verification Loop, 2D Living "Agent Town", 35 Automation Features across 5 Tiers, and Stonic — a Human-Like Emotional AI Companion with a 5-Tier Living Memory Brain.</b>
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

### 🆕 35 Automation Features (5 Tiers)

Stonic now automates your **entire digital life** across 5 tiers:

| Tier | Name | Features | Focus |
|------|------|----------|-------|
| 🎯 **Tier 1** | Real Feel | Goals, Context Memory, Patterns, Notifications | Agent ko REAL feel |
| ⚡ **Tier 2** | Full Automation | Email, Calendar, Files, Auto-Reply, Weather | Complete automation |
| 🤖 **Tier 3** | Independent Agent | Workflows, Skill Learning, Self-Diagnosis, Preferences | Agent becomes independent |
| 🏠 **Tier 4** | Physical World | Phone (ADB), Smart Home (MQTT) | Real world control |
| 🧠 **Tier 5** | Proactive Intelligence | Mood, Habits, Knowledge Graph, Night Mode | Next-level AI |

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
| **Agent Orchestrator** | `services/agent_orchestrator.py` | Multi-step Groq `tool_use` loop with **parallel execution** (asyncio.gather, 3x speedup) |
| **Risk Tier Engine** | `services/risk_engine.py` | 🟢 safe auto-execute · 🟡 cautious needs confirmation · 🔴 blocked hard-refuse |
| **Voice Command Engine** | `services/voice_command_engine.py` | Always-listening wake word (Vosk) + Whisper STT — 100% local |
| **Vision Verify Loop** | `services/vision_verify.py` | Screenshot → Gemini 2.5 Flash verdict → Stonic reports success/failure |
| **Reply Engine** | `services/reply_engine.py` | Pure LLM/learned replies — zero canned text anywhere |

---

### 2. 🎯 Tier 1: Real Feel — Goal Tracking + Context + Patterns

| Feature | Endpoint | What it does |
|---------|----------|--------------|
| **Goal Engine** | `GET/POST /api/goals` | NL goal tracking with auto-generated milestones, deadline alerts, daily focus scoring, progress reports |
| **Context Memory** | `GET /api/context/*` | Conversation carryover — search by topic, correction learning, topic timeline, preference extraction |
| **Pattern Engine** | `GET/POST /api/patterns/*` | Habit detection from behavior, mood trends, schedule suggestions, streak tracking |
| **Notification Filter** | `GET/POST /api/notifications*` | Smart categorization (urgent/normal/low/spam), daily digests, auto-actions |

---

### 3. ⚡ Tier 2: Full Automation — Email + Calendar + Files + Weather

| Feature | Endpoint | What it does |
|---------|----------|--------------|
| **Email Processor** | `GET/POST /api/email/*` | Gmail/IMAP auto-categorize (urgent/newsletter/spam), archive, LLM auto-reply |
| **Calendar Intelligence** | `GET/POST /api/calendar/*` | Today's events, next meeting, free slots, weekly summary, meeting notes generation |
| **File Watcher** | `GET/POST /api/files/*` | Folder monitoring, auto-organize rules (move/copy/recent files) |
| **Auto-Reply Engine** | `GET/POST /api/auto-reply/*` | Rule-based triggers + LLM reply generation for email/WhatsApp |
| **Weather + Traffic** | `GET /api/weather/*` | Live weather, forecasts, morning briefing, commute time |

---

### 4. 🤖 Tier 3: Independent Agent — Workflows + Self-Improvement

| Feature | Endpoint | What it does |
|---------|----------|--------------|
| **Workflow Engine** | `GET/POST /api/workflows/*` | Multi-step automation with dependencies, parallel execution, run history |
| **Skill Learning** | `GET/POST /api/skills/learned` | Self-improvement pipeline — learn, track proficiency, suggest new skills |
| **Self-Diagnosis** | `GET /api/health/*` | System health checks (CPU/RAM/Disk/Network), alerts, auto-fix |
| **Preference Learning** | `GET/POST /api/preferences/*` | User behavior analysis — response style, active hours, topic interests |

---

### 5. 🏠 Tier 4: Physical World — Phone + Smart Home

| Feature | Endpoint | What it does |
|---------|----------|--------------|
| **Phone Integration (ADB)** | `GET/POST /api/phone/*` | Calls, SMS, WhatsApp, contacts, battery, screenshots, notifications |
| **Smart Home (MQTT)** | `GET/POST /api/smarthome/*` | Device control (lights/AC/fan), scenes, energy usage, auto-mode |

---

### 6. 🧠 Tier 5: Proactive Intelligence — Mood + Habits + Knowledge

| Feature | Endpoint | What it does |
|---------|----------|--------------|
| **Mood Tracker** | `GET/POST /api/mood/*` | Voice tone + text sentiment analysis, mood trends, chart data, suggestions |
| **Habit Builder** | `GET/POST /api/habits/*` | Habit tracking with streaks, completion rates, weekly reports, LLM suggestions |
| **Knowledge Graph** | `GET/POST /api/knowledge/*` | Entity-relationship mapping from conversations, relationship visualization |
| **Night Mode** | `POST /api/night/*` | Auto DND, system cleanup, backup, next-day prep, daily summary |

---

### 7. 🌸 Stonic — Human-Like Emotional Companion

- **Empathetic Persona**: Warm, affectionate companion speaking natural Roman Urdu + English. Calls you *jaan*.
- **Soul Engine (v4.0)**: 6-state mood machine (Calm/Empathetic/Happy/Curious/Playful/Urgent), relationship depth meter, personality drift tracking, emotional memory binding.
- **3-Layer Persona Architecture**: Soul layer (core identity) + Relation layer (how she talks to you) + Moment layer (time/activity/energy-aware responses).
- **5-Tier Living Memory Brain**: Working memory → Episodic timeline → Semantic graph → Procedural habits → Affective tracking. SM-2 spaced repetition, emotional context binding, associative multi-hop recall.
- **Dream Consolidation**: Autonomous sleep cycles purge decay and organize memories. Skill reflection learns from recent command history.
- **ZERO Hardcoded Responses**: Every line Stonic speaks comes from the **live LLM** or the **adaptive engine**. No canned templates anywhere.
- **Streaming TTS**: Gemini Live Audio (Kore voice) streams responses. ElevenLabs / Edge-TTS fallbacks.

---

### 8. 🎤 Always-Listening Voice Pipeline

- **Wake Words**: *"Hey Stonic"*, *"Stonic"*, *"Suno"*, *"Jarvis"* (configurable)
- **Fully Local**: Vosk small model (~40 MB) for wake detection, Whisper `small` for command transcription
- **Streaming Transcripts**: Partial results appear in real-time via WebSocket
- **Barge-In Support**: Say "ruko" / "chup" / "stop" while Stonic speaks to interrupt
- **HUD Voice Orb**: bottom-right mic orb breathes while listening, pulses pink when recording

---

### 9. 🎨 Level 3 Sci-Fi HUD (Next-Gen FX Layer)

- **Glassmorphism**: frosted-glass cards with backdrop blur, hover lift & light refraction
- **HUD Corner Brackets**: sci-fi frames that expand on hover
- **Action Replay Timeline**: every tool execution logged live with success dots + timestamps
- **Risk Confirmation Card**: pops up for cautious actions — voice or click HAAN/NAHI
- **Ripple Micro-Interactions**: every button click ripples
- **Settings Suite**: 4-tab panel — Soul evolution, Memory browser, Skills manager, Risk levels

---

### 10. 🎭 Agent Town & Personas

2D living pixel office with autonomous agents, A* pathfinding, POIs, emote bubbles, task sprints.

| Agent | Specialty | Focus |
|:-----:|:---------:|:------|
| **STONIC** | Companion & Memory | Loving companion, 5-tier brain, system control voice |
| **ALICE** | Strategy & Architecture | Orchestration, planning |
| **BOB** | Linux Dev & OS Healer | Shell automation, diagnostics |
| **CAROL** | Mobile ADB Specialist | Android bridge, phone control |
| **DAVE** | Cyber Threat Analyst | Global intel, security radar |

---

### 11. 📅 Natural Language Routines

```
"Har subah mujhe email summary bhejo"
"Every 2 hours system health check karo"
"Har shaam mood check karo"
```

Schedule any automation with natural language. Routine engine parses time (Urdu + English), runs in background, defers when user is active.

---

### 12. 🖥️ Desktop App, Mobile PWA & Remote Phone

- **Electron Desktop App**: auto-spawns backend, global **Ctrl+Alt+J** summon, tray, dev tools, media/camera permissions pre-granted
- **Mobile PWA**: installable dashboard (`/mobile`) with voice input, camera, chat
- **Remote Phone Control**: WiFi / Tailscale VPN / USB — tap, swipe, type, screenshot, notifications
- **Camera System**: multi-device detection with automatic browser-camera fallback

---

## 🔌 API Reference (70+ Endpoints)

### Core System
```bash
# Health check
curl http://localhost:8000/api/health

# Full automation dashboard (all 35 features overview)
curl http://localhost:8000/api/automation/dashboard

# System command via function calling
curl -X POST localhost:8000/api/system-command \
  -d '{"command":"wifi ka status batao"}' -H "Content-Type: application/json"

# List all 27 tools
curl http://localhost:8000/api/system-control/tools
```

### Goals & Context
```bash
# Create a goal with auto-milestones
curl -X POST localhost:8000/api/goals \
  -d '{"title":"FYP Complete","deadline":"2026-12-31","milestones":["Proposal","Implementation"]}' \
  -H "Content-Type: application/json"

# Search conversation history
curl "http://localhost:8000/api/context/search?q=FYP"

# Get daily focus
curl http://localhost:8000/api/goals/focus/today
```

### Habits & Mood
```bash
# Create a habit
curl -X POST localhost:8000/api/habits \
  -d '{"name":"Exercise","frequency":"daily"}' -H "Content-Type: application/json"

# Record mood
curl -X POST localhost:8000/api/mood \
  -d '{"mood":"happy","intensity":8}' -H "Content-Type: application/json"

# Get mood trend
curl http://localhost:8000/api/mood/trend?days=7
```

### Workflows
```bash
# Create a workflow
curl -X POST localhost:8000/api/workflows \
  -d '{"name":"Deploy","steps":["build","test","push"]}' -H "Content-Type: application/json"

# Run workflow
curl -X POST localhost:8000/api/workflows/{id}/run
```

### Night Mode
```bash
# Activate night mode
curl -X POST localhost:8000/api/night/activate

# Run night routine (backup + cleanup + prep)
curl -X POST localhost:8000/api/night/routine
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
│   └── personas/                    # 3-Layer Persona Architecture
│       ├── stonic.py                # Soul + Relation + Moment layers
│       ├── alice.py, bob.py, carol.py, dave.py
│       └── __init__.py              # Persona registry with evolution
├── data/                            # SQLite DBs, configs, backups (gitignored)
├── electron/                        # Desktop App (main.js, splash)
├── services/                        # Microservices (35+ files)
│   ├── config.py                    # ★ Centralized config (300+ env vars)
│   ├── tool_registry.py             # ★ 27 typed tools for LLM function calling
│   ├── agent_orchestrator.py        # ★ Groq tool_use + parallel execution
│   ├── risk_engine.py               # ★ 3-tier safety + 3 risk levels
│   ├── voice_command_engine.py      # ★ Wake word + streaming + barge-in
│   ├── vision_verify.py             # ★ Screenshot → Gemini verify loop
│   ├── reply_engine.py              # ★ Pure LLM reply generation
│   ├── routine_engine.py            # ★ NL scheduling engine
│   │
│   │── TIER 1: Real Feel
│   ├── goal_engine.py               # Goal tracking + milestones + deadlines
│   ├── context_memory.py            # Conversation carryover + corrections
│   ├── pattern_engine.py            # Habit detection + mood trends
│   ├── notification_filter.py       # Smart categorization + digests
│   │
│   │── TIER 2: Full Automation
│   ├── email_processor.py           # Gmail/IMAP + auto-categorize
│   ├── calendar_engine.py           # Meetings + free slots + notes
│   ├── file_watcher.py              # Folder monitor + auto-organize
│   ├── auto_reply.py                # Rule-based + LLM auto-replies
│   ├── weather_traffic.py           # Live weather + commute + briefing
│   │
│   │── TIER 3: Independent Agent
│   ├── workflow_engine.py           # Multi-step automation with deps
│   ├── skill_learner.py             # Self-improvement pipeline
│   ├── self_diagnosis.py            # System health + auto-fix
│   ├── preference_engine.py         # User behavior analysis
│   │
│   │── TIER 4: Physical World
│   ├── phone_integration.py         # ADB calls/SMS/contacts/WhatsApp
│   ├── smart_home.py                # MQTT device control + scenes
│   │
│   │── TIER 5: Proactive Intelligence
│   ├── mood_tracker.py              # Voice + text sentiment tracking
│   ├── habit_builder.py             # Habit streaks + weekly reports
│   ├── knowledge_graph.py           # Entity-relationship mapping
│   ├── night_mode.py                # Auto DND + cleanup + prep
│   │
│   ├── llm_gateway.py               # Multi-Model Gateway
│   ├── tts_engine.py                # Gemini Live Audio TTS
│   ├── camera_service.py            # Multi-cam + browser fallback
│   ├── desktop_automation.py        # Files, apps, input, shell
│   ├── browser_automation.py        # Chrome profiles, tabs
│   ├── api_integrations.py          # 10 external APIs
│   ├── chrono_daemon.py             # Proactive care + skill reflection
│   ├── hallucination_guard.py       # Confidence scoring
│   ├── calm_core.py                 # Panic/robotic phrase scrubber
│   ├── consistency_engine.py        # Contradiction prevention
│   └── ...                          # vault, reminders, telegram, etc.
├── ui/
│   ├── static/
│   │   ├── css/
│   │   │   ├── style.css            # Core HUD stylesheet
│   │   │   ├── effects.css          # ★ Level 3 FX (glass, orbs, timeline)
│   │   │   └── automation.css       # ★ Automation dashboard (35 features)
│   │   └── js/modules/
│   │       ├── hud_fx.js            # ★ Waveform, wake orb, timeline, ripples
│   │       ├── automation_dashboard.js  # ★ 1865-line 5-tab dashboard
│   │       ├── voice_assistant.js   # Mic & duplex loop
│   │       ├── websocket.js         # WS pipeline (streams tool events)
│   │       ├── settings_panel.js    # 4-tab Settings Suite
│   │       └── ...
│   └── templates/                   # dashboard.html, mobile.html
├── tests/                           # 60+ automated tests
├── .env.example                     # ★ Full documented config template
├── requirements.txt
└── server.py                        # FastAPI + WebSocket server (70+ API endpoints)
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
- *"FYP ka goal banao December tak"* — creates goal with auto-milestones
- *"aaj mera mood kaisa hai?"* — mood analysis + suggestion
- *"exercise habit banao"* — streak tracking
- *"rm -rf slash kar do"* — **blocked**, offers safer path

### Text Chat
- *"Stonic, aaj mera din kaisa raha?"* — memory recall
- *"meri routine yaad hai?"* — habits tier
- *"Bob, top processes dikhao"* — agent addressing
- *"night mode on karo"* — system cleanup + DND + next-day prep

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
- **Risk Gate**: dangerous actions hard-blocked; confirmation data is deterministically templated
- **API Key Auth**: `JARVIS_API_KEY` protects sensitive endpoints
- **AES-256 Vault**: encrypted memory backups
- **`.env` gitignored** — keys never committed (rotate any previously exposed keys!)
- **3 Risk Levels**: Conservative (max safety), Balanced (default), Fearless (auto-execute everything except hard-blocked)

---

## 🧪 Tests

```bash
python -m pytest tests/ -v
```

---

## 📊 Stats

| Metric | Count |
|--------|-------|
| Service Files | 35+ |
| API Endpoints | 70+ |
| Typed Tools | 27 |
| Automation Features | 35 |
| Risk Tiers | 3 (safe/cautious/blocked) |
| Risk Levels | 3 (conservative/balanced/fearless) |
| Persona Layers | 3 (soul/relation/moment) |
| Soul Evolution Stages | 5 (acquaintance → soulmate) |
| Memory Tiers | 5 (working/episodic/semantic/procedural/affective) |
| Dashboard JS Lines | 1865 |
| Dashboard CSS Lines | 400+ |

---

## 📜 License

**MIT License** — see `LICENSE`.

---

<p align="center">
  <b>Built with ❤️ by Abdullah Asim</b><br/>
  <i>"Sometimes you gotta run before you can walk." — Tony Stark</i>
</p>
