# ⚡ JARVIS AI — Autonomous Desktop Command Center

**JARVIS AI** is a self-hosted, autonomous multi-agent command center for the desktop — a personal "Neural OS" that combines an LLM-powered agent, a streaming voice pipeline, phone + desktop control, messaging integrations, a persistent memory brain, and a 535-route API — all running on your own machine. **Stonic** is its emotional companion module: an empathetic, mood-aware persona (the "Soul Engine") layered over the agent core.

> Current stats: **209 files** · **~42.9k lines of Python** across **131 Python files** · **535 unique API routes** (`server.py`, ~5,150 lines) · **84 service modules** · **7 agent modules** · **18 test files** · FastAPI + uvicorn backend, Electron desktop app, WebSocket realtime channel.

---

## 📑 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Quickstart](#quickstart)
  - [Local](#local-run)
  - [Docker](#docker-run)
  - [Electron desktop app](#electron-desktop-app)
- [Configuration](#configuration)
- [Security model](#security-model)
- [API overview](#api-overview)
- [WebSocket](#websocket)
- [Tests](#tests)
- [Project structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

---

## Features

### 🧠 Autonomous agent core
- **LLM function calling** — multi-provider gateway (`services/llm_gateway.py`) across Google Gemini, Groq, OpenAI and any OpenAI-compatible local/free LLM; typed tool registry (`services/tool_registry.py`) the agent can call, with execution step limits and timeouts.
- **Risk-tier safety engine** (`services/risk_engine.py`) — commands are classified by danger; raising the tier (e.g. to `fearless`) requires the API key **even on localhost**.
- **Code pipeline** (`services/code_pipeline.py`) — LLM-generated code runs **Docker-sandboxed only**; if Docker is unavailable execution **fails closed**. PR creation against GitHub is gated by an allowlist.
- **Vision verify loop** (`services/vision_verify.py`) — agent actions can be verified against what is actually on screen before proceeding.
- **Hallucination guard** (`services/hallucination_guard.py`) — confidence thresholds and reply-length shaping keep answers grounded.

### 💭 Thinking mind (Phase 7)
- **Inner monologue** (`services/mindstream.py`) — in quiet moments the AI *thinks*: 1–3 short thoughts from memory, goals and senses, stored as inner-thought episodes. Thinking and acting are strictly separate; the decision engine may later choose to act on a thought.
- **Functional affect as control signals** — curiosity (novelty rate), urgency (upcoming calendar), boredom (inaction + low novelty) computed from real state and fed to decisions as measurements, not feelings.
- **Generative dreams** — nightly reflection now also fuses distant memories into novel ideas → `data/morning_ideas.json`, surfaced at morning review (`GET /api/ideas/morning`).
- **Self-model** (`services/self_model.py`) — honest inventory of capabilities plus recurring failure patterns; the AI knows what it can't do reliably before promising it.
- **Theory of mind** — per-person predicted needs (probabilistic, labeled as such) in `services/relationship_memory.py`; DND rules stay absolute.
- **Human-like conversation** — shared-history callbacks, mood-calibrated humor, interruption-friendly chunked speech (`TTSEngine.speak_chunked`).

### 🧬 Self-evolution (Phase 8)
- The AI writes its own code: detect (self-diagnosis code alerts / self-model capability gaps) → LLM drafts a patch or new module → **static gates on host** (py_compile + pyflakes + secret-pattern scan — analysis never executes code) → **Docker-sandbox selftest** (`--network none`; Docker unavailable = refuse, no PR) → opens a PR labeled `self-evolved`. **A human always merges** — self-written code is never auto-merged; the loop has no merge capability at all.
- Hard guardrails: `SELF_EVOLUTION_PROTECTED_PATHS` (server.py, decision_engine.py, risk_engine.py, self_evolution.py itself + anything `.env`/secret/credential/`.pem`/`.key`) — modification attempts are BLOCKED and audit-logged as security events; max 1 candidate per cycle, max 1 cycle per 24h (chrono daemon, low cadence); every step audit-logged to `data/self_evolution.jsonl`; `SELF_EVOLUTION_ENABLED` kill switch + `POST /api/evolution/pause|resume`; observe via `GET /api/evolution/status` and `GET /api/evolution/log`.

### 🎙️ Streaming voice pipeline
- **100% local wake word** — "hey stonic / stonic / suno / jarvis" via Vosk; offline STT (Vosk / Whisper).
- **TTS** — Edge-TTS, ElevenLabs, and Gemini native audio; Urdu + English voice presets (`STONIC_URDU_EDGE_VOICE=ur-PK-UzmaNeural` by default).
- **Voice biometrics** (`services/voice_biometrics.py`) — speaker identification; **voice cloning** (`services/voice_cloner.py`) for custom agent voices.

### 💬 Messaging & communication
- **WhatsApp** — Business API integration (`services/whatsapp_integration.py`) *and* a zero-API-key `whatsapp_simple` bridge (Node.js, QR pairing). Pairing QR is **localhost-only**; the inbound webhook verifies `X-Hub-Signature-256`.
- **Telegram** bot bridge, **email/Gmail** send + OAuth + auto-reply, desktop notifications.
- **Phone control via ADB** (`tools/adb_tools.py`) — touch/tap/swipe/type/key events, screen mirroring, screencap, WhatsApp automation from the phone.

### 🧠 Memory brain
- **Episodic + factual memory** — facts, habits, journal, activity log; a memory **vault** with export/restore.
- **Vector search + RAG** (`services/vector_search.py`, `services/rag_pipeline.py`) over local embeddings; knowledge graph; context compression and conversation summarization.
- **Learning systems** — reward learner, skill learner, pattern engine, user profiler, preference engine; a background **Chrono daemon** (`services/chrono_daemon.py`) runs consolidation, spaced repetition, backups and health checks.

### 🌐 12+ platform integrations
GitHub, Notion, Vercel, LinkedIn, Google Sheets, Google Calendar, Google Maps, Spotify, Home Assistant / smart home, OpenWeather, NewsAPI, Tavily web search — built on a shared `services/base_integration.py` (`is_configured` / `get_status` / `to_dict`).

### 🖥️ Control surfaces
- **Desktop automation** — file operations (jailed to a workspace dir, see [Security](#security-model)), shell commands, app launching, screen capture, camera.
- **Browser automation** (Puppeteer), workflow engine, plugin loader (`plugins/`), background **auto-agent** with proactive advisory and reminders.

### 🖥️ Interfaces
- **Electron desktop app** (`electron/`) — hardened (`nodeIntegration:false`, `contextIsolation:true`), ships to Linux/Windows/macOS via electron-builder; also buildable from CI.
- **Dashboard / mobile / phone web UIs** — served from `ui/` (templates + static assets).
- **REST API** — 535 unique routes; **WebSocket** realtime channel (`/ws`).

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│  Electron app / Dashboard / Mobile UI / API clients      │
└──────────────┬──────────────────────────┬────────────────┘
               │ HTTP + X-API-Key          │ WebSocket (/ws, ?token=)
               ▼                           ▼
┌──────────────────────────────────────────────────────────┐
│  server.py — FastAPI (~5,150 lines, 535 routes)           │
│  • default-deny auth middleware (localhost bypass)       │
│  • per-IP rate limiting (30 req/min, TTL eviction)       │
│  • global exception handler (no trace leaks)             │
└──────────────┬──────────────────────────┬────────────────┘
               ▼                           ▼
┌──────────────────────────┐   ┌──────────────────────────┐
│  agents/                 │   │  services/ (84 modules)  │
│  • jarvis_agent          │   │  • llm_gateway           │
│  • soul_engine (Stonic)  │   │  • tool_registry         │
│  • episodic_memory       │   │  • memory / vector / rag │
│  • skill_registry        │   │  • voice / TTS / STT     │
│  • personas              │   │  • whatsapp / telegram   │
│  • memory_db (SQLite)    │   │  • desktop / phone (ADB) │
│                          │   │  • chrono_daemon         │
└──────────────────────────┘   └──────────────────────────┘
               │                           │
               ▼                           ▼
┌──────────────────────────────────────────────────────────┐
│  Node bridges: whatsapp_simple.js, social_simple.js       │
│  SQLite memory DBs · data/ (runtime, gitignored)         │
└──────────────────────────────────────────────────────────┘
```

- **Entry points:** `main.py` (voice/CLI agent loop), `server.py` (API), `electron/main.js` (desktop shell).
- **Config:** single `.env` loader via `python-dotenv` (values already in the real environment are never overridden).

---

## Quickstart

### Prerequisites
- Python **3.10–3.12**, Node.js **22** (for the WhatsApp/social bridges and Electron), Docker (for the code pipeline sandbox + optional container run), `adb` (for phone control).

### Local run

```bash
git clone https://github.com/abdullahasim1/Stonic-AI.git
cd Stonic-AI

# 1. Configure
cp .env.example .env

# 2. Set the API key (required for any network use; see Security)
python -c "import secrets; print(secrets.token_urlsafe(32))"
# paste the output as JARVIS_API_KEY in .env

# 3. Add at least one LLM key (e.g. GEMINI_API_KEY)

# 4. Install
pip install -r requirements.txt
npm install   # WhatsApp/social bridges + Electron (PUPPETEER_SKIP_DOWNLOAD=true to skip Chromium)

# 5. Run the voice/CLI agent
python main.py

# 6. Or run the API server (separate terminal)
uvicorn server:app --host 127.0.0.1 --port 8000
```

Open the dashboard at `http://127.0.0.1:8000/dashboard`.

### Docker run

```bash
cp .env.example .env   # set JARVIS_API_KEY — compose FAILS FAST if it is missing
docker compose up --build
```

- Ports: `8000:8000`; mounts `./data`, `./logs`, `./.env`; healthcheck hits `/api/health`.
- `SERVER_HOST=0.0.0.0` inside the container — the API key is mandatory, every endpoint is behind auth.

### Electron desktop app

```bash
npm install
npm start          # dev
npm run dist:linux # or dist:win / dist:mac / dist:all
```

CI also builds the Linux AppImage on pushes to `main` and uploads it as a build artifact.

---

## Configuration

All configuration lives in `.env` (see `.env.example` — the canonical template). Key variables:

| Variable | Default | Description |
|---|---|---|
| `JARVIS_API_KEY` | *(none — required)* | Master API key. **Required for any network deployment**; send in the `X-API-Key` header. Localhost requests are trusted without it (local Electron/desktop app). Generate: `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `SERVER_HOST` | `127.0.0.1` | Bind address (`0.0.0.0` in docker-compose) |
| `SERVER_PORT` | `8000` | API port |
| `JARVIS_WORKSPACE` | `~/jarvis-workspace` | Jail root for all file read/write/create/delete/move/copy operations |
| `CODE_PIPELINE_ALLOWED_REPOS` | *(empty = disabled)* | Comma-separated `owner/repo` list the code pipeline may open PRs against |
| `WHATSAPP_APP_SECRET` | *(none)* | Meta app secret for `X-Hub-Signature-256` webhook verification. **Webhook requests are rejected when unset (fail closed).** |
| `PASSWORD_VAULT_KEY` | *(auto-generated)* | Fernet key for the password vault. If unset, one is generated and stored at `data/.vault_passwords.key` (mode `600`, gitignored) |
| `GEMINI_API_KEY` | | Google Gemini (primary LLM) |
| `GROQ_API_KEY` | | Groq (fast inference + tool calling) |
| `OPENAI_API_KEY` | | OpenAI (GPT, Whisper, TTS) |
| `FREE_LLM_BASE_URL` / `FREE_LLM_API_KEY` / `FREE_LLM_MODEL` | | Any OpenAI-compatible local/free LLM |
| `ELEVENLABS_API_KEY` / `ELEVENLABS_VOICE_ID` | | ElevenLabs TTS |
| `TAVILY_API_KEY` | | Web search |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | | Telegram bridge |
| `WHATSAPP_PHONE_NUMBER_ID` / `WHATSAPP_ACCESS_TOKEN` / `WHATSAPP_VERIFY_TOKEN` | | WhatsApp Business API |
| `GITHUB_TOKEN` / `GITHUB_USERNAME` | | GitHub integration + code-pipeline PR creation |
| `NOTION_TOKEN`, `VERCEL_TOKEN`, `SPOTIFY_CLIENT_ID/SECRET`, `GOOGLE_MAPS_API_KEY`, `OPENWEATHER_API_KEY`, `NEWS_API_KEY` | | Optional integrations |
| `DEFAULT_CITY` / `DEFAULT_LATITUDE` / `DEFAULT_LONGITUDE` / `DEFAULT_TIMEZONE` | `Lahore` / `31.5204` / `74.3587` / `Asia/Karachi` | Location defaults |
| `OWNER_NAME` / `USER_NAME` | `Abdullah` / `Abdullah` | Identity |
| `WAKE_WORDS` | `hey stonic,stonic,suno,jarvis` | Wake-word phrases |
| `AUTO_REPLY_EMAIL` / `AUTO_REPLY_WHATSAPP` | `false` | Autonomous reply toggles — enable deliberately |
| Timeouts & limits | *(see `.env.example`)* | Shell/ADB/code-exec timeouts, history limits, rate-limiter settings, etc. |

> ⚠️ **Gemini key rotation:** a key committed before 2026-10-01 exists in git history. If that key is still in use, **rotate it in Google Cloud Console** — no code change can fix a leaked key.

---

## Security model

Hardened in the 2026-10-18 security pass. The posture is **default-deny**:

- **Auth:** every endpoint requires a valid key in the **`X-API-Key`** header (constant-time `hmac.compare_digest` comparison), except an explicit **public allowlist**: `/`, `/dashboard`, `/mobile`, `/phone`, `/api/health`, `/api/status`, `/api/version`, `/favicon.ico`, static assets, `/ws`, and the HMAC-signed inbound webhooks (Meta/Slack call these; they authenticate via signature, not the API key).
- **Localhost bypass:** requests from localhost are trusted without a key — this is how the local Electron/desktop app talks to the API (same key-or-localhost pattern the WebSocket already used).
- **Query-param keys removed:** `?api_key=` is no longer accepted (it leaks into logs/proxies). The WebSocket keeps `?token=` because browsers can't set WS headers — remote WS connections still require the key.
- **Risk tiers:** `POST /api/risk-level` requires the API key **even on localhost** — flipping to `fearless` is never casual.
- **File operations jailed:** all path resolution is contained under `JARVIS_WORKSPACE` (default `~/jarvis-workspace`) via resolve + containment checks.
- **Code execution:** LLM-generated code runs in **Docker only**; no Docker → **fail closed**. PR creation is allowlisted (`CODE_PIPELINE_ALLOWED_REPOS`).
- **WhatsApp:** pairing QR endpoint is **localhost-only** (403 otherwise); send endpoints behind auth; inbound webhook verifies `X-Hub-Signature-256` (fail closed without `WHATSAPP_APP_SECRET`).
- **Password vault:** `secrets`-generated passwords (length clamped 1–128), Fernet-encrypted storage.
- **Rate limiting:** per-IP buckets (30 req/min), idle buckets evicted.
- **Secrets hygiene:** no hardcoded keys in current code; SQLite DBs and runtime data are gitignored; committed personal runtime files were removed in favor of `.example` templates.
- **Transport:** run behind TLS (reverse proxy) if the API is exposed beyond localhost; the API key is a bearer secret.

---

## API overview

Base URL `http://127.0.0.1:8000` (header `X-API-Key: <key>` for non-localhost / non-allowlisted calls). 535 unique routes; the categories below are a map, not an exhaustive list — see [`API_DOCS.md`](API_DOCS.md) for more endpoints.

| Area | Example endpoints |
|---|---|
| Health & status | `GET /api/health`, `GET /api/status`, `GET /api/system/info` |
| Command & chat | `POST /api/command`, `POST /api/chat/stream` (SSE) |
| Voice | `POST /api/voice/tts`, voice command engine, wake-word config |
| Memory | `POST /api/memory/overview`, `GET/POST /api/memory/facts`, `POST /api/memory/habit`, `POST /api/memory/journal`, vault `GET /api/memory/vault/list`, `POST /api/memory/vault/export|restore` |
| Mood & soul | `GET/POST /api/mood`, `GET /api/mood/trend`, patterns endpoints |
| Messaging | `POST /api/email/send`, `POST /api/gmail/send`, `/api/whatsapp-simple/send`, `/api/whatsapp-full/*`, `/api/telegram/send` |
| Phone (ADB) | `/api/phone/touch|tap|swipe|type|key`, `/api/phone/frame`, `/api/phone/mirror/*` |
| Desktop | `/api/screen/capture`, `/api/camera/*`, file read/write/create/move/copy (jailed) |
| Autonomy | `POST /api/autonomy/execute`, `POST /api/risk-level`, `POST /api/system-command`, code pipeline `/api/code/pipeline` |
| Passwords | `POST /api/passwords/save`, `GET /api/passwords/get` |
| Briefings | `GET /api/briefing`, `/api/weather/briefing`, `/api/youtube/search` |

Example:

```bash
curl -H "X-API-Key: $JARVIS_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"command": "open firefox"}' \
     http://127.0.0.1:8000/api/command
```

## WebSocket

Realtime channel at **`/ws`** — on the public allowlist, but remote connections must still present the key via `?token=<key>` (browsers can't set WS headers). Localhost connects without it.

---

## Tests

- **18 test files** in `tests/` (`pytest.ini` at root), covering agent messaging/orchestration, LLM gateway, memory DB + compressor, learning engine, phone services, plugin loader, workflow engine, soul engine/moods, self-diagnosis, error handler, import smoke (`test_imports.py`), and more.
- CI (`.github/workflows/ci.yml`, Python 3.10–3.12): installs deps, runs `ruff check`, `compileall` over `agents services tools server.py main.py`, then `pytest tests/ -v --tb=short`. (Note: the `|| true` on the pytest step is a known TODO — it should fail CI on test failures.)
- Static hygiene: repo is **pyflakes-clean** (no unused imports/variables), compile-checked.

```bash
python -m pytest tests/ -v --tb=short
```

---

## Project structure

```
Stonic-AI/
├── main.py                  # Voice/CLI agent loop (python-dotenv config, Gemini client)
├── server.py                # FastAPI API (~5,150 lines, 535 unique routes, /ws)
├── agents/                  # Agent core: jarvis_agent, soul_engine (Stonic),
│                            # episodic_memory, memory_db, skill_registry,
│                            # cognitive_learner, activity_logger, personas/
├── services/                # 84 modules: llm_gateway, tool_registry, voice (tts/stt),
│                            # whatsapp/telegram bridges, desktop_automation, vector_search,
│                            # rag_pipeline, chrono_daemon, risk_engine, code_pipeline,
│                            # vault_manager, password manager, base_integration, ...
│   └── local_ai/            # Local-model support
├── tools/                   # system_tools.py (shell/apps), adb_tools.py (phone)
├── ui/                      # Dashboard/mobile/phone web UI (templates/ + static/)
├── electron/                # Desktop app shell (main.js, splash.html)
├── plugins/                 # Plugin loader extensions
├── scripts/                 # Utility scripts
├── tests/                   # 18 pytest files
├── data/                    # Runtime DBs & state (gitignored; *.example templates)
├── docs/                    # Design notes (memory brain enhancements, master plan)
├── Dockerfile               # Slimmed image (keeps adb for phone features)
├── docker-compose.yml       # API service; JARVIS_API_KEY mandatory (fail-fast)
├── requirements.txt         # Pinned deps (FastAPI, uvicorn, websockets, transformers…)
├── package.json             # Node bridges + Electron (electron-builder)
├── API_DOCS.md              # Extended endpoint reference
├── action.md                # Agent action notes
├── Makefile / build.sh / build.bat / build-mac.sh
└── .github/workflows/ci.yml # Lint + compile + test + Electron build
```

---

## Contributing

1. Fork / branch from `main`.
2. Keep secrets out of code and git — use `.env` (see `.env.example`).
3. New integrations should extend `services/base_integration.py`.
4. Keep the repo pyflakes-clean and `compileall`-passing; add tests under `tests/` for new behavior.
5. Security-sensitive changes (auth, exec, file I/O, messaging sends) need extra review — the default-deny model must stay intact.
6. Open a PR against `main`; CI must pass.

## Auto-update

The app keeps itself on the latest `main` — you never need to `git pull` by hand.

- On every app start, Electron runs `scripts/auto_update.py` **before** the
  backend boots: `git fetch` → if behind, `git stash push` (your uncommitted
  work) → `git pull --ff-only origin main` → `git stash pop`.
- **Safety first:** fast-forward only, never merges/rebases/forces. Offline,
  diverged history, or a stash conflict → it aborts, restores your working
  tree exactly, and logs to `logs/auto_update.log` (git-ignored). Your local
  changes are never lost.
- Manual run: `python3 scripts/auto_update.py` (or `bash scripts/update.sh`);
  `python3 scripts/auto_update.py --check` prints `{behind, local, remote}`.
- Disable: `STONIC_AUTO_UPDATE=0`.

## Packaged app auto-update (VS Code style)

The packaged desktop app updates itself from **GitHub Releases** — no git
checkout needed on the machine running it.

**How a release flows:**

1. Bump `version` in `package.json`.
2. Make sure the release workflow file is in place at
   `.github/workflows/release.yml` (it builds on version tags).
3. Push a tag matching the version: `git tag vX.Y.Z && git push origin vX.Y.Z`.
4. GitHub Actions builds the Linux **AppImage** and creates a GitHub Release
   with the update metadata (`latest-linux.yml`).
5. Install that AppImage **once**. From then on, every launch checks the
   latest release in the background, downloads a newer version automatically,
   and prompts **Restart now / Later** when the download is ready (choosing
   Later installs on the next quit).

**Platform notes:**

- **Linux:** auto-update works **only for the AppImage target**. The `deb` /
  `rpm` builds cannot self-update and must be reinstalled manually.
- **Windows:** the NSIS installer is supported by the same setup.
- **Private repo:** releases are not public, so the packaged app needs
  `STONIC_UPDATE_TOKEN` set in its environment (fine-grained PAT, Contents
  read-only, this repo only — see `.env.example`). Without it, update checks
  fail logged-and-skipped; the app itself runs normally.
- **Source runs are unchanged:** running from a git clone keeps using the
  git auto-pull above; the packaged updater only activates in packaged
  builds (`app.isPackaged`). `STONIC_AUTO_UPDATE=0` disables both paths.

## Microphone troubleshooting (desktop app)

The Electron app auto-grants mic/camera permission to the local dashboard — no
browser prompt should appear. If the mic still doesn't work, the voice banner now
shows the **real** error (`Mic error [Name]: message`) instead of failing silently.

- **`Mic error [NotFoundError]`** — no input device visible to the app.
  On Linux check the OS-level input:
  ```bash
  arecord -l                       # list capture devices
  pavucontrol                       # → Input Devices → pick the mic, unmute, set as fallback
  ```
  Then restart the app (audio devices are enumerated at startup).
- **`Mic error [NotReadableError]`** — the mic is held by another app (browser tab,
  Zoom/Meet, etc.). Close it and retry.
- **`Mic error [NotAllowedError]`** — permission was blocked. Restart the app;
  the main process grants `media`/`microphone` to `http://127.0.0.1:*` on launch.
- **`Heard nothing`** — the mic captured only silence. Speak closer / raise the
  input volume in `pavucontrol`.
- While listening, the voice banner shows a live level meter
  (`Listening… ▮▮▮▯▯▯▯▯`) — if the bars never move, the OS isn't delivering audio.

## License

No license file is committed to this repository. It is a private project — do not reuse or redistribute the code without the owner's permission.
