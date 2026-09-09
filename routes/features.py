# =========================================================
# SUPER FEATURES ROUTES
# =========================================================

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional

router = APIRouter()

# These will be set in server.py after imports
chat_memory = None
smart_replies = None
voice_history = None
learning_dashboard = None
task_manager = None
daily_report = None
password_generator = None
image_generator = None
doc_summarizer = None
notification_center = None
activity_monitor = None
app_usage_tracker = None
call_log = None
sms_automation = None
battery_optimizer = None
photo_sync = None
location_tracker = None
tab_manager = None
youtube_control = None

def init_feature_routes(cm, sr, vh, ld, tm, dr, pg, ig, ds, nc, am, au, cl, sm, bo, ps, lt, tmgr, yc):
    global chat_memory, smart_replies, voice_history, learning_dashboard
    global task_manager, daily_report, password_generator, image_generator
    global doc_summarizer, notification_center, activity_monitor
    global app_usage_tracker, call_log, sms_automation, battery_optimizer
    global photo_sync, location_tracker, tab_manager, youtube_control
    
    chat_memory = cm
    smart_replies = sr
    voice_history = vh
    learning_dashboard = ld
    task_manager = tm
    daily_report = dr
    password_generator = pg
    image_generator = ig
    doc_summarizer = ds
    notification_center = nc
    activity_monitor = am
    app_usage_tracker = au
    call_log = cl
    sms_automation = sm
    battery_optimizer = bo
    photo_sync = ps
    location_tracker = lt
    tab_manager = tmgr
    youtube_control = yc

# Chat History
@router.get("/api/features/chat/history")
async def get_chat_history(limit: int = 50):
    if not chat_memory:
        raise HTTPException(503, "Chat memory not available")
    history = chat_memory.get_history(limit)
    return JSONResponse(content={"history": history})

@router.post("/api/features/chat/save")
async def save_chat_message(payload: dict):
    if not chat_memory:
        raise HTTPException(503, "Chat memory not available")
    result = chat_memory.save(payload.get("role", "user"), payload.get("content", ""))
    return JSONResponse(content=result)

# Task Manager
@router.get("/api/features/tasks")
async def get_tasks():
    if not task_manager:
        raise HTTPException(503, "Task manager not available")
    tasks = task_manager.get_all()
    return JSONResponse(content={"tasks": tasks})

@router.post("/api/features/tasks")
async def create_task(payload: dict):
    if not task_manager:
        raise HTTPException(503, "Task manager not available")
    result = task_manager.create(payload)
    return JSONResponse(content=result)

@router.put("/api/features/tasks/{task_id}")
async def update_task(task_id: str, payload: dict):
    if not task_manager:
        raise HTTPException(503, "Task manager not available")
    result = task_manager.update(task_id, payload)
    return JSONResponse(content=result)

@router.delete("/api/features/tasks/{task_id}")
async def delete_task(task_id: str):
    if not task_manager:
        raise HTTPException(503, "Task manager not available")
    result = task_manager.delete(task_id)
    return JSONResponse(content=result)

# Password Generator
@router.post("/api/features/password/generate")
async def generate_password(payload: dict = None):
    if not password_generator:
        raise HTTPException(503, "Password generator not available")
    length = (payload or {}).get("length", 16)
    result = password_generator.generate(length)
    return JSONResponse(content=result)

# Daily Report
@router.get("/api/features/report/daily")
async def get_daily_report():
    if not daily_report:
        raise HTTPException(503, "Daily report not available")
    report = daily_report.generate()
    return JSONResponse(content=report)

# Learning Dashboard
@router.get("/api/features/learning/score")
async def get_learning_score():
    if not learning_dashboard:
        raise HTTPException(503, "Learning dashboard not available")
    score = learning_dashboard.get_score()
    return JSONResponse(content=score)

# Notification Center
@router.get("/api/features/notifications")
async def get_notifications():
    if not notification_center:
        raise HTTPException(503, "Notification center not available")
    notifs = notification_center.get_all()
    return JSONResponse(content={"notifications": notifs})

@router.post("/api/features/notifications")
async def add_notification(payload: dict):
    if not notification_center:
        raise HTTPException(503, "Notification center not available")
    result = notification_center.add(payload)
    return JSONResponse(content=result)

# Battery Status
@router.get("/api/features/battery")
async def get_battery_status():
    if not battery_optimizer:
        raise HTTPException(503, "Battery optimizer not available")
    status = battery_optimizer.get_status()
    return JSONResponse(content=status)

# Location
@router.get("/api/features/location")
async def get_location():
    if not location_tracker:
        raise HTTPException(503, "Location tracker not available")
    location = location_tracker.get_location()
    return JSONResponse(content=location)

# Call Log
@router.get("/api/features/calls")
async def get_call_log():
    if not call_log:
        raise HTTPException(503, "Call log not available")
    calls = call_log.get_recent()
    return JSONResponse(content={"calls": calls})

# SMS
@router.get("/api/features/sms")
async def get_sms():
    if not sms_automation:
        raise HTTPException(503, "SMS automation not available")
    messages = sms_automation.get_recent()
    return JSONResponse(content={"messages": messages})

# Image Generation
@router.post("/api/features/image/generate")
async def generate_image(payload: dict):
    if not image_generator:
        raise HTTPException(503, "Image generator not available")
    result = await image_generator.generate(payload.get("prompt", ""))
    return JSONResponse(content=result)

# Document Summarizer
@router.post("/api/features/document/summarize")
async def summarize_document(payload: dict):
    if not doc_summarizer:
        raise HTTPException(503, "Document summarizer not available")
    result = await doc_summarizer.summarize(payload.get("text", ""))
    return JSONResponse(content=result)

# YouTube
@router.post("/api/features/youtube/search")
async def youtube_search(payload: dict):
    if not youtube_control:
        raise HTTPException(503, "YouTube control not available")
    results = await youtube_control.search(payload.get("query", ""))
    return JSONResponse(content={"results": results})

# Activity Monitor
@router.get("/api/features/activity")
async def get_activity():
    if not activity_monitor:
        raise HTTPException(503, "Activity monitor not available")
    activity = activity_monitor.get_recent()
    return JSONResponse(content={"activity": activity})

# Tab Manager
@router.get("/api/features/tabs")
async def get_tabs():
    if not tab_manager:
        raise HTTPException(503, "Tab manager not available")
    tabs = tab_manager.get_tabs()
    return JSONResponse(content={"tabs": tabs})
