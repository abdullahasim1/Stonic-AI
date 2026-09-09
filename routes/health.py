# =========================================================
# HEALTH & STATUS ROUTES
# =========================================================

from fastapi import APIRouter
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
import psutil
import os

router = APIRouter()
templates = Jinja2Templates(directory="ui/templates")

@router.get("/api/health")
async def health_check():
    return JSONResponse(content={"status": "healthy", "core": "online", "version": "2.0.0"})

@router.get("/api/status")
async def system_status():
    cpu = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return JSONResponse(content={
        "cpu_percent": cpu,
        "memory_percent": mem.percent,
        "memory_used_gb": round(mem.used / (1024**3), 2),
        "memory_total_gb": round(mem.total / (1024**3), 2),
        "disk_percent": disk.percent,
        "disk_used_gb": round(disk.used / (1024**3), 2),
        "disk_total_gb": round(disk.total / (1024**3), 2),
        "pid": os.getpid(),
    })

@router.get("/", response_class=HTMLResponse)
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(request, "dashboard.html", {"request": request})

@router.get("/mobile", response_class=HTMLResponse)
@router.get("/phone", response_class=HTMLResponse)
async def mobile(request: Request):
    return templates.TemplateResponse(request, "mobile.html", {"request": request})

@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return HTMLResponse(content="", status_code=204)
