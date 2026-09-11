# ⚡ STONIC AI — Autonomous Multi-Agent Command Center & Neural OS

<p align="center">
  <img src="ui/static/assets/icon.png" width="160" height="160" alt="Stonic AI Arc Reactor Logo" />
</p>

<p align="center">
  <b>Iron-Man Level Autonomous Command Center with Full Voice-Controlled System Access, Native LLM Function Calling, 3-Tier Safety Engine, Always-Listening Wake Word, Vision Verification Loop, 2D Living "Agent Town", 65 Tools, 10 Platform Integrations, and Stonic — a Human-Like Emotional AI Companion.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.104%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Node.js-WhatsApp%20Web-339933?style=for-the-badge&logo=node.js&logoColor=white" alt="Node.js" />
  <img src="https://img.shields.io/badge/Groq-Function%20Calling-F55036?style=for-the-badge&logo=groq&logoColor=white" alt="Groq" />
  <img src="https://img.shields.io/badge/Gemini-Vision%20Verify-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini" />
  <img src="https://img.shields.io/badge/WhatsApp-Web.js-25D366?style=for-the-badge&logo=whatsapp&logoColor=white" alt="WhatsApp" />
</p>

---

## 🌌 Overview

**Stonic AI** is a next-generation, cyberpunk-styled autonomous desktop command center. It bridges natural language reasoning (Gemini / Groq native function calling) directly with **full hardware & OS automation** — files, apps, browser, shell, phone (ADB), camera, **WhatsApp**, **GitHub**, **Notion**, **Instagram**, **Facebook**, **YouTube**, **LinkedIn**, **Vercel**, **Home Assistant**, **Google Sheets** — all controllable by **voice or text**, guarded by a **3-tier safety engine**, and verified by a **screenshot-based vision loop**.

Say **"Hey Stonic"** or **"Suno"** anywhere near the mic and she wakes up, listens, plans with function calling, asks before risky actions, executes, then shows you proof.

---

## 🆕 What's New

### WhatsApp Simple (No API Key Needed)
- **QR Code Scan** — Connect via WhatsApp Web, no Business API required
- **Send Messages** — Direct REST endpoint, instant delivery
- **Receive Messages** — Incoming messages forwarded to Stonic via WebSocket
- **Contacts & Chats** — Load from connected WhatsApp account
- **Agent Integration** — Voice/text commands to send WhatsApp messages

### 10 Platform Integrations
| Platform | Auth | Features |
|----------|------|----------|
| **WhatsApp** | QR Scan | Send, receive, contacts, chats |
| **GitHub** | Token | Repos, issues, PRs, commits, actions |
| **Notion** | Token | Pages, databases, blocks, search |
| **Instagram** | Access Token | Profile, media, stories, insights, comments, DMs |
| **Facebook** | Access Token | Pages, posts, insights, comments, messages |
| **YouTube** | API Key | Search, videos, channels, playlists, comments |
| **LinkedIn** | Access Token | Profile, posts, comments, likes, company pages |
| **Vercel** | Token | Projects, deployments, create deploy |
| **Home Assistant** | URL + Token | Entities, lights, switches, climate, automations |
| **Google Sheets** | OAuth | Read, write, append, create spreadsheets |

### 65 Tools (27 Original + 38 Integration)
All tools are typed with JSON schemas for native LLM function calling.

---

## ✨ Key Features

### 1. 🧠 Full System Control — Voice/Text → Function Calling → Verified Execution

```
Voice ("Hey Stonic") / Text
   → Wake word (Vosk, always-listening)
   → Whisper (local CPU transcription)
   → LLM native function calling (Groq gpt-oss-120b, Gemini fallback)
   → Risk gate (safe / confirm / blocked)
   → Tool execution (65 typed tools)
   → Screenshot → Gemini Vision verify
   → Warm Roman Urdu reply + spoken TTS
```

| Component | File | What it does |
|-----------|------|--------------|
| **Tool Registry** | `services/tool_registry.py` | 65 typed tools — files (9), system (10), apps (3), browser (4), phone (1), integrations (38) |
| **Agent Orchestrator** | `services/agent_orchestrator.py` | Multi-step Groq `tool_use` loop with parallel execution (asyncio.gather) |
| **Risk Tier Engine** | `services/risk_engine.py` | 🟢 safe auto-execute · 🟡 cautious needs confirmation · 🔴 blocked hard-refuse |
| **Voice Command Engine** | `services/voice_command_engine.py` | Always-listening wake word (Vosk) + Whisper STT — 100% local |
| **Vision Verify Loop** | `services/vision_verify.py` | Screenshot → Gemini 2.5 Flash verdict |
| **Reply Engine** | `services/reply_engine.py` | Pure LLM/learned replies — zero canned text |

---

### 2. 📱 WhatsApp Integration (Simple — No API Key)

```
Dashboard "Send" Button
   → REST /api/whatsapp-simple/send
   → WhatsApp Simple Bridge (Python async)
   → Node.js whatsapp-web.js subprocess
   → WhatsApp delivered ✅
```

| Feature | Endpoint | What it does |
|---------|----------|--------------|
| **Start Connection** | `POST /api/whatsapp-simple/start` | Launch Chrome + generate QR code |
| **Get QR Code** | `GET /api/whatsapp-simple/qr` | Get current QR for scanning |
| **Check Status** | `GET /api/whatsapp-simple/status` | Connected? QR available? |
| **Send Message** | `POST /api/whatsapp-simple/send` | Send to any phone number |
| **Get Contacts** | `GET /api/whatsapp-simple/contacts` | List WhatsApp contacts |
| **Get Chats** | `GET /api/whatsapp-simple/chats` | List recent chats |
| **Stop** | `POST /api/whatsapp-simple/stop` | Disconnect WhatsApp |

**Architecture:**
- `services/whatsapp_simple.js` — Node.js whatsapp-web.js client (QR auth, send, contacts, incoming messages)
- `services/whatsapp_simple_bridge.py` — Python async bridge (asyncio subprocess, result queue)
- Auth saved in `.wwebjs_auth/` — auto-connects next time without QR

---

### 3. 🔗 Integration Tools (38 Tools)

#### WhatsApp (4 tools)
| Tool | Description |
|------|-------------|
| `whatsapp_send_message` | Send text message to phone number |
| `whatsapp_get_contacts` | List all WhatsApp contacts |
| `whatsapp_get_chats` | List recent chat conversations |
| `whatsapp_read_messages` | Read messages from a specific chat |

#### GitHub (6 tools)
| Tool | Description |
|------|-------------|
| `github_list_repos` | List user repositories |
| `github_create_issue` | Create new issue |
| `github_list_issues` | List issues in a repository |
| `github_create_pr` | Create pull request |
| `github_list_prs` | List pull requests |
| `github_get_commits` | Get recent commits |

#### Notion (6 tools)
| Tool | Description |
|------|-------------|
| `notion_search` | Search across all pages |
| `notion_get_page` | Get page content |
| `notion_create_page` | Create new page |
| `notion_update_page` | Update existing page |
| `notion_query_database` | Query a database |
| `notion_create_database` | Create new database |

#### Instagram (6 tools)
| Tool | Description |
|------|-------------|
| `instagram_get_profile` | Get user profile info |
| `instagram_list_media` | List user media posts |
| `instagram_get_stories` | Get active stories |
| `instagram_get_insights` | Get post insights |
| `instagram_get_comments` | Get post comments |
| `instagram_send_dm` | Send direct message |

#### Facebook (5 tools)
| Tool | Description |
|------|-------------|
| `facebook_get_pages` | List managed pages |
| `facebook_create_post` | Create page post |
| `facebook_get_posts` | List page posts |
| `facebook_get_insights` | Get page insights |
| `facebook_reply_comment` | Reply to a comment |

#### YouTube (4 tools)
| Tool | Description |
|------|-------------|
| `youtube_search` | Search videos |
| `youtube_get_video` | Get video details |
| `youtube_list_channels` | List channels |
| `youtube_get_comments` | Get video comments |

#### LinkedIn (5 tools)
| Tool | Description |
|------|-------------|
| `linkedin_get_profile` | Get user profile |
| `linkedin_create_post` | Create text post |
| `linkedin_get_posts` | List recent posts |
| `linkedin_get_comments` | Get post comments |
| `linkedin_like_post` | Like a post |

#### Vercel (3 tools)
| Tool | Description |
|------|-------------|
| `vercel_list_projects` | List all projects |
| `vercel_get_deployments` | List deployments |
| `vercel_create_deploy` | Trigger new deployment |

#### Home Assistant (4 tools)
| Tool | Description |
|------|-------------|
| `ha_get_entities` | List all entities |
| `ha_control_light` | Turn on/off/dim lights |
| `ha_control_switch` | Turn on/off switches |
| `ha_run_automation` | Trigger automation |

#### Google Sheets (3 tools)
| Tool | Description |
|------|-------------|
| `sheets_read` | Read spreadsheet data |
| `sheets_write` | Write data to cells |
| `sheets_create` | Create new spreadsheet |

---

### 4. 🎯 Tier 1-5 Automation Features

| Tier | Name | Features |
|------|------|----------|
| 🎯 **Tier 1** | Real Feel | Goals, Context Memory, Patterns, Notifications |
| ⚡ **Tier 2** | Full Automation | Email, Calendar, Files, Auto-Reply, Weather |
| 🤖 **Tier 3** | Independent Agent | Workflows, Skill Learning, Self-Diagnosis, Preferences |
| 🏠 **Tier 4** | Physical World | Phone (ADB), Smart Home (MQTT), **WhatsApp** |
| 🧠 **Tier 5** | Proactive Intelligence | Mood, Habits, Knowledge Graph, Night Mode |

---

### 5. 🌸 Stonic — Human-Like Emotional Companion

- **Empathetic Persona**: Warm, affectionate companion speaking natural Roman Urdu + English
- **Soul Engine (v4.0)**: 6-state mood machine, relationship depth meter, personality drift
- **3-Layer Persona**: Soul layer + Relation layer + Moment layer
- **5-Tier Living Memory Brain**: Working → Episodic → Semantic → Procedural → Affective
- **Dream Consolidation**: Autonomous sleep cycles, skill reflection
- **ZERO Hardcoded Responses**: Every line from live LLM or adaptive engine
- **Streaming TTS**: Gemini Live Audio (Kore voice), ElevenLabs / Edge-TTS fallbacks

---

### 6. 🎤 Always-Listening Voice Pipeline

- **Wake Words**: "Hey Stonic", "Stonic", "Suno", "Jarvis" (configurable)
- **Fully Local**: Vosk (~40 MB) + Whisper `small`
- **Streaming Transcripts**: Real-time via WebSocket
- **Barge-In Support**: "ruko" / "chup" / "stop" to interrupt
- **HUD Voice Orb**: breathes while listening, pulses pink when recording

---

### 7. 🎨 Level 3 Sci-Fi HUD

- **Glassmorphism**: frosted-glass cards with backdrop blur
- **HUD Corner Brackets**: sci-fi frames that expand on hover
- **Action Replay Timeline**: every tool execution logged live
- **Risk Confirmation Card**: pops up for cautious actions
- **Settings Suite**: 4-tab panel — Soul, Memory, Skills, Risk levels

---

### 8. 🎭 Agent Town & Personas

2D living pixel office with autonomous agents, A* pathfinding, POIs, emote bubbles.

| Agent | Specialty |
|:-----:|:---------:|
| **STONIC** | Companion & Memory |
| **ALICE** | Strategy & Architecture |
| **BOB** | Linux Dev & OS Healer |
| **CAROL** | Mobile ADB Specialist |
| **DAVE** | Cyber Threat Analyst |

---

### 9. 📅 Natural Language Routines

```
"Har subah mujhe email summary bhejo"
"Every 2 hours system health check karo"
"WhatsApp pe Ali ko good morning bhej do"
```

---

### 10. 🖥️ Desktop App & Mobile PWA

- **Electron Desktop App**: auto-spawns backend, global Ctrl+Alt+J summon
- **Mobile PWA**: installable dashboard with voice input, camera, chat
- **Remote Phone Control**: WiFi / Tailscale VPN / USB

---

## 🔌 API Reference (140+ Endpoints)

### Core System
```bash
curl http://localhost:8000/api/health
curl http://localhost:8000/api/automation/dashboard
curl http://localhost:8000/api/system-control/tools
curl http://localhost:8000/api/system/status
```

### WhatsApp Simple
```bash
# Start connection
curl -X POST http://localhost:8000/api/whatsapp-simple/start

# Get QR code
curl http://localhost:8000/api/whatsapp-simple/qr

# Check status
curl http://localhost:8000/api/whatsapp-simple/status

# Send message
curl -X POST http://localhost:8000/api/whatsapp-simple/send \
  -H "Content-Type: application/json" \
  -d '{"phone":"923001234567","message":"Hello!"}'

# Get contacts
curl http://localhost:8000/api/whatsapp-simple/contacts

# Stop
curl -X POST http://localhost:8000/api/whatsapp-simple/stop
```

### Integrations
```bash
# GitHub
curl http://localhost:8000/api/github/repos
curl -X POST http://localhost:8000/api/github/issues \
  -d '{"repo":"owner/repo","title":"Bug","body":"Details"}'

# Notion
curl http://localhost:8000/api/notion/search?q=query

# Home Assistant
curl http://localhost:8000/api/homeassistant/entities

# Google Sheets
curl http://localhost:8000/api/sheets/read?spreadsheetId=xxx&range=A1:B2

# Vercel
curl http://localhost:8000/api/vercel/projects
curl -X POST http://localhost:8000/api/vercel/deploy -d '{"project":"xxx"}'
```

### Goals, Habits, Workflows
```bash
curl -X POST http://localhost:8000/api/goals \
  -d '{"title":"FYP Complete","deadline":"2026-12-31"}'
curl -X POST http://localhost:8000/api/habits \
  -d '{"name":"Exercise","frequency":"daily"}'
curl -X POST http://localhost:8000/api/workflows \
  -d '{"name":"Deploy","steps":["build","test","push"]}'
```

---

## 📁 Repository Structure

```
Stonic AI/
├── agents/                          # Agent Personas & Memory
│   ├── jarvis_agent.py              # Core Orchestrator
│   ├── memory_db.py                 # 5-Tier Persistent Memory DB
│   ├── soul_engine.py               # Living Emotional Consciousness
│   ├── skill_registry.py            # Skills & Reflection
│   ├── cognitive_learner.py         # Organic Fact Learner
│   └── personas/                    # 3-Layer Persona Architecture
│       ├── stonic.py, alice.py, bob.py, carol.py, dave.py
├── services/                        # Microservices (40+ files)
│   ├── config.py                    # Centralized config (300+ env vars)
│   ├── tool_registry.py             # ★ 65 typed tools for LLM function calling
│   ├── agent_orchestrator.py        # ★ Groq tool_use + parallel execution
│   ├── risk_engine.py               # ★ 3-tier safety engine
│   ├── voice_command_engine.py      # ★ Wake word + streaming + barge-in
│   ├── vision_verify.py             # ★ Screenshot → Gemini verify
│   ├── reply_engine.py              # ★ Pure LLM reply generation
│   ├── routine_engine.py            # ★ NL scheduling engine
│   │
│   │── INTEGRATIONS (10 services)
│   ├── whatsapp_simple_bridge.py    # ★ WhatsApp QR-based bridge (async)
│   ├── whatsapp_integration.py      # WhatsApp Business API
│   ├── github_integration.py        # GitHub API
│   ├── notion_integration.py        # Notion API
│   ├── instagram_integration.py     # Instagram Graph API
│   ├── facebook_integration.py      # Facebook Graph API
│   ├── youtube_integration.py       # YouTube Data API v3
│   ├── linkedin_integration.py      # LinkedIn API
│   ├── vercel_integration.py        # Vercel API
│   ├── home_assistant_integration.py # Home Assistant API
│   ├── google_sheets_integration.py # Google Sheets API
│   │
│   │── NODE.JS
│   ├── whatsapp_simple.js           # ★ whatsapp-web.js client (QR auth, send, receive)
│   │
│   │── TIER 1-5 SERVICES
│   ├── goal_engine.py, context_memory.py, pattern_engine.py
│   ├── notification_filter.py, email_processor.py, calendar_engine.py
│   ├── file_watcher.py, auto_reply.py, weather_traffic.py
│   ├── workflow_engine.py, skill_learner.py, self_diagnosis.py
│   ├── preference_engine.py, phone_integration.py, smart_home.py
│   ├── mood_tracker.py, habit_builder.py, knowledge_graph.py, night_mode.py
│   │
│   ├── llm_gateway.py, tts_engine.py, camera_service.py
│   ├── desktop_automation.py, browser_automation.py
│   ├── chrono_daemon.py, hallucination_guard.py, calm_core.py
│   └── consistency_engine.py
├── ui/
│   ├── static/
│   │   ├── css/ (style.css, effects.css, automation.css)
│   │   └── js/modules/
│   │       ├── communication.js     # ★ WhatsApp UI (QR, send, contacts)
│   │       ├── automation_dashboard.js
│   │       ├── voice_assistant.js, websocket.js, settings_panel.js
│   └── templates/ (dashboard.html, mobile.html)
├── data/                            # SQLite DBs, configs (gitignored)
├── electron/                        # Desktop App
├── node_modules/                    # WhatsApp Web.js dependencies
├── .wwebjs_auth/                    # WhatsApp auth session (gitignored)
├── .env.example                     # Full documented config template
├── requirements.txt
└── server.py                        # FastAPI server (140+ API endpoints)
```

---

## 🚀 Quick Start

### 1. Prerequisites

- **OS**: Linux (Ubuntu 20.04+), macOS 12+, Windows 10+
- **Python** 3.10+, **Node.js** 18+
- **Google Chrome** (for WhatsApp Web.js)

### 2. Install

```bash
git clone https://github.com/abdullahasim1/Stonic-AI.git
cd "Stonic AI"

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# WhatsApp Web.js
PUPPETEER_SKIP_DOWNLOAD=true npm install whatsapp-web.js qrcode-terminal
```

### 3. Configure

```bash
cp .env.example .env
nano .env
```

**Required keys:**
```env
GEMINI_API_KEY=...             # Vision verify + TTS
GROQ_API_KEY=...               # Function calling (gpt-oss-120b)
```

**Optional keys (for integrations):**
```env
GITHUB_TOKEN=...               # GitHub API
NOTION_TOKEN=...               # Notion API
YOUTUBE_API_KEY=...            # YouTube Data API
INSTAGRAM_ACCESS_TOKEN=...     # Instagram Graph API
FACEBOOK_ACCESS_TOKEN=...      # Facebook Graph API
LINKEDIN_ACCESS_TOKEN=...      # LinkedIn API
VERCEL_TOKEN=...               # Vercel deployments
HOME_ASSISTANT_URL=...         # Home Assistant
HOME_ASSISTANT_TOKEN=...       # Home Assistant
GOOGLE_SHEETS_CREDENTIALS=...  # Google Sheets OAuth
```

### 4. Run

```bash
# Web dashboard
source venv/bin/activate
python server.py               # → http://127.0.0.1:8000

# Or desktop app
npm start
```

### 5. Connect WhatsApp

1. Open dashboard → Integrations → WhatsApp
2. Click **Start WhatsApp**
3. Scan QR code from your phone
4. Done! Send/receive messages via Stonic

---

## ⌨️ Example Commands

### Voice (after "Hey Stonic")
- *"WhatsApp pe Ali ko good morning bhej do"*
- *"GitHub pe naya issue banao"*
- *"Notion mein notes likho"*
- *"Home Assistant se light on karo"*
- *"wifi ka status batao"*
- *"rm -rf slash kar do"* — **blocked**

### Text Chat
- *"Stonic, WhatsApp connect karo"*
- *"GitHub repos list karo"*
- *"Notion mein FYP notes dhundho"*
- *"night mode on karo"*

---

## 🛡️ Privacy & Security

- **Local-First**: all data on your machine
- **Risk Gate**: dangerous actions hard-blocked
- **API Key Auth**: `JARVIS_API_KEY` protects sensitive endpoints
- **AES-256 Vault**: encrypted memory backups
- **`.env` gitignored** — keys never committed
- **WhatsApp Auth**: `.wwebjs_auth/` gitignored

---

## 📊 Stats

| Metric | Count |
|--------|-------|
| Service Files | 40+ |
| API Endpoints | 140+ |
| Typed Tools | **65** |
| Platform Integrations | **10** |
| Automation Features | 35 (5 Tiers) |
| Risk Tiers | 3 (safe/cautious/blocked) |
| Persona Layers | 3 (soul/relation/moment) |
| Soul Evolution Stages | 5 |
| Memory Tiers | 5 |

---

## 📜 License

**MIT License** — see `LICENSE`.

---

<p align="center">
  <b>Built with ❤️ by Abdullah Asim</b><br/>
  <i>"Sometimes you gotta run before you can walk." — Tony Stark</i>
</p>
