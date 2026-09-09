# =========================================================
# PHONE CONTROL ROUTES
# =========================================================

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import json

router = APIRouter()

# These will be set in server.py after imports
network_bridge = None
screen_mirror = None
notification_relay = None
camera_service = None
screen_capture = None

def init_phone_routes(nb, sm, nr, cs, sc):
    global network_bridge, screen_mirror, notification_relay, camera_service, screen_capture
    network_bridge = nb
    screen_mirror = sm
    notification_relay = nr
    camera_service = cs
    screen_capture = sc

@router.get("/api/phone/status")
async def phone_status():
    status = network_bridge.get_status() if network_bridge else {"connected": False}
    return JSONResponse(content=status)

@router.post("/api/phone/connect")
async def phone_connect(config: dict = None):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    result = await network_bridge.connect(config or {})
    return JSONResponse(content=result)

@router.post("/api/phone/disconnect")
async def phone_disconnect():
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    await network_bridge.disconnect()
    return JSONResponse(content={"status": "disconnected"})

@router.post("/api/phone/command")
async def phone_command(payload: dict):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    cmd = payload.get("command", "")
    result = await network_bridge.execute_command(cmd)
    return JSONResponse(content={"result": result})

@router.post("/api/phone/shell")
async def phone_shell(payload: dict):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    cmd = payload.get("command", "")
    result = await network_bridge.execute_shell(cmd)
    return JSONResponse(content={"output": result})

@router.get("/api/phone/screen")
async def phone_screen():
    if not screen_mirror:
        raise HTTPException(503, "Screen mirror not available")
    frame = await screen_mirror.get_frame()
    if frame:
        return JSONResponse(content={"frame": frame, "format": "jpeg"})
    return JSONResponse(content={"error": "No frame available"}, status_code=404)

@router.get("/api/phone/notifications")
async def phone_notifications():
    if not notification_relay:
        raise HTTPException(503, "Notification relay not available")
    notifs = await notification_relay.get_notifications()
    return JSONResponse(content={"notifications": notifs})

@router.post("/api/phone/screenshot")
async def phone_screenshot():
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    result = await network_bridge.screenshot()
    return JSONResponse(content=result)

@router.get("/api/phone/apps")
async def phone_apps():
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    apps = await network_bridge.list_apps()
    return JSONResponse(content={"apps": apps})

@router.post("/api/phone/app/launch")
async def phone_app_launch(payload: dict):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    package = payload.get("package", "")
    result = await network_bridge.launch_app(package)
    return JSONResponse(content=result)

@router.post("/api/phone/app/kill")
async def phone_app_kill(payload: dict):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    package = payload.get("package", "")
    result = await network_bridge.kill_app(package)
    return JSONResponse(content=result)

@router.post("/api/phone/tap")
async def phone_tap(payload: dict):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    x = payload.get("x", 0)
    y = payload.get("y", 0)
    result = await network_bridge.tap(x, y)
    return JSONResponse(content=result)

@router.post("/api/phone/swipe")
async def phone_swipe(payload: dict):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    x1 = payload.get("x1", 0)
    y1 = payload.get("y1", 0)
    x2 = payload.get("x2", 0)
    y2 = payload.get("y2", 0)
    result = await network_bridge.swipe(x1, y1, x2, y2)
    return JSONResponse(content=result)

@router.post("/api/phone/type")
async def phone_type(payload: dict):
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    text = payload.get("text", "")
    result = await network_bridge.type_text(text)
    return JSONResponse(content=result)

@router.get("/api/phone/battery")
async def phone_battery():
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    battery = await network_bridge.get_battery()
    return JSONResponse(content=battery)

@router.get("/api/phone/wifi")
async def phone_wifi():
    if not network_bridge:
        raise HTTPException(503, "Phone bridge not available")
    wifi = await network_bridge.get_wifi()
    return JSONResponse(content=wifi)

@router.get("/api/phone/camera/stream")
async def phone_camera_stream():
    if not camera_service:
        raise HTTPException(503, "Camera service not available")
    return JSONResponse(content={"status": "streaming"})

@router.get("/api/screen/capture")
async def screen_capture_get():
    if not screen_capture:
        raise HTTPException(503, "Screen capture not available")
    frame = await screen_capture.get_frame()
    if frame:
        return JSONResponse(content={"frame": frame, "format": "jpeg"})
    return JSONResponse(content={"error": "No frame available"}, status_code=404)

@router.post("/api/screen/capture/screenshot")
async def screen_screenshot():
    if not screen_capture:
        raise HTTPException(503, "Screen capture not available")
    result = await screen_capture.screenshot()
    return JSONResponse(content=result)
