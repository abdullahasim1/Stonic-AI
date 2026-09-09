# =========================================================
# JARVIS AI OS - COMMAND CENTER SERVER
# Modular FastAPI with Route Separation
# =========================================================

from fastapi import FastAPI, WebSocket, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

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
from services.local_ai_service import local_ai
from services.super_features import (
    chat_memory, smart_replies, voice_history, learning_dashboard,
    task_manager, daily_report, password_generator, image_generator,
    doc_summarizer, notification_center, activity_monitor,
    app_usage_tracker, call_log, sms_automation, battery_optimizer,
    photo_sync, location_tracker, tab_manager, youtube_control
)

from routes import health, phone, features, api_integrations, chat

# ==========================================
# SECURITY: API Key Authentication
# ==========================================
JARVIS_API_KEY = os.environ.get("JARVIS_API_KEY", "").strip()
PUBLIC_ENDPOINTS = {"/", "/api/health", "/api/status", "/ws"}
PROTECTED_ENDPOINTS = {"/api/code/run", "/api/memory/clear", "/api/phone/shell", "/api/phone/connect", "/api/phone/disconnect"}

def is_auth_required(path: str) -> bool:
    if not JARVIS_API_KEY: return False
    if path in PUBLIC_ENDPOINTS or path.startswith("/ws"): return False
    if path.startswith("/static") or path.endswith((".html", ".js", ".css")): return False
    return True

def verify_api_key(request) -> bool:
    if not JARVIS_API_KEY: return True
    api_key = request.headers.get("X-API-Key", "") or request.query_params.get("api_key", "")
    return api_key == JARVIS_API_KEY

# ==========================================
# WEBSOCKET CONNECTION MANAGER
# ==========================================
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
        try: await websocket.send_json(message)
        except Exception: pass

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try: await connection.send_json(message)
            except Exception: pass

manager = ConnectionManager()
agent: JarvisAgent = JarvisAgent(websocket_manager=manager)
telegram_bridge.agent = agent

async def broadcast_memory_learned(fact: dict):
    await manager.broadcast({"type": "memory_learned", "fact": fact})

cognitive_learner.on_memory_learned(broadcast_memory_learned)

# ==========================================
# BACKGROUND WORKERS
# ==========================================
async def sentry_worker():
    await asyncio.sleep(12)
    while True:
        try:
            alert = await agent.check_proactive_sentry()
            if alert: await manager.broadcast(alert)
        except Exception: pass
        await asyncio.sleep(45)

# ==========================================
# LIFESPAN & APP SETUP
# ==========================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    await agent.start()
    sentry_task = asyncio.create_task(sentry_worker())
    telegram_task = asyncio.create_task(telegram_bridge.start())
    ingestor_task = asyncio.create_task(passive_ingestor.start())
    chrono_task = asyncio.create_task(chrono_daemon.start())

    try:
        from services.vector_search import get_hybrid_search
        hs = get_hybrid_search()
        hs.rebuild_index()
    except Exception as e:
        print(f"Vector search rebuild warning: {e}")

    print("Stonic/Jarvis Living Core Online!")
    yield
    chrono_daemon.stop()
    chrono_task.cancel()
    passive_ingestor.stop()
    ingestor_task.cancel()
    telegram_bridge.stop()
    telegram_task.cancel()
    sentry_task.cancel()
    await agent.stop()
    print("Living Core Offline.")

app = FastAPI(title="Jarvis AI OS", version="3.0.0", lifespan=lifespan)

# ==========================================
# MIDDLEWARE
# ==========================================
@app.middleware("http")
async def add_no_cache_headers(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/static") or path in ["/", "/dashboard"]:
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate, max-age=0"
    return response

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    path = request.url.path
    if is_auth_required(path) and not verify_api_key(request):
        return JSONResponse(content={"error": "Unauthorized"}, status_code=401)
    return await call_next(request)

# ==========================================
# STATIC FILES & TEMPLATES
# ==========================================
app.mount("/static", StaticFiles(directory="ui/static"), name="static")
templates = Jinja2Templates(directory="ui/templates")

# ==========================================
# REGISTER ROUTES
# ==========================================
app.include_router(health.router)
app.include_router(chat.router)
app.include_router(phone.router)
app.include_router(features.router)
app.include_router(api_integrations.router)

# Initialize route dependencies
chat.init_chat_routes(agent, manager)
phone.init_phone_routes(network_bridge, screen_mirror, notification_relay, camera_service, screen_capture)
features.init_feature_routes(
    chat_memory, smart_replies, voice_history, learning_dashboard,
    task_manager, daily_report, password_generator, image_generator,
    doc_summarizer, notification_center, activity_monitor,
    app_usage_tracker, call_log, sms_automation, battery_optimizer,
    photo_sync, location_tracker, tab_manager, youtube_control
)
api_integrations.init_api_routes(gmail, calendar_api, whatsapp_business, spotify, weather, news, maps, telegram, notion, github)

# ==========================================
# DESKTOP AUTOMATION ROUTES
# ==========================================
@app.get("/api/desktop/screens")
async def desktop_screens():
    return JSONResponse(content=desktop.get_screens())

@app.post("/api/desktop/mouse/move")
async def desktop_mouse_move(payload: dict):
    return JSONResponse(content=desktop.mouse_move(payload.get("x", 0), payload.get("y", 0)))

@app.post("/api/desktop/mouse/click")
async def desktop_mouse_click(payload: dict):
    return JSONResponse(content=desktop.mouse_click(payload.get("button", "left")))

@app.post("/api/desktop/keyboard/type")
async def desktop_keyboard_type(payload: dict):
    return JSONResponse(content=desktop.type_text(payload.get("text", "")))

@app.post("/api/desktop/keyboard/shortcut")
async def desktop_keyboard_shortcut(payload: dict):
    return JSONResponse(content=desktop.hotkey(*payload.get("keys", [])))

@app.post("/api/desktop/app/open")
async def desktop_app_open(payload: dict):
    return JSONResponse(content=desktop.open_app(payload.get("command", "")))

# ==========================================
# BROWSER AUTOMATION ROUTES
# ==========================================
@app.get("/api/browser/tabs")
async def browser_tabs():
    return JSONResponse(content=browser.get_tabs())

@app.post("/api/browser/open")
async def browser_open(payload: dict):
    return JSONResponse(content=browser.open_url(payload.get("url", "")))

@app.post("/api/browser/screenshot")
async def browser_screenshot():
    return JSONResponse(content=browser.screenshot())

# ==========================================
# AUTO AGENT ROUTES
# ==========================================
@app.get("/api/auto/status")
async def auto_status():
    return JSONResponse(content=auto_agent.get_status())

@app.post("/api/auto/start")
async def auto_start():
    return JSONResponse(content=await auto_agent.start_monitoring())

@app.post("/api/auto/stop")
async def auto_stop():
    return JSONResponse(content=auto_agent.stop_monitoring())

# ==========================================
# VOICE INPUT ROUTES
# ==========================================
@app.get("/api/voice/status")
async def voice_status():
    return JSONResponse(content=voice_input.get_status())

@app.post("/api/voice/start")
async def voice_start():
    return JSONResponse(content=await voice_input.start_listening())

@app.post("/api/voice/stop")
async def voice_stop():
    return JSONResponse(content=voice_input.stop_listening())

# ==========================================
# MEMORY ROUTES
# ==========================================
@app.get("/api/memory/stats")
async def memory_stats():
    return JSONResponse(content=memory_db.get_stats())

@app.post("/api/memory/search")
async def memory_search(payload: dict):
    results = memory_db.search(payload.get("query", ""), payload.get("limit", 10))
    return JSONResponse(content={"results": results})

@app.post("/api/memory/clear")
async def memory_clear():
    return JSONResponse(content=memory_db.clear())

# ==========================================
# TTS ROUTES
# ==========================================
@app.post("/api/tts/speak")
async def tts_speak(payload: dict):
    text = payload.get("text", "")
    audio = await TTSEngine.speak(text)
    return JSONResponse(content={"audio": audio})

# ==========================================
# CHRONO DAEMON ROUTES
# ==========================================
@app.get("/api/chrono/milestones")
async def chrono_milestones():
    return JSONResponse(content=chrono_daemon.get_milestones())

@app.post("/api/chrono/backup")
async def chrono_backup():
    return JSONResponse(content=await chrono_daemon.backup())

# ==========================================
# VAULT ROUTES
# ==========================================
@app.get("/api/vault/export")
async def vault_export():
    return JSONResponse(content=vault_manager.export_all())

@app.post("/api/vault/import")
async def vault_import(payload: dict):
    return JSONResponse(content=vault_manager.import_data(payload))

# ==========================================
# REMINDER ROUTES
# ==========================================
@app.get("/api/reminders")
async def get_reminders():
    return JSONResponse(content=reminder_service.get_all())

@app.post("/api/reminders")
async def create_reminder(payload: dict):
    return JSONResponse(content=reminder_service.create(payload))

@app.delete("/api/reminders/{reminder_id}")
async def delete_reminder(reminder_id: str):
    return JSONResponse(content=reminder_service.delete(reminder_id))

# ==========================================
# WHATSAPP ROUTES
# ==========================================
@app.post("/api/whatsapp/send")
async def whatsapp_send(payload: dict):
    return JSONResponse(content=whatsapp.send_message(payload.get("phone", ""), payload.get("message", "")))

@app.get("/api/whatsapp/status")
async def whatsapp_status():
    return JSONResponse(content=whatsapp.get_status())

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
async def local_ai_history(limit: int = 20):
    return JSONResponse(content=local_ai.get_conversation_history(limit))

@app.post("/api/local-ai/process")
async def local_ai_process(payload: dict):
    result = local_ai.process_message(
        user_input=payload.get("message", ""),
        context=payload.get("context", {})
    )
    return JSONResponse(content=result)

@app.post("/api/local-ai/feedback")
async def local_ai_feedback(payload: dict):
    result = local_ai.provide_feedback(
        user_input=payload.get("user_input", ""),
        ai_response=payload.get("ai_response", ""),
        positive=payload.get("positive", True)
    )
    return JSONResponse(content=result)

@app.post("/api/local-ai/set-name")
async def local_ai_set_name(payload: dict):
    name = payload.get("name", "Dost")
    local_ai.set_user_name(name)
    return JSONResponse(content={"success": True, "name": name})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
