from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request, Form, Body
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
import asyncio
import json
import time
import os
import sys
import psutil

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
from services.config import config
from agents.jarvis_agent import JarvisAgent
from agents.memory_db import memory_db
from agents.cognitive_learner import cognitive_learner
from services.llm_gateway import llm_gateway
from services.tts_engine import TTSEngine
from services.telegram_bridge import telegram_bridge
from services.passive_ingestor import passive_ingestor
from services.vault_manager import vault_manager
from services.chrono_daemon import chrono_daemon
from services.network_bridge import network_bridge
from services.screen_mirror import screen_mirror
from services.notification_relay import notification_relay
from services.camera_service import camera_service
from services.screen_capture import screen_capture
from services.whatsapp_service import whatsapp
from services.reminder_service import reminder_service
from services.desktop_automation import desktop
from services.browser_automation import browser
from services.auto_agent import auto_agent
from services.voice_input import voice_input
from services.api_integrations import gmail, calendar_api, whatsapp_business, spotify, weather, news, maps, telegram, notion, github
from services.super_features import (
    chat_memory, smart_replies, voice_history, learning_dashboard,
    task_manager, daily_report, password_generator, image_generator,
    doc_summarizer, notification_center, activity_monitor,
    app_usage_tracker, call_log, sms_automation, battery_optimizer,
    photo_sync, location_tracker, tab_manager, youtube_control
)
from services.local_ai_service import local_ai

# Full system-control stack (function calling + risk tiers + wake word + vision)
from services.tool_registry import tool_registry
from services.voice_command_engine import voice_command_engine

# Main event loop reference — used by voice stream callbacks (from mic thread)
_voice_loop: asyncio.AbstractEventLoop = None
from agents.skill_registry import skill_registry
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

# Endpoints that are ALWAYS public (no auth required)
PUBLIC_ENDPOINTS = {
    "/",
    "/api/health",
    "/api/status",
    "/ws",
}

# Endpoints that REQUIRE auth when JARVIS_API_KEY is set
PROTECTED_ENDPOINTS = {
    "/api/code/run",
    "/api/memory/clear",
    "/api/memory/vault/export",
    "/api/memory/vault/restore",
    "/api/phone/shell",
    "/api/phone/connect",
    "/api/phone/disconnect",
}

def is_auth_required(path: str) -> bool:
    """Check if a path requires authentication."""
    if not JARVIS_API_KEY:
        return False
    if path in PUBLIC_ENDPOINTS:
        return False
    if path.startswith("/ws"):
        return False
    # Dashboard static files are always public
    if path.startswith("/static") or path.endswith(".html") or path.endswith(".js") or path.endswith(".css"):
        return False
    return True

def verify_api_key(request) -> bool:
    """Verify API key from header or query parameter."""
    if not JARVIS_API_KEY:
        return True
    # Check X-API-Key header
    api_key = request.headers.get("X-API-Key", "")
    if api_key == JARVIS_API_KEY:
        return True
    # Check query parameter
    api_key_param = request.query_params.get("api_key", "")
    if api_key_param == JARVIS_API_KEY:
        return True
    return False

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

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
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

    await agent.start()
    sentry_task = asyncio.create_task(sentry_worker())
    telegram_task = asyncio.create_task(telegram_bridge.start())
    ingestor_task = asyncio.create_task(passive_ingestor.start())
    chrono_task = asyncio.create_task(chrono_daemon.start())

    # Auto-rebuild vector search index on startup
    try:
        from services.vector_search import get_hybrid_search
        hs = get_hybrid_search()
        hs.rebuild_index()
    except Exception as e:
        print(f"Vector search rebuild warning: {e}")

    print(" Stonic/Jarvis Living Core, Proactive Sentry, Mobile Bridge, Passive Ingestor & ChronoDaemon Online!")
    yield
    chrono_daemon.stop()
    chrono_task.cancel()
    passive_ingestor.stop()
    ingestor_task.cancel()
    telegram_bridge.stop()
    telegram_task.cancel()
    sentry_task.cancel()
    await agent.stop()
    print(" Living Core Offline.")

app = FastAPI(title="Jarvis AI OS - Command Center", version="2.0.0", lifespan=lifespan)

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
    """API key authentication middleware for sensitive endpoints."""
    path = request.url.path
    if is_auth_required(path) and not verify_api_key(request):
        return JSONResponse(
            content={"error": "Unauthorized", "message": "Valid X-API-Key header required"},
            status_code=401
        )
    return await call_next(request)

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
    await manager.connect(websocket)
    try:
        # Send initial full status & circuits
        await manager.send_personal_message({
            "type": "init",
            "status": agent.get_status(),
            "headlines": agent.headlines,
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

            except asyncio.TimeoutError:
                continue
            except json.JSONDecodeError:
                continue

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"Client {client_id} disconnected")

async def handle_agent_command(command: str, websocket: WebSocket, target_agent: Optional[str] = None, audio_telemetry: Optional[dict] = None):
    """Process command with real-time token streaming and instant response + background TTS."""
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
            await manager.send_personal_message({
                "type": "stream_token",
                "delta": chunk.get("delta", "")
            }, websocket)
        elif chunk_type == "done":
            reply_text = chunk.get("reply", "")
            speech_text = chunk.get("speech_text")
            agent_name = chunk.get("agent", "STONIC")
            emotion_data = chunk.get("emotion")
            emotion_str = emotion_data.get("emotion", "calm") if isinstance(emotion_data, dict) else (emotion_data or "calm")

            # INSTANT: Send text response immediately (no TTS wait)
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

            # BACKGROUND: Generate TTS audio and send when ready
            if reply_text:
                asyncio.create_task(_generate_and_send_audio(
                    reply_text, speech_text, agent_name, emotion_str, websocket
                ))

async def _generate_and_send_audio(reply_text: str, speech_text: Optional[str], agent_name: str, emotion_str: str, websocket: WebSocket):
    """Generate TTS audio in background and send audio_chunk when ready."""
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
        tts_res = await TTSEngine.synthesize(
            reply_text,
            voice=agent_name.lower(),
            emotion=emotion_str,
            speech_text=speech_text
        )
        if tts_res and tts_res.get("audio_base64"):
            await manager.send_personal_message({
                "type": "audio_chunk",
                "audio_base64": tts_res.get("audio_base64"),
                "mime_type": tts_res.get("mime_type", "audio/mpeg"),
                "agent": agent_name,
                "emotion": emotion_str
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

@app.get("/api/headlines")
async def get_headlines():
    return {"headlines": agent.headlines}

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

@app.post("/api/phone/swipe")
async def api_phone_swipe(payload: dict = Body(...)):
    """Forward swipe gesture to connected Android device."""
    x1_pct = payload.get("x1_pct", 0.5)
    y1_pct = payload.get("y1_pct", 0.8)
    x2_pct = payload.get("x2_pct", 0.5)
    y2_pct = payload.get("y2_pct", 0.2)
    duration = payload.get("duration", 250)
    res = await asyncio.to_thread(agent.adb_tools['send_swipe_input'], x1_pct, y1_pct, x2_pct, y2_pct, duration)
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

    # SAFETY: Block dangerous shell commands
    DANGEROUS_SHELL_PATTERNS = [
        "rm -rf", "mkfs", "dd if=", "> /dev/", "chmod 777",
        "wget ", "curl ", "nc ", "netcat", "/etc/passwd", "/etc/shadow",
        "shutdown", "reboot", "halt", "init 0", "init 6",
        "systemctl", "service ", "kill -9 1", "killall",
    ]
    code_lower = code.lower()
    for pattern in DANGEROUS_SHELL_PATTERNS:
        if pattern in code_lower:
            return {"success": False, "output": f"Blocked: potentially dangerous command detected ('{pattern}')", "code": code, "lang": lang}

    # SAFETY: Limit code length
    if len(code) > 50000:
        return {"success": False, "output": "Code too long (max 50,000 characters)", "code": code, "lang": lang}

    if lang == "python":
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_path = f.name
        res = agent.system_tools['run_shell_command'](f"timeout 30 python3 {temp_path}")
        import os
        if os.path.exists(temp_path):
            os.remove(temp_path)
    else:
        # Shell: wrap in timeout to prevent infinite loops
        res = agent.system_tools['run_shell_command'](f"timeout 30 bash -c '{code.replace(chr(39), chr(39)+chr(92)+chr(39)+chr(39))}'")

    return {
        "success": res.get("success", False),
        "output": res.get("output", "")[:5000],
        "code": code,
        "lang": lang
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

@app.get("/api/memory/overview")
async def api_get_memory_overview():
    """Retrieve full 5-tier living memory brain snapshot."""
    return memory_db.get_memory_overview()

@app.get("/api/memory/facts")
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

@app.get("/api/skills")
async def api_skills_list():
    """List all registered skills."""
    skills = skill_registry.get_all_skills()
    return JSONResponse(content={"skills": skills})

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
    x1 = payload.get("x1", 0.5)
    y1 = payload.get("y1", 0.2)
    x2 = payload.get("x2", 0.5)
    y2 = payload.get("y2", 0.8)
    duration = payload.get("duration", 300)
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

@app.post("/api/phone/screenshot")
async def api_phone_screenshot():
    """Capture phone screenshot."""
    result = network_bridge.capture_screenshot()
    return JSONResponse(content=result)

@app.get("/api/phone/notifications")
async def api_phone_notifications(request: Request):
    """Get phone notifications."""
    limit = request.query_params.get("limit", config.limits.DEFAULT_NOTIFICATION_LIMIT)
    result = network_bridge.get_notifications(int(limit))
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
async def api_screen_capture():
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
async def api_stonic_see_camera():
    """Capture camera and send to Stonic for analysis."""
    result = camera_service.capture_for_analysis()
    if result["success"]:
        return JSONResponse(content={
            "success": True,
            "frame": result["frame"],
            "message": "Camera captured. Send to Gemini for mood/face analysis.",
        })
    return JSONResponse(content=result)

# ==========================================
# WHATSAPP AUTOMATION ENDPOINTS
# ==========================================

@app.get("/api/whatsapp/status")
async def api_whatsapp_status():
    """Get WhatsApp automation status."""
    status = whatsapp.get_status()
    return JSONResponse(content=status)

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
async def api_reminders_upcoming():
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

@app.post("/api/desktop/screenshot")
async def api_desktop_screenshot():
    """Take a screenshot."""
    result = desktop.take_screenshot()
    return JSONResponse(content=result)

@app.post("/api/desktop/click")
async def api_desktop_click(payload: dict = Body(...)):
    """Click at coordinates."""
    x = payload.get("x", 0)
    y = payload.get("y", 0)
    button = payload.get("button", "left")
    result = desktop.click_at(x, y, button)
    return JSONResponse(content=result)

@app.post("/api/desktop/type")
async def api_desktop_type(payload: dict = Body(...)):
    """Type text."""
    text = payload.get("text", "")
    if not text:
        return JSONResponse(content={"error": "text required"}, status_code=400)
    result = desktop.type_text(text)
    return JSONResponse(content=result)

@app.post("/api/desktop/key")
async def api_desktop_key(payload: dict = Body(...)):
    """Press a key."""
    key = payload.get("key", "")
    if not key:
        return JSONResponse(content={"error": "key required"}, status_code=400)
    result = desktop.press_key(key)
    return JSONResponse(content=result)

@app.post("/api/desktop/hotkey")
async def api_desktop_hotkey(payload: dict = Body(...)):
    """Press key combination."""
    keys = payload.get("keys", [])
    if not keys:
        return JSONResponse(content={"error": "keys required"}, status_code=400)
    result = desktop.hotkey(*keys)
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
    if not VOICECMD_ENABLED:
        return JSONResponse(content={"success": False, "error": "Voice command engine not loaded"})

    jarvis = agent

    async def on_voice_command(transcript: str):
        """Voice transcript → system control → Stonic speaks the result."""
        try:
            result = await jarvis.execute_command(transcript)
            reply = result.get("response", "")
            if reply and jarvis.ws_manager:
                await jarvis.ws_manager.broadcast(json.dumps({
                    "type": "voice_command_result",
                    "transcript": transcript,
                    "reply": reply,
                }))
        except Exception as e:
            print(f"[VoiceCommand] execution failed: {e}")

    # Stream live voice events (partial transcripts, wake word, barge-in) to all clients
    def on_stream_event(event_type: str, text: str):
        try:
            payload = json.dumps({"type": f"voice_{event_type}", "text": text})
            if jarvis.ws_manager:
                # Fire-and-forget broadcast from the audio thread
                asyncio.get_event_loop().create_task(
                    jarvis.ws_manager.broadcast(payload)
                )
        except RuntimeError:
            # No running loop in this thread — use the stored loop
            try:
                asyncio.run_coroutine_threadsafe(
                    jarvis.ws_manager.broadcast(payload), _voice_loop
                )
            except Exception:
                pass

    voice_command_engine.on_stream_event(on_stream_event)
    result = voice_command_engine.start(on_voice_command)
    return JSONResponse(content=result)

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
async def api_set_risk_level(payload: dict = Body(...)):
    """Set risk level: conservative | balanced | fearless."""
    from services.risk_engine import risk_engine
    result = risk_engine.set_risk_level(payload.get("level", ""))
    return JSONResponse(content=result)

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
async def api_weather_forecast(city: str = config.defaults.DEFAULT_CITY, days: int = 5):
    """Get weather forecast."""
    result = weather.get_forecast(city, days)
    return JSONResponse(content=result)

# ==========================================
# 6. NEWS API ENDPOINTS
# ==========================================

@app.get("/api/news/headlines")
async def api_news_headlines(category: str = "general", country: str = config.defaults.DEFAULT_COUNTRY_CODE):
    """Get top headlines."""
    result = news.get_headlines(country, category)
    return JSONResponse(content=result)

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
# 9. NOTION API ENDPOINTS
# ==========================================

@app.post("/api/notion/search")
async def api_notion_search(payload: dict = Body(...)):
    """Search Notion pages."""
    query = payload.get("query", "")
    result = notion.search_pages(query)
    return JSONResponse(content=result)

@app.post("/api/notion/create")
async def api_notion_create(payload: dict = Body(...)):
    """Create Notion page."""
    title = payload.get("title", "")
    content = payload.get("content", "")
    parent_id = payload.get("parent_id", None)
    result = notion.create_page(title, content, parent_id)
    return JSONResponse(content=result)

@app.get("/api/notion/page/{page_id}")
async def api_notion_page(page_id: str):
    """Get Notion page."""
    result = notion.get_page(page_id)
    return JSONResponse(content=result)

@app.post("/api/notion/append")
async def api_notion_append(payload: dict = Body(...)):
    """Append to Notion page."""
    page_id = payload.get("page_id", "")
    content = payload.get("content", "")
    result = notion.append_block(page_id, content)
    return JSONResponse(content=result)

# ==========================================
# 10. GITHUB API ENDPOINTS
# ==========================================

@app.get("/api/github/repos")
async def api_github_repos():
    """Get user repositories."""
    result = github.get_repos()
    return JSONResponse(content=result)

@app.get("/api/github/issues/{repo}")
async def api_github_issues(repo: str):
    """Get repository issues."""
    result = github.get_issues(repo)
    return JSONResponse(content=result)

@app.post("/api/github/issue/create")
async def api_github_create_issue(payload: dict = Body(...)):
    """Create GitHub issue."""
    repo = payload.get("repo", "")
    title = payload.get("title", "")
    body = payload.get("body", "")
    result = github.create_issue(repo, title, body)
    return JSONResponse(content=result)

@app.get("/api/github/pulls/{repo}")
async def api_github_pulls(repo: str):
    """Get pull requests."""
    result = github.get_pull_requests(repo)
    return JSONResponse(content=result)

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
# NOTIFICATION CENTER
# ==========================================

@app.post("/api/notifications/add")
async def api_notifications_add(payload: dict = Body(...)):
    title = payload.get("title", "")
    message = payload.get("message", "")
    category = payload.get("category", "info")
    priority = payload.get("priority", "normal")
    result = notification_center.add(title, message, category, priority)
    return JSONResponse(content=result)

@app.get("/api/notifications")
async def api_notifications(unread_only: bool = False):
    result = notification_center.get_all(unread_only)
    return JSONResponse(content=result)

@app.post("/api/notifications/read/{notif_id}")
async def api_notifications_read(notif_id: int):
    result = notification_center.mark_read(notif_id)
    return JSONResponse(content=result)

@app.delete("/api/notifications")
async def api_notifications_clear():
    result = notification_center.clear()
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

@app.post("/api/phone/sms/send")
async def api_phone_sms_send(payload: dict = Body(...)):
    number = payload.get("number", "")
    message = payload.get("message", "")
    result = sms_automation.send_sms(number, message)
    return JSONResponse(content=result)

@app.get("/api/phone/sms")
async def api_phone_sms(limit: int = config.limits.DEFAULT_CALL_LOG_LIMIT):
    result = sms_automation.get_recent_sms(limit)
    return JSONResponse(content=result)

@app.get("/api/phone/battery")
async def api_phone_battery():
    result = battery_optimizer.get_battery_status()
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
async def api_youtube_search(payload: dict = Body(...)):
    query = payload.get("query", "")
    result = youtube_control.search_and_play(query)
    return JSONResponse(content=result)

@app.post("/api/youtube/channel")
async def api_youtube_channel(payload: dict = Body(...)):
    channel = payload.get("channel", "")
    result = youtube_control.open_channel(channel)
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=config.defaults.SERVER_PORT)
