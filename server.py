from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request, Form, Body
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
from pathlib import Path
import asyncio
import json
import time
import os
import sys
import psutil
import io
import wave
import base64
import hmac
import logging

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# ==========================================
# STRUCTURED LOGGING
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/server.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("jarvis")

from datetime import datetime
from services.config import config
from agents.memory_db import memory_db
from agents.cognitive_learner import cognitive_learner
from agents.soul_engine import MoodState
from services.llm_gateway import llm_gateway
from services.tts_engine import TTSEngine
from services.telegram_bridge import telegram_bridge
from services.passive_ingestor import passive_ingestor
from services.vault_manager import vault_manager
from services.cache import cache, cached
from services.chrono_daemon import chrono_daemon
from services.network_bridge import network_bridge
from services.screen_mirror import screen_mirror
from services.notification_relay import notification_relay
from services.camera_service import camera_service
from services.screen_capture import screen_capture
from services.whatsapp_simple_bridge import whatsapp_simple
from services.reminder_service import reminder_service
from services.desktop_automation import desktop
from services.browser_automation import browser
from services.auto_agent import auto_agent
from services.voice_input import voice_input
from services.api_integrations import gmail, calendar_api, whatsapp_business, spotify, weather, news, maps, telegram
from services.super_features import (
    chat_memory, smart_replies, voice_history, learning_dashboard,
    task_manager, daily_report, password_generator, image_generator,
    doc_summarizer, activity_monitor,
    app_usage_tracker, call_log,
    photo_sync, location_tracker, tab_manager
)
from services.local_ai_service import local_ai

# Full system-control stack (function calling + risk tiers + wake word + vision)
from services.tool_registry import tool_registry
from services.voice_command_engine import voice_command_engine

# Main event loop reference — used by voice stream callbacks (from mic thread)
_voice_loop: asyncio.AbstractEventLoop = None
from agents.skill_registry import skill_registry
from services.routine_engine import routine_engine

# ── TIER 1: Real Feel ────────────────────────────────────────────────────────
from services.goal_engine import goal_engine
from services.context_memory import context_memory
from services.pattern_engine import pattern_engine
from services.notification_filter import notification_filter

# ── TIER 2: Full Automation ──────────────────────────────────────────────────
from services.email_processor import email_processor
from services.calendar_engine import calendar_engine
from services.file_watcher import file_watcher
from services.auto_reply import auto_reply_engine
from services.weather_traffic import weather_traffic

# ── TIER 3: Independent Agent ────────────────────────────────────────────────
from services.workflow_engine import workflow_engine
from services.skill_learner import skill_learner
from services.self_diagnosis import self_diagnosis
from services.preference_engine import preference_engine

# ── TIER 4: Physical World ───────────────────────────────────────────────────
from services.phone_integration import phone_integration
from services.smart_home import smart_home

# ── TIER 5: Proactive Intelligence ───────────────────────────────────────────
from services.mood_tracker import mood_tracker
from services.habit_builder import habit_builder
from services.knowledge_graph import knowledge_graph
from services.night_mode import night_mode

# ── Roadmap: Intelligence / Autonomy / Scale ─────────────────────────────────
from services.rag_pipeline import rag_pipeline
from services.cost_tracker import cost_tracker
from services.task_executor import task_executor
from services.code_pipeline import code_pipeline, run_code_sandboxed
from services.chat_bridges import slack_bridge, discord_bridge
from services.proactive_advisor import proactive_advisor
from services.swarm import swarm
from services.federated_learning import federated_learning
from services.context_window import context_window

from agents.jarvis_agent import (
    JarvisAgent,
    _SYSTEM_CONTROL_ENABLED as SYSCTRL_ENABLED,
    _VOICE_COMMAND_ENABLED as VOICECMD_ENABLED,
    _VISION_VERIFY_ENABLED as VISIONVERIFY_ENABLED,
)

# ==========================================
# SECURITY: API Key Authentication Middleware
# ==========================================
JARVIS_API_KEY = os.environ.get("JARVIS_API_KEY", "").strip()

# Repos the /api/code/pipeline endpoint is allowed to open PRs against.
# Comma-separated "owner/repo" values, e.g. "abdullahasim1/Stonic-AI".
# Empty = PR creation disabled (code is still generated + tested).
CODE_PIPELINE_ALLOWED_REPOS = {
    r.strip() for r in os.environ.get("CODE_PIPELINE_ALLOWED_REPOS", "").split(",") if r.strip()
}

# Endpoints that are ALWAYS public (no auth required, even from the network).
# Keep this list minimal. Webhook receivers that Meta/Slack call directly
# authenticate via HMAC signatures instead of the API key.
PUBLIC_ENDPOINTS = {
    "/",
    "/dashboard",
    "/mobile",
    "/phone",
    "/api/health",
    "/api/status",
    "/api/version",
    "/favicon.ico",
    # Inbound webhooks: secured by provider HMAC signatures (see handlers)
    "/api/whatsapp-full/webhook",  # Meta: X-Hub-Signature-256 + hub.challenge verify
    "/api/slack/events",           # Slack: X-Slack-Signature
}

def is_local_request(request: Request) -> bool:
    """Check if request originates from localhost / loopback interface."""
    client_host = request.client.host if request.client else ""
    return client_host in ("127.0.0.1", "::1", "localhost", "testclient")

def is_auth_required(path: str, request: Optional[Request] = None) -> bool:
    """Default-deny: every endpoint requires auth except the explicit public
    allowlist above.

    Localhost requests (the local Electron/desktop app) are trusted without a
    key, mirroring the WebSocket key-or-localhost gate. Remote requests always
    need a valid X-API-Key header.
    """
    if path in PUBLIC_ENDPOINTS:
        return False
    if path.startswith("/static") or path.endswith((".html", ".js", ".css", ".ico", ".png", ".svg", ".map")):
        return False
    if path.startswith("/ws"):
        return False  # WebSocket enforces its own key-or-localhost check
    if request and is_local_request(request):
        return False
    return True

def verify_api_key(request: Request) -> bool:
    """Verify API key from the X-API-Key header ONLY.

    Query-param keys (?api_key=...) were removed: they leak into server logs,
    proxies, and browser history.
    """
    if not JARVIS_API_KEY:
        return is_local_request(request)
    api_key = request.headers.get("X-API-Key", "")
    if not api_key:
        return False
    return hmac.compare_digest(api_key, JARVIS_API_KEY)


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_json(message)
        except Exception:
            pass

    async def broadcast(self, message: Any):
        payload = message
        if isinstance(message, str):
            try:
                payload = json.loads(message)
            except Exception:
                pass
        for connection in list(self.active_connections):
            try:
                if isinstance(payload, dict):
                    await connection.send_json(payload)
                else:
                    await connection.send_text(str(payload))
            except Exception:
                pass

manager = ConnectionManager()
agent: JarvisAgent = JarvisAgent(websocket_manager=manager)

def get_soul_engine():
    """Get the live SoulEngine from the running agent (init'd with memory_db)."""
    se = getattr(agent, "soul", None)
    if se is None:
        from agents.soul_engine import init_soul_engine
        from agents.memory_db import memory_db
        se = init_soul_engine(memory_db)
        agent.soul = se
    return se
telegram_bridge.agent = agent

async def broadcast_memory_learned(fact: dict):
    await manager.broadcast({
        "type": "memory_learned",
        "fact": fact
    })

cognitive_learner.on_memory_learned(broadcast_memory_learned)

async def handle_whatsapp_incoming(data: dict):
    """Handle incoming WhatsApp message: silently broadcast to UI only, no auto-speech."""
    sender_name = data.get("sender_name") or "Someone"
    body = data.get("body") or ""
    from_id = data.get("from") or ""
    is_group = data.get("is_group", False)
    group_name = data.get("group_name", "")

    if not body:
        return

    # Save to memory_db so Stonic has context for replies
    try:
        memory_db.save_message("user", f"[WhatsApp from {sender_name}]: {body}", agent="STONIC")
    except Exception:
        pass

    # Phase 6: remember who this human is + let the mind decide whether to react
    try:
        from services.relationship_memory import relationships
        from services.trigger_bus import trigger_bus
        person = None
        if from_id and not is_group:
            person = relationships.note_interaction(
                channel="whatsapp", remote_id=from_id,
                name=sender_name, summary=body[:200],
            )
        trigger_bus.publish({
            "type": "message_received",
            "source": "whatsapp",
            "summary": f"WhatsApp from {sender_name}: {body[:100]}",
            "person_id": person["id"] if person else None,
            "data": {"person_id": person["id"] if person else None,
                     "sender": sender_name, "body": body[:500],
                     "is_group": is_group},
        })
    except Exception:
        pass

    # Broadcast to frontend only — no auto TTS, user asks when they want to hear
    try:
        await manager.broadcast({
            "type": "whatsapp_incoming",
            "sender": sender_name,
            "from": from_id,
            "body": body,
            "is_group": is_group,
            "group_name": group_name,
            "timestamp": data.get("timestamp"),
        })
    except Exception as bc_err:
        print(f"[WhatsApp Broadcast Error]: {bc_err}")

whatsapp_simple.on_message(handle_whatsapp_incoming)

async def sentry_worker():
    """Autonomous proactive sentry running in the background."""
    await asyncio.sleep(12)
    while True:
        try:
            alert = await agent.check_proactive_sentry()
            if alert:
                await manager.broadcast(alert)
        except Exception:
            pass
        await asyncio.sleep(45)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Capture main event loop for voice stream callbacks (mic thread → WS broadcast)
    global _voice_loop
    _voice_loop = asyncio.get_running_loop()

    # ==========================================
    # STARTUP VALIDATION
    # ==========================================
    logger.info("Starting Jarvis AI OS v2.0.0...")

    # Validate API keys
    missing_keys = []
    if not config.api_keys.GEMINI_API_KEY:
        missing_keys.append("GEMINI_API_KEY")
    if not config.api_keys.GROQ_API_KEY:
        missing_keys.append("GROQ_API_KEY")
    if missing_keys:
        logger.warning(f"Missing API keys: {', '.join(missing_keys)} - Some features may not work")

    # Validate directories
    for dir_name, dir_path in [("data", config.paths.get("data_dir")), ("logs", config.paths.get("logs_dir"))]:
        if dir_path and not dir_path.exists():
            logger.warning(f"Directory {dir_name} missing, creating: {dir_path}")
            dir_path.mkdir(parents=True, exist_ok=True)

    await agent.start()

    # Routine Engine — NL scheduled jobs (deferred while user is mid-turn)
    try:
        def user_active() -> bool:
            return agent.status.status in ("thinking", "executing")
        routine_engine.set_user_active_fn(user_active)

        async def on_routine_result(routine, summary):
            """Routine finished → broadcast result as a proactive message."""
            # Phase 4: also feed the decision engine, so the mind sees outcomes
            # (especially failures) and can decide to follow up or stay quiet.
            try:
                from services.trigger_bus import trigger_bus
                trigger_bus.publish({
                    "type": "routine_completed",
                    "source": "routine_engine",
                    "summary": f"Routine '{routine['name']}' finished: {'ok' if summary.get('success') else 'had issues'}",
                    "data": {"routine": routine.get("name"), "success": summary.get("success"),
                             "steps": summary.get("steps", [])[:5]},
                })
            except Exception:
                pass
            if agent.ws_manager:
                steps_txt = "\n".join(summary.get("steps", [])[:5])
                await agent.ws_manager.broadcast({
                    "type": "proactive_alert",
                    "agent": "ROUTINE",
                    "message": f"📋 Routine '{routine['name']}' complete:\n{steps_txt}",
                })
        routine_engine.on_result(on_routine_result)
        await routine_engine.start()
    except Exception as e:
        print(f"Routine engine startup note: {e}")
    sentry_task = asyncio.create_task(sentry_worker())
    telegram_task = asyncio.create_task(telegram_bridge.start())
    ingestor_task = asyncio.create_task(passive_ingestor.start())
    chrono_task = asyncio.create_task(chrono_daemon.start())

    # Proactive advisor (calendar + weather leave-now nudges)
    try:
        proactive_advisor.bind_ws(manager)
        await proactive_advisor.start()
    except Exception as e:
        print(f"Proactive advisor startup note: {e}")

    # Context window: archive old conversations on boot
    try:
        compress_result = await context_window.compress_archive(older_than_days=30)
        if compress_result and not compress_result.get("error"):
            print(f" Context compress: {compress_result}")
    except Exception as e:
        print(f"Context compress note: {e}")

    # Auto-rebuild vector search index on startup
    try:
        from services.vector_search import get_hybrid_search
        hs = get_hybrid_search()
        hs.rebuild_index()
    except Exception as e:
        print(f"Vector search rebuild warning: {e}")

    # Auto-start WhatsApp Web if session exists
    try:
        auth_dir = Path(__file__).parent / ".wwebjs_auth"
        if auth_dir.exists():
            asyncio.create_task(whatsapp_simple.start())
            print(" [WhatsApp] Auto-resuming saved WhatsApp Web session in background...")
    except Exception as wa_boot_err:
        print(f" [WhatsApp Auto-Boot Warning]: {wa_boot_err}")

    print(" Stonic/Jarvis Living Core, Proactive Sentry, Mobile Bridge, Passive Ingestor & ChronoDaemon Online!")
    yield
    # ── Graceful Shutdown ──────────────────────────────────────────────
    logger.info("Shutting down Jarvis AI OS...")
    proactive_advisor.stop()
    chrono_daemon.stop()
    chrono_task.cancel()
    passive_ingestor.stop()
    ingestor_task.cancel()
    telegram_bridge.stop()
    telegram_task.cancel()
    sentry_task.cancel()

    # Clean temp files
    try:
        import glob
        for pattern in ["data/*.tmp", "data/*.bak", "/tmp/jarvis_*"]:
            for f in glob.glob(pattern):
                try:
                    os.unlink(f)
                except Exception:
                    pass
    except Exception:
        pass

    # Flush memory DB
    try:
        from agents.memory_db import memory_db
        conn = memory_db._get_conn()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.close()
    except Exception:
        pass

    # Flush health state
    try:
        self_diagnosis._save()
    except Exception:
        pass

    await agent.stop()
    logger.info("Jarvis AI OS shutdown complete.")

app = FastAPI(title="Jarvis AI OS - Command Center", version="2.0.0", lifespan=lifespan)

# ==========================================
# CORS CONFIGURATION
# ==========================================
ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# RATE LIMITING (in-memory)
# ==========================================
_rate_limits: Dict[str, List[float]] = {}
_rate_limit_seen: Dict[str, float] = {}  # key -> last-seen timestamp (for eviction)
RATE_LIMIT_WINDOW = int(os.environ.get("RATE_LIMIT_WINDOW", "60"))  # seconds
RATE_LIMIT_MAX = int(os.environ.get("RATE_LIMIT_MAX", "30"))  # requests per window

def _evict_stale_rate_limits(now: float) -> None:
    """Drop per-IP buckets idle for >2 windows so the dict can't grow unbounded."""
    cutoff = now - (2 * RATE_LIMIT_WINDOW)
    for key in [k for k, seen in _rate_limit_seen.items() if seen < cutoff]:
        _rate_limits.pop(key, None)
        _rate_limit_seen.pop(key, None)

def check_rate_limit(key: str, max_requests: int = RATE_LIMIT_MAX) -> bool:
    """Check if request is within rate limit. Returns True if allowed."""
    now = time.time()
    _rate_limit_seen[key] = now
    if len(_rate_limit_seen) % 100 == 0:  # amortized cleanup
        _evict_stale_rate_limits(now)
    if key not in _rate_limits:
        _rate_limits[key] = []
    _rate_limits[key] = [t for t in _rate_limits[key] if now - t < RATE_LIMIT_WINDOW]
    if len(_rate_limits[key]) >= max_requests:
        return False
    _rate_limits[key].append(now)
    return True

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """Rate limit API endpoints (skip static files and health checks)."""
    path = request.url.path
    if path.startswith("/static") or path in ("/", "/dashboard", "/mobile", "/api/health", "/api/status"):
        return await call_next(request)
    if path.startswith("/api/"):
        client_ip = request.client.host if request.client else "unknown"
        key = client_ip  # Global rate limit per IP, not per-path
        if not check_rate_limit(key):
            return JSONResponse(
                content={"error": "Rate limit exceeded", "message": "Too many requests. Try again later."},
                status_code=429,
            )
    return await call_next(request)

@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/static") or path in ["/", "/dashboard"]:
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    path = request.url.path
    if is_auth_required(path, request) and not verify_api_key(request):
        return JSONResponse(
            content={"error": "Unauthorized", "message": "Valid X-API-Key header required"},
            status_code=401
        )
    return await call_next(request)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all exception handler to prevent stack trace leaks."""
    logger.error(f"Unhandled exception: {type(exc).__name__}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "message": str(exc)[:200]},
    )

app.mount("/static", StaticFiles(directory=str(config.paths["static_dir"])), name="static")
templates = Jinja2Templates(directory=str(config.paths["templates_dir"]))

@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(request, "dashboard.html", {"request": request})

@app.get("/mobile", response_class=HTMLResponse)
@app.get("/phone", response_class=HTMLResponse)
async def mobile(request: Request):
    return templates.TemplateResponse(request, "mobile.html", {"request": request})

@app.get("/api/health")
async def health_check():
    return JSONResponse(content={"status": "healthy", "core": "online", "version": "2.0.0"})

# ── VOICE BIOMETRICS (voiceprint — "kaun bol raha hai?") ──────────────────────

# ── VOICE CLONING (XTTS-v2 local — "Stonic meri awaaz mein bolo") ─────────────

@app.get("/api/voiceclone/status")
async def api_voiceclone_status():
    """Voice cloner status (reference set, model loaded)."""
    try:
        from services.voice_cloner import voice_cloner
        return JSONResponse(content=voice_cloner.status())
    except Exception as e:
        return JSONResponse(content={"reference_set": False, "error": str(e)})

@app.post("/api/voiceclone/reference")
async def api_voiceclone_reference(payload: dict = Body(...)):
    """Save Abdullah's reference voice clip (6+ sec)."""
    try:
        from services.voice_cloner import voice_cloner
        audio_b64 = payload.get("audio_base64", "")
        mime = payload.get("mime_type", "audio/webm")
        result = await voice_cloner.set_reference_from_base64(audio_b64, mime)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.post("/api/voiceclone/speak")
async def api_voiceclone_speak(payload: dict = Body(...)):
    """Clone text in Abdullah's voice (XTTS-v2 local)."""
    try:
        from services.voice_cloner import voice_cloner
        text = payload.get("text", "")
        lang = payload.get("language", "ur")
        result = await voice_cloner.clone_text(text, lang)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.post("/api/voiceclone/reset")
async def api_voiceclone_reset():
    """Delete reference voice."""
    try:
        from services.voice_cloner import voice_cloner
        return JSONResponse(content=voice_cloner.reset_reference())
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.get("/api/voiceprint/status")
async def api_voiceprint_status():
    """Voiceprint enrollment status + phrases."""
    try:
        from services.voice_biometrics import voice_biometrics, SAMPLE_PHRASES
        st = voice_biometrics.status()
        st["phrases"] = SAMPLE_PHRASES
        return JSONResponse(content=st)
    except Exception as e:
        return JSONResponse(content={"enrolled": False, "error": str(e)})

@app.post("/api/voiceprint/enroll")
async def api_voiceprint_enroll(payload: dict = Body(...)):
    """Add one enrollment sample (base64 audio of user speaking the phrase)."""
    try:
        from services.voice_biometrics import voice_biometrics
        audio_b64 = payload.get("audio_base64", "")
        mime = payload.get("mime_type", "audio/webm")
        result = await voice_biometrics.enroll_from_base64(audio_b64, mime)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.post("/api/voiceprint/verify")
async def api_voiceprint_verify(payload: dict = Body(...)):
    """Verify speaker identity from live audio."""
    try:
        from services.voice_biometrics import voice_biometrics
        audio_b64 = payload.get("audio_base64", "")
        mime = payload.get("mime_type", "audio/webm")
        result = await voice_biometrics.verify_base64(audio_b64, mime)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"verified": None, "error": str(e)})

@app.post("/api/voiceprint/reset")
async def api_voiceprint_reset():
    """Delete voiceprint — re-enroll from scratch."""
    try:
        from services.voice_biometrics import voice_biometrics
        return JSONResponse(content=voice_biometrics.reset())
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.get("/api/briefing")
async def api_morning_briefing():
    """Retrieve an executive strategic briefing from Alice."""
    briefing = agent.generate_morning_briefing()
    return JSONResponse(content=briefing)

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return HTMLResponse(content="", status_code=204)

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    client_host = websocket.client.host if websocket.client else ""
    is_local = client_host in ("127.0.0.1", "::1", "localhost", "testclient")
    if JARVIS_API_KEY:
        token = websocket.query_params.get("api_key") or websocket.query_params.get("token") or websocket.headers.get("X-API-Key")
        if not is_local and token != JARVIS_API_KEY:
            await websocket.close(code=1008, reason="Unauthorized")
            return
    elif not is_local:
        await websocket.close(code=1008, reason="Remote WebSocket access forbidden without JARVIS_API_KEY")
        return

    await manager.connect(websocket)
    try:
        # Send initial full status & circuits
        await manager.send_personal_message({
            "type": "init",
            "status": agent.get_status(),
            "latest_execution": agent.latest_execution,
            "circuits": agent.circuits
        }, websocket)

        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)

                if message.get("type") == "command":
                    command = message.get("command", "")
                    target_agent = message.get("target_agent")
                    audio_telemetry = message.get("audio_telemetry")
                    asyncio.create_task(handle_agent_command(command, websocket, target_agent=target_agent, audio_telemetry=audio_telemetry))

                elif message.get("type") == "ping":
                    await manager.send_personal_message({"type": "pong"}, websocket)

                elif message.get("type") == "update_circuit":
                    circuit = message.get("circuit")
                    payload = message.get("payload")
                    if circuit in agent.circuits:
                        agent.circuits[circuit] = payload
                        await manager.broadcast({
                            "type": "circuits_updated",
                            "circuits": agent.circuits
                        })

                elif message.get("type") == "sync_circuits":
                    await manager.send_personal_message({
                        "type": "circuits_updated",
                        "circuits": agent.circuits
                    }, websocket)

                elif message.get("type") == "whiteboard_draw":
                    await manager.broadcast({
                        "type": "whiteboard_draw",
                        "data": message.get("data")
                    })

            except json.JSONDecodeError:
                continue

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"Client {client_id} disconnected")

async def handle_agent_command(command: str, websocket: WebSocket, target_agent: Optional[str] = None, audio_telemetry: Optional[dict] = None):
    """Process command with real-time token streaming and instant response + synchronized background TTS."""
    # Multi-step skill chains: run every step (not just the first)
    try:
        chain = skill_registry.match_skill_chain(command)
        if chain:
            steps = json.loads(chain.get("steps") or "[]")
            if len(steps) > 1:
                step_results = []
                all_ok = True
                for st in steps:
                    tool = st.get("skill") or st.get("tool") or "llm"
                    args = st.get("params") or st.get("args") or {}
                    if tool == "llm":
                        out = await llm_gateway.generate(str(args.get("task", command)), temperature=0.5)
                        ok = bool(out)
                        step_results.append({"tool": tool, "ok": ok, "output": (out or "")[:400]})
                    else:
                        res = await tool_registry.execute_tool(tool, args)
                        ok = bool(res.get("success", res.get("ok")))
                        step_results.append({"tool": tool, "ok": ok, "output": str(res.get("output") or res)[:400]})
                    all_ok = all_ok and ok
                skill_registry.record_chain_execution(chain["chain_name"], all_ok)
                summary = "\n".join(
                    f"{'✓' if s['ok'] else '✗'} {s['tool']}: {s['output'][:120]}" for s in step_results
                )
                reply = f"Chain '{chain['chain_name']}' done ({'ok' if all_ok else 'partial'}):\n{summary}"
                await manager.send_personal_message({
                    "type": "stream_start",
                    "agent": "STONIC",
                    "command": command,
                }, websocket)
                await manager.send_personal_message({
                    "type": "command_response",
                    "command": command,
                    "response": reply,
                    "speech_text": reply,
                    "audio_base64": None,
                    "mime_type": "audio/mpeg",
                    "agent": "STONIC",
                    "duration": 0,
                    "tool": "skill_chain",
                    "execution": {"steps": step_results},
                    "audio_pending": False,
                }, websocket)
                return
    except Exception:
        pass

    async for chunk in agent.stream_command(command, target_agent=target_agent, audio_telemetry=audio_telemetry):
        chunk_type = chunk.get("type")
        if chunk_type == "start":
            await manager.send_personal_message({
                "type": "stream_start",
                "agent": chunk.get("agent", "STONIC"),
                "command": command
            }, websocket)
        elif chunk_type == "delegation":
            await manager.send_personal_message({
                "type": "agent_delegation",
                "orchestrator": chunk.get("orchestrator", "STONIC"),
                "agent": chunk.get("agent"),
                "task": chunk.get("task")
            }, websocket)
        elif chunk_type == "token":
            delta = chunk.get("delta", "")
            await manager.send_personal_message({
                "type": "stream_token",
                "delta": delta
            }, websocket)
        elif chunk_type == "done":
            reply_text = chunk.get("reply", "")
            speech_text = chunk.get("speech_text") or reply_text
            agent_name = chunk.get("agent", "STONIC")
            emotion_data = chunk.get("emotion")
            emotion_str = emotion_data.get("emotion", "calm") if isinstance(emotion_data, dict) else (emotion_data or "calm")

            # INSTANT: Send text response immediately to UI (0ms delay)
            await manager.send_personal_message({
                "type": "command_response",
                "command": command,
                "response": reply_text,
                "speech_text": speech_text,
                "audio_base64": None,
                "mime_type": "audio/mpeg",
                "agent": agent_name,
                "delegated_agent": chunk.get("delegated_agent"),
                "tool": chunk.get("tool"),
                "duration": chunk.get("duration", 0),
                "emotion": chunk.get("emotion"),
                "execution": agent.latest_execution,
                "audio_pending": bool(reply_text)
            }, websocket)

            # BACKGROUND: Generate TTS audio (Gemini only) and dispatch
            if reply_text:
                asyncio.create_task(_generate_and_send_audio(
                    reply_text, speech_text, agent_name, emotion_str, websocket
                ))

async def _generate_and_send_audio(reply_text: str, speech_text: Optional[str], agent_name: str, emotion_str: str, websocket: WebSocket):
    """STREAM Gemini TTS: send audio chunks the moment they arrive (voice starts in ~2-3s)."""
    try:
        # Voice barge-in: mark Stonic as speaking (wake-word 'stop/ruko' can interrupt)
        try:
            voice_command_engine.set_speaking(True)
        except Exception:
            pass
        await manager.send_personal_message({
            "type": "assistant_speaking",
            "agent": agent_name,
            "emotion": emotion_str,
        }, websocket)

        # Language detection (same logic as synthesize)
        has_arabic = any('\u0600' <= c <= '\u06FF' for c in (speech_text or reply_text))
        is_urdu = has_arabic or any(w in reply_text.lower() for w in (
            "hai", "houn", "karo", "kaisi", "kaise", "mera", "main", "acha",
            "theek", "nahi", "haan", "pyaar", "jaan", "suno", "bolo"))

        gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        TTSEngine._ensure_env_loaded()
        gemini_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        gemini_voice = os.environ.get("GEMINI_TTS_VOICE", "Kore").strip()

        if not gemini_api_key:
            await manager.send_personal_message({
                "type": "audio_fallback",
                "text": reply_text,
                "agent": agent_name,
                "emotion": emotion_str,
                "speech_params": None
            }, websocket)
            return

        total_chunks = 0
        first_chunk_sent = False
        pcm_buffer = bytearray()

        async for chunk in TTSEngine.stream_gemini_tts(
            text=reply_text, api_key=gemini_api_key,
            voice_name=gemini_voice, emotion=emotion_str, is_urdu=is_urdu
        ):
            if chunk.get("final"):
                break
            audio_b64 = chunk.get("audio_b64", "")
            if not audio_b64:
                continue
            import base64 as _b64
            pcm_buffer.extend(_b64.b64decode(audio_b64))
            total_chunks += 1
            if not first_chunk_sent:
                first_chunk_sent = True
                # First chunk — tell browser streaming has begun
                await manager.send_personal_message({
                    "type": "audio_stream_start",
                    "agent": agent_name,
                    "emotion": emotion_str,
                    "sample_rate": chunk.get("sample_rate", 24000),
                }, websocket)
            # Send raw PCM chunk immediately
            await manager.send_personal_message({
                "type": "audio_stream_chunk",
                "audio_base64": audio_b64,
                "agent": agent_name,
            }, websocket)

        if total_chunks > 0:
            # Full WAV for word-sync reveal + duplex re-listen
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(bytes(pcm_buffer))
            full_wav_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            await manager.send_personal_message({
                "type": "audio_stream_end",
                "audio_base64": full_wav_b64,
                "mime_type": "audio/wav",
                "agent": agent_name,
                "emotion": emotion_str
            }, websocket)
        else:
            await manager.send_personal_message({
                "type": "audio_fallback",
                "text": reply_text,
                "agent": agent_name,
                "emotion": emotion_str,
                "speech_params": None
            }, websocket)
    except Exception as tts_err:
        print(f"[Background TTS Notice]: {tts_err}")
    finally:
        # Speaking done — barge-in window closed
        try:
            voice_command_engine.set_speaking(False)
            await manager.send_personal_message({
                "type": "assistant_silent",
                "agent": agent_name,
            }, websocket)
        except Exception:
            pass

@app.get("/api/status")
async def get_status():
    return agent.get_status()

@app.get("/api/history")
async def get_history(limit: int = config.limits.DEFAULT_HISTORY_LIMIT):
    return {"history": agent.history.commands[-limit:]}

@app.get("/api/circuits")
async def get_circuits():
    return {"circuits": agent.circuits}

@app.post("/api/circuits/{circuit_name}")
async def update_circuit(circuit_name: str, payload: dict = Body(...)):
    if circuit_name in agent.circuits:
        agent.circuits[circuit_name] = payload
        return {"success": True, "circuit": agent.circuits[circuit_name]}
    raise HTTPException(status_code=404, detail="Circuit not found")

@app.post("/api/clear-history")
async def clear_history():
    agent.chat_history = []
    agent.history.commands = []
    return {"success": True, "message": "Conversation history cleared"}

@app.post("/api/command")
async def run_command(command: str = Form(...)):
    response = await agent.execute_command(command)
    return {"command": command, "response": response}

# =========================================================
# NEXT-LEVEL FEATURE ENDPOINTS
# =========================================================

@app.get("/api/screen/capture")
async def api_screen_capture():
    """Capture screen and return base64 data URL."""
    res = await asyncio.to_thread(agent.system_tools['capture_screen'])
    return res

@app.get("/api/phone/frame")
async def api_phone_frame():
    """Capture live phone frame for real-time mirroring without event-loop blocking."""
    res = await asyncio.to_thread(agent.adb_tools['capture_phone_frame'])
    return res

@app.post("/api/phone/touch")
async def api_phone_touch(payload: dict = Body(...)):
    """Forward interactive touch click to connected Android device."""
    x_pct = payload.get("x_pct", 0.5)
    y_pct = payload.get("y_pct", 0.5)
    res = await asyncio.to_thread(agent.adb_tools['send_touch_input'], x_pct, y_pct)
    return res

@app.post("/api/agents/hire")
async def api_hire_agent(payload: dict = Body(...)):
    """Hire a new resident agent into Agent Town."""
    from agents.jarvis_agent import AgentStatus
    name = payload.get("name", "Eve").strip()
    key = name.upper()
    role = payload.get("role", "Specialized AI Resident").strip()
    agent.sub_agents[key] = AgentStatus(name=name, role=role, status="idle")
    agent.status.metrics["active_nodes"] = len(agent.sub_agents)
    await manager.broadcast({
        "type": "agent_status",
        "agent": agent.get_status().get("agent"),
        "sub_agents": {k: v.__dict__ for k, v in agent.sub_agents.items()}
    })
    return {"success": True, "agent_key": key, "name": name, "role": role}

@app.get("/api/smarthome")
async def api_get_smarthome():
    return {"smart_home": agent.smart_home}

@app.post("/api/smarthome/mode")
async def api_set_smarthome_mode(payload: dict = Body(...)):
    mode = payload.get("mode", "normal")
    res_tuple = await agent._execute_tool("set_room_mode", {"mode": mode})
    return {"success": True, "smart_home": agent.smart_home, "message": res_tuple[0]}

@app.get("/api/notifications/new")
async def api_get_new_notifications():
    """Poll for new SMS/notifications."""
    from tools.adb_tools import fetch_new_notifications, fetch_new_sms
    notifs = fetch_new_notifications()
    sms = fetch_new_sms()
    return {"notifications": notifs, "sms": sms}

@app.post("/api/processes/terminate")
async def api_terminate_process(payload: dict = Body(...)):
    target = payload.get("target")
    res = agent.system_tools['terminate_process'](target)
    return res

@app.get("/api/processes")
async def api_list_processes():
    """List running system processes."""
    try:
        import psutil
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = p.info
                procs.append({
                    'pid': info['pid'],
                    'name': info['name'],
                    'cpu': round(info['cpu_percent'] or 0, 1),
                    'memory': round(info['memory_percent'] or 0, 1),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        procs.sort(key=lambda x: x['cpu'], reverse=True)
        return {"success": True, "processes": procs[:50]}
    except Exception as e:
        return {"success": False, "error": str(e)}

# =========================================================
# PROFESSIONAL ENTERPRISE API SUITE
# =========================================================

@app.get("/api/analytics")
async def api_get_analytics():
    """Retrieve system performance analytics and task distribution."""
    return agent.analytics_engine.get_summary()

@app.get("/api/system/info")
async def api_get_system_info():
    """Retrieve live CPU, RAM, and core metrics for holographic radial gauges."""
    try:
        cpu = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()
        cpu_count = psutil.cpu_count(logical=True) or 4
        ram_used_gb = round(mem.used / (1024 ** 3), 1)
        ram_total_gb = round(mem.total / (1024 ** 3), 1)
        return {
            "success": True,
            "cpu_percent": cpu,
            "ram_percent": mem.percent,
            "cpu_count": cpu_count,
            "ram_used_gb": ram_used_gb,
            "ram_total_gb": ram_total_gb,
        }
    except Exception as e:
        return {
            "success": False,
            "cpu_percent": 15.0,
            "ram_percent": 40.0,
            "cpu_count": 4,
            "ram_used_gb": 4.0,
            "ram_total_gb": 16.0,
            "error": str(e)
        }

@app.post("/api/reports/generate")
async def api_generate_report(payload: dict = Body(...)):
    """Generate executive audit, threat intelligence, or agent logs."""
    report_type = payload.get("type", "system")
    return agent.generate_report(report_type)

@app.get("/api/collaboration/whiteboard")
async def api_get_whiteboard():
    """Retrieve collaborative whiteboard paths."""
    return {"paths": agent.collaboration_manager.get_whiteboard()}

@app.post("/api/collaboration/whiteboard")
async def api_save_whiteboard_stroke(payload: dict = Body(...)):
    """Save drawing stroke or clear canvas."""
    if payload.get("action") == "clear":
        agent.collaboration_manager.clear_whiteboard()
        return {"success": True, "action": "cleared"}
    agent.collaboration_manager.save_stroke(payload)
    return {"success": True}

@app.post("/api/email/draft")
async def api_draft_email(payload: dict = Body(...)):
    """Draft professional email and generate mailto link."""
    import urllib.parse
    recipient = payload.get("to", "").strip()
    subject = payload.get("subject", "Status Update").strip()
    body = payload.get("body", "").strip()
    mailto = f"mailto:{recipient}?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body)}"
    return {"success": True, "to": recipient, "subject": subject, "body": body, "mailto": mailto}

@app.post("/api/code/run")
async def api_run_code(payload: dict = Body(...)):
    """Execute Python or Shell script with safety sandbox."""
    code = payload.get("code", "")
    lang = payload.get("lang", "python")

    # SAFETY: Limit code length
    if len(code) > 50000:
        return {"success": False, "output": "Code too long (max 50,000 characters)", "code": code, "lang": lang}

    # SAFETY: Block dangerous shell and network exfiltration commands (pre-sandbox)
    DANGEROUS_PATTERNS = [
        "rm -rf", "rm -r ", "mkfs", "dd if=", "> /dev/", "chmod 777",
        "wget ", "curl ", "nc ", "netcat", "socat", "/dev/tcp", "/dev/udp",
        "/etc/passwd", "/etc/shadow", "shutdown", "reboot", "halt", "init 0", "init 6",
        "systemctl", "service ", "kill -9 1", "killall", ":(){ :|:& };:", "base64 -d",
    ]
    code_lower = code.lower()
    for pattern in DANGEROUS_PATTERNS:
        if pattern in code_lower:
            return {"success": False, "output": f"Blocked: potentially dangerous pattern detected ('{pattern}')", "code": code, "lang": lang}

    # Docker sandbox (network-none, 256MB) with local timeout fallback
    result = await asyncio.to_thread(run_code_sandboxed, code, lang, 30)
    return {
        "success": bool(result.get("success")),
        "output": (result.get("output") or "").strip()[:5000],
        "code": code,
        "lang": lang,
        "sandbox": result.get("sandbox", "unknown"),
    }

# =========================================================
# REAL-TIME CONVERSATION & NEURAL VOICE ENDPOINTS
# =========================================================

@app.post("/api/voice/tts")
async def api_synthesize_speech(payload: dict = Body(...)):
    """Synthesize human-grade neural speech via Edge-TTS, ElevenLabs, or OpenAI."""
    text = payload.get("text", "")
    speech_text = payload.get("speech_text")
    voice = payload.get("voice") or payload.get("voice_key") or payload.get("agent") or "stonic"
    emotion = payload.get("emotion") or "calm"
    result = await TTSEngine.synthesize(text, voice, emotion=emotion, speech_text=speech_text)
    return result

@app.post("/api/chat/stream")
async def api_chat_stream(payload: dict = Body(...)):
    """Stream AI conversation response token-by-token using Server-Sent Events (SSE)."""
    command = payload.get("command", "").strip()
    if not command:
        return JSONResponse({"error": "Empty command"}, status_code=400)

    async def event_generator():
        async for chunk in agent.stream_command(command):
            yield f"data: {json.dumps(chunk)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/api/feedback")
async def api_feedback(payload: dict = Body(...)):
    """Record user feedback on agent responses."""
    from services.learning_engine import learning_engine
    command = payload.get("command", "")
    response = payload.get("response", "")
    rating = payload.get("rating", "good")  # good/bad/correction
    comment = payload.get("comment", "")
    result = learning_engine.record_feedback(command, response, rating, comment)
    return JSONResponse(content={"success": True, "feedback_id": result["id"]})

@app.get("/api/learning")
async def api_learning_summary():
    """Get learning stats: mistakes, feedback, suggestions."""
    from services.learning_engine import learning_engine
    return JSONResponse(content=learning_engine.get_learning_summary())

@app.get("/api/learning/mistakes")
async def api_learning_mistakes():
    """Get all unresolved mistakes."""
    from services.learning_engine import learning_engine
    mistakes = [m for m in learning_engine._mistakes if not m.get("resolved")]
    return JSONResponse(content={"mistakes": mistakes[-20:]})

@app.get("/api/learning/suggestions")
async def api_learning_suggestions():
    """Get proactive suggestions."""
    from services.learning_engine import learning_engine
    suggestions = learning_engine.generate_proactive_suggestions()
    return JSONResponse(content={"suggestions": suggestions})

# ── Phase 5: learning flywheel observability ──

@app.get("/api/learning/reward")
async def api_learning_reward():
    """Reward-model stats + what recent feedback says (shapes decisions)."""
    from services.reward_learner import reward_learner
    stats = reward_learner.feedback_stats()
    stats["recent_guidance"] = reward_learner.recent_summary()
    return JSONResponse(content=stats)

@app.get("/api/skills/learned")
async def api_skills_learned():
    """Skills the AI distilled itself from repeated success."""
    from services.skill_learner import SkillLearner
    sl = SkillLearner()
    skills = list(getattr(sl, "_skills", {}).values())
    return JSONResponse(content={"count": len(skills), "skills": skills[-50:]})

@app.get("/api/health/report")
async def api_health_report():
    """Latest self-diagnosis report."""
    from services.self_diagnosis import SelfDiagnosis
    return JSONResponse(content=SelfDiagnosis().get_health_report())

# ── Phase 6: relationship memory (people the AI knows) ──

@app.get("/api/people")
async def api_people_list():
    """Everyone the AI has learned about, most recent first."""
    from services.relationship_memory import relationships
    return JSONResponse(content={"people": relationships.all_people()})

@app.get("/api/people/{person_id:path}")
async def api_person_get(person_id: str):
    """One person's profile: channels, preferences, DND, history."""
    from services.relationship_memory import relationships
    p = relationships.get_person(person_id)
    if not p:
        return JSONResponse(content={"error": "not found"}, status_code=404)
    p = dict(p)
    p["dnd_active"] = relationships.is_dnd(person_id)
    return JSONResponse(content=p)

@app.post("/api/people/{person_id:path}/dnd")
async def api_person_dnd(person_id: str, payload: dict = Body(...)):
    """Set a daily do-not-disturb window: {"start": "22:00", "end": "08:00"}."""
    from services.relationship_memory import relationships
    ok = relationships.set_dnd(person_id, payload.get("start", ""), payload.get("end", ""))
    if not ok:
        return JSONResponse(content={"error": "invalid person or time (HH:MM)"}, status_code=400)
    return JSONResponse(content={"dnd": relationships.get_person(person_id)["dnd"]})

@app.delete("/api/people/{person_id:path}/dnd")
async def api_person_dnd_clear(person_id: str):
    """Clear the do-not-disturb window."""
    from services.relationship_memory import relationships
    return JSONResponse(content={"cleared": relationships.clear_dnd(person_id)})

@app.post("/api/people/{person_id:path}/note")
async def api_person_note(person_id: str, payload: dict = Body(...)):
    """Add a note about a person (evidence-based, e.g. 'prefers voice notes')."""
    from services.relationship_memory import relationships
    ok = relationships.add_note(person_id, payload.get("note", ""))
    if not ok:
        return JSONResponse(content={"error": "person not found"}, status_code=404)
    return JSONResponse(content={"noted": True})

@app.post("/api/people/{person_id:path}/preference")
async def api_person_preference(person_id: str, payload: dict = Body(...)):
    """Set a per-person preference."""
    from services.relationship_memory import relationships
    ok = relationships.set_preference(person_id, payload.get("key", ""), payload.get("value", ""))
    if not ok:
        return JSONResponse(content={"error": "person not found"}, status_code=404)
    return JSONResponse(content={"set": True})

@app.get("/api/memory/overview")
@app.post("/api/memory/overview")
async def api_get_memory_overview():
    """Retrieve full 5-tier living memory brain snapshot."""
    return memory_db.get_memory_overview()

@app.get("/api/memory/facts")
@cached(ttl=30, key_prefix="memory_facts")
async def api_get_memory_facts():
    """Retrieve all persistent facts remembered by Jarvis/Stonic."""
    return {"facts": memory_db.get_all_facts()}

@app.post("/api/memory/facts")
async def api_save_memory_fact(payload: dict = Body(...)):
    """Manually add or update a persistent user fact (with contradiction resolution)."""
    key = payload.get("key", "").strip()
    value = payload.get("value", "").strip()
    category = payload.get("category", "identity")
    if key and value:
        memory_db.save_fact(key, value, category)
        return {"success": True, "key": key, "value": value, "category": category}
    return {"success": False, "error": "Key and value required"}

@app.delete("/api/memory/fact/{key}")
async def api_delete_memory_fact(key: str):
    """Delete a learned fact by key."""
    deleted = memory_db.delete_fact(key)
    return {"success": deleted, "key": key}

@app.post("/api/memory/habit")
async def api_save_memory_habit(payload: dict = Body(...)):
    """Add or update an observed procedural habit."""
    habit_key = payload.get("key", "").strip()
    description = payload.get("description", "").strip()
    category = payload.get("category", "routine")
    if habit_key and description:
        memory_db.save_habit(habit_key, description, category)
        return {"success": True, "key": habit_key, "description": description}
    return {"success": False, "error": "Key and description required"}

@app.delete("/api/memory/habit/{key}")
async def api_delete_memory_habit(key: str):
    """Delete an observed habit."""
    deleted = memory_db.delete_habit(key)
    return {"success": deleted, "key": key}

@app.post("/api/memory/journal")
async def api_save_memory_journal(payload: dict = Body(...)):
    """Add an episodic journal entry."""
    summary = payload.get("summary", "").strip()
    key_events = payload.get("key_events", [])
    sentiment = payload.get("sentiment", "positive")
    if summary:
        memory_db.save_episodic_journal(summary, key_events=key_events, sentiment=sentiment)
        return {"success": True, "summary": summary}
    return {"success": False, "error": "Summary required"}

@app.delete("/api/memory/journal/{id}")
async def api_delete_memory_journal(id: int):
    """Delete an episodic journal entry by ID."""
    deleted = memory_db.delete_episode(id)
    return {"success": deleted, "id": id}

@app.get("/api/memory/history")
async def api_get_memory_history(limit: int = config.limits.DEFAULT_MEMORY_HISTORY_LIMIT):
    """Retrieve persistent conversation history across sessions."""
    return {"history": memory_db.get_recent_history(limit=limit)}

@app.post("/api/memory/absorb-biodata")
async def api_absorb_biodata(payload: dict = Body(...)):
    """Deeply absorb and comprehend user bio-data, daily journal, or lifestyle notes."""
    text = payload.get("text", "").strip()
    if not text:
        return JSONResponse({"success": False, "error": "Text cannot be empty"}, status_code=400)
    
    result = await cognitive_learner.absorb_biodata_deep(text)
    return result

@app.post("/api/memory/clear")
async def api_clear_all_memory(payload: dict = Body(default={})):
    """Completely wipe all memory: facts, habits, journals, emotional history, and conversations."""
    include_conversations = payload.get("include_conversations", True) if isinstance(payload, dict) else True
    memory_db.clear_all_memory(include_conversations=include_conversations)
    return {"success": True, "message": "All memory and conversation records have been cleared."}

# ============================================================
# MEMORY BRAIN 3.0: VAULT, EVOLUTION, FLASHBACKS & SCRATCHPAD
# ============================================================

@app.post("/api/memory/vault/export")
async def api_export_vault(payload: dict = Body(default={})):
    """Create an AES-256 encrypted zero-cloud local backup snapshot of all memories."""
    secret = payload.get("secret")
    result = vault_manager.export_vault(secret=secret)
    return JSONResponse(content=result)

@app.get("/api/memory/vault/list")
async def api_list_vaults():
    """List all available AES-256 encrypted local vault backup snapshots."""
    vaults = vault_manager.list_vaults()
    return JSONResponse(content={"vaults": vaults})

@app.post("/api/memory/vault/restore")
async def api_restore_vault(payload: dict = Body(...)):
    """Restore memory database from a local encrypted snapshot."""
    filename = payload.get("filename")
    if not filename:
        return JSONResponse(content={"success": False, "error": "Filename required"}, status_code=400)
    secret = payload.get("secret")
    result = vault_manager.restore_vault(vault_filename=filename, secret=secret)
    return JSONResponse(content=result)

@app.get("/api/memory/evolution")
async def api_get_memory_evolution(fact_key: Optional[str] = None, limit: int = config.limits.DEFAULT_EVOLUTION_LIMIT):
    """Retrieve history of how facts, beliefs, and tech choices have evolved over time."""
    history = memory_db.get_memory_evolution(fact_key=fact_key, limit=limit)
    return JSONResponse(content={"evolution": history})

@app.get("/api/memory/flashbacks")
async def api_get_flashback_milestones():
    """Check for milestone flashbacks (1 week ago, 1 month, 1 year)."""
    flashbacks = memory_db.check_flashback_milestones()
    return JSONResponse(content={"flashbacks": flashbacks})

@app.get("/api/memory/temporal")
async def api_get_temporal_memories(phrase: str = ""):
    """Search episodic memories by natural time anchors (kal, subah, raat, sunday)."""
    memories = memory_db.search_temporal_memories(phrase)
    return JSONResponse(content={"memories": memories})

@app.get("/api/memory/scratchpad")
async def api_get_scratchpad():
    """Retrieve active working memory dual-buffer scratchpad items."""
    scratchpad = agent.get_working_scratchpad()
    return JSONResponse(content={"scratchpad": scratchpad})

@app.post("/api/memory/scratchpad")
async def api_set_scratchpad(payload: dict = Body(...)):
    """Set a temporary working memory scratchpad item (default 15m TTL)."""
    key = payload.get("key", "").strip()
    value = payload.get("value", "").strip()
    ttl_minutes = payload.get("ttl_minutes", 15)
    if not key or not value:
        return JSONResponse(content={"success": False, "error": "Key and value required"}, status_code=400)
    agent.set_working_scratchpad(key, value, ttl_minutes)
    return JSONResponse(content={"success": True, "key": key, "value": value, "ttl_minutes": ttl_minutes})

@app.delete("/api/memory/scratchpad")
async def api_clear_scratchpad(key: Optional[str] = None):
    """Clear transient working memory scratchpad items."""
    agent.clear_working_scratchpad(key)
    return JSONResponse(content={"success": True, "cleared": key or "all"})


@app.get("/api/stonic/greeting")
@app.post("/api/stonic/greeting")
async def api_stonic_dynamic_greeting(request: Request):
    """
    Generate a 100% dynamic, context-, time-, and memory-aware spontaneous greeting from Stonic.
    Never recites fixed formulas or robotic lines.
    """
    now = datetime.now()
    hour = now.hour
    
    if 5 <= hour < 12:
        period = "Morning"
        time_vibe = "Fresh morning start, coffee or breakfast time, starting the day with enthusiasm"
    elif 12 <= hour < 17:
        period = "Afternoon"
        time_vibe = "Active afternoon, productive work and development session"
    elif 17 <= hour < 22:
        period = "Evening"
        time_vibe = "Pleasant evening, winding down work or relaxed companion conversation"
    else:
        period = "Late Night"
        time_vibe = "Late night quiet hours (night owl session), coding focus or warm companionship before rest"

    user_name = memory_db.get_fact("user_name") or "mere pyare dost"
    profile_summary = memory_db.get_formatted_5tier_profile()
    emotional_trend = memory_db.get_emotional_trend()
    recent_episodes = memory_db.get_recent_episodes(limit=2)
    episode_context = ""
    if recent_episodes:
        ep_lines = [f"  * [{ep.get('date', 'Recent')}]: {ep.get('summary', '')}" for ep in recent_episodes if ep.get("summary")]
        if ep_lines:
            episode_context = "\n- Recent Day Reflections & User Journey:\n" + "\n".join(ep_lines)

    greeting_prompt = f"""You are Stonic, a sweet, warm, affectionate, caring Pakistani female AI companion girl.
You speak with a lovely, articulate, pyari tone in natural Roman Urdu and English.
You are welcoming and greeting the user right now as they open the app or click Start AI.

Current Context:
- Local Time: {now.strftime('%I:%M %p')} ({period})
- Time Context: {time_vibe}
- User's Name: {user_name}
- Emotional Trajectory: {emotional_trend}
{episode_context}
- Living 5-Tier Memory Profile:
{profile_summary}

Rules:
1. NEVER use robotic, formal, or repetitive phrases like "Systems nominal", "How may I assist you", "Ready for commands", "Sir", "Alice reporting".
2. Create a COMPLETELY SPONTANEOUS, fresh, warm greeting (1 to 2 short sentences).
3. Naturally acknowledge the time of day ({period}) and naturally touch upon a relevant habit, project, or mood if appropriate (e.g. if late night and he codes late, mention coding or coffee; if morning, wish a lovely productive day).
4. PROACTIVE RECALL: If there is a recent day reflection or milestone mentioned above (e.g. user worked on a project, had a bug, or felt tired), naturally check in on it like a caring friend (e.g., "Kal aap us task pe kaam kar rahe the, kaisa raha wo?", "Kal raat aap kafi thak gaye the, ab tabiyat kaisi hai?").
5. Tone should feel like a real caring, affectionate female companion/best friend who is genuinely happy to see him.
6. Choose matching emotion: "Happy", "Calm", "Empathetic", "Curious", or "Playful".

Return ONLY JSON:
{{"greeting": "your spontaneous warm 1-2 sentence greeting", "emotion": "Happy|Calm|Empathetic|Playful|Curious"}}"""

    try:
        raw_res = await llm_gateway.generate(greeting_prompt, temperature=0.7)
        if raw_res and '{' in raw_res and '}' in raw_res:
            data = json.loads(raw_res[raw_res.index('{'):raw_res.rindex('}') + 1])
            greeting = data.get("greeting", "").strip()
            emo = data.get("emotion", "Happy").capitalize()
            if greeting:
                return {
                    "success": True,
                    "greeting": greeting,
                    "emotion": emo,
                    "period": period,
                    "user_name": user_name
                }
    except Exception as e:
        print(f"Dynamic greeting generation error: {e}")

    # High-quality dynamic fallbacks (time-aware & name-aware)
    fallback_greetings = {
        "Morning": f"Good morning {user_name}! Umeed hai aapki neend achi rahi hogi aur coffee ready hai. Aaj kis naye task pe rock karna hai?",
        "Afternoon": f"Assalam-o-Alaikum {user_name}! Din kaisa guzar raha hai aapka? Main har waqt aapke sath hoon.",
        "Evening": f"Hey {user_name}! Shaam bakhair. Kahiye, aaj ka din kaisa raha aapka?",
        "Late Night": f"Assalam-o-Alaikum {user_name}! Raat ke {now.strftime('%I:%M')} baj rahe hain, lagta hai aaj bhi late-night coding session on hai! Kaisi chal rahi hai raat?"
    }
    return {
        "success": True,
        "greeting": fallback_greetings.get(period, f"Hey {user_name}! Stonic yahan hai. Kahiye, aaj kaisa mood hai aapka?"),
        "emotion": "Happy" if period != "Late Night" else "Calm",
        "period": period,
        "user_name": user_name
    }

@app.get("/api/stonic/weekly_recap")
async def api_stonic_weekly_recap():
    """Retrieve or synthesize the weekly life story digest from Stonic."""
    recap_data = await memory_db.synthesize_weekly_recap()
    return JSONResponse(content=recap_data)

@app.post("/api/memory/consolidate")
async def api_memory_consolidate():
    """Trigger Memory Brain 4.0 Dream/Sleep Consolidation cycle with smart decay."""
    stats = memory_db.consolidate_memories()
    return JSONResponse(content=stats)

# ============================================================
# MEMORY BRAIN 4.0: HEALTH, SPACED REPETITION & HYBRID SEARCH
# ============================================================

@app.get("/api/memory/health")
async def api_memory_health():
    """Get comprehensive memory health scorecard."""
    health = memory_db.get_memory_health_score()
    return JSONResponse(content=health)

@app.get("/api/memory/spaced-repetition")
async def api_spaced_repetition(limit: int = config.limits.DEFAULT_SPACED_REP_LIMIT):
    """Get facts due for spaced repetition review."""
    items = memory_db.get_facts_for_review(limit=limit)
    return JSONResponse(content={"items": items, "count": len(items)})

@app.post("/api/memory/reinforce/{key}")
async def api_reinforce_memory(key: str, boost: float = 0.2):
    """Manually reinforce a specific memory fact."""
    memory_db.reinforce_fact(key, boost)
    return JSONResponse(content={"success": True, "key": key, "boost": boost})

@app.post("/api/memory/tag-core/{key}")
async def api_tag_core_memory(key: str):
    """Mark a fact as permanent Core Memory (immune to decay)."""
    memory_db.tag_core_memory(key, is_core=True)
    return JSONResponse(content={"success": True, "key": key, "is_core": True})

@app.get("/api/memory/emotional-facts")
async def api_emotional_facts(emotion: str = "Happy", limit: int = config.limits.DEFAULT_EMOTIONAL_FACTS_LIMIT):
    """Get facts bound to a specific emotional state."""
    facts = memory_db.get_emotionally_bound_facts(emotion, limit)
    return JSONResponse(content={"emotion": emotion, "facts": facts})

@app.get("/api/memory/associative-recall")
async def api_associative_recall(query: str = "", depth: int = 2):
    """Multi-hop associative memory recall following knowledge graph."""
    results = memory_db.associative_recall(query, depth=depth)
    return JSONResponse(content={"query": query, "depth": depth, "results": results})

@app.get("/api/chrono/status")
async def api_chrono_status():
    """Get ChronoDaemon proactive care engine status."""
    return JSONResponse(content=chrono_daemon.get_status())

@app.get("/api/memory/vector-stats")
async def api_vector_stats():
    """Get vector search engine statistics."""
    from services.vector_search import get_hybrid_search
    hs = get_hybrid_search()
    return JSONResponse(content=hs.get_stats())

@app.post("/api/memory/hybrid-search")
@app.post("/api/memory/search")
async def api_hybrid_search(payload: dict = Body(...)):
    """Hybrid search combining vector + keyword + graph traversal."""
    query = payload.get("query", "").strip()
    if not query:
        return JSONResponse(content={"error": "Query required"}, status_code=400)
    results = await agent.hybrid_memory_search(query, top_k=payload.get("top_k", 5))
    return JSONResponse(content={"query": query, "results": results})

@app.post("/api/screen/inspect")
async def api_screen_inspect(payload: dict = Body(default={})):
    """Inspect active desktop screen with multimodal vision and return Stonic companion insights."""
    from tools.system_tools import capture_screen
    instruction = payload.get("instruction", "Describe and analyze the screen, identify open windows, and fix any visible errors.")
    res = capture_screen()
    if not res.get("success") or not res.get("bytes"):
        return JSONResponse(content={"success": False, "error": res.get("output", "Screenshot failed")})

    vision_prompt = f"""You are Stonic, an articulate, sweet, caring Pakistani female AI companion and expert tech partner.
The user clicked "Screen Inspect" with instruction: "{instruction}"

Examine this desktop screenshot carefully:
1. Identify the active application / window (e.g. VS Code, Terminal, Browser, Settings, or Desktop).
2. If any error message, bug, exception, stack trace, or red warning is visible, clearly state what the error is and provide the direct solution/fix.
3. If coding or working on a project, provide a smart, encouraging companion insight.
Reply directly in natural Roman Urdu and English with a warm, sharp tone. Avoid raw JSON or technical wrappers."""
    analysis = await llm_gateway.generate_vision(vision_prompt, res.get("bytes"))
    if not analysis:
        analysis = f"Screenshot taken ({res.get('path')}). Screen inspection complete."

    return JSONResponse(content={"success": True, "analysis": analysis, "path": res.get("path")})

# ==========================================
# SOUL ENGINE ENDPOINTS
# ==========================================

@app.get("/api/soul/state")
async def api_soul_state():
    """Get current soul state — mood, relationship depth, personality."""
    soul = get_soul_engine()
    mood = soul.get_current_mood().value
    metrics = soul.get_relationship_metrics()
    personality = soul.get_personality_context_string()
    return JSONResponse(content={
        "mood": mood,
        "relationship": metrics,
        "personality_hints": personality,
        "soul_context": soul.build_soul_context()
    })

@app.get("/api/soul/status")
async def api_soul_status():
    """Soul status for the Settings UI — mood + evolution stage + metrics."""
    soul = get_soul_engine()
    evolution = {}
    try:
        evolution = soul.get_evolution_stage()
    except Exception:
        pass
    return JSONResponse(content={
        "mood": soul.get_current_mood().value,
        "evolution": {
            "stage": evolution.get("stage", 1),
            "stage_name": evolution.get("stage_name", "ACQUAINTANCE"),
            "depth": evolution.get("depth", 0.0),
            "voice_traits": evolution.get("voice_traits", ""),
            "metrics": evolution.get("metrics", {}),
        },
    })

# ==========================================
# SKILLS MANAGER ENDPOINTS
# ==========================================

@app.get("/api/skills")
async def api_list_skills():
    """All skills with stats for the Settings UI."""
    skills = skill_registry.get_all_skills(enabled_only=False)
    return JSONResponse(content={"skills": skills, "total": len(skills)})

@app.post("/api/skills/{name}/toggle")
async def api_toggle_skill(name: str):
    """Enable/disable a skill."""
    skill = skill_registry.get_skill(name)
    if not skill:
        return JSONResponse(content={"success": False, "error": "Skill not found"})
    new_state = not bool(skill.get("enabled", 1))
    try:
        with skill_registry._get_conn() as conn:
            conn.execute("UPDATE skills SET enabled = ? WHERE name = ?", (1 if new_state else 0, name))
            conn.commit()
        return JSONResponse(content={"success": True, "enabled": new_state, "name": name})
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.delete("/api/skills/{name}")
async def api_delete_skill(name: str):
    """Delete a skill permanently."""
    try:
        with skill_registry._get_conn() as conn:
            cur = conn.execute("DELETE FROM skills WHERE name = ?", (name,))
            conn.commit()
        return JSONResponse(content={"success": cur.rowcount > 0, "name": name})
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.post("/api/soul/mood")
async def api_soul_mood(payload: dict = Body(...)):
    """Manually set or update mood."""
    soul = get_soul_engine()
    mood_str = payload.get("mood", "Calm")
    context = payload.get("context", "")
    try:
        new_mood = MoodState(mood_str)
        soul.update_mood(new_mood, context=context)
        return JSONResponse(content={"success": True, "mood": new_mood.value})
    except ValueError:
        return JSONResponse(content={"error": f"Invalid mood: {mood_str}. Valid: {[m.value for m in MoodState]}"}, status_code=400)

@app.get("/api/soul/relationship")
async def api_soul_relationship():
    """Get relationship depth metrics."""
    soul = get_soul_engine()
    metrics = soul.get_relationship_metrics()
    return JSONResponse(content=metrics)

@app.post("/api/soul/bind-emotion")
async def api_soul_bind_emotion(payload: dict = Body(...)):
    """Bind an emotion to a memory fact."""
    soul = get_soul_engine()
    fact_key = payload.get("fact_key", "")
    emotion = payload.get("emotion", "Calm")
    intensity = payload.get("intensity", 0.5)
    context = payload.get("context", "")
    if not fact_key:
        return JSONResponse(content={"error": "fact_key required"}, status_code=400)
    soul.bind_emotion_to_fact(fact_key, emotion, intensity, context)
    return JSONResponse(content={"success": True})

@app.get("/api/soul/emotional-bindings")
async def api_soul_emotional_bindings(fact_key: str = None):
    """Get emotional bindings for facts."""
    soul = get_soul_engine()
    bindings = soul.get_emotional_bindings(fact_key)
    return JSONResponse(content={"bindings": bindings})

# ==========================================
# SKILL REGISTRY ENDPOINTS
# ==========================================

@app.get("/api/skills/analytics")
async def api_skills_analytics():
    """Get skill system analytics."""
    analytics = skill_registry.get_analytics()
    return JSONResponse(content=analytics)

@app.get("/api/skills/top")
async def api_skills_top(limit: int = config.limits.DEFAULT_SKILLS_TOP_LIMIT):
    """Get top used skills."""
    skills = skill_registry.get_top_skills(limit)
    return JSONResponse(content={"skills": skills})

@app.get("/api/skills/suggestions")
async def api_skills_suggestions():
    """Get contextual skill suggestions."""
    suggestions = skill_registry.suggest_contextual_skills()
    return JSONResponse(content={"suggestions": suggestions})

@app.post("/api/skills/teach")
async def api_skills_teach(payload: dict = Body(...)):
    """Teach Stonic a new skill."""
    name = payload.get("name", "").strip()
    trigger_phrase = payload.get("trigger_phrase", "").strip()
    action_steps = payload.get("steps", [])
    description = payload.get("description", "")
    if not name or not trigger_phrase:
        return JSONResponse(content={"error": "name and trigger_phrase required"}, status_code=400)
    success = skill_registry.teach_skill(name, trigger_phrase, action_steps, description)
    return JSONResponse(content={"success": success, "skill_name": name})

@app.post("/api/skills/chain")
async def api_skills_chain(payload: dict = Body(...)):
    """Create a skill chain."""
    chain_name = payload.get("chain_name", "").strip()
    steps = payload.get("steps", [])
    trigger_patterns = payload.get("trigger_patterns", [])
    description = payload.get("description", "")
    if not chain_name or not steps:
        return JSONResponse(content={"error": "chain_name and steps required"}, status_code=400)
    success = skill_registry.create_skill_chain(chain_name, steps, trigger_patterns, description)
    return JSONResponse(content={"success": success, "chain_name": chain_name})

@app.get("/api/skills/chains")
async def api_skills_chains():
    """List all skill chains."""
    chains = skill_registry.get_skill_chains()
    return JSONResponse(content={"chains": chains})

@app.get("/api/skills/user-taught")
async def api_skills_user_taught():
    """Get all user-taught skills."""
    skills = skill_registry.get_user_taught_skills()
    return JSONResponse(content={"skills": skills})

# ==========================================
# PHONE CONTROL ENDPOINTS
# ==========================================

@app.get("/api/phone/status")
async def api_phone_status():
    """Get comprehensive phone status."""
    status = network_bridge.get_phone_status()
    return JSONResponse(content=status)

@app.get("/api/phone/methods")
async def api_phone_methods():
    """Get available connection methods."""
    methods = network_bridge.get_connection_methods()
    return JSONResponse(content={"methods": methods})

@app.get("/api/phone/bridge")
async def api_phone_bridge():
    """Get network bridge status."""
    status = network_bridge.get_status()
    return JSONResponse(content=status)

@app.post("/api/phone/connect")
async def api_phone_connect(payload: dict = Body(...)):
    """Connect to phone via USB/WiFi/Tailscale."""
    mode = payload.get("mode", "auto")
    phone_ip = payload.get("ip")
    port = payload.get("port", config.defaults.ADB_DEFAULT_PORT)

    if mode == "usb":
        result = network_bridge.connect_usb()
    elif mode == "wifi":
        result = network_bridge.connect_wifi(phone_ip, port)
    elif mode == "tailscale":
        result = network_bridge.connect_tailscale()
    elif mode == "auto":
        result = network_bridge.connect_auto()
    else:
        return JSONResponse(content={"error": f"Unknown mode: {mode}"}, status_code=400)

    return JSONResponse(content=result)

@app.post("/api/phone/disconnect")
async def api_phone_disconnect():
    """Disconnect from phone."""
    result = network_bridge.disconnect()
    return JSONResponse(content=result)

@app.post("/api/phone/tap")
async def api_phone_tap(payload: dict = Body(...)):
    """Tap on phone screen at percentage coordinates."""
    x = payload.get("x", 0.5)
    y = payload.get("y", 0.5)
    result = network_bridge.remote_tap(x, y)
    return JSONResponse(content=result)

@app.post("/api/phone/swipe")
async def api_phone_swipe(payload: dict = Body(...)):
    """Swipe on phone screen."""
    x1 = payload.get("x1_pct", payload.get("x1", 0.5))
    y1 = payload.get("y1_pct", payload.get("y1", 0.2))
    x2 = payload.get("x2_pct", payload.get("x2", 0.5))
    y2 = payload.get("y2_pct", payload.get("y2", 0.8))
    duration = payload.get("duration", 300)
    if hasattr(agent, "adb_tools") and agent.adb_tools and 'send_swipe_input' in agent.adb_tools:
        try:
            res = await asyncio.to_thread(agent.adb_tools['send_swipe_input'], x1, y1, x2, y2, duration)
            if res.get("success"):
                return res
        except Exception:
            pass
    result = network_bridge.remote_swipe(x1, y1, x2, y2, duration)
    return JSONResponse(content=result)

@app.post("/api/phone/type")
async def api_phone_type(payload: dict = Body(...)):
    """Type text on phone."""
    text = payload.get("text", "")
    if not text:
        return JSONResponse(content={"error": "text required"}, status_code=400)
    result = network_bridge.remote_type(text)
    return JSONResponse(content=result)

@app.post("/api/phone/key")
async def api_phone_key(payload: dict = Body(...)):
    """Send key event to phone (back, home, volume_up, etc)."""
    key = payload.get("key", "back")
    result = network_bridge.remote_key(key)
    return JSONResponse(content=result)

@app.post("/api/phone/shell")
async def api_phone_shell(payload: dict = Body(...)):
    """Execute shell command on phone."""
    command = payload.get("command", "")
    if not command:
        return JSONResponse(content={"error": "command required"}, status_code=400)
    result = network_bridge.remote_shell(command)
    return JSONResponse(content=result)

@app.post("/api/phone/notify")
async def api_phone_notify(payload: dict = Body(...)):
    """Send notification to phone."""
    title = payload.get("title", "Jarvis")
    message = payload.get("message", "")
    result = network_bridge.send_notification(title, message)
    return JSONResponse(content=result)

# Screen Mirror

@app.get("/api/phone/mirror/status")
async def api_mirror_status():
    """Get screen mirror status."""
    status = screen_mirror.get_status()
    return JSONResponse(content=status)

@app.post("/api/phone/mirror/start")
async def api_mirror_start(payload: dict = Body(...)):
    """Start screen mirroring."""
    quality = payload.get("quality", "medium")
    fps = payload.get("fps", 30)
    result = screen_mirror.start_stream(quality, fps)
    return JSONResponse(content=result)

@app.post("/api/phone/mirror/stop")
async def api_mirror_stop():
    """Stop screen mirroring."""
    result = screen_mirror.stop_stream()
    return JSONResponse(content=result)

@app.get("/api/phone/mirror/snapshot")
async def api_mirror_snapshot():
    """Get single screenshot snapshot."""
    result = screen_mirror.get_snapshot()
    return JSONResponse(content=result)

# Notification Relay

@app.get("/api/phone/relay/status")
async def api_relay_status():
    """Get notification relay status."""
    status = notification_relay.get_status()
    return JSONResponse(content=status)

@app.get("/api/phone/relay/history")
async def api_relay_history(request: Request):
    """Get notification history."""
    limit = request.query_params.get("limit", config.limits.DEFAULT_RELAY_HISTORY_LIMIT)
    history = notification_relay.get_history(int(limit))
    return JSONResponse(content={"history": history})

@app.post("/api/phone/relay/filter")
async def api_relay_filter(payload: dict = Body(...)):
    """Add/remove app from notification filter."""
    action = payload.get("action", "add")
    app = payload.get("app", "")
    if not app:
        return JSONResponse(content={"error": "app name required"}, status_code=400)
    if action == "add":
        result = notification_relay.add_filter(app)
    elif action == "remove":
        result = notification_relay.remove_filter(app)
    else:
        return JSONResponse(content={"error": f"Unknown action: {action}"}, status_code=400)
    return JSONResponse(content=result)

@app.post("/api/phone/relay/clear")
async def api_relay_clear():
    """Clear notification history."""
    notification_relay.clear_history()
    return JSONResponse(content={"success": True})

# ==========================================
# CAMERA & SCREEN ACCESS ENDPOINTS
# ==========================================

@app.get("/api/camera/status")
async def api_camera_status():
    """Get camera service status."""
    status = camera_service.get_status()
    return JSONResponse(content=status)

@app.get("/api/camera/info")
async def api_camera_info():
    """Get camera device info."""
    info = camera_service.get_camera_info()
    return JSONResponse(content=info)

@app.post("/api/camera/capture")
async def api_camera_capture():
    """Capture single frame from webcam."""
    result = camera_service.capture_frame()
    return JSONResponse(content=result)

@app.post("/api/camera/analyze")
async def api_camera_analyze():
    """Capture frame for Stonic analysis."""
    result = camera_service.capture_for_analysis()
    return JSONResponse(content=result)

@app.post("/api/camera/detect-faces")
async def api_camera_detect_faces():
    """Detect faces in captured frame."""
    result = camera_service.detect_faces()
    return JSONResponse(content=result)

@app.post("/api/camera/set")
async def api_camera_set(payload: dict = Body(...)):
    """Switch camera device."""
    index = payload.get("index", 0)
    result = camera_service.set_camera(index)
    return JSONResponse(content=result)

@app.post("/api/camera/browser-capture")
async def api_camera_browser_capture(payload: dict = Body(...)):
    """Capture frame from browser camera (base64 image)."""
    image_data = payload.get("image", "")
    if not image_data:
        return JSONResponse(content={"success": False, "output": "No image data provided"})
    result = camera_service.capture_from_browser(image_data)
    return JSONResponse(content=result)

@app.get("/api/camera/available")
async def api_camera_available():
    """Get list of all available cameras."""
    cameras = camera_service.get_available_cameras()
    return JSONResponse(content={"success": True, "cameras": cameras})

@app.post("/api/camera/browser-mode")
async def api_camera_browser_mode(payload: dict = Body(...)):
    """Toggle browser camera mode."""
    enabled = payload.get("enabled", True)
    result = camera_service.set_browser_mode(enabled)
    return JSONResponse(content=result)

@app.get("/api/screen/status")
async def api_screen_status():
    """Get screen capture service status."""
    status = screen_capture.get_status()
    return JSONResponse(content=status)

@app.get("/api/screen/info")
async def api_screen_info():
    """Get screen resolution and monitor info."""
    info = screen_capture.get_screen_info()
    return JSONResponse(content=info)

@app.post("/api/screen/capture")
async def api_screen_capture_full():
    """Capture full desktop screenshot."""
    result = screen_capture.capture_full_screen()
    return JSONResponse(content=result)

@app.post("/api/screen/capture-region")
async def api_screen_capture_region(payload: dict = Body(...)):
    """Capture specific screen region."""
    x = payload.get("x", 0)
    y = payload.get("y", 0)
    width = payload.get("width", 800)
    height = payload.get("height", 600)
    result = screen_capture.capture_region(x, y, width, height)
    return JSONResponse(content=result)

@app.get("/api/screen/active-window")
async def api_screen_active_window():
    """Get active window title."""
    title = screen_capture.get_active_window_title()
    return JSONResponse(content={"title": title})

@app.post("/api/screen/auto-capture")
async def api_screen_auto_capture(payload: dict = Body(...)):
    """Enable/disable auto screen capture."""
    enabled = payload.get("enabled", False)
    interval = payload.get("interval", 5.0)
    result = screen_capture.set_auto_capture(enabled, interval)
    return JSONResponse(content=result)

@app.post("/api/stonic/see-screen")
async def api_stonic_see_screen():
    """Capture screen and send to Stonic for analysis."""
    result = screen_capture.capture_full_screen()
    if result["success"]:
        return JSONResponse(content={
            "success": True,
            "frame": result["frame"],
            "message": "Screen captured. Send to Gemini for analysis.",
            "active_window": screen_capture.get_active_window_title(),
        })
    return JSONResponse(content=result)

@app.post("/api/stonic/see-camera")
async def api_stonic_see_camera(payload: dict = Body(default={})):
    """Capture camera and send to Gemini for visual analysis."""
    # Accept image from browser camera or capture from server camera
    image_payload = payload.get("image") if isinstance(payload, dict) else None

    if image_payload:
        frame_b64 = image_payload
    else:
        result = camera_service.capture_for_analysis()
        if not result["success"]:
            return JSONResponse(content=result)
        frame_b64 = result.get("frame", "")

    if not frame_b64:
        return JSONResponse(content={"success": False, "output": "No frame captured"})

    # Strip data URL prefix for Gemini
    if "," in frame_b64:
        frame_b64 = frame_b64.split(",", 1)[1]

    try:
        import google.generativeai as genai
        from services.config import config as _cfg
        api_key = _cfg.api_keys.GEMINI_API_KEY
        if not api_key:
            return JSONResponse(content={"success": False, "output": "No Gemini API key configured"})

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.0-flash")

        import base64 as _b64
        image_bytes = _b64.b64decode(frame_b64)
        image_part = {"mime_type": "image/jpeg", "data": image_bytes}

        response = model.generate_content([
            "You are Stonic AI. Analyze this camera image. Identify any objects, people, animals, text, or notable things visible. Be concise — 1-2 sentences in mixed Urdu/English style like a friendly AI assistant. If someone is present, describe them briefly.",
            image_part
        ])

        analysis = response.text.strip()
        camera_service._last_mood = analysis[:80]

        return JSONResponse(content={
            "success": True,
            "output": analysis,
        })
    except Exception as e:
        return JSONResponse(content={"success": False, "output": f"Analysis error: {str(e)}"})

# ==========================================
# WHATSAPP AUTOMATION ENDPOINTS
# ==========================================

@app.get("/api/whatsapp/status")
async def api_whatsapp_status():
    """Get WhatsApp automation status."""
    status = whatsapp.get_status()
    return JSONResponse(content=status)

# ==========================================
# DESKTOP CONTROL ENDPOINTS (mouse/keyboard)
# ==========================================

@app.post("/api/desktop/click")
async def api_desktop_click(payload: dict = Body(...)):
    x = payload.get("x", 0)
    y = payload.get("y", 0)
    button = payload.get("button", "left")
    from services.desktop_automation import DesktopAutomation
    result = DesktopAutomation().click_at(x, y, button)
    return JSONResponse(content=result)

@app.post("/api/desktop/type")
async def api_desktop_type(payload: dict = Body(...)):
    text = payload.get("text", "")
    from services.desktop_automation import DesktopAutomation
    result = DesktopAutomation().type_text(text)
    return JSONResponse(content=result)

@app.post("/api/desktop/key")
async def api_desktop_key(payload: dict = Body(...)):
    key = payload.get("key", "")
    from services.desktop_automation import DesktopAutomation
    result = DesktopAutomation().press_key(key)
    return JSONResponse(content=result)

@app.post("/api/desktop/hotkey")
async def api_desktop_hotkey(payload: dict = Body(...)):
    keys = payload.get("keys", [])
    from services.desktop_automation import DesktopAutomation
    result = DesktopAutomation().hotkey(keys)
    return JSONResponse(content=result)

@app.post("/api/desktop/scroll")
async def api_desktop_scroll(payload: dict = Body(...)):
    direction = payload.get("direction", "down")
    amount = payload.get("amount", 5)
    from services.desktop_automation import DesktopAutomation
    result = DesktopAutomation().scroll(direction, amount)
    return JSONResponse(content=result)

@app.post("/api/desktop/mouse")
async def api_desktop_mouse(payload: dict = Body(...)):
    x = payload.get("x", 0)
    y = payload.get("y", 0)
    from services.desktop_automation import DesktopAutomation
    result = DesktopAutomation().move_mouse(x, y)
    return JSONResponse(content=result)

@app.post("/api/desktop/screenshot")
async def api_desktop_screenshot():
    from services.desktop_automation import DesktopAutomation
    result = DesktopAutomation().take_screenshot()
    return JSONResponse(content=result)

@app.post("/api/whatsapp/send")
async def api_whatsapp_send(payload: dict = Body(...)):
    """Send WhatsApp message."""
    phone = payload.get("phone", "")
    message = payload.get("message", "")
    if not phone or not message:
        return JSONResponse(content={"error": "phone and message required"}, status_code=400)
    result = whatsapp.send_message(phone, message)
    return JSONResponse(content=result)

@app.post("/api/whatsapp/open")
async def api_whatsapp_open(payload: dict = Body(...)):
    """Open WhatsApp chat."""
    phone = payload.get("phone")
    name = payload.get("name")
    result = whatsapp.open_chat(phone=phone, name=name)
    return JSONResponse(content=result)

@app.get("/api/whatsapp/notifications")
async def api_whatsapp_notifications(request: Request):
    """Read WhatsApp notifications."""
    limit = request.query_params.get("limit", config.limits.DEFAULT_WHATSAPP_NOTIF_LIMIT)
    result = whatsapp.read_notifications(int(limit))
    return JSONResponse(content=result)

@app.get("/api/whatsapp/last-message")
async def api_whatsapp_last_message():
    """Get last WhatsApp message."""
    result = whatsapp.get_last_message()
    return JSONResponse(content=result)

@app.get("/api/whatsapp/history")
async def api_whatsapp_history(request: Request):
    """Get WhatsApp chat history."""
    phone = request.query_params.get("phone")
    limit = request.query_params.get("limit", config.limits.DEFAULT_WHATSAPP_HISTORY_LIMIT)
    history = whatsapp.get_chat_history(phone=phone, limit=int(limit))
    return JSONResponse(content={"history": history})

@app.post("/api/whatsapp/contact")
async def api_whatsapp_contact(payload: dict = Body(...)):
    """Save contact for quick access."""
    name = payload.get("name", "")
    phone = payload.get("phone", "")
    if not name or not phone:
        return JSONResponse(content={"error": "name and phone required"}, status_code=400)
    result = whatsapp.save_contact(name, phone)
    return JSONResponse(content=result)

@app.get("/api/whatsapp/contacts")
async def api_whatsapp_contacts():
    """List saved contacts."""
    result = whatsapp.list_contacts()
    return JSONResponse(content=result)

@app.post("/api/whatsapp/command")
async def api_whatsapp_command(payload: dict = Body(...)):
    """Parse natural language WhatsApp command."""
    text = payload.get("text", "")
    if not text:
        return JSONResponse(content={"error": "text required"}, status_code=400)
    result = whatsapp.parse_command(text)
    if result:
        if result["action"] == "send":
            send_result = whatsapp.send_message(result["phone"], result["message"])
            return JSONResponse(content={"parsed": result, "result": send_result})
        elif result["action"] == "open":
            open_result = whatsapp.open_chat(phone=result.get("phone"), name=result.get("name"))
            return JSONResponse(content={"parsed": result, "result": open_result})
        elif result["action"] == "reminder":
            reminder_result = reminder_service.create_reminder(
                result["phone"], result["message"], result["time"], contact_name=result.get("name", "")
            )
            return JSONResponse(content={"parsed": result, "result": reminder_result})
    return JSONResponse(content={"error": "Could not parse command"}, status_code=400)

# ==========================================
# REMINDER ENDPOINTS
# ==========================================

@app.get("/api/reminders/status")
async def api_reminders_status():
    """Get reminder service status."""
    status = reminder_service.get_status()
    return JSONResponse(content=status)

@app.get("/api/reminders/pending")
async def api_reminders_pending():
    """Get all pending reminders."""
    reminders = reminder_service.get_pending()
    return JSONResponse(content={"reminders": reminders})

@app.get("/api/reminders/upcoming")
async def api_reminders_upcoming(request: Request):
    """Get reminders due in next 24 hours."""
    hours = request.query_params.get("hours", 24)
    reminders = reminder_service.get_upcoming(int(hours))
    return JSONResponse(content={"reminders": reminders})

@app.post("/api/reminders/create")
async def api_reminders_create(payload: dict = Body(...)):
    """Create a reminder."""
    phone = payload.get("phone", "")
    message = payload.get("message", "")
    remind_at = payload.get("time", "")
    contact_name = payload.get("contact_name", "")
    recurring = payload.get("recurring")

    if not phone or not message or not remind_at:
        return JSONResponse(content={"error": "phone, message, and time required"}, status_code=400)

    result = reminder_service.create_reminder(phone, message, remind_at, contact_name=contact_name, recurring=recurring)
    return JSONResponse(content=result)

@app.post("/api/reminders/cancel")
async def api_reminders_cancel(payload: dict = Body(...)):
    """Cancel a reminder."""
    reminder_id = payload.get("id", "")
    if not reminder_id:
        return JSONResponse(content={"error": "reminder id required"}, status_code=400)
    result = reminder_service.cancel(reminder_id)
    return JSONResponse(content=result)

@app.post("/api/reminders/cancel-all")
async def api_reminders_cancel_all():
    """Cancel all pending reminders."""
    result = reminder_service.cancel_all()
    return JSONResponse(content=result)

@app.post("/api/reminders/natural")
async def api_reminders_natural(payload: dict = Body(...)):
    """Create reminder from natural language."""
    text = payload.get("text", "")
    if not text:
        return JSONResponse(content={"error": "text required"}, status_code=400)
    result = reminder_service.parse_and_create(text, whatsapp)
    return JSONResponse(content=result)

# ==========================================
# DESKTOP AUTOMATION ENDPOINTS
# ==========================================

@app.get("/api/desktop/status")
async def api_desktop_status():
    """Get desktop automation status."""
    info = desktop.get_system_info()
    return JSONResponse(content=info)

@app.post("/api/desktop/command")
async def api_desktop_command(payload: dict = Body(...)):
    """Run any shell command."""
    cmd = payload.get("command", "")
    if not cmd:
        return JSONResponse(content={"error": "command required"}, status_code=400)
    result = desktop.run_command(cmd)
    return JSONResponse(content=result)

@app.post("/api/desktop/file/read")
async def api_desktop_file_read(payload: dict = Body(...)):
    """Read file contents."""
    path = payload.get("path", "")
    if not path:
        return JSONResponse(content={"error": "path required"}, status_code=400)
    result = desktop.read_file(path)
    return JSONResponse(content=result)

@app.post("/api/desktop/file/write")
async def api_desktop_file_write(payload: dict = Body(...)):
    """Write to file."""
    path = payload.get("path", "")
    content = payload.get("content", "")
    append = payload.get("append", False)
    if not path:
        return JSONResponse(content={"error": "path required"}, status_code=400)
    result = desktop.write_file(path, content, append)
    return JSONResponse(content=result)

@app.post("/api/desktop/file/create")
async def api_desktop_file_create(payload: dict = Body(...)):
    """Create a new file."""
    path = payload.get("path", "")
    content = payload.get("content", "")
    if not path:
        return JSONResponse(content={"error": "path required"}, status_code=400)
    result = desktop.create_file(path, content)
    return JSONResponse(content=result)

@app.post("/api/desktop/file/delete")
async def api_desktop_file_delete(payload: dict = Body(...)):
    """Delete a file or folder."""
    path = payload.get("path", "")
    if not path:
        return JSONResponse(content={"error": "path required"}, status_code=400)
    result = desktop.delete_file(path)
    return JSONResponse(content=result)

@app.post("/api/desktop/file/move")
async def api_desktop_file_move(payload: dict = Body(...)):
    """Move/rename a file."""
    source = payload.get("source", "")
    destination = payload.get("destination", "")
    if not source or not destination:
        return JSONResponse(content={"error": "source and destination required"}, status_code=400)
    result = desktop.move_file(source, destination)
    return JSONResponse(content=result)

@app.post("/api/desktop/file/copy")
async def api_desktop_file_copy(payload: dict = Body(...)):
    """Copy a file."""
    source = payload.get("source", "")
    destination = payload.get("destination", "")
    if not source or not destination:
        return JSONResponse(content={"error": "source and destination required"}, status_code=400)
    result = desktop.copy_file(source, destination)
    return JSONResponse(content=result)

@app.post("/api/desktop/folder/create")
async def api_desktop_folder_create(payload: dict = Body(...)):
    """Create a directory."""
    path = payload.get("path", "")
    if not path:
        return JSONResponse(content={"error": "path required"}, status_code=400)
    result = desktop.create_folder(path)
    return JSONResponse(content=result)

@app.post("/api/desktop/folder/list")
async def api_desktop_folder_list(payload: dict = Body(...)):
    """List folder contents."""
    path = payload.get("path", "~")
    show_hidden = payload.get("show_hidden", False)
    result = desktop.list_folder(path, show_hidden)
    return JSONResponse(content=result)

@app.post("/api/desktop/folder/search")
async def api_desktop_folder_search(payload: dict = Body(...)):
    """Search for files."""
    path = payload.get("path", "~")
    pattern = payload.get("pattern", "*")
    result = desktop.search_files(path, pattern)
    return JSONResponse(content=result)

@app.post("/api/desktop/browser/open")
async def api_desktop_browser_open(payload: dict = Body(...)):
    """Open URL in browser."""
    url = payload.get("url", "")
    if not url:
        return JSONResponse(content={"error": "url required"}, status_code=400)
    result = desktop.open_url(url)
    return JSONResponse(content=result)

@app.post("/api/desktop/app/open")
async def api_desktop_app_open(payload: dict = Body(...)):
    """Open an application."""
    app_name = payload.get("app", "")
    if not app_name:
        return JSONResponse(content={"error": "app name required"}, status_code=400)
    result = desktop.open_app(app_name)
    return JSONResponse(content=result)

@app.post("/api/desktop/app/close")
async def api_desktop_app_close(payload: dict = Body(...)):
    """Close an application."""
    app_name = payload.get("app", "")
    if not app_name:
        return JSONResponse(content={"error": "app name required"}, status_code=400)
    result = desktop.close_app(app_name)
    return JSONResponse(content=result)

@app.get("/api/desktop/windows")
async def api_desktop_windows():
    """List open windows."""
    result = desktop.list_windows()
    return JSONResponse(content=result)

@app.post("/api/desktop/clipboard/get")
async def api_desktop_clipboard_get():
    """Get clipboard content."""
    result = desktop.get_clipboard()
    return JSONResponse(content=result)

@app.post("/api/desktop/clipboard/set")
async def api_desktop_clipboard_set(payload: dict = Body(...)):
    """Set clipboard content."""
    text = payload.get("text", "")
    result = desktop.set_clipboard(text)
    return JSONResponse(content=result)

@app.post("/api/desktop/volume")
async def api_desktop_volume(payload: dict = Body(...)):
    """Set volume."""
    percent = payload.get("percent", 50)
    result = desktop.set_volume(percent)
    return JSONResponse(content=result)

@app.get("/api/desktop/volume")
async def api_desktop_volume_get():
    """Get volume."""
    result = desktop.get_volume()
    return JSONResponse(content=result)

@app.post("/api/desktop/processes")
async def api_desktop_processes(payload: dict = Body(...)):
    """Get running processes."""
    limit = payload.get("limit", config.limits.DEFAULT_PROCESS_LIMIT)
    result = desktop.get_processes(limit)
    return JSONResponse(content=result)

@app.post("/api/desktop/process/kill")
async def api_desktop_process_kill(payload: dict = Body(...)):
    """Kill a process."""
    pid = payload.get("pid")
    name = payload.get("name")
    result = desktop.kill_process(pid, name)
    return JSONResponse(content=result)

# ==========================================
# BROWSER AUTOMATION ENDPOINTS
# ==========================================

@app.get("/api/browser/profiles")
async def api_browser_profiles():
    """List Chrome profiles."""
    result = browser.get_chrome_profiles()
    return JSONResponse(content=result)

@app.post("/api/browser/profile/open")
async def api_browser_profile_open(payload: dict = Body(...)):
    """Open Chrome with specific profile."""
    profile = payload.get("profile", "Default")
    url = payload.get("url", "")
    result = browser.open_chrome_profile(profile, url)
    return JSONResponse(content=result)

@app.post("/api/browser/open")
async def api_browser_open(payload: dict = Body(...)):
    """Open URL in browser."""
    url = payload.get("url", "")
    if not url:
        return JSONResponse(content={"error": "url required"}, status_code=400)
    result = browser.open_website(url)
    return JSONResponse(content=result)

@app.post("/api/browser/tab/new")
async def api_browser_tab_new(payload: dict = Body(...)):
    """Open new tab."""
    url = payload.get("url", "")
    result = browser.open_new_tab(url)
    return JSONResponse(content=result)

@app.post("/api/browser/tab/close")
async def api_browser_tab_close():
    """Close current tab."""
    result = browser.close_current_tab()
    return JSONResponse(content=result)

@app.post("/api/browser/tab/switch")
async def api_browser_tab_switch(payload: dict = Body(...)):
    """Switch to tab number."""
    tab = payload.get("tab", 1)
    result = browser.switch_tab(tab)
    return JSONResponse(content=result)

@app.post("/api/browser/tab/next")
async def api_browser_tab_next():
    """Switch to next tab."""
    result = browser.next_tab()
    return JSONResponse(content=result)

@app.post("/api/browser/tab/previous")
async def api_browser_tab_previous():
    """Switch to previous tab."""
    result = browser.previous_tab()
    return JSONResponse(content=result)

@app.post("/api/browser/window/new")
async def api_browser_window_new(payload: dict = Body(...)):
    """Open new window."""
    url = payload.get("url", "")
    result = browser.new_window(url)
    return JSONResponse(content=result)

@app.post("/api/browser/close-all")
async def api_browser_close_all():
    """Close all Chrome tabs."""
    result = browser.close_all_tabs()
    return JSONResponse(content=result)

@app.post("/api/browser/bookmarks")
async def api_browser_bookmarks():
    """Get Chrome bookmarks."""
    result = browser.get_chrome_bookmarks()
    return JSONResponse(content=result)

@app.post("/api/browser/bookmarks/search")
async def api_browser_bookmarks_search(payload: dict = Body(...)):
    """Search bookmarks."""
    query = payload.get("query", "")
    if not query:
        return JSONResponse(content={"error": "query required"}, status_code=400)
    result = browser.search_bookmarks(query)
    return JSONResponse(content=result)

@app.post("/api/browser/history")
async def api_browser_history(payload: dict = Body(...)):
    """Get browsing history."""
    limit = payload.get("limit", config.limits.DEFAULT_BROWSER_HISTORY_LIMIT)
    result = browser.get_chrome_history(limit)
    return JSONResponse(content=result)

# ==========================================
# EMAIL ENDPOINTS
# ==========================================

@app.post("/api/email/compose")
async def api_email_compose(payload: dict = Body(...)):
    """Open Gmail compose with pre-filled fields."""
    to = payload.get("to", "")
    subject = payload.get("subject", "")
    body = payload.get("body", "")
    if not to:
        return JSONResponse(content={"error": "to required"}, status_code=400)
    result = browser.compose_email_gmail(to, subject, body)
    return JSONResponse(content=result)

@app.post("/api/email/send")
async def api_email_send(payload: dict = Body(...)):
    """Send email via Gmail."""
    to = payload.get("to", "")
    subject = payload.get("subject", "")
    body = payload.get("body", "")
    if not to:
        return JSONResponse(content={"error": "to required"}, status_code=400)
    result = browser.send_email_gmail(to, subject, body)
    return JSONResponse(content=result)

# ==========================================
# WHATSAPP BROWSER ENDPOINTS
# ==========================================

@app.post("/api/whatsapp/web")
async def api_whatsapp_web():
    """Open WhatsApp Web."""
    result = browser.open_whatsapp_web()
    return JSONResponse(content=result)

@app.post("/api/whatsapp/chat")
async def api_whatsapp_chat(payload: dict = Body(...)):
    """Open WhatsApp chat with contact."""
    phone = payload.get("phone", "")
    name = payload.get("name", "")
    result = browser.open_whatsapp_chat(phone, name)
    return JSONResponse(content=result)

# ==========================================
# QUICK WEBSITES ENDPOINTS
# ==========================================

@app.post("/api/web/youtube")
async def api_web_youtube(payload: dict = Body(...)):
    """Open YouTube."""
    search = payload.get("search", "")
    result = browser.open_youtube(search)
    return JSONResponse(content=result)

@app.post("/api/web/google")
async def api_web_google(payload: dict = Body(...)):
    """Google search."""
    query = payload.get("query", "")
    result = browser.search_google(query)
    return JSONResponse(content=result)

@app.post("/api/web/gmail")
async def api_web_gmail():
    """Open Gmail."""
    result = browser.open_gmail()
    return JSONResponse(content=result)

@app.post("/api/web/github")
async def api_web_github():
    """Open GitHub."""
    result = browser.open_github()
    return JSONResponse(content=result)

@app.post("/api/web/chatgpt")
async def api_web_chatgpt():
    """Open ChatGPT."""
    result = browser.open_chatgpt()
    return JSONResponse(content=result)

@app.post("/api/web/twitter")
async def api_web_twitter():
    """Open Twitter."""
    result = browser.open_twitter()
    return JSONResponse(content=result)

@app.post("/api/web/facebook")
async def api_web_facebook():
    """Open Facebook."""
    result = browser.open_facebook()
    return JSONResponse(content=result)

@app.post("/api/web/instagram")
async def api_web_instagram():
    """Open Instagram."""
    result = browser.open_instagram()
    return JSONResponse(content=result)

@app.post("/api/web/linkedin")
async def api_web_linkedin():
    """Open LinkedIn."""
    result = browser.open_linkedin()
    return JSONResponse(content=result)

@app.post("/api/web/drive")
async def api_web_drive():
    """Open Google Drive."""
    result = browser.open_drive()
    return JSONResponse(content=result)

@app.post("/api/web/calendar")
async def api_web_calendar():
    """Open Google Calendar."""
    result = browser.open_calendar()
    return JSONResponse(content=result)

@app.post("/api/web/docs")
async def api_web_docs():
    """Open Google Docs."""
    result = browser.open_docs()
    return JSONResponse(content=result)

@app.post("/api/web/maps")
async def api_web_maps(payload: dict = Body(...)):
    """Open Google Maps."""
    query = payload.get("query", "")
    result = browser.open_maps(query)
    return JSONResponse(content=result)

@app.post("/api/web/translate")
async def api_web_translate(payload: dict = Body(...)):
    """Open Google Translate."""
    text = payload.get("text", "")
    result = browser.open_translate(text)
    return JSONResponse(content=result)

# ==========================================
# AUTO AGENT ENDPOINTS
# ==========================================

@app.get("/api/auto/status")
async def api_auto_status():
    """Get auto agent status."""
    result = auto_agent.get_status()
    return JSONResponse(content=result)

@app.post("/api/auto/start")
async def api_auto_start():
    """Start auto monitoring."""
    result = auto_agent.start_monitoring()
    return JSONResponse(content=result)

@app.post("/api/auto/stop")
async def api_auto_stop():
    """Stop auto monitoring."""
    result = auto_agent.stop_monitoring()
    return JSONResponse(content=result)

@app.get("/api/auto/emails/pending")
async def api_auto_emails_pending():
    """Get pending emails."""
    result = auto_agent.check_new_emails()
    return JSONResponse(content=result)

@app.get("/api/auto/whatsapp/pending")
async def api_auto_whatsapp_pending():
    """Get pending WhatsApp messages."""
    result = auto_agent.check_whatsapp_messages()
    return JSONResponse(content=result)

@app.post("/api/auto/email/reply")
async def api_auto_email_reply(payload: dict = Body(...)):
    """Auto-reply to email."""
    to = payload.get("to", "")
    subject = payload.get("subject", "")
    body = payload.get("body", "")
    reply = payload.get("reply", "")
    if not to or not reply:
        return JSONResponse(content={"error": "to and reply required"}, status_code=400)
    result = auto_agent.auto_reply_email(to, subject, body, reply)
    return JSONResponse(content=result)

@app.post("/api/auto/whatsapp/reply")
async def api_auto_whatsapp_reply(payload: dict = Body(...)):
    """Auto-reply to WhatsApp message."""
    phone = payload.get("phone", "")
    message = payload.get("message", "")
    reply = payload.get("reply", "")
    if not phone or not reply:
        return JSONResponse(content={"error": "phone and reply required"}, status_code=400)
    result = auto_agent.auto_reply_whatsapp(phone, message, reply)
    return JSONResponse(content=result)

@app.post("/api/auto/whatsapp/send")
async def api_auto_whatsapp_send(payload: dict = Body(...)):
    """Auto-send WhatsApp message."""
    phone = payload.get("phone", "")
    message = payload.get("message", "")
    if not phone or not message:
        return JSONResponse(content={"error": "phone and message required"}, status_code=400)
    result = auto_agent.auto_reply_whatsapp(phone, "", message)
    return JSONResponse(content=result)

@app.post("/api/auto/config")
async def api_auto_config(payload: dict = Body(...)):
    """Update auto agent config."""
    result = auto_agent.update_config(payload)
    return JSONResponse(content=result)

@app.post("/api/auto/toggle")
async def api_auto_toggle(payload: dict = Body(...)):
    """Toggle auto-reply features."""
    feature = payload.get("feature", "")
    enabled = payload.get("enabled", True)
    result = auto_agent.toggle_auto_reply(feature, enabled)
    return JSONResponse(content=result)

@app.get("/api/auto/log")
async def api_auto_log():
    """Get action log."""
    result = auto_agent.get_action_log()
    return JSONResponse(content={"log": result})

@app.get("/api/auto/alerts")
async def api_auto_alerts():
    """Get system alerts."""
    result = auto_agent.check_system_alerts()
    return JSONResponse(content={"alerts": result})

@app.get("/api/auto/battery")
async def api_auto_battery():
    """Get battery status."""
    result = auto_agent.check_battery()
    return JSONResponse(content=result)

@app.post("/api/auto/notify")
async def api_auto_notify(payload: dict = Body(...)):
    """Send desktop notification."""
    title = payload.get("title", "")
    message = payload.get("message", "")
    urgency = payload.get("urgency", "normal")
    result = auto_agent.send_desktop_notification(title, message, urgency)
    return JSONResponse(content=result)

@app.post("/api/auto/generate-reply")
async def api_auto_generate_reply(payload: dict = Body(...)):
    """Generate auto-reply for a message."""
    context = payload.get("context", "")
    message = payload.get("message", "")
    reply = auto_agent.generate_auto_reply(context, message)
    return JSONResponse(content={"reply": reply})

# ==========================================
# VOICE INPUT ENDPOINTS
# ==========================================

@app.get("/api/voice/engines")
async def api_voice_engines():
    """Check available STT engines."""
    result = voice_input.get_available_engines()
    return JSONResponse(content=result)

@app.post("/api/voice/record")
async def api_voice_record(payload: dict = Body(...)):
    """Record audio from microphone."""
    duration = payload.get("duration", config.defaults.DEFAULT_VOICE_RECORD_DURATION)
    result = voice_input.record_audio(duration)
    return JSONResponse(content=result)

@app.post("/api/voice/transcribe")
async def api_voice_transcribe(payload: dict = Body(...)):
    """Convert audio to text."""
    audio_path = payload.get("audio_path", "")
    language = payload.get("language", config.defaults.DEFAULT_VOICE_LANGUAGE)
    result = voice_input.speech_to_text(audio_path, language)
    return JSONResponse(content=result)

@app.post("/api/voice/transcribe-audio")
async def api_voice_transcribe_audio(payload: dict = Body(...)):
    """Transcribe base64-encoded audio (Electron desktop app) + verify speaker identity."""
    import base64, tempfile, os
    audio_b64 = payload.get("audio_base64", "")
    mime_type = payload.get("mime_type", "audio/webm")
    if not audio_b64:
        return JSONResponse(content={"success": False, "error": "No audio data"})
    try:
        ext = ".webm" if "webm" in mime_type else ".wav" if "wav" in mime_type else ".mp3"
        tmp = tempfile.NamedTemporaryFile(suffix=ext, delete=False)
        tmp.write(base64.b64decode(audio_b64))
        tmp.close()
        result = voice_input.speech_to_text(tmp.name, config.defaults.DEFAULT_VOICE_LANGUAGE)
        os.unlink(tmp.name)

        # Voiceprint identity check (runs only if enrolled)
        try:
            from services.voice_biometrics import voice_biometrics
            st = voice_biometrics.status()
            if st.get("enrolled"):
                vres = await voice_biometrics.verify_base64(audio_b64, mime_type)
                # Annotate transcript with speaker identity
                if vres.get("verified") is not None:
                    result["speaker"] = {
                        "is_owner": vres.get("is_owner", True),
                        "verified": vres.get("verified"),
                        "verdict": vres.get("verdict"),
                        "score": vres.get("score"),
                    }
        except Exception as vb_err:
            print(f"[VoiceBiometrics] verify note: {vb_err}")

        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.post("/api/voice/listen")
async def api_voice_listen(payload: dict = Body(...)):
    """Record and transcribe in one step."""
    duration = payload.get("duration", config.defaults.DEFAULT_VOICE_RECORD_DURATION)
    language = payload.get("language", config.defaults.DEFAULT_VOICE_LANGUAGE)

    # Record
    record_result = voice_input.record_audio(duration)
    if not record_result.get("success"):
        return JSONResponse(content=record_result)

    # Transcribe
    transcribe_result = voice_input.speech_to_text(record_result.get("path"), language)
    return JSONResponse(content=transcribe_result)

@app.get("/api/voice/mic-status")
async def api_voice_mic_status():
    """Check microphone status."""
    result = voice_input.get_mic_status()
    return JSONResponse(content=result)

@app.get("/api/voice/mic-test")
async def api_voice_mic_test():
    """Test microphone."""
    result = voice_input.test_mic()
    return JSONResponse(content=result)

@app.post("/api/voice/start-listener")
async def api_voice_start_listener(payload: dict = Body(...)):
    """Start continuous voice listener."""
    language = payload.get("language", "ur")

    def callback(text):
        # This will be called when voice is detected
        # In real implementation, this would trigger the agent
        pass

    result = voice_input.start_desktop_listener(callback, language)
    return JSONResponse(content=result)

@app.post("/api/voice/stop-listener")
async def api_voice_stop_listener():
    """Stop continuous voice listener."""
    result = voice_input.stop_desktop_listener()
    return JSONResponse(content=result)


# ==========================================
# SYSTEM CONTROL ENDPOINTS (function calling + risk tiers + wake word + vision)
# ==========================================

@app.get("/api/system-control/tools")
async def api_system_control_tools():
    """List all tools available for LLM function calling."""
    from services.tool_registry import tool_registry
    return JSONResponse(content=tool_registry.get_stats())

@app.get("/api/system-control/status")
async def api_system_control_status():
    """Status of the full system-control stack."""
    from services.risk_engine import risk_engine
    from services.vision_verify import vision_verify
    return JSONResponse(content={
        "orchestrator_enabled": SYSCTRL_ENABLED,
        "voice_command_enabled": VOICECMD_ENABLED,
        "vision_verify_enabled": VISIONVERIFY_ENABLED,
        "voice_engine": voice_command_engine.get_status() if VOICECMD_ENABLED else None,
        "risk_engine": risk_engine.get_status(),
        "vision_verify": vision_verify.get_status() if VISIONVERIFY_ENABLED else None,
        "tools": tool_registry.get_stats(),
    })

@app.post("/api/voice-command/start")
async def api_voice_command_start():
    """Start always-listening wake word engine ('Hey Stonic' / 'Suno')."""
    result = await _start_voice_engine()
    return JSONResponse(content=result)


async def _start_voice_engine():
    """Core logic to start the voice command engine (used by route + auto-boot)."""
    if not VOICECMD_ENABLED:
        return {"success": False, "error": "Voice command engine not loaded"}

    jarvis = agent

    async def on_voice_command(transcript: str):
        """Voice transcript → system control → chat box + Stonic voice reply."""
        try:
            # 1. User transcript instantly in chat box
            if jarvis.ws_manager:
                await jarvis.ws_manager.broadcast({
                    "type": "chat_message",
                    "role": "user",
                    "agent": "USER",
                    "message": transcript,
                    "source": "voice",
                })

            # 2. Execute + generate reply (LLM + tools)
            result = await jarvis.execute_command(transcript)
            reply = result.get("response", "")
            if not reply:
                return
            raw_emotion = result.get("emotion") or "caring"
            emotion = raw_emotion.get("emotion", "caring") if isinstance(raw_emotion, dict) else str(raw_emotion)

            # 3. Stonic reply in chat box
            if jarvis.ws_manager:
                await jarvis.ws_manager.broadcast({
                    "type": "chat_message",
                    "role": "assistant",
                    "agent": "STONIC",
                    "message": reply,
                    "source": "voice",
                    "emotion": emotion,
                })

            # 4. TTS audio broadcast (Gemini Urdu voice) — after chat so text is instant
            try:
                voice_command_engine.set_speaking(True)
                if jarvis.ws_manager:
                    await jarvis.ws_manager.broadcast({
                        "type": "assistant_speaking", "agent": "STONIC", "emotion": emotion,
                    })
                tts_res = await TTSEngine.synthesize(reply, voice="stonic", emotion=emotion)
                if tts_res and tts_res.get("audio_base64") and jarvis.ws_manager:
                    await jarvis.ws_manager.broadcast({
                        "type": "audio_chunk",
                        "audio_base64": tts_res.get("audio_base64"),
                        "mime_type": tts_res.get("mime_type", "audio/mpeg"),
                        "agent": "STONIC",
                        "emotion": emotion,
                        "transcript": transcript,
                    })
                elif jarvis.ws_manager:
                    await jarvis.ws_manager.broadcast({
                        "type": "audio_fallback",
                        "text": reply, "agent": "STONIC", "emotion": emotion,
                        "speech_params": tts_res.get("speech_params") if tts_res else None,
                    })
            except Exception as tts_err:
                print(f"[VoiceCommand TTS Notice]: {tts_err}")
            finally:
                try:
                    voice_command_engine.set_speaking(False)
                    if jarvis.ws_manager:
                        await jarvis.ws_manager.broadcast({
                            "type": "assistant_silent", "agent": "STONIC",
                        })
                except Exception:
                    pass

            # 5. Legacy event (HUD toast etc.)
            if jarvis.ws_manager:
                await jarvis.ws_manager.broadcast({
                    "type": "voice_command_result",
                    "transcript": transcript,
                    "reply": reply,
                })
        except Exception as e:
            print(f"[VoiceCommand] execution failed: {e}")

    # Stream live voice events (partial transcripts, wake word, barge-in) to all clients
    def on_stream_event(event_type: str, text: str):
        try:
            payload = json.dumps({"type": f"voice_{event_type}", "text": text})
            if jarvis.ws_manager:
                # Audio thread → schedule broadcast on the main event loop
                try:
                    _voice_loop.call_soon_threadsafe(
                        lambda: asyncio.create_task(jarvis.ws_manager.broadcast(payload))
                    )
                except Exception:
                    pass
        except Exception:
            pass

    voice_command_engine.on_stream_event(on_stream_event)
    result = voice_command_engine.start(on_voice_command)
    return result


@app.post("/api/voice-command/stop")
async def api_voice_command_stop():
    """Stop always-listening voice command engine."""
    result = voice_command_engine.stop()
    return JSONResponse(content=result)

@app.get("/api/voice-command/status")
async def api_voice_command_status():
    """Voice command engine status."""
    return JSONResponse(content=voice_command_engine.get_status())

@app.post("/api/voice-command/download-vosk")
async def api_voice_command_download_vosk():
    """Download the small Vosk wake-word model (~40MB)."""
    result = await asyncio.to_thread(voice_command_engine.download_vosk_model)
    return JSONResponse(content=result)

@app.post("/api/system-command")
async def api_system_command(payload: dict = Body(...)):
    """Execute a system-control command via the orchestrator (text entry point)."""
    command = payload.get("command", "").strip()
    if not command:
        return JSONResponse(content={"success": False, "error": "Empty command"})
    jarvis = agent
    result = await jarvis.process_system_command(command)
    return JSONResponse(content=result if result else {"success": False, "error": "Not a system command"})

@app.get("/api/system-command/confirmation")
async def api_system_command_confirmation():
    """Get pending risk-tier confirmation (if Stonic asked 'karun?' and is waiting)."""
    from services.risk_engine import risk_engine
    return JSONResponse(content=risk_engine.get_status())

@app.get("/api/risk-level")
async def api_get_risk_level():
    """Current risk level (conservative/balanced/fearless)."""
    from services.risk_engine import risk_engine
    return JSONResponse(content=risk_engine.get_risk_level())

@app.post("/api/risk-level")
async def api_set_risk_level(request: Request, payload: dict = Body(...)):
    """Set risk level: conservative | balanced | fearless.

    Always requires a valid X-API-Key header — even on localhost — so a
    stray local page/script can't silently flip the agent to 'fearless'.
    (When no JARVIS_API_KEY is configured at all, there is no key to check
    and local use is trusted, as before.)
    """
    if JARVIS_API_KEY and not verify_api_key(request):
        return JSONResponse(
            content={"error": "Unauthorized", "message": "Valid X-API-Key header required to change risk level"},
            status_code=401,
        )
    from services.risk_engine import risk_engine
    result = risk_engine.set_risk_level(payload.get("level", ""))
    return JSONResponse(content=result)

# ==========================================
# AUTONOMY — the AI's own decision engine
# (protected by default-deny auth like everything else)
# ==========================================

@app.get("/api/autonomy/status")
async def api_autonomy_status():
    """Is the autonomous mind on? Stats on what it has decided lately."""
    from services.decision_engine import decision_engine
    return JSONResponse(content=decision_engine.status())

@app.post("/api/autonomy/pause")
async def api_autonomy_pause():
    """Kill switch: pause all autonomous decisions (back to reactive mode)."""
    from services.decision_engine import decision_engine
    return JSONResponse(content=decision_engine.pause())

@app.post("/api/autonomy/resume")
async def api_autonomy_resume():
    """Resume autonomous decisions."""
    from services.decision_engine import decision_engine
    return JSONResponse(content=decision_engine.resume())

@app.get("/api/autonomy/audit")
async def api_autonomy_audit(limit: int = 20):
    """Recent autonomous decisions: trigger → reasoning → actions → outcome."""
    from services.decision_engine import decision_engine
    limit = max(1, min(int(limit or 20), 100))
    return JSONResponse(content={"entries": decision_engine.recent_audit(limit)})

# ==========================================
# SELF-EVOLUTION — Phase 8: the AI writes its own code
# (protected by default-deny auth like everything else)
# ==========================================

@app.get("/api/evolution/status")
async def api_evolution_status():
    """Self-evolution loop status: enabled, paused, last cycle, guardrails, stats."""
    from services.self_evolution import self_evolution
    return JSONResponse(content=self_evolution.status())

@app.post("/api/evolution/pause")
async def api_evolution_pause():
    """Kill switch: pause the self-evolution loop (no new drafts or PRs)."""
    from services.self_evolution import self_evolution
    return JSONResponse(content=self_evolution.pause())

@app.post("/api/evolution/resume")
async def api_evolution_resume():
    """Resume the self-evolution loop."""
    from services.self_evolution import self_evolution
    return JSONResponse(content=self_evolution.resume())

@app.get("/api/evolution/log")
async def api_evolution_log(limit: int = 20):
    """Self-evolution audit log: trigger → stage → target → blocked? → tests → PR."""
    from services.self_evolution import self_evolution
    limit = max(1, min(int(limit or 20), 100))
    return JSONResponse(content={"entries": self_evolution.recent_audit(limit)})

# ==========================================
# MINDSTREAM — the AI's inner monologue (Phase 7)
# (protected by default-deny auth like everything else)
# ==========================================

@app.get("/api/mindstream/status")
async def api_mindstream_status():
    """Is the inner monologue running? Pass stats."""
    from services.mindstream import mindstream
    return JSONResponse(content=mindstream.status())

@app.get("/api/mindstream/thoughts")
async def api_mindstream_thoughts(limit: int = 20):
    """Recent inner thoughts (thinking is separate from acting)."""
    from services.mindstream import mindstream
    limit = max(1, min(int(limit or 20), 50))
    return JSONResponse(content={"thoughts": mindstream.recent_thoughts(limit)})

@app.get("/api/ideas/morning")
async def api_morning_ideas():
    """Ideas the AI dreamed overnight — suggestions for morning review."""
    import json as _json
    from pathlib import Path as _Path
    p = _Path(__file__).parent / "data" / "morning_ideas.json"
    try:
        days = _json.loads(p.read_text()) if p.exists() else []
    except Exception:
        days = []
    return JSONResponse(content={"days": days[:7]})

@app.post("/api/people/refresh-predictions")
async def api_refresh_predictions():
    """Refresh theory-of-mind predictions for known people (probabilistic)."""
    from services.relationship_memory import relationships
    return JSONResponse(content=await relationships.refresh_predictions(force=True))

# ==========================================
# SENSES — unified perception feed (Phase 2)
# (protected by default-deny auth like everything else)
# ==========================================

@app.get("/api/senses/snapshot")
async def api_senses_snapshot():
    """What the AI's senses report right now: screen, mic, calendar, smart home, notifications."""
    from services.perception_feed import get_snapshot
    return JSONResponse(content={"snapshot": await get_snapshot()})

@app.get("/api/senses/wake-word")
async def api_wake_word_status():
    """Wake-word listener state (env-gated; off unless WAKE_WORD_ENABLED=1)."""
    from services.wake_word import wake_word_listener
    return JSONResponse(content=wake_word_listener.status())

# ==========================================
# BODY — voice calls + media generation (Phase 3)
# (protected by default-deny auth; calls/media self-gate via risk engine;
#  money movement is hard-blocked in config and can never be autonomous)
# ==========================================

@app.get("/api/voice-call/status")
async def api_voice_call_status():
    """AI voice-call provider status (configured or not, never exposes keys)."""
    from services.voice_call_ai import voice_call_ai
    return JSONResponse(content=voice_call_ai.status())

@app.post("/api/voice-call/place")
async def api_voice_call_place(payload: dict = Body(...)):
    """Place an AI-handled outbound call. Risk-gated: needs confirmation unless allowed."""
    from services.voice_call_ai import voice_call_ai
    return JSONResponse(content=voice_call_ai.place_call(
        to_number=payload.get("to_number", ""),
        purpose=payload.get("purpose", ""),
        dynamic_vars=payload.get("dynamic_vars"),
        agent_id=payload.get("agent_id"),
    ))

@app.get("/api/voice-call/call/{call_id}")
async def api_voice_call_get(call_id: str):
    """Call status / transcript after the call."""
    from services.voice_call_ai import voice_call_ai
    return JSONResponse(content=voice_call_ai.get_call(call_id))

@app.get("/api/media/status")
async def api_media_status():
    """Media generation provider status."""
    from services.media_gen import media_gen
    return JSONResponse(content=media_gen.status())

@app.post("/api/media/generate-image")
async def api_media_generate_image(payload: dict = Body(...)):
    """Generate an image from a prompt (confirmation-gated when autonomous)."""
    from services.media_gen import media_gen
    return JSONResponse(content=media_gen.generate_image(
        prompt=payload.get("prompt", ""),
        size=payload.get("size", "1024x1024"),
        filename=payload.get("filename"),
    ))

# ==========================================
# ROUTINES — natural language scheduling
# ==========================================

@app.get("/api/routines")
async def api_list_routines():
    """List all routines with schedules and last results."""
    return JSONResponse(content=routine_engine.get_status())

@app.post("/api/routines")
async def api_create_routine(payload: dict = Body(...)):
    """Create a routine from natural language.

    Body: {"name": "Morning briefing", "steps": ["check unread email",
          "summarize urgent items"], "when": "har subah"}
    """
    steps = payload.get("steps") or []
    # Accept single string step too
    if isinstance(steps, str):
        steps = [steps]
    when_text = payload.get("when") or payload.get("schedule") or ""
    if not steps or not when_text:
        return JSONResponse(content={
            "success": False,
            "error": "steps (list) aur when (natural language schedule) required",
        })
    result = await routine_engine.create_routine(
        name=payload.get("name", ""),
        steps=steps,
        when_text=when_text,
    )
    return JSONResponse(content=result)

@app.post("/api/routines/{routine_id}/pause")
async def api_pause_routine(routine_id: str):
    return JSONResponse(content=routine_engine.pause(routine_id))

@app.post("/api/routines/{routine_id}/resume")
async def api_resume_routine(routine_id: str):
    return JSONResponse(content=routine_engine.resume(routine_id))

@app.post("/api/routines/{routine_id}/run")
async def api_run_routine_now(routine_id: str):
    return JSONResponse(content=routine_engine.run_now(routine_id))

@app.delete("/api/routines/{routine_id}")
async def api_delete_routine(routine_id: str):
    return JSONResponse(content=routine_engine.delete(routine_id))

# ==========================================
# 1. GMAIL API ENDPOINTS
# ==========================================

@app.get("/api/gmail/unread")
async def api_gmail_unread():
    """Get unread emails."""
    result = gmail.get_unread_emails()
    return JSONResponse(content=result)

@app.post("/api/gmail/send")
async def api_gmail_send(payload: dict = Body(...)):
    """Send email."""
    to = payload.get("to", "")
    subject = payload.get("subject", "")
    body = payload.get("body", "")
    result = gmail.send_email(to, subject, body)
    return JSONResponse(content=result)

@app.post("/api/gmail/reply")
async def api_gmail_reply(payload: dict = Body(...)):
    """Reply to email."""
    message_id = payload.get("message_id", "")
    reply_body = payload.get("reply", "")
    result = gmail.reply_to_email(message_id, reply_body)
    return JSONResponse(content=result)

# ==========================================
# 2. GOOGLE CALENDAR API ENDPOINTS
# ==========================================

@app.get("/api/calendar/events")
async def api_calendar_events():
    """Get upcoming events."""
    result = calendar_api.get_upcoming_events()
    return JSONResponse(content=result)

@app.post("/api/calendar/event/create")
async def api_calendar_create(payload: dict = Body(...)):
    """Create calendar event."""
    summary = payload.get("summary", "")
    start_time = payload.get("start_time", "")
    end_time = payload.get("end_time", "")
    description = payload.get("description", "")
    location = payload.get("location", "")
    result = calendar_api.create_event(summary, start_time, end_time, description, location)
    return JSONResponse(content=result)

@app.post("/api/calendar/event/delete")
async def api_calendar_delete(payload: dict = Body(...)):
    """Delete calendar event."""
    event_id = payload.get("event_id", "")
    result = calendar_api.delete_event(event_id)
    return JSONResponse(content=result)

# ==========================================
# 3. WHATSAPP BUSINESS API ENDPOINTS
# ==========================================

@app.post("/api/whatsapp-business/send")
async def api_whatsapp_business_send(payload: dict = Body(...)):
    """Send WhatsApp message via Business API."""
    to = payload.get("to", "")
    message = payload.get("message", "")
    result = whatsapp_business.send_message(to, message)
    return JSONResponse(content=result)

@app.post("/api/whatsapp-business/template")
async def api_whatsapp_business_template(payload: dict = Body(...)):
    """Send WhatsApp template message."""
    to = payload.get("to", "")
    template = payload.get("template", "")
    result = whatsapp_business.send_template(to, template)
    return JSONResponse(content=result)

# ==========================================
# 4. SPOTIFY API ENDPOINTS
# ==========================================

@app.get("/api/spotify/now-playing")
async def api_spotify_now_playing():
    """Get currently playing track."""
    result = spotify.get_current_track()
    return JSONResponse(content=result)

@app.post("/api/spotify/play")
async def api_spotify_play(payload: dict = Body(...)):
    """Play music."""
    query = payload.get("query", "")
    result = spotify.play(query)
    return JSONResponse(content=result)

@app.post("/api/spotify/pause")
async def api_spotify_pause():
    """Pause playback."""
    result = spotify.pause()
    return JSONResponse(content=result)

@app.post("/api/spotify/next")
async def api_spotify_next():
    """Next track."""
    result = spotify.next_track()
    return JSONResponse(content=result)

@app.post("/api/spotify/previous")
async def api_spotify_previous():
    """Previous track."""
    result = spotify.previous_track()
    return JSONResponse(content=result)

@app.post("/api/spotify/volume")
async def api_spotify_volume(payload: dict = Body(...)):
    """Set volume."""
    volume = payload.get("volume", 50)
    result = spotify.set_volume(volume)
    return JSONResponse(content=result)

@app.post("/api/spotify/search")
async def api_spotify_search(payload: dict = Body(...)):
    """Search Spotify."""
    query = payload.get("query", "")
    result = spotify.search(query)
    return JSONResponse(content=result)

# ==========================================
# 5. WEATHER API ENDPOINTS
# ==========================================

@app.get("/api/weather/current")
async def api_weather_current(city: str = config.defaults.DEFAULT_CITY):
    """Get current weather."""
    result = weather.get_current(city)
    return JSONResponse(content=result)

@app.get("/api/weather/forecast")
async def api_weather_forecast(city: Optional[str] = None, location: Optional[str] = None, days: int = 5):
    """Get weather forecast."""
    target = city or location or getattr(config.defaults, "DEFAULT_CITY", "London")
    try:
        res = await weather_traffic.get_forecast(days)
        if res and res.get("success"):
            return JSONResponse(content=res)
    except Exception:
        pass
    result = weather.get_forecast(target, days)
    return JSONResponse(content=result)

# ==========================================
# 6. NEWS API ENDPOINTS
# ==========================================

@app.post("/api/news/search")
async def api_news_search(payload: dict = Body(...)):
    """Search news."""
    query = payload.get("query", "")
    result = news.search(query)
    return JSONResponse(content=result)

@app.get("/api/news/world-news")
async def api_news_world_news():
    """Get world news from multiple regions for globe display."""
    result = news.get_world_news()
    return JSONResponse(content=result)

@app.get("/api/news/region/{region}")
async def api_news_region(region: str):
    """Get news for a specific region."""
    country_codes = {
        "sudan": "sa", "middle_east": "ae", "europe": "gb",
        "asia": "in", "americas": "us", "africa": "ng"
    }
    code = country_codes.get(region, "us")
    result = news.get_news_by_region(code)
    return JSONResponse(content=result)

# ==========================================
# 7. GOOGLE MAPS API ENDPOINTS
# ==========================================

@app.post("/api/maps/directions")
async def api_maps_directions(payload: dict = Body(...)):
    """Get directions."""
    origin = payload.get("origin", "")
    destination = payload.get("destination", "")
    result = maps.get_directions(origin, destination)
    return JSONResponse(content=result)

@app.post("/api/maps/geocode")
async def api_maps_geocode(payload: dict = Body(...)):
    """Get coordinates from address."""
    address = payload.get("address", "")
    result = maps.geocode(address)
    return JSONResponse(content=result)

@app.post("/api/maps/nearby")
async def api_maps_nearby(payload: dict = Body(...)):
    """Find nearby places."""
    lat = payload.get("lat", config.defaults.DEFAULT_LATITUDE)
    lng = payload.get("lng", config.defaults.DEFAULT_LONGITUDE)
    place_type = payload.get("type", "restaurant")
    result = maps.nearby_places(lat, lng, place_type)
    return JSONResponse(content=result)

# ==========================================
# 8. TELEGRAM BOT API ENDPOINTS
# ==========================================

@app.post("/api/telegram/send")
async def api_telegram_send(payload: dict = Body(...)):
    """Send Telegram message."""
    message = payload.get("message", "")
    chat_id = payload.get("chat_id", None)
    result = telegram.send_message(message, chat_id)
    return JSONResponse(content=result)

@app.post("/api/telegram/notify")
async def api_telegram_notify(payload: dict = Body(...)):
    """Send Telegram notification."""
    title = payload.get("title", "")
    message = payload.get("message", "")
    result = telegram.send_notification(title, message)
    return JSONResponse(content=result)

@app.get("/api/telegram/updates")
async def api_telegram_updates():
    """Get bot updates."""
    result = telegram.get_updates()
    return JSONResponse(content=result)

# ==========================================
# ==========================================
# SUPER FEATURES - AI MEMORY & CHAT
# ==========================================

@app.post("/api/chat/save")
async def api_chat_save(payload: dict = Body(...)):
    role = payload.get("role", "user")
    content = payload.get("content", "")
    session_id = payload.get("session_id", "default")
    result = chat_memory.save_message(role, content, session_id)
    return JSONResponse(content=result)

@app.get("/api/chat/history")
async def api_chat_history(session_id: str = "default", limit: int = config.limits.DEFAULT_CHAT_HISTORY_LIMIT):
    result = chat_memory.get_history(session_id, limit)
    return JSONResponse(content=result)

@app.post("/api/chat/search")
async def api_chat_search(payload: dict = Body(...)):
    query = payload.get("query", "")
    result = chat_memory.search_chats(query)
    return JSONResponse(content=result)

@app.get("/api/chat/stats")
async def api_chat_stats():
    result = chat_memory.get_chat_stats()
    return JSONResponse(content=result)

# ==========================================
# SMART REPLY SUGGESTIONS
# ==========================================

@app.post("/api/smart-replies")
async def api_smart_replies(payload: dict = Body(...)):
    context = payload.get("context", "")
    result = smart_replies.get_suggestions(context)
    return JSONResponse(content=result)

# ==========================================
# VOICE COMMAND HISTORY
# ==========================================

@app.post("/api/voice/history/save")
async def api_voice_history_save(payload: dict = Body(...)):
    command = payload.get("command", "")
    response = payload.get("response", "")
    duration_ms = payload.get("duration_ms", 0)
    success = payload.get("success", True)
    result = voice_history.save_command(command, response, duration_ms, success)
    return JSONResponse(content=result)

@app.get("/api/voice/history")
async def api_voice_history(limit: int = config.limits.DEFAULT_VOICE_HISTORY_LIMIT):
    result = voice_history.get_history(limit)
    return JSONResponse(content=result)

@app.get("/api/voice/frequent")
async def api_voice_frequent():
    result = voice_history.get_frequent_commands()
    return JSONResponse(content=result)

@app.get("/api/voice/repeat")
async def api_voice_repeat():
    result = voice_history.repeat_last()
    return JSONResponse(content=result)

# ==========================================
# AI LEARNING DASHBOARD
# ==========================================

@app.post("/api/learning/log")
async def api_learning_log(payload: dict = Body(...)):
    metric = payload.get("metric", "")
    value = payload.get("value", 0)
    result = learning_dashboard.log_metric(metric, value)
    return JSONResponse(content=result)

@app.get("/api/learning/metrics")
async def api_learning_metrics(days: int = 7):
    result = learning_dashboard.get_metrics(days)
    return JSONResponse(content=result)

@app.get("/api/learning/score")
async def api_learning_score():
    result = learning_dashboard.get_learning_score()
    return JSONResponse(content=result)

# ==========================================
# TASK MANAGER
# ==========================================

@app.post("/api/tasks/create")
async def api_tasks_create(payload: dict = Body(...)):
    title = payload.get("title", "")
    description = payload.get("description", "")
    priority = payload.get("priority", "medium")
    due_date = payload.get("due_date", "")
    tags = payload.get("tags", [])
    result = task_manager.create_task(title, description, priority, due_date, tags)
    return JSONResponse(content=result)

@app.get("/api/tasks")
async def api_tasks(status: str = None, priority: str = None):
    result = task_manager.get_tasks(status, priority)
    return JSONResponse(content=result)

@app.post("/api/tasks/complete/{task_id}")
async def api_tasks_complete(task_id: int):
    result = task_manager.complete_task(task_id)
    return JSONResponse(content=result)

@app.delete("/api/tasks/{task_id}")
async def api_tasks_delete(task_id: int):
    result = task_manager.delete_task(task_id)
    return JSONResponse(content=result)

@app.get("/api/tasks/stats")
async def api_tasks_stats():
    result = task_manager.get_task_stats()
    return JSONResponse(content=result)

# ==========================================
# DAILY REPORT
# ==========================================

@app.get("/api/reports/daily")
async def api_reports_daily():
    result = daily_report.generate_report()
    return JSONResponse(content=result)

# ==========================================
# PASSWORD GENERATOR
# ==========================================

@app.post("/api/passwords/generate")
async def api_passwords_generate(payload: dict = Body(...)):
    length = payload.get("length", 16)
    include_symbols = payload.get("include_symbols", True)
    result = password_generator.generate(length, include_symbols)
    return JSONResponse(content=result)

@app.post("/api/passwords/save")
async def api_passwords_save(payload: dict = Body(...)):
    site = payload.get("site", "")
    username = payload.get("username", "")
    password = payload.get("password", "")
    notes = payload.get("notes", "")
    result = password_generator.save_password(site, username, password, notes)
    return JSONResponse(content=result)

@app.get("/api/passwords/sites")
async def api_passwords_sites():
    result = password_generator.get_saved_sites()
    return JSONResponse(content=result)

@app.get("/api/passwords/get")
async def api_passwords_get(site: str):
    """Retrieve (decrypt) the saved password for a site."""
    result = password_generator.get_password(site)
    return JSONResponse(content=result)

# ==========================================
# IMAGE GENERATION
# ==========================================

@app.post("/api/image/generate")
async def api_image_generate(payload: dict = Body(...)):
    description = payload.get("description", "")
    result = image_generator.generate_prompt(description)
    return JSONResponse(content=result)

@app.get("/api/image/suggestions")
async def api_image_suggestions(style: str = "general"):
    result = image_generator.get_suggestions(style)
    return JSONResponse(content=result)

# ==========================================
# DOCUMENT SUMMARY
# ==========================================

@app.post("/api/docs/summarize")
async def api_docs_summarize(payload: dict = Body(...)):
    text = payload.get("text", "")
    max_length = payload.get("max_length", 200)
    result = doc_summarizer.summarize_text(text, max_length)
    return JSONResponse(content=result)

# ==========================================
# ACTIVITY MONITOR
# ==========================================

@app.post("/api/activity/log")
async def api_activity_log(payload: dict = Body(...)):
    activity_type = payload.get("activity_type", "")
    details = payload.get("details", "")
    duration = payload.get("duration", 0)
    result = activity_monitor.log_activity(activity_type, details, duration)
    return JSONResponse(content=result)

@app.get("/api/activity/today")
async def api_activity_today():
    result = activity_monitor.get_today_activity()
    return JSONResponse(content=result)

# ==========================================
# PHONE FEATURES (5-10)
# ==========================================

@app.get("/api/phone/app-usage")
async def api_phone_app_usage():
    result = app_usage_tracker.get_usage()
    return JSONResponse(content=result)

@app.get("/api/phone/calls")
async def api_phone_calls(limit: int = config.limits.DEFAULT_CALL_LOG_LIMIT):
    result = call_log.get_recent_calls(limit)
    return JSONResponse(content=result)

@app.get("/api/phone/photos")
async def api_phone_photos(limit: int = config.limits.DEFAULT_PHOTO_LIMIT):
    result = photo_sync.get_recent_photos(limit)
    return JSONResponse(content=result)

@app.post("/api/phone/photo/pull")
async def api_phone_photo_pull(payload: dict = Body(...)):
    filename = payload.get("filename", "")
    result = photo_sync.pull_photo(filename)
    return JSONResponse(content=result)

@app.get("/api/phone/location")
async def api_phone_location():
    result = location_tracker.get_location()
    return JSONResponse(content=result)

# ==========================================
# BROWSER FEATURES (11-15)
# ==========================================

@app.get("/api/browser/tabs")
async def api_browser_tabs():
    result = tab_manager.get_chrome_tabs()
    return JSONResponse(content=result)

@app.post("/api/youtube/search")
async def api_youtube_search_post(payload: dict = Body(...)):
    """YouTube search (POST alias of GET /api/youtube/search). Kept for backward compatibility."""
    query = payload.get("query", "")
    result = await social_simple.yt_search(query)
    return JSONResponse(content=result)

@app.post("/api/youtube/channel")
async def api_youtube_channel(payload: dict = Body(...)):
    channel = payload.get("channel", "")
    result = await social_simple.yt_play(channel)
    return JSONResponse(content=result)

# ==========================================
# LOCAL AI ROUTES
# ==========================================

@app.get("/api/local-ai/stats")
async def local_ai_stats():
    return JSONResponse(content=local_ai.get_memory_stats())

@app.get("/api/local-ai/profile")
async def local_ai_profile():
    return JSONResponse(content=local_ai.get_user_profile())

@app.get("/api/local-ai/history")
async def local_ai_history(limit: int = config.limits.DEFAULT_HISTORY_LIMIT):
    return JSONResponse(content=local_ai.get_conversation_history(limit))

@app.post("/api/local-ai/process")
async def local_ai_process(payload: dict = Body(...)):
    result = local_ai.process_message(
        user_input=payload.get("message", ""),
        context=payload.get("context", {})
    )
    return JSONResponse(content=result)

@app.post("/api/local-ai/feedback")
async def local_ai_feedback(payload: dict = Body(...)):
    result = local_ai.provide_feedback(
        user_input=payload.get("user_input", ""),
        ai_response=payload.get("ai_response", ""),
        positive=payload.get("positive", True)
    )
    return JSONResponse(content=result)

@app.post("/api/local-ai/set-name")
async def local_ai_set_name(payload: dict = Body(...)):
    name = payload.get("name", config.defaults.DEFAULT_USER_NAME)
    local_ai.set_user_name(name)
    return JSONResponse(content={"success": True, "name": name})


# ── Stonic Training API (RLHF + Episodic Memory + Stats) ─────────────────────

@app.post("/api/training/feedback")
async def training_feedback(payload: dict = Body(...)):
    """
    RLHF feedback endpoint — called when user clicks 👍 ❤️ 👎 on a message.
    payload: {query, response, feedback: "love"|"like"|"neutral"|"dislike"|"skip"}
    """
    try:
        from services.reward_learner import reward_learner
        query    = payload.get("query", "")
        response = payload.get("response", "")
        feedback = payload.get("feedback", "neutral")
        reward_learner.record_feedback(query, response, feedback)
        return JSONResponse(content={"success": True, "feedback": feedback})
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)}, status_code=500)


@app.get("/api/training/stats")
async def training_stats():
    """Return stats from all training modules."""
    result = {}
    try:
        from services.hallucination_guard import hallucination_guard
        result["hallucination_guard"] = hallucination_guard.stats()
    except Exception:
        pass
    try:
        from services.calm_core import calm_core
        result["calm_core"] = calm_core.stats()
    except Exception:
        pass
    try:
        from services.reward_learner import reward_learner
        result["reward_learner"] = reward_learner.feedback_stats()
    except Exception:
        pass
    try:
        from agents.episodic_memory import episodic_memory
        result["episodic_memory"] = episodic_memory.stats()
    except Exception:
        pass
    try:
        from services.consistency_engine import consistency_engine
        result["consistency_engine"] = consistency_engine.stats()
    except Exception:
        pass
    return JSONResponse(content=result)


@app.get("/api/training/episodes")
async def get_episodes(query: str = "", limit: int = config.limits.DEFAULT_EPISODES_LIMIT):
    """Return recent episodic memories, optionally filtered by query."""
    try:
        from agents.episodic_memory import episodic_memory
        if query:
            episodes = episodic_memory.recall(query, top_k=limit)
        else:
            episodes = episodic_memory.recall_recent(hours=72, limit=limit)
        return JSONResponse(content={"episodes": episodes})
    except Exception as e:
        return JSONResponse(content={"episodes": [], "error": str(e)})


@app.post("/api/training/reward-train")
async def trigger_reward_training():
    """Manually trigger RLHF reward model retraining."""
    try:
        from services.reward_learner import reward_learner
        result = reward_learner.train(epochs=10)
        return JSONResponse(content=result)
    except Exception as e:
        return JSONResponse(content={"trained": False, "error": str(e)}, status_code=500)


# ═════════════════════════════════════════════════════════════════════════════
#  AUTOMATION ENGINE API — 35 Features (70+ endpoints)
# ═════════════════════════════════════════════════════════════════════════════

# ── TIER 1: GOALS ───────────────────────────────────────────────────────────

@app.get("/api/goals")
async def api_list_goals():
    return JSONResponse(content={"goals": await goal_engine.list_goals()})

@app.post("/api/goals")
async def api_create_goal(payload: dict = Body(...)):
    result = await goal_engine.add_goal(
        title=payload["title"],
        description=payload.get("description", ""),
        deadline=payload.get("deadline", ""),
        milestones=payload.get("milestones"),
    )
    return JSONResponse(content=result)

@app.get("/api/goals/{goal_id}")
async def api_get_goal(goal_id: str):
    goal = await goal_engine.get_goal(goal_id)
    if not goal:
        return JSONResponse(content={"error": "not found"}, status_code=404)
    return JSONResponse(content=goal)

@app.post("/api/goals/{goal_id}/progress")
async def api_update_goal_progress(goal_id: str, payload: dict = Body(...)):
    return JSONResponse(content=await goal_engine.update_progress(
        goal_id, payload.get("progress", 0), payload.get("note", "")
    ))

@app.post("/api/goals/{goal_id}/milestone/{index}")
async def api_complete_milestone(goal_id: str, index: int):
    return JSONResponse(content=await goal_engine.complete_milestone(goal_id, index))

@app.delete("/api/goals/{goal_id}")
async def api_delete_goal(goal_id: str):
    return JSONResponse(content=await goal_engine.delete_goal(goal_id))

@app.get("/api/goals/focus/today")
async def api_daily_focus():
    return JSONResponse(content=await goal_engine.get_daily_focus())

@app.get("/api/goals/report")
async def api_goal_report():
    return JSONResponse(content=await goal_engine.get_progress_report())

# ── Phase 4: AI-proposed goals (propose ≠ adopt; approval is always human) ──

@app.get("/api/goals/proposed")
async def api_list_proposed_goals():
    """Goals the AI proposed itself, awaiting human approval."""
    return JSONResponse(content={
        "goals": await goal_engine.list_goals(status_filter="proposed"),
    })

@app.post("/api/goals/{goal_id}/approve")
async def api_approve_goal(goal_id: str):
    """Human approves a proposed goal → it becomes active."""
    goal = await goal_engine.approve_goal(goal_id)
    if not goal:
        return JSONResponse(content={"error": "not found or not proposed"}, status_code=404)
    return JSONResponse(content=goal)

@app.post("/api/goals/{goal_id}/reject")
async def api_reject_goal(goal_id: str):
    """Human rejects a proposed goal."""
    ok = await goal_engine.reject_goal(goal_id)
    if not ok:
        return JSONResponse(content={"error": "not found or not proposed"}, status_code=404)
    return JSONResponse(content={"rejected": goal_id})

# ── TIER 1: CONTEXT MEMORY ─────────────────────────────────────────────────

@app.get("/api/context/recent")
async def api_recent_context(n: int = 10):
    return JSONResponse(content={"turns": await context_memory.get_recent_context(n)})

@app.get("/api/context/search")
async def api_search_context(q: str, n: int = 5):
    return JSONResponse(content={"results": await context_memory.search_context(q, n)})

@app.get("/api/context/corrections")
async def api_corrections():
    return JSONResponse(content={"corrections": await context_memory.get_corrections()})

@app.get("/api/context/preferences")
async def api_context_preferences():
    return JSONResponse(content=await context_memory.get_user_preferences())

@app.get("/api/context/summary")
async def api_context_summary():
    return JSONResponse(content=await context_memory.get_context_summary())

@app.get("/api/context/topics")
async def api_topics_timeline():
    return JSONResponse(content=await context_memory.get_topics_timeline())

# ── TIER 1: PATTERNS ───────────────────────────────────────────────────────

@app.get("/api/patterns")
async def api_list_patterns():
    return JSONResponse(content={"patterns": await pattern_engine.get_active_patterns()})

@app.post("/api/patterns/activity")
async def api_record_activity(payload: dict = Body(...)):
    await pattern_engine.record_activity(payload["activity"], payload.get("metadata"))
    return JSONResponse(content={"success": True})

@app.post("/api/patterns/detect")
async def api_detect_patterns():
    return JSONResponse(content=await pattern_engine.detect_patterns())

@app.get("/api/patterns/schedule")
async def api_schedule_suggestion():
    return JSONResponse(content=await pattern_engine.get_schedule_suggestion())

@app.post("/api/patterns/mood")
async def api_record_mood_pattern(payload: dict = Body(...)):
    await pattern_engine.record_mood(payload["mood"], payload.get("intensity", 5))
    return JSONResponse(content={"success": True})

@app.get("/api/patterns/mood/trend")
async def api_mood_trend_pattern(days: int = 7):
    return JSONResponse(content=await pattern_engine.get_mood_trend(days))

@app.get("/api/patterns/streak/{habit}")
async def api_habit_streak(habit: str):
    return JSONResponse(content=await pattern_engine.get_habit_streak(habit))

# ── TIER 1: NOTIFICATIONS ──────────────────────────────────────────────────

@app.get("/api/notifications")
async def api_list_notifications(priority: str = None, category: str = None, unread: bool = False):
    return JSONResponse(content={"notifications": await notification_filter.get_notifications(priority, category, unread)})

@app.post("/api/notifications")
async def api_add_notification(payload: dict = Body(...)):
    result = await notification_filter.add_notification(
        payload["source"], payload["title"], payload["body"]
    )
    return JSONResponse(content=result)

@app.get("/api/notifications/summary")
async def api_notification_summary():
    return JSONResponse(content=await notification_filter.get_summary())

# ── STUB ENDPOINTS (automation dashboard expects these) ─────────────────────

@app.get("/api/patterns/detected")
async def api_patterns_detected():
    return JSONResponse(content={"patterns": []})

@app.get("/api/email/status")
async def api_email_status():
    return JSONResponse(content={"connected": False, "unread": 0, "provider": None})

@app.get("/api/night")
async def api_night_mode():
    return JSONResponse(content={"active": False, "schedule": None})

@app.get("/api/notifications/digest")
async def api_notification_digest(hours: int = 24):
    return JSONResponse(content=await notification_filter.get_digest(hours))

@app.post("/api/notifications/{nid}/read")
async def api_mark_notification_read(nid: str):
    return JSONResponse(content=await notification_filter.mark_read(nid))

# ── TIER 2: EMAIL ──────────────────────────────────────────────────────────

@app.get("/api/email")
async def api_list_emails(max_results: int = 20):
    return JSONResponse(content=await email_processor.fetch_emails(max_results))

@app.get("/api/email/urgent")
async def api_urgent_emails():
    return JSONResponse(content=await email_processor.get_urgent_emails())

@app.post("/api/email/process")
async def api_process_inbox():
    return JSONResponse(content=await email_processor.process_inbox())

@app.get("/api/email/summary")
async def api_email_summary(hours: int = 24):
    return JSONResponse(content=await email_processor.get_email_summary(hours))

@app.post("/api/email/{eid}/archive")
async def api_archive_email(eid: str):
    return JSONResponse(content=await email_processor.archive_email(eid))

@app.post("/api/email/{eid}/reply")
async def api_auto_reply_email(eid: str, payload: dict = Body(...)):
    return JSONResponse(content=await email_processor.auto_reply(eid, payload.get("tone", "professional")))

# ── TIER 2: CALENDAR ───────────────────────────────────────────────────────

@app.get("/api/calendar")
async def api_list_events(days: int = 7):
    return JSONResponse(content=await calendar_engine.get_events(days))

@app.post("/api/calendar")
async def api_create_event(payload: dict = Body(...)):
    return JSONResponse(content=await calendar_engine.create_event(
        payload["title"], payload["start"], payload["end"],
        payload.get("description", ""), payload.get("attendees")
    ))

@app.get("/api/calendar/today")
async def api_today_events():
    return JSONResponse(content=await calendar_engine.get_today_events())

@app.get("/api/calendar/next")
async def api_next_meeting():
    return JSONResponse(content=await calendar_engine.get_next_meeting())

@app.get("/api/calendar/free")
async def api_free_slots(days: int = 7):
    return JSONResponse(content=await calendar_engine.get_free_slots(days))

@app.get("/api/calendar/weekly")
async def api_weekly_summary():
    return JSONResponse(content=await calendar_engine.get_weekly_summary())

@app.post("/api/calendar/{eid}/notes")
async def api_meeting_notes(eid: str):
    return JSONResponse(content=await calendar_engine.generate_meeting_notes(eid))

# ── TIER 2: FILE WATCHER ───────────────────────────────────────────────────

@app.get("/api/files/watched")
async def api_watched_folders():
    return JSONResponse(content=file_watcher.get_watched_folders())

@app.post("/api/files/watch")
async def api_add_watch(payload: dict = Body(...)):
    file_watcher.add_folder(payload["path"], payload.get("patterns"), payload.get("actions"))
    return JSONResponse(content={"success": True})

@app.post("/api/files/scan")
async def api_scan_files(payload: dict = Body(...)):
    return JSONResponse(content=file_watcher.scan_folder(payload.get("path")))

@app.post("/api/files/organize")
async def api_organize_files(payload: dict = Body(...)):
    return JSONResponse(content=file_watcher.auto_organize(payload["file_path"], payload.get("rules")))

@app.get("/api/files/recent")
async def api_recent_files(hours: int = 24):
    return JSONResponse(content=file_watcher.get_recent_files(hours))

# ── TIER 2: AUTO-REPLY ─────────────────────────────────────────────────────

@app.get("/api/auto-reply/rules")
async def api_auto_reply_rules():
    return JSONResponse(content=auto_reply_engine.list_rules())

@app.post("/api/auto-reply/rules")
async def api_create_auto_reply(payload: dict = Body(...)):
    result = auto_reply_engine.add_rule(payload["trigger"], payload["reply_template"], payload.get("channel", "email"))
    return JSONResponse(content=result)

@app.post("/api/auto-reply/rules/{rid}/toggle")
async def api_toggle_auto_reply(rid: str):
    return JSONResponse(content=auto_reply_engine.toggle_rule(rid))

@app.delete("/api/auto-reply/rules/{rid}")
async def api_delete_auto_reply(rid: str):
    return JSONResponse(content=auto_reply_engine.delete_rule(rid))

@app.get("/api/auto-reply/history")
async def api_auto_reply_history(n: int = 50):
    return JSONResponse(content=auto_reply_engine.get_reply_history(n))

@app.post("/api/auto-reply/check")
async def api_check_auto_reply(payload: dict = Body(...)):
    return JSONResponse(content=await auto_reply_engine.check_and_reply(payload["message"], payload.get("channel", "email")))

# ── TIER 2: WEATHER + TRAFFIC ───────────────────────────────────────────────

@app.get("/api/weather")
async def api_weather(location: str = None):
    return JSONResponse(content=await weather_traffic.get_weather(location))


@app.get("/api/traffic")
async def api_traffic(from_loc: str = None, to_loc: str = None):
    return JSONResponse(content=await weather_traffic.get_traffic(from_loc, to_loc))

@app.get("/api/weather/briefing")
async def api_weather_briefing():
    return JSONResponse(content=await weather_traffic.get_morning_briefing())

# ── TIER 3: WORKFLOWS ──────────────────────────────────────────────────────

@app.get("/api/workflows")
async def api_list_workflows():
    return JSONResponse(content=workflow_engine.list_workflows())

@app.post("/api/workflows")
async def api_create_workflow(payload: dict = Body(...)):
    result = workflow_engine.create_workflow(payload["name"], payload["steps"], payload.get("trigger", "manual"))
    return JSONResponse(content=result)

@app.get("/api/workflows/{wid}")
async def api_get_workflow(wid: str):
    return JSONResponse(content=workflow_engine.get_workflow(wid))

@app.post("/api/workflows/{wid}/run")
async def api_run_workflow(wid: str, payload: dict = Body(...)):
    result = await workflow_engine.run_workflow(wid, payload.get("context"))
    return JSONResponse(content=result)

@app.delete("/api/workflows/{wid}")
async def api_delete_workflow(wid: str):
    return JSONResponse(content=workflow_engine.delete_workflow(wid))

@app.get("/api/workflows/history")
async def api_workflow_history():
    return JSONResponse(content=workflow_engine.get_run_history())

# ── TIER 3: SKILL LEARNING ─────────────────────────────────────────────────

@app.get("/api/skills/learned")
async def api_learned_skills():
    return JSONResponse(content=skill_learner.get_skills())

@app.post("/api/skills/learn")
async def api_learn_skill(payload: dict = Body(...)):
    result = skill_learner.learn_skill(payload["name"], payload.get("description", ""), payload.get("examples"))
    return JSONResponse(content=result)

@app.post("/api/skills/{sid}/use")
async def api_record_skill_use(sid: str, payload: dict = Body(...)):
    return JSONResponse(content=skill_learner.record_use(sid, payload.get("context", ""), payload.get("success", True)))

@app.post("/api/skills/{sid}/improve")
async def api_improve_skill(sid: str, payload: dict = Body(...)):
    return JSONResponse(content=await skill_learner.improve_skill(sid, payload["example"]))

@app.delete("/api/skills/learned/{sid}")
async def api_delete_learned_skill(sid: str):
    return JSONResponse(content=skill_learner.delete_skill(sid))

@app.get("/api/skills/stats")
async def api_skill_stats():
    return JSONResponse(content=skill_learner.get_usage_stats())

# ── TIER 3: SELF-DIAGNOSIS ─────────────────────────────────────────────────

@app.get("/api/health/full")
async def api_full_health():
    return JSONResponse(content=await self_diagnosis.run_full_check())

@app.get("/api/health/report")
async def api_health_report():
    return JSONResponse(content=self_diagnosis.get_health_report())

@app.get("/api/health/alerts")
async def api_health_alerts(severity: str = None):
    return JSONResponse(content=self_diagnosis.get_alerts(severity))

@app.post("/api/health/fix/{alert_id}")
async def api_auto_fix(alert_id: str):
    return JSONResponse(content=await self_diagnosis.auto_fix(alert_id))

@app.get("/api/health/info")
async def api_system_info():
    return JSONResponse(content=self_diagnosis.get_system_info())

@app.get("/api/health/code")
async def api_code_health():
    return JSONResponse(content=await self_diagnosis.check_code_health())

@app.post("/api/health/self-heal")
async def api_self_heal():
    return JSONResponse(content=await self_diagnosis.self_heal())

@app.post("/api/health/apply-fix")
async def api_apply_fix(request: Request):
    body = await request.json()
    return JSONResponse(content=await self_diagnosis.apply_fix(
        body.get("file", ""),
        body.get("code", ""),
        backup=body.get("backup", True),
    ))

@app.get("/api/monitor")
async def api_monitor():
    from services.monitor_dashboard import monitor_dashboard
    return JSONResponse(content=monitor_dashboard.get_metrics())

@app.get("/api/monitor/latency")
async def api_monitor_latency(last_n: int = 60):
    from services.monitor_dashboard import monitor_dashboard
    return JSONResponse(content=monitor_dashboard.get_latency_history(last_n))

# ── TIER 3: PREFERENCES ────────────────────────────────────────────────────

@app.get("/api/preferences")
async def api_list_preferences(category: str = None):
    return JSONResponse(content=preference_engine.get_all_preferences() if not category else preference_engine.get_preference(category))

@app.post("/api/preferences")
async def api_set_preference(payload: dict = Body(...)):
    preference_engine.set_preference(payload["category"], payload["key"], payload["value"], payload.get("source", "explicit"))
    return JSONResponse(content={"success": True})

@app.get("/api/preferences/style")
async def api_response_style():
    return JSONResponse(content=preference_engine.get_response_style())

@app.get("/api/preferences/hours")
async def api_active_hours():
    return JSONResponse(content=preference_engine.get_active_hours())

@app.get("/api/preferences/topics")
async def api_topic_interests():
    return JSONResponse(content=preference_engine.get_topic_interests())

# ── TIER 4: PHONE (ADB) ────────────────────────────────────────────────────

@app.get("/api/phone/devices")
async def api_phone_devices():
    return JSONResponse(content=await phone_integration.list_devices())

@app.get("/api/phone/notifications")
async def api_phone_notifications():
    return JSONResponse(content=await phone_integration.get_notifications())

@app.post("/api/phone/sms")
async def api_phone_sms(payload: dict = Body(...)):
    return JSONResponse(content=await phone_integration.send_sms(payload["number"], payload["message"]))

@app.get("/api/phone/sms/history")
async def api_phone_sms_history(limit: int = 20):
    """Get SMS history from phone."""
    try:
        result = await phone_integration.get_sms(limit=limit)
        return JSONResponse(content={"success": True, "messages": result.get("messages", []) if isinstance(result, dict) else []})
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)})

@app.post("/api/phone/call")
async def api_phone_call(payload: dict = Body(...)):
    return JSONResponse(content=await phone_integration.make_call(payload["number"]))

@app.post("/api/phone/end-call")
async def api_phone_end_call():
    return JSONResponse(content=await phone_integration.end_call())

@app.get("/api/phone/contacts")
async def api_phone_contacts(query: str = None):
    return JSONResponse(content=await phone_integration.get_contacts(query))

@app.get("/api/phone/battery")
async def api_phone_battery():
    return JSONResponse(content=await phone_integration.get_battery())

@app.get("/api/phone/screenshot")
async def api_phone_screenshot():
    return JSONResponse(content=await phone_integration.screenshot())

# ── TIER 4: SMART HOME ─────────────────────────────────────────────────────

@app.get("/api/smarthome/devices")
async def api_smarthome_devices():
    return JSONResponse(content=await smart_home.get_devices())

@app.post("/api/smarthome/control")
async def api_smarthome_control(payload: dict = Body(...)):
    return JSONResponse(content=await smart_home.control_device(
        payload["device_id"], payload["action"], payload.get("params")
    ))

@app.get("/api/smarthome/scenes")
async def api_smarthome_scenes():
    return JSONResponse(content=await smart_home.get_scenes())

@app.post("/api/smarthome/scene")
async def api_set_scene(payload: dict = Body(...)):
    return JSONResponse(content=await smart_home.set_scene(payload["name"]))

@app.post("/api/smarthome/auto")
async def api_smarthome_auto(payload: dict = Body(...)):
    return JSONResponse(content=await smart_home.auto_mode(payload.get("enabled", True)))

# Guest / scene orchestration presets ("Guest aa rahe hain")
_GUEST_SCENES = {
    "guest": {
        "name": "guest",
        "device_states": {
            "living_light": {"power": "on", "brightness": 90},
            "hall_light": {"power": "on", "brightness": 80},
            "ac_living": {"power": "on", "temperature": 24},
        },
    },
    "party": {
        "name": "party",
        "device_states": {
            "living_light": {"power": "on", "brightness": 40},
            "ac_living": {"power": "on", "temperature": 22},
        },
    },
}

@app.post("/api/smarthome/scene/preset")
async def api_smarthome_scene_preset(payload: dict = Body(...)):
    """Apply a named orchestration preset (guest/party/...), creating it if needed."""
    name = (payload.get("name") or "").lower().strip()
    if not name:
        return JSONResponse(content={"error": "name required"}, status_code=400)
    if name in _GUEST_SCENES and name not in smart_home._scenes:
        await smart_home.create_scene(_GUEST_SCENES[name]["name"], _GUEST_SCENES[name]["device_states"])
    result = await smart_home.set_scene(name)
    # Also flip room mode so local ambiance matches
    try:
        mode = "normal" if name == "guest" else ("movie" if name == "party" else name)
        await agent._execute_tool("set_room_mode", {"mode": mode})
        result["room_mode"] = mode
        result["smart_home"] = agent.smart_home
    except Exception:
        pass
    # Fire-and-forget music cue if spotify configured
    return JSONResponse(content=result)

@app.post("/api/smarthome/orchestrate")
async def api_smarthome_orchestrate(payload: dict = Body(...)):
    """NL orchestration: {intent: 'guests arriving'} → scene + room mode."""
    intent = (payload.get("intent") or "").lower()
    if any(w in intent for w in ("guest", "visitor", "mehmaan")):
        name = "guest"
    elif any(w in intent for w in ("party", "music", "dost")):
        name = "party"
    elif "sleep" in intent or "sona" in intent:
        name = "sleep"
    else:
        name = payload.get("scene", "day")
    return await api_smarthome_scene_preset({"name": name})

# ── TIER 5: MOOD TRACKER ───────────────────────────────────────────────────

@app.get("/api/mood")
async def api_mood_history(days: int = 30):
    return JSONResponse(content=mood_tracker.get_mood_history(days))

@app.post("/api/mood")
async def api_record_mood(payload: dict = Body(...)):
    mood_tracker.record_mood(payload["mood"], payload.get("intensity", 5), payload.get("source", "manual"), payload.get("context", ""))
    return JSONResponse(content={"success": True})

@app.post("/api/mood/analyze")
async def api_analyze_mood(payload: dict = Body(...)):
    return JSONResponse(content=await mood_tracker.analyze_text_mood(payload["text"]))

@app.get("/api/mood/trend")
async def api_mood_trend(days: int = 7):
    return JSONResponse(content=mood_tracker.get_mood_trend(days))

@app.get("/api/mood/summary")
async def api_mood_summary():
    return JSONResponse(content=mood_tracker.get_mood_summary())

@app.get("/api/mood/chart")
async def api_mood_chart(days: int = 7):
    return JSONResponse(content=mood_tracker.get_mood_chart_data(days))

@app.get("/api/mood/suggest")
async def api_mood_suggest(mood: str = "neutral"):
    return JSONResponse(content=await mood_tracker.suggest_mood_action(mood))

# ── TIER 5: HABITS ─────────────────────────────────────────────────────────

@app.get("/api/habits")
async def api_list_habits():
    return JSONResponse(content=habit_builder.list_habits())

@app.post("/api/habits")
async def api_create_habit(payload: dict = Body(...)):
    result = habit_builder.add_habit(payload["name"], payload.get("frequency", "daily"), payload.get("target_count", 1), payload.get("reminders"))
    return JSONResponse(content=result)

@app.post("/api/habits/{hid}/complete")
async def api_complete_habit(hid: str, payload: dict = Body(...)):
    return JSONResponse(content=habit_builder.complete_habit(hid, payload.get("note", "")))

@app.get("/api/habits/daily")
async def api_daily_habits():
    return JSONResponse(content=habit_builder.get_daily_summary())

@app.get("/api/habits/weekly")
async def api_weekly_habits():
    return JSONResponse(content=habit_builder.get_weekly_report())

@app.post("/api/habits/suggest")
async def api_suggest_habits():
    return JSONResponse(content=await habit_builder.suggest_habits())

@app.delete("/api/habits/{hid}")
async def api_delete_habit(hid: str):
    return JSONResponse(content=habit_builder.delete_habit(hid))

# ── TIER 5: KNOWLEDGE GRAPH ────────────────────────────────────────────────

@app.get("/api/knowledge")
async def api_knowledge_entities(entity_type: str = None):
    if entity_type:
        return JSONResponse(content=knowledge_graph.get_entity_type(entity_type))
    return JSONResponse(content=knowledge_graph.get_stats())

@app.post("/api/knowledge/entity")
async def api_add_entity(payload: dict = Body(...)):
    result = knowledge_graph.add_entity(payload["name"], payload["type"], payload.get("properties"))
    return JSONResponse(content=result)

@app.post("/api/knowledge/edge")
async def api_add_edge(payload: dict = Body(...)):
    result = knowledge_graph.add_edge(payload["from_id"], payload["to_id"], payload["relationship"], payload.get("context", ""))
    return JSONResponse(content=result)

@app.get("/api/knowledge/entity/{eid}")
async def api_get_entity(eid: str):
    return JSONResponse(content=knowledge_graph.get_entity(eid))

@app.get("/api/knowledge/search")
async def api_search_knowledge(q: str, entity_type: str = None):
    return JSONResponse(content=knowledge_graph.search_entities(q, entity_type))

@app.post("/api/knowledge/extract")
async def api_extract_knowledge(payload: dict = Body(...)):
    return JSONResponse(content=await knowledge_graph.extract_from_conversation(payload["text"]))

# ── TIER 5: NIGHT MODE ─────────────────────────────────────────────────────

@app.get("/api/night/status")
async def api_night_status():
    return JSONResponse(content={"active": night_mode.is_active()})

@app.post("/api/night/activate")
async def api_night_activate():
    return JSONResponse(content=await night_mode.activate())

@app.post("/api/night/deactivate")
async def api_night_deactivate():
    return JSONResponse(content=await night_mode.deactivate())

@app.post("/api/night/routine")
async def api_night_routine():
    return JSONResponse(content=await night_mode.run_night_routine())

@app.get("/api/night/log")
async def api_night_log():
    return JSONResponse(content=night_mode.get_night_log())

@app.post("/api/night/schedule")
async def api_night_schedule(payload: dict = Body(...)):
    await night_mode.schedule_auto_night(payload.get("night_time", "23:00"))
    await night_mode.schedule_auto_morning(payload.get("morning_time", "7:00"))
    return JSONResponse(content={"success": True})

# ── UNIFIED AUTOMATION DASHBOARD ────────────────────────────────────────────

@app.get("/api/automation/dashboard")
async def api_automation_dashboard():
    """Complete overview of all 35 automation features."""
    goals = await goal_engine.list_goals()
    patterns = await pattern_engine.get_active_patterns()
    corrections = await context_memory.get_corrections()
    notifications = await notification_filter.get_notifications()
    watched = file_watcher.get_watched_folders()
    rules = auto_reply_engine.list_rules()
    skills = skill_learner.get_skills()
    alerts = self_diagnosis.get_alerts()
    prefs = preference_engine.get_all_preferences()
    habits = habit_builder.list_habits()
    stats = knowledge_graph.get_stats()
    return JSONResponse(content={
        "tier_1_real_feel": {
            "goals": len(goals),
            "patterns": len(patterns),
            "corrections": len(corrections),
            "notifications": len(notifications),
        },
        "tier_2_automation": {
            "watched_folders": len(watched),
            "auto_reply_rules": len(rules),
        },
        "tier_3_independent": {
            "workflows": len(workflow_engine.list_workflows()),
            "learned_skills": len(skills),
            "health_alerts": len(alerts),
            "preferences": len(prefs),
        },
        "tier_4_physical": {
            "phone_devices": 0,
            "smart_home_devices": 0,
        },
        "tier_5_proactive": {
            "habits": len(habits),
            "knowledge_entities": stats.get("total_entities", 0),
            "night_mode": night_mode.is_active(),
        },
        "total_features": 35,
    })


# ═══════════════════════════════════════════════════════════
# INTEGRATIONS — WhatsApp, Notion, GitHub, Home Assistant, Google Sheets
# ═══════════════════════════════════════════════════════════

from services.whatsapp_integration import whatsapp
from services.notion_integration import notion_integration
from services.github_integration import github
from services.home_assistant_integration import home_assistant
from services.google_sheets_integration import google_sheets
from services.social_simple_bridge import social_simple
from services.vercel_integration import vercel
from services.linkedin_integration import linkedin

# ── WhatsApp ──
@app.get("/api/whatsapp-full/status")
async def api_whatsapp_full_status():
    return JSONResponse(content=whatsapp.get_status())

@app.post("/api/whatsapp-full/send")
async def api_whatsapp_full_send(payload: dict = Body(...)):
    result = await whatsapp.send_message(payload["to"], payload["message"], payload.get("type", "text"))
    return JSONResponse(content=result)

@app.post("/api/whatsapp-full/template")
async def api_whatsapp_full_template(payload: dict = Body(...)):
    result = await whatsapp.send_template(payload["to"], payload["template"], payload.get("lang", "en_US"), payload.get("params"))
    return JSONResponse(content=result)

@app.get("/api/whatsapp-full/history")
async def api_whatsapp_full_history(phone: str, limit: int = 20):
    result = await whatsapp.get_chat_history(phone, limit)
    return JSONResponse(content={"messages": result})

@app.get("/api/whatsapp-full/unread")
async def api_whatsapp_full_unread():
    result = await whatsapp.get_unread()
    return JSONResponse(content={"unread": result})

@app.post("/api/whatsapp-full/webhook")
async def api_whatsapp_full_webhook(request: Request):
    """Meta WhatsApp webhook. Public by design (Meta calls it), so auth here is
    the HMAC-SHA256 X-Hub-Signature-256 check — requests with a bad/missing
    signature are rejected before any message is processed."""
    raw = await request.body()
    if not whatsapp.verify_webhook_signature(request.headers.get("X-Hub-Signature-256", ""), raw):
        return JSONResponse(content={"error": "bad signature"}, status_code=401)
    try:
        payload = json.loads(raw)
    except Exception:
        return JSONResponse(content={"error": "invalid json"}, status_code=400)
    result = await whatsapp.process_webhook(payload)
    return JSONResponse(content=result)


@app.get("/api/whatsapp-full/webhook")
async def api_whatsapp_full_webhook_verify(request: Request):
    """Meta webhook verification handshake (hub.challenge)."""
    mode = request.query_params.get("hub.mode", "")
    token = request.query_params.get("hub.verify_token", "")
    challenge = request.query_params.get("hub.challenge", "")
    if mode == "subscribe" and whatsapp.check_verify_token(token):
        return HTMLResponse(content=challenge)
    return JSONResponse(content={"error": "verification failed"}, status_code=403)

# ── Notion ──
@app.get("/api/notion/status")
async def api_notion_status():
    return JSONResponse(content=notion_integration.get_status())

@app.get("/api/notion/search")
async def api_notion_search(q: str, type: str = "", limit: int = 10):
    result = await notion_integration.search(q, type, limit)
    return JSONResponse(content=result)

@app.get("/api/notion/page/{page_id}")
async def api_notion_page(page_id: str):
    result = await notion_integration.get_page(page_id)
    return JSONResponse(content=result)

@app.get("/api/notion/page/{page_id}/content")
async def api_notion_page_content(page_id: str):
    result = await notion_integration.get_page_content(page_id)
    return JSONResponse(content=result)

@app.post("/api/notion/page")
async def api_notion_create_page(payload: dict = Body(...)):
    result = await notion_integration.create_page(payload["database_id"], payload["title"], payload.get("properties"))
    return JSONResponse(content=result)

@app.get("/api/notion/database/{db_id}/query")
async def api_notion_query_db(db_id: str, limit: int = 10):
    result = await notion_integration.query_database(db_id, page_size=limit)
    return JSONResponse(content=result)

# ── GitHub ──
@app.get("/api/github/status")
async def api_github_status():
    return JSONResponse(content=github.get_status())

@app.get("/api/github/user")
async def api_github_user():
    result = await github.get_user()
    return JSONResponse(content=result)

@app.get("/api/github/repos")
async def api_github_repos(sort: str = "updated", limit: int = 10):
    result = await github.list_repos(sort, limit)
    return JSONResponse(content=result)

@app.get("/api/github/repos/{full_name}")
async def api_github_repo(full_name: str):
    result = await github.get_repo(full_name)
    return JSONResponse(content=result)

@app.get("/api/github/repos/{repo}/issues")
async def api_github_issues(repo: str, state: str = "open", limit: int = 10):
    result = await github.list_issues(repo, state, limit)
    return JSONResponse(content=result)

@app.post("/api/github/repos/{repo}/issues")
async def api_github_create_issue(repo: str, payload: dict = Body(...)):
    result = await github.create_issue(repo, payload["title"], payload.get("body", ""), payload.get("labels"))
    return JSONResponse(content=result)

@app.get("/api/github/repos/{repo}/pulls")
async def api_github_pulls(repo: str, state: str = "open", limit: int = 10):
    result = await github.list_pulls(repo, state, limit)
    return JSONResponse(content=result)

@app.get("/api/github/repos/{repo}/commits")
async def api_github_commits(repo: str, limit: int = 10):
    result = await github.get_commits(repo, limit)
    return JSONResponse(content=result)

@app.get("/api/github/repos/{repo}/actions")
async def api_github_actions(repo: str, limit: int = 5):
    result = await github.get_actions(repo, limit)
    return JSONResponse(content=result)

# ── Home Assistant ──
@app.get("/api/homeassistant/status")
async def api_ha_status():
    return JSONResponse(content=home_assistant.get_status())

@app.get("/api/homeassistant/states")
async def api_ha_states(domain: str = ""):
    result = await home_assistant.get_states(domain)
    return JSONResponse(content=result)

@app.get("/api/homeassistant/entity/{entity_id:path}")
async def api_ha_entity(entity_id: str):
    result = await home_assistant.get_entity(entity_id)
    return JSONResponse(content=result)

@app.post("/api/homeassistant/service")
async def api_ha_service(payload: dict = Body(...)):
    result = await home_assistant.call_service(payload["domain"], payload["service"], payload["entity_id"], payload.get("data"))
    return JSONResponse(content=result)

@app.post("/api/homeassistant/light")
async def api_ha_light(payload: dict = Body(...)):
    result = await home_assistant.toggle_light(payload["entity_id"], payload.get("state", "toggle"), payload.get("brightness"), payload.get("color"))
    return JSONResponse(content=result)

@app.post("/api/homeassistant/switch")
async def api_ha_switch(payload: dict = Body(...)):
    result = await home_assistant.toggle_switch(payload["entity_id"], payload.get("state", "toggle"))
    return JSONResponse(content=result)

@app.post("/api/homeassistant/climate")
async def api_ha_climate(payload: dict = Body(...)):
    result = await home_assistant.set_climate(payload["entity_id"], payload.get("temperature"), payload.get("mode"))
    return JSONResponse(content=result)

@app.get("/api/homeassistant/automations")
async def api_ha_automations():
    result = await home_assistant.get_automations()
    return JSONResponse(content=result)

@app.post("/api/homeassistant/automation/trigger")
async def api_ha_trigger(payload: dict = Body(...)):
    result = await home_assistant.trigger_automation(payload["entity_id"])
    return JSONResponse(content=result)

@app.post("/api/homeassistant/notification")
async def api_ha_notification(payload: dict = Body(...)):
    result = await home_assistant.send_notification(payload["title"], payload["message"], payload.get("target", ""))
    return JSONResponse(content=result)

# ── Google Sheets ──
@app.get("/api/sheets/status")
async def api_sheets_status():
    return JSONResponse(content=google_sheets.get_status())

@app.get("/api/sheets/{spreadsheet_id}")
async def api_sheets_get(spreadsheet_id: str):
    result = await google_sheets.get_spreadsheet(spreadsheet_id)
    return JSONResponse(content=result)

@app.get("/api/sheets/{spreadsheet_id}/read")
async def api_sheets_read(spreadsheet_id: str, range: str = "Sheet1!A1:Z100"):
    result = await google_sheets.read_range(spreadsheet_id, range)
    return JSONResponse(content=result)

@app.post("/api/sheets/{spreadsheet_id}/write")
async def api_sheets_write(spreadsheet_id: str, payload: dict = Body(...)):
    result = await google_sheets.write_range(spreadsheet_id, payload["range"], payload["values"])
    return JSONResponse(content=result)

@app.post("/api/sheets/{spreadsheet_id}/append")
async def api_sheets_append(spreadsheet_id: str, payload: dict = Body(...)):
    result = await google_sheets.append_rows(spreadsheet_id, payload["range"], payload["values"])
    return JSONResponse(content=result)

@app.post("/api/sheets/create")
async def api_sheets_create(payload: dict = Body(...)):
    result = await google_sheets.create_spreadsheet(payload["title"])
    return JSONResponse(content=result)

# ── Instagram & Facebook (personal accounts via browser — no API keys) ──
@app.get("/api/instagram/status")
async def api_instagram_status():
    return JSONResponse(content=await social_simple.status("instagram"))

@app.post("/api/instagram/login")
async def api_instagram_login():
    """Open visible browser for one-time manual login. Session persists."""
    return JSONResponse(content=await social_simple.login("instagram"))

@app.post("/api/instagram/stop")
async def api_instagram_stop():
    return JSONResponse(content=await social_simple.stop_platform("instagram"))

@app.get("/api/instagram/notifications")
async def api_instagram_notifications():
    return JSONResponse(content=await social_simple.notifications("instagram"))

@app.get("/api/instagram/feed")
async def api_instagram_feed():
    return JSONResponse(content=await social_simple.feed("instagram"))

@app.post("/api/instagram/dm")
async def api_instagram_dm(payload: dict = Body(...)):
    return JSONResponse(content=await social_simple.dm("instagram", payload["target"], payload["message"]))

@app.get("/api/facebook/status")
async def api_facebook_status():
    return JSONResponse(content=await social_simple.status("facebook"))

@app.post("/api/facebook/login")
async def api_facebook_login():
    """Open visible browser for one-time manual login. Session persists."""
    return JSONResponse(content=await social_simple.login("facebook"))

@app.post("/api/facebook/stop")
async def api_facebook_stop():
    return JSONResponse(content=await social_simple.stop_platform("facebook"))

@app.get("/api/facebook/notifications")
async def api_facebook_notifications():
    return JSONResponse(content=await social_simple.notifications("facebook"))

@app.get("/api/facebook/feed")
async def api_facebook_feed():
    return JSONResponse(content=await social_simple.feed("facebook"))

@app.post("/api/facebook/dm")
async def api_facebook_dm(payload: dict = Body(...)):
    return JSONResponse(content=await social_simple.dm("facebook", payload["target"], payload["message"]))


# ── YouTube (browser-based — no API key) ──
@app.get("/api/youtube/status")
async def api_youtube_status():
    return JSONResponse(content=await social_simple.status("youtube"))

@app.get("/api/youtube/search")
async def api_youtube_search(q: str):
    result = await social_simple.yt_search(q)
    return JSONResponse(content=result)

@app.get("/api/youtube/now-playing")
async def api_youtube_now_playing():
    result = await social_simple.yt_now_playing()
    return JSONResponse(content=result)

@app.post("/api/youtube/play")
async def api_youtube_play(payload: dict = Body(...)):
    result = await social_simple.yt_play(payload.get("query", ""))
    return JSONResponse(content=result)

@app.post("/api/youtube/control")
async def api_youtube_control(payload: dict = Body(...)):
    result = await social_simple.yt_control(payload.get("control", ""))
    return JSONResponse(content=result)

# ── Vercel ──
@app.get("/api/vercel/status")
async def api_vercel_status():
    return JSONResponse(content=vercel.get_status())

@app.get("/api/vercel/user")
async def api_vercel_user():
    result = await vercel.get_user()
    return JSONResponse(content=result)

@app.get("/api/vercel/projects")
async def api_vercel_projects(limit: int = 20):
    result = await vercel.list_projects(limit)
    return JSONResponse(content=result)

@app.get("/api/vercel/projects/{project_id}")
async def api_vercel_project(project_id: str):
    result = await vercel.get_project(project_id)
    return JSONResponse(content=result)

@app.get("/api/vercel/deployments")
async def api_vercel_deployments(project_id: str = None, limit: int = 10):
    result = await vercel.list_deployments(project_id, limit)
    return JSONResponse(content=result)

@app.get("/api/vercel/deployments/{deploy_id}")
async def api_vercel_deployment(deploy_id: str):
    result = await vercel.get_deployment(deploy_id)
    return JSONResponse(content=result)

@app.post("/api/vercel/deploy")
async def api_vercel_create_deploy(payload: dict = Body(...)):
    result = await vercel.create_deploy(payload["project_id"], payload["name"], payload.get("files"))
    return JSONResponse(content=result)

# ── LinkedIn ──
@app.get("/api/linkedin/status")
async def api_linkedin_status():
    return JSONResponse(content=linkedin.get_status())

@app.get("/api/linkedin/profile")
async def api_linkedin_profile():
    result = await linkedin.get_profile()
    return JSONResponse(content=result)

@app.get("/api/linkedin/posts")
async def api_linkedin_posts(limit: int = 10):
    result = await linkedin.get_posts(limit)
    return JSONResponse(content=result)

@app.post("/api/linkedin/post")
async def api_linkedin_create_post(payload: dict = Body(...)):
    result = await linkedin.create_post(payload["text"], payload.get("visibility", "PUBLIC"))
    return JSONResponse(content=result)

@app.get("/api/linkedin/comments/{post_id}")
async def api_linkedin_comments(post_id: str, limit: int = 20):
    result = await linkedin.get_post_comments(post_id, limit)
    return JSONResponse(content=result)

@app.post("/api/linkedin/like")
async def api_linkedin_like(payload: dict = Body(...)):
    result = await linkedin.like_post(payload["post_id"])
    return JSONResponse(content=result)

@app.get("/api/linkedin/pages")
async def api_linkedin_pages():
    result = await linkedin.get_company_pages()
    return JSONResponse(content=result)

# ── WhatsApp Simple (No API key — QR scan) ──
@app.get("/api/whatsapp-simple/status")
async def api_whatsapp_simple_status():
    return JSONResponse(content=whatsapp_simple.get_status())

@app.post("/api/whatsapp-simple/start")
async def api_whatsapp_simple_start():
    result = await whatsapp_simple.start()
    return JSONResponse(content=result)

@app.post("/api/whatsapp-simple/stop")
async def api_whatsapp_simple_stop():
    result = await whatsapp_simple.stop()
    return JSONResponse(content=result)

@app.post("/api/whatsapp-simple/reset")
async def api_whatsapp_simple_reset():
    """Clear session and restart fresh to generate new QR code."""
    result = await whatsapp_simple.reset()
    return JSONResponse(content=result)

@app.post("/api/whatsapp-simple/send")
async def api_whatsapp_simple_send(payload: dict = Body(...)):
    result = await whatsapp_simple.send_message(payload["phone"], payload["message"])
    return JSONResponse(content=result)

@app.get("/api/whatsapp-simple/contacts")
async def api_whatsapp_simple_contacts():
    contacts = await whatsapp_simple.get_contacts()
    return JSONResponse(content={"contacts": contacts})

@app.get("/api/whatsapp-simple/chats")
async def api_whatsapp_simple_chats():
    chats = await whatsapp_simple.get_chats()
    return JSONResponse(content={"chats": chats})

@app.get("/api/whatsapp-simple/qr")
async def api_whatsapp_simple_qr(request: Request):
    """Get current QR code for scanning.

    LOCALHOST ONLY: the live pairing QR is never served over the network, so a
    network attacker can't link their device to this WhatsApp account.
    """
    if not is_local_request(request):
        return JSONResponse(
            content={"error": "Forbidden", "message": "QR pairing is only available on localhost"},
            status_code=403,
        )
    return JSONResponse(content={"qr": whatsapp_simple.qr, "connected": whatsapp_simple.connected})


@app.get("/api/cache/stats")
async def api_cache_stats():
    """Get cache statistics."""
    return cache.stats()


@app.post("/api/cache/clear")
async def api_cache_clear():
    """Clear all cache entries."""
    cache.clear()
    return {"success": True, "message": "Cache cleared"}


# ═════════════════════════════════════════════════════════════════════════════
# ROADMAP — Phase 1..5 endpoints
# ═════════════════════════════════════════════════════════════════════════════

# ── 1. RAG Pipeline ──────────────────────────────────────────────────────────

@app.post("/api/rag/upload")
async def api_rag_upload(payload: dict = Body(...)):
    """Upload a document: {filename, content_base64} or {filename, text}."""
    filename = payload.get("filename", "document.txt")
    if payload.get("text") is not None:
        content = str(payload["text"]).encode("utf-8")
    else:
        b64 = payload.get("content_base64", "") or payload.get("content", "")
        try:
            content = base64.b64decode(b64)
        except Exception:
            return JSONResponse(content={"success": False, "error": "invalid base64"}, status_code=400)
    try:
        result = rag_pipeline.ingest(filename, content)
    except Exception as e:
        return JSONResponse(content={"success": False, "error": str(e)}, status_code=400)
    return JSONResponse(content=result)

@app.get("/api/rag/documents")
async def api_rag_documents():
    return JSONResponse(content={"documents": rag_pipeline.list_documents()})

@app.delete("/api/rag/document/{doc_id}")
async def api_rag_delete(doc_id: str):
    return JSONResponse(content={"success": rag_pipeline.delete_document(doc_id)})

@app.post("/api/rag/search")
async def api_rag_search(payload: dict = Body(...)):
    q = payload.get("query", "")
    return JSONResponse(content={"results": rag_pipeline.search(q, top_k=int(payload.get("top_k", 5)))})

@app.post("/api/rag/ask")
async def api_rag_ask(payload: dict = Body(...)):
    """RAG Q&A: retrieve chunks + LLM answer."""
    q = payload.get("query", "").strip()
    if not q:
        return JSONResponse(content={"error": "query required"}, status_code=400)
    hits = rag_pipeline.search(q, top_k=4)
    context = "\n\n".join(f"[{h['filename']}]: {h['text']}" for h in hits)
    prompt = (
        "Answer using ONLY this document context. If not in context, say you don't know.\n\n"
        f"Context:\n{context or '(empty)'}\n\nQuestion: {q}"
    )
    answer = await llm_gateway.generate(prompt, temperature=0.3)
    return JSONResponse(content={"answer": answer or "", "sources": hits})

# ── 2/3. Memory consolidation + context window ──────────────────────────────

@app.post("/api/memory/consolidate/run")
async def api_memory_consolidate_run():
    """Force dream-cycle: decay trivial, reinforce important."""
    return JSONResponse(content=memory_db.consolidate_memories())

@app.post("/api/memory/compress")
async def api_memory_compress(payload: dict = Body(...)):
    return JSONResponse(content=await context_window.compress_archive(
        older_than_days=int(payload.get("older_than_days", 30))
    ))

@app.post("/api/context/manage")
async def api_context_manage(payload: dict = Body(...)):
    """Summarize overflow of a long message list. {messages: [{role,message}]}"""
    messages = payload.get("messages") or []
    result = await context_window.manage(messages)
    return JSONResponse(content=result)

@app.get("/api/context/summaries")
async def api_context_summaries():
    return JSONResponse(content={"summaries": context_window.get_summaries()})

# ── 4. Multi-modal chat (image → vision) ────────────────────────────────────

@app.post("/api/chat/image")
async def api_chat_image(payload: dict = Body(...)):
    """Image upload chat: {image_base64, prompt?, mime_type?} — screenshot→code fix."""
    b64 = payload.get("image_base64", "") or payload.get("image", "")
    if not b64:
        return JSONResponse(content={"error": "image_base64 required"}, status_code=400)
    b64 = b64.split(",", 1)[-1]
    try:
        image_bytes = base64.b64decode(b64)
    except Exception:
        return JSONResponse(content={"error": "invalid base64"}, status_code=400)
    mime = payload.get("mime_type", "image/png")
    prompt = payload.get("prompt") or (
        "Describe this image precisely. If it contains code, a bug, or an error screenshot, "
        "explain the issue and give the fix as code."
    )
    answer = await llm_gateway.generate_vision(prompt, image_bytes, mime)
    # Persist exchange so follow-ups have context
    try:
        memory_db.save_message("user", f"[image] {prompt[:200]}", agent="STONIC")
        memory_db.save_message("assistant", answer or "", agent="STONIC")
    except Exception:
        pass
    return JSONResponse(content={"answer": answer or "", "prompt": prompt})

# ── 5. Proactive advisor ────────────────────────────────────────────────────

@app.post("/api/proactive/check")
async def api_proactive_check():
    alert = await proactive_advisor.check_once()
    return JSONResponse(content={"alert": alert})

@app.get("/api/proactive/status")
async def api_proactive_status():
    return JSONResponse(content={"running": proactive_advisor._running, "cooldown_s": proactive_advisor._cooldown})

# ── 6. Autonomous task execution ────────────────────────────────────────────

@app.post("/api/autonomy/execute")
async def api_autonomy_execute(payload: dict = Body(...)):
    goal = (payload.get("goal") or "").strip()
    if not goal:
        return JSONResponse(content={"error": "goal required"}, status_code=400)
    dry = bool(payload.get("dry_run", False))
    run = await task_executor.execute(goal, dry_run=dry)
    return JSONResponse(content=run)

@app.get("/api/autonomy/history")
async def api_autonomy_history(limit: int = 20):
    return JSONResponse(content={"runs": task_executor.get_history(limit)})

# ── 8. Code generation pipeline ─────────────────────────────────────────────

@app.post("/api/code/pipeline")
async def api_code_pipeline(payload: dict = Body(...)):
    feature = (payload.get("feature") or "").strip()
    if not feature:
        return JSONResponse(content={"error": "feature required"}, status_code=400)
    repo = payload.get("repo")
    if repo and repo not in CODE_PIPELINE_ALLOWED_REPOS:
        return JSONResponse(
            content={"error": f"repo '{repo}' is not in CODE_PIPELINE_ALLOWED_REPOS; PR creation refused"},
            status_code=403,
        )
    result = await code_pipeline.run_feature(
        feature,
        run_tests=payload.get("run_tests", True),
        repo=repo,
    )
    return JSONResponse(content=result)

# ── 11. Slack / Discord ─────────────────────────────────────────────────────

@app.get("/api/slack/status")
async def api_slack_status():
    return JSONResponse(content=slack_bridge.get_status())

@app.post("/api/slack/events")
async def api_slack_events(request: Request):
    raw = await request.body()
    try:
        payload = json.loads(raw)
    except Exception:
        return JSONResponse(content={"error": "invalid json"}, status_code=400)
    ts = request.headers.get("X-Slack-Request-Timestamp", "")
    sig = request.headers.get("X-Slack-Signature", "")
    if not slack_bridge.verify_signature(ts, sig, raw):
        return JSONResponse(content={"error": "bad signature"}, status_code=401)
    return JSONResponse(content=await slack_bridge.handle_event(payload))

@app.post("/api/slack/send")
async def api_slack_send(payload: dict = Body(...)):
    return JSONResponse(content=await slack_bridge.send(payload.get("channel", ""), payload.get("text", "")))

@app.get("/api/discord/status")
async def api_discord_status():
    return JSONResponse(content=discord_bridge.get_status())

@app.post("/api/discord/interactions")
async def api_discord_interactions(payload: dict = Body(...)):
    return JSONResponse(content=await discord_bridge.handle_interaction(payload))

@app.post("/api/discord/send")
async def api_discord_send(payload: dict = Body(...)):
    return JSONResponse(content=await discord_bridge.send(
        str(payload.get("channel_id", "")), payload.get("text", "")
    ))

# ── 13. Calendar conflicts ──────────────────────────────────────────────────

@app.get("/api/calendar/conflicts")
async def api_calendar_conflicts():
    """Detect overlapping events in the local calendar store."""
    events = []
    for e in calendar_engine._events.values():
        try:
            s = datetime.fromisoformat(e.get("start_time", ""))
            en = datetime.fromisoformat(e.get("end_time", "")) if e.get("end_time") else s
            events.append({"id": e.get("id"), "title": e.get("title"), "start": s, "end": en})
        except Exception:
            continue
    events.sort(key=lambda x: x["start"])
    conflicts = []
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            a, b = events[i], events[j]
            if b["start"] < a["end"] and a["start"] < b["end"]:
                conflicts.append({
                    "a": {"title": a["title"], "start": a["start"].isoformat(), "end": a["end"].isoformat()},
                    "b": {"title": b["title"], "start": b["start"].isoformat(), "end": b["end"].isoformat()},
                })
    return JSONResponse(content={"conflicts": conflicts, "checked": len(events)})

# ── 15. Multi-device sync ───────────────────────────────────────────────────

_SYNC_PATH = Path(__file__).parent / "data" / "device_sync.json"

@app.get("/api/sync/state")
async def api_sync_state():
    if _SYNC_PATH.exists():
        try:
            return JSONResponse(content=json.loads(_SYNC_PATH.read_text()))
        except Exception:
            pass
    return JSONResponse(content={"turns": [], "facts": {}, "updated_at": 0})

@app.post("/api/sync/state")
async def api_sync_state_push(payload: dict = Body(...)):
    """Devices push/pull shared context (recent turns + core facts)."""
    state = {"turns": [], "facts": {}, "updated_at": time.time()}
    if _SYNC_PATH.exists():
        try:
            state = json.loads(_SYNC_PATH.read_text())
        except Exception:
            pass
    if payload.get("turns"):
        state["turns"] = (state.get("turns") or []) + payload["turns"]
        state["turns"] = state["turns"][-50:]
    if payload.get("facts"):
        state["facts"].update(payload["facts"])
    state["updated_at"] = time.time()
    _SYNC_PATH.parent.mkdir(parents=True, exist_ok=True)
    _SYNC_PATH.write_text(json.dumps(state, indent=2, default=str))
    # optionally seed facts into memory
    for k, v in (payload.get("facts") or {}).items():
        try:
            memory_db.save_fact(str(k), str(v), category="sync")
        except Exception:
            pass
    return JSONResponse(content={"success": True, "updated_at": state["updated_at"]})

# ── 17. Audit trail ─────────────────────────────────────────────────────────

@app.get("/api/audit")
async def api_audit(limit: int = 50, agent: str = ""):
    from agents.activity_logger import activity_logger
    entries = activity_logger.get_recent_activities(limit)
    if agent:
        entries = [e for e in entries if (e.get("agent") or "").upper() == agent.upper()]
    # enrich with authorize/risk info when present
    for e in entries:
        kw = e.get("kwargs") or {}
        e.setdefault("authorized_by", kw.get("authorized_by") or kw.get("user") or "local")
        e.setdefault("why", kw.get("why") or kw.get("reason") or e.get("command", "")[:80])
    return JSONResponse(content={"entries": entries})

@app.get("/api/audit/stats")
async def api_audit_stats():
    from agents.activity_logger import activity_logger
    return JSONResponse(content=activity_logger.get_system_stats())

# ── 19. Cost tracker ────────────────────────────────────────────────────────

@app.get("/api/cost")
async def api_cost(days: int = 7):
    return JSONResponse(content=cost_tracker.summary(days))

@app.get("/api/cost/budget")
async def api_cost_budget():
    s = cost_tracker.summary(1)
    return JSONResponse(content={
        "daily_limit_usd": s["daily_limit_usd"],
        "today_cost_usd": s["today_cost_usd"],
        "over_budget": s["over_budget"],
    })

@app.post("/api/cost/budget")
async def api_cost_budget_set(payload: dict = Body(...)):
    return JSONResponse(content=cost_tracker.set_budget(float(payload.get("daily_limit_usd", 0))))

@app.post("/api/cost/record")
async def api_cost_record(payload: dict = Body(...)):
    return JSONResponse(content=cost_tracker.record(
        payload.get("provider", "unknown"),
        model=payload.get("model", ""),
        prompt_chars=int(payload.get("prompt_chars", 0)),
        completion_chars=int(payload.get("completion_chars", 0)),
    ))

# ── 20. Federated learning ──────────────────────────────────────────────────

@app.post("/api/federated/round")
async def api_federated_round():
    return JSONResponse(content=await federated_learning.run_round())

@app.get("/api/federated/status")
async def api_federated_status():
    return JSONResponse(content=federated_learning.status())

@app.post("/api/federated/update")
async def api_federated_update(payload: dict = Body(...)):
    """Peer node: receive a weight delta, return our local update."""
    # Accept peer update (average into local immediately if weights match)
    peer = payload.get("update") or {}
    local = federated_learning.local_update()
    if peer.get("weights") and local.get("weights") and len(peer["weights"]) == len(local["weights"]):
        avg = federated_learning.average_weights([peer["weights"], local["weights"]])
        local["weights"] = avg
    return JSONResponse(content={"update": local})

# ── 21. Digital twin page ───────────────────────────────────────────────────

@app.get("/digital-twin", response_class=HTMLResponse)
@app.get("/twin", response_class=HTMLResponse)
async def digital_twin_page(request: Request):
    return templates.TemplateResponse(request, "digital_twin.html", {"request": request})

# ── 23. AR overlay ──────────────────────────────────────────────────────────

@app.get("/ar", response_class=HTMLResponse)
async def ar_page(request: Request):
    return templates.TemplateResponse(request, "ar_overlay.html", {"request": request})

@app.post("/api/ar/identify")
async def api_ar_identify(payload: dict = Body(...)):
    """Capture/vision → labels for AR overlay."""
    b64 = payload.get("image_base64", "") or payload.get("image", "")
    if not b64 and payload.get("source") == "camera":
        cap = camera_service.capture_frame()
        b64 = cap.get("frame") or cap.get("image_base64") or ""
        if b64.startswith("data:"):
            b64 = b64.split(",", 1)[-1]
    if not b64 and payload.get("source") == "screen":
        cap = screen_capture.capture_full_screen()
        b64 = cap.get("frame") or cap.get("image_base64") or ""
        if b64.startswith("data:"):
            b64 = b64.split(",", 1)[-1]
    if not b64:
        return JSONResponse(content={"error": "image_base64 or source required"}, status_code=400)
    b64 = b64.split(",", 1)[-1]
    try:
        image_bytes = base64.b64decode(b64)
    except Exception:
        return JSONResponse(content={"error": "invalid base64"}, status_code=400)
    user_prompt = payload.get("prompt") or "List visible objects"
    prompt = (
        f"{user_prompt}. "
        "Return ONLY JSON: {{\"labels\":[{{\"label\":\"...\",\"x\":50,\"y\":50}}]}} "
        "where x,y are percentages 0-100."
    )
    answer = await llm_gateway.generate_vision(prompt, image_bytes, payload.get("mime_type", "image/png"))
    labels = []
    if answer:
        try:
            start, end = answer.find("{"), answer.rfind("}")
            if start >= 0 and end > start:
                labels = (json.loads(answer[start:end + 1]) or {}).get("labels") or []
        except Exception:
            pass
    return JSONResponse(content={"answer": answer or "", "labels": labels})

# ── 25. Swarm intelligence ──────────────────────────────────────────────────

@app.post("/api/swarm/run")
async def api_swarm_run(payload: dict = Body(...)):
    task = (payload.get("task") or payload.get("goal") or "").strip()
    if not task:
        return JSONResponse(content={"error": "task required"}, status_code=400)
    agents_n = int(payload.get("agents", 3))
    return JSONResponse(content=await swarm.run(task, agents_n))

@app.get("/api/swarm/history")
async def api_swarm_history():
    return JSONResponse(content={"runs": swarm.history})


if __name__ == "__main__":
    import uvicorn
    server_host = os.environ.get("SERVER_HOST", "127.0.0.1")
    uvicorn.run(app, host=server_host, port=config.defaults.SERVER_PORT)
