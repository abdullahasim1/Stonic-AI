# =========================================================
# CHAT & WEBSOCKET ROUTES
# =========================================================

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import asyncio
import json

router = APIRouter()

# These will be set in server.py after imports
agent = None
manager = None

def init_chat_routes(a, m):
    global agent, manager
    agent = a
    manager = m

@router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await manager.connect(websocket)
    try:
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
                        await manager.broadcast({"type": "circuits_updated", "circuits": agent.circuits})

            except asyncio.TimeoutError:
                continue
            except json.JSONDecodeError:
                continue

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"Client {client_id} disconnected")

async def handle_agent_command(command: str, websocket: WebSocket, target_agent: Optional[str] = None, audio_telemetry: Optional[dict] = None):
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

            await manager.send_personal_message({
                "type": "stream_done",
                "reply": reply_text,
                "agent": agent_name,
                "emotion": emotion_str,
                "speech_text": speech_text
            }, websocket)

@router.get("/api/briefing")
async def api_morning_briefing():
    briefing = agent.generate_morning_briefing()
    return JSONResponse(content=briefing)

@router.post("/api/command")
async def post_command(payload: dict):
    command = payload.get("command", "")
    if not command:
        raise HTTPException(400, "Missing command")
    result = await agent.process_command(command)
    return JSONResponse(content=result)
