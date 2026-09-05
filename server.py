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

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agents.jarvis_agent import JarvisAgent
from agents.memory_db import memory_db
from services.tts_engine import TTSEngine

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
    await agent.start()
    sentry_task = asyncio.create_task(sentry_worker())
    print("🚀 Stonic/Jarvis Living Core & Proactive Sentry Online!")
    yield
    sentry_task.cancel()
    await agent.stop()
    print("🛑 Living Core Offline.")

app = FastAPI(title="Jarvis AI OS - Command Center", version="2.0.0", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="ui/static"), name="static")
templates = Jinja2Templates(directory="ui/templates")

@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(request, "dashboard.html", {"request": request})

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
    """Process command with real-time token streaming over WebSocket."""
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
            await manager.send_personal_message({
                "type": "command_response",
                "command": command,
                "response": chunk.get("reply", ""),
                "agent": chunk.get("agent", "STONIC"),
                "delegated_agent": chunk.get("delegated_agent"),
                "tool": chunk.get("tool"),
                "duration": chunk.get("duration", 0),
                "emotion": chunk.get("emotion"),
                "execution": agent.latest_execution
            }, websocket)

@app.get("/api/status")
async def get_status():
    return agent.get_status()

@app.get("/api/headlines")
async def get_headlines():
    return {"headlines": agent.headlines}

@app.get("/api/history")
async def get_history(limit: int = 50):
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
    """Execute arbitrary Python or Shell script in the interactive editor."""
    code = payload.get("code", "")
    lang = payload.get("lang", "python")
    if lang == "python":
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
            f.write(code)
            temp_path = f.name
        res = agent.system_tools['run_shell_command'](f"python3 {temp_path}")
        import os
        if os.path.exists(temp_path):
            os.remove(temp_path)
    else:
        res = agent.system_tools['run_shell_command'](code)

    return {
        "success": res.get("success", False),
        "output": res.get("output", ""),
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
    voice = payload.get("voice") or payload.get("voice_key") or payload.get("agent") or "stonic"
    emotion = payload.get("emotion") or "calm"
    result = await TTSEngine.synthesize(text, voice, emotion=emotion)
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

@app.get("/api/memory/facts")
async def api_get_memory_facts():
    """Retrieve all persistent facts remembered by Jarvis."""
    return {"facts": memory_db.get_all_facts()}

@app.post("/api/memory/facts")
async def api_save_memory_fact(payload: dict = Body(...)):
    """Manually add or update a persistent user fact."""
    key = payload.get("key", "").strip()
    value = payload.get("value", "").strip()
    category = payload.get("category", "user")
    if key and value:
        memory_db.save_fact(key, value, category)
        return {"success": True, "key": key, "value": value}
    return {"success": False, "error": "Key and value required"}

@app.get("/api/memory/history")
async def api_get_memory_history(limit: int = 25):
    """Retrieve persistent conversation history across sessions."""
    return {"history": memory_db.get_recent_history(limit=limit)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
