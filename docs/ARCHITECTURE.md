# Architecture — Stonic-AI (JARVIS AI)

How the system is put together, based on the code as of `main` (Nov 2026).
For setup and troubleshooting see [`SETUP_AND_TROUBLESHOOTING.md`](SETUP_AND_TROUBLESHOOTING.md);
for the doc index see [`README.md`](README.md) in this folder.

## Entry points

| Entry point | What it is |
|---|---|
| `server.py` | FastAPI API server (~5,150 lines, 535 routes per README) — default-deny auth middleware, per-IP rate limiting, WebSocket at `/ws` |
| `main.py` | Voice/CLI agent loop |
| `electron/main.js` | Desktop shell (Electron). Contains BOTH update paths: source git auto-pull (`scripts/auto_update.py`, before backend boot) and the packaged-app updater (electron-updater, after backend is healthy) — there is no separate updater file |
| `agents/jarvis_agent.py` | The main agent that wires everything together at startup |

## Top-level layout

```
agents/     Agent core: jarvis_agent, soul_engine (the "Stonic" persona),
            episodic_memory, memory_db (SQLite), skill_registry,
            cognitive_learner, personas/
services/   94 entries (~92 Python modules + local_ai/ + 2 Node .js bridges)
tools/      Only 2 files: system_tools.py (shell/apps), adb_tools.py (phone).
            The tool *registry* itself lives in services/tool_registry.py —
            tools/ is not where most tool code is.
ui/         Web UI: templates/ + static/ subdirectories only
electron/   main.js + splash.html
plugins/    Plugin-loader extensions
scripts/    Utility scripts (incl. auto_update.py)
tests/      pytest suite (pytest.ini at repo root)
data/       Runtime DBs, state files, audit logs (gitignored)
```

## Services map (grouped by function)

### Mind & autonomy
| Module | Role |
|---|---|
| `decision_engine.py` | Autonomous choice. Receives triggers, builds a context packet, asks the LLM to decide `act` / `nothing`. No hardcoded behaviour rules — only safety guardrails (risk gate, hourly budget, kill switch, audit) |
| `mindstream.py` | Inner monologue (Phase 7). Thinks in idle moments, **never acts**; thoughts go to episodic memory |
| `self_model.py` | Honest self-model: capabilities, known weak spots, capability gaps (feeds self-evolution) |
| `self_evolution.py` | Self-evolution (Phase 8) — the AI writes its own code; see flow below |
| `self_diagnosis.py` | Health checks / code-health alerts (feeds self-evolution candidates) |
| `goal_engine.py`, `learning_engine.py`, `preference_engine.py`, `reward_learner.py`, `pattern_engine.py`, `habit_builder.py`, `routine_engine.py`, `proactive_advisor.py` | Goals, lessons, preferences, feedback learning, patterns, habits, routines, suggestions |
| `chrono_daemon.py`, `trigger_bus.py` | Time ticks and the unified trigger pipeline every sense feeds into |
| `risk_engine.py` | 3-tier safety gate for every tool call (see Safety spine) |
| `code_pipeline.py` | Docker-sandboxed code execution (`--network none`), fail closed |
| `agents/soul_engine.py`, `agents/cognitive_learner.py` | Persona/affect state and cognitive learning (in `agents/`, not `services/`) |

### Voice
`tts_engine.py` (largest voice module), `voice_input.py`, `voice_command_engine.py`,
`wake_word.py` (Vosk wake-word detection; Whisper transcribes the command after a wake),
`voice_biometrics.py` (speaker verification), `voice_cloner.py` (XTTS), `voice_call_ai.py`,
`speaker_profiler.py`.

### LLM
`llm_gateway.py` — multi-provider gateway with fallback (Groq / Gemini / OpenAI / free-LLM
endpoint, configured via `services/config.py`). `local_ai_service.py` + `local_ai/` for
local models, `hallucination_guard.py`, `cost_tracker.py`, `context_window.py`.

### Execution & tools
`tool_registry.py` (the registry/dispatch), `agent_orchestrator.py` (runs the
LLM → tool-call loop with the risk gate + confirm callback), `task_executor.py`,
`workflow_engine.py`, `desktop_automation.py`, `browser_automation.py`,
`phone_integration.py`, plus `tools/system_tools.py` and `tools/adb_tools.py`.

### Memory
`context_memory.py`, `memory_compressor.py`, `knowledge_graph.py`, `vector_search.py`,
`rag_pipeline.py`, `relationship_memory.py`, `vault_manager.py`, `cache.py` / `api_cache.py`,
and in `agents/`: `episodic_memory.py`, `memory_db.py`.

### Perception (senses)
`perception_feed.py` (unified snapshot), `screen_capture.py`, `screen_mirror.py`,
`camera_service.py`, `file_watcher.py`, `notification_filter.py`, `notification_relay.py`,
`passive_ingestor.py`.

### Integrations & bridges
`api_integrations.py`, `base_integration.py` (base class new integrations extend),
`github_integration.py`, `google_sheets_integration.py`, `home_assistant_integration.py` /
`smart_home.py`, `linkedin_integration.py`, `notion_integration.py`, `telegram_bridge.py`,
`whatsapp_integration.py` + Node bridges (`whatsapp_simple.js`, `social_simple.js` with
their `_bridge.py` wrappers), `chat_bridges.py`, `agent_messaging.py`, `auto_reply.py`,
`reply_engine.py`, `email_processor.py`, `calendar_engine.py`, `weather_traffic.py`,
`vercel_integration.py`, `media_gen.py`.

### Core / misc
`config.py` (single source of truth for configuration, incl. risk-tier patterns),
`error_handler.py`, `plugin_loader.py`, `skill_learner.py`, `consistency_engine.py`,
`calm_core.py`, `night_mode.py`, `mood_tracker.py`, `federated_learning.py`,
`monitor_dashboard.py`, `network_bridge.py`, `super_features.py`, `vision_verify.py`,
`swarm.py`, `auto_agent.py`.

## Data flow — a user command

```
Wake word (wake_word.py, only if WAKE_WORD_ENABLED=1)
  or mic button / dashboard / POST /api/command
        │
        ▼
Whisper STT (voice_input / voice_command_engine)
        │
        ▼
agents/jarvis_agent.py  →  services/agent_orchestrator.py
        │   (LLM picks tool calls via llm_gateway)
        ▼
services/risk_engine.gate(tool, args)          ← every tool call, no exceptions
   ├─ safe     → execute
   ├─ cautious → confirmation question → human yes/no (voice phrases or UI)
   └─ blocked  → never executes
        │
        ▼
services/tool_registry.py  →  the tool (desktop / phone / web / messaging …)
        │
        ▼
Reply: reply_engine wording → tts_engine (voice) and/or UI
```

## Data flow — autonomous action (no human asked)

```
Senses (chrono tick, new file, notification, email, calendar, smart home…)
        │  poll sources registered on
        ▼
services/trigger_bus.py  (one queue; plumbing only, never decides)
        ▼
services/decision_engine.decide_and_act(event)
   1. Kill switch: AUTONOMY_ENABLED != "1" or persisted pause → ignore trigger
   2. Build context: time, active goals, recalled memories, soul/affect state,
      self-model, lessons, preferences, relationship/DND info, live senses
   3. LLM verdict (JSON): "act" with a plan, or "nothing" (the common,
      healthy outcome; an LLM failure also resolves to "nothing" — restraint)
   4. Hourly budget gate: AUTONOMY_MAX_ACTIONS_PER_HOUR (default 20)
   5. Execute via agent_orchestrator.run(risk_check=risk_engine.gate,
      confirm_callback=autonomous_confirm)
      — in autonomous mode there is no human to ask, so a cautious tool is
        NEVER self-approved: it is recorded as a pending confirmation
        (risk_engine.create_pending) and deferred for the human
   6. Everything is written to data/autonomy_audit.jsonl + episodic memory
```

MindStream runs alongside this: in idle moments it produces 1–3 short thoughts
and stores them in episodic memory tagged `[inner thought]`. It has no path to
action — only the decision engine can later choose to act on a thought, through
the same guardrails above.

## Self-evolution flow (Phase 8)

```
DETECT   self_diagnosis code-health alert (file + error)
         or self_model capability gap
   ▼
DRAFT    LLM drafts a patch (anchor replacement) or a new module, as strict
         JSON: action / path / anchor / code / selftest
   ▼
GUARD    is_protected() checked BEFORE anything else:
         - SELF_EVOLUTION_PROTECTED_PATHS (12 files: server.py,
           decision_engine, risk_engine, self_evolution itself, code_pipeline,
           config, github_integration, trigger_bus, desktop_automation,
           jarvis_agent, scripts/auto_update.py, electron/main.js)
         - anything under tests/, any .env / secret / credential / .pem /
           .key path, absolute or ..-escaping paths
         A hit is BLOCKED and audit-logged as a security event.
   ▼
STATIC   py_compile + pyflakes + secret-pattern grep (host; analysis only,
         code is never executed on the host)
   ▼
SANDBOX  Candidate + its selftest run ONLY in Docker via
         code_pipeline.run_code_sandboxed (--network none).
         Docker unavailable → refuse, no PR, ever. Fail closed.
   ▼
PROPOSE  PR opened via github_integration, labelled `self-evolved`, body
         states the code is AI-written with gate/sandbox results.
         **A human always merges. The SelfEvolution class has no merge
         capability at all.**
```

Cycle discipline: at most **one candidate per cycle**, and `run_cycle()` runs
at most **once per 24h** (timestamp in `data/self_evolution_state.json`).
Kill switches mirror autonomy: `SELF_EVOLUTION_ENABLED` (default `1`) plus
`pause()` / `resume()`. Every step is logged to `data/self_evolution.jsonl`.

## Safety spine (the hardcoded part — by design, behaviour is never if/else)

- **Risk tiers** (`risk_engine.py` + patterns in `config.py`): SAFE (read-only)
  auto-executes; CAUTIOUS (write/delete/send/shell/unlock…) needs confirmation;
  BLOCKED never runs. Money patterns (`transfer_money`, `make_payment`,
  `buy_crypto`, …) are in BLOCKED — autonomous spending is never allowed in
  any mode. Unknown tools default to CAUTIOUS.
- **Risk levels**: `conservative` / `balanced` (default) / `fearless`.
  Fearless auto-confirms CAUTIOUS only; BLOCKED stays blocked. The AI can
  never set fearless itself — changing the level is a human action
  (`POST /api/risk-level` requires the API key even on localhost).
- **Kill switches**: `AUTONOMY_ENABLED`, `MINDSTREAM_ENABLED`,
  `SELF_EVOLUTION_ENABLED` (all default `1`), plus persisted pause/resume for
  autonomy and self-evolution so a human pause survives restarts.
- **API**: default-deny auth (`X-API-Key`, localhost bypass for the local
  app), file operations jailed under `JARVIS_WORKSPACE`, WhatsApp QR
  endpoint localhost-only, HMAC-verified inbound webhooks. See README
  "Security model" for the full list.
