"""
Pydantic Models — Input Validation for API Endpoints
====================================================
All request/response models for type-safe API validation.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


# ==========================================
# ENUMS
# ==========================================

class FeedbackRating(str, Enum):
    GOOD = "good"
    BAD = "bad"
    CORRECTION = "correction"


class MoodType(str, Enum):
    CALM = "Calm"
    HAPPY = "Happy"
    EMPATHETIC = "Empathetic"
    PLAYFUL = "Playful"
    URGENT = "Urgent"
    CURIOUS = "Curious"
    REFLECTIVE = "Reflective"
    AFFECTIONATE = "Affectionate"


# ==========================================
# CHAT & COMMAND MODELS
# ==========================================

class CommandRequest(BaseModel):
    """Request model for /api/command"""
    command: str = Field(..., min_length=1, max_length=5000, description="User command")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")

    class Config:
        json_schema_extra = {
            "example": {"command": "open firefox", "context": {}}
        }


class ChatStreamRequest(BaseModel):
    """Request model for /api/chat/stream"""
    command: str = Field(..., min_length=1, max_length=5000, description="User message")


class TTSRequest(BaseModel):
    """Request model for /api/voice/tts"""
    text: str = Field(..., min_length=1, max_length=5000, description="Text to speak")
    provider: Optional[str] = Field(default=None, description="TTS provider")


# ==========================================
# MEMORY MODELS
# ==========================================

class MemoryFactRequest(BaseModel):
    """Request model for /api/memory/facts POST"""
    key: str = Field(..., min_length=1, max_length=200, description="Fact key")
    value: str = Field(..., min_length=1, max_length=5000, description="Fact value")
    category: str = Field(default="identity", max_length=100, description="Fact category")


class MemoryHabitRequest(BaseModel):
    """Request model for /api/memory/habit POST"""
    name: str = Field(..., min_length=1, max_length=200, description="Habit name")
    frequency: str = Field(default="daily", max_length=50, description="Frequency")
    time: Optional[str] = Field(default=None, max_length=20, description="Time")


class MemoryJournalRequest(BaseModel):
    """Request model for /api/memory/journal POST"""
    content: str = Field(..., min_length=1, max_length=10000, description="Journal entry")
    mood: Optional[str] = Field(default=None, max_length=50, description="Mood")


class ScratchpadRequest(BaseModel):
    """Request model for /api/memory/scratchpad POST"""
    content: str = Field(..., min_length=1, max_length=5000, description="Scratchpad content")


# ==========================================
# FEEDBACK MODELS
# ==========================================

class FeedbackRequest(BaseModel):
    """Request model for /api/feedback POST"""
    command: str = Field(..., min_length=1, max_length=5000, description="Original command")
    response: str = Field(..., min_length=1, max_length=5000, description="Agent response")
    rating: FeedbackRating = Field(..., description="Feedback rating")
    comment: Optional[str] = Field(default="", max_length=2000, description="User comment")


# ==========================================
# AGENT MODELS
# ==========================================

class AgentHireRequest(BaseModel):
    """Request model for /api/agents/hire POST"""
    role: str = Field(..., min_length=1, max_length=100, description="Agent role")
    skills: Optional[List[str]] = Field(default=None, description="Agent skills")


class CircuitUpdateRequest(BaseModel):
    """Request model for /api/circuits/{name} POST"""
    enabled: Optional[bool] = Field(default=None, description="Enable/disable circuit")
    config: Optional[Dict[str, Any]] = Field(default=None, description="Circuit config")


# ==========================================
# SMART HOME MODELS
# ==========================================

class SmartHomeModeRequest(BaseModel):
    """Request model for /api/smarthome/mode POST"""
    mode: str = Field(..., min_length=1, max_length=50, description="Home mode")


# ==========================================
# PROCESS MODELS
# ==========================================

class ProcessTerminateRequest(BaseModel):
    """Request model for /api/processes/terminate POST"""
    pid: int = Field(..., gt=0, description="Process ID to terminate")


# ==========================================
# EMAIL MODELS
# ==========================================

class EmailDraftRequest(BaseModel):
    """Request model for /api/email/draft POST"""
    to: str = Field(..., min_length=1, max_length=500, description="Recipient email")
    subject: str = Field(..., min_length=1, max_length=500, description="Email subject")
    body: str = Field(..., min_length=1, max_length=50000, description="Email body")


# ==========================================
# CODE MODELS
# ==========================================

class CodeRunRequest(BaseModel):
    """Request model for /api/code/run POST"""
    language: str = Field(..., min_length=1, max_length=20, description="Programming language")
    code: str = Field(..., min_length=1, max_length=50000, description="Code to execute")


# ==========================================
# PHONE MODELS
# ==========================================

class PhoneTouchRequest(BaseModel):
    """Request model for /api/phone/touch POST"""
    x_pct: float = Field(..., ge=0.0, le=1.0, description="X coordinate (0-1)")
    y_pct: float = Field(..., ge=0.0, le=1.0, description="Y coordinate (0-1)")


class PhoneSwipeRequest(BaseModel):
    """Request model for /api/phone/swipe POST"""
    x1_pct: float = Field(..., ge=0.0, le=1.0, description="Start X (0-1)")
    y1_pct: float = Field(..., ge=0.0, le=1.0, description="Start Y (0-1)")
    x2_pct: float = Field(..., ge=0.0, le=1.0, description="End X (0-1)")
    y2_pct: float = Field(..., ge=0.0, le=1.0, description="End Y (0-1)")


# ==========================================
# WHATSAPP MODELS
# ==========================================

class WhatsAppSendRequest(BaseModel):
    """Request model for WhatsApp send"""
    phone: str = Field(..., min_length=1, max_length=20, description="Phone number")
    message: str = Field(..., min_length=1, max_length=5000, description="Message")


# ==========================================
# VAULT MODELS
# ==========================================

class VaultRestoreRequest(BaseModel):
    """Request model for /api/memory/vault/restore POST"""
    vault_name: str = Field(..., min_length=1, max_length=200, description="Vault name")


# ==========================================
# WHITEBOARD MODELS
# ==========================================

class WhiteboardRequest(BaseModel):
    """Request model for /api/collaboration/whiteboard POST"""
    action: str = Field(..., min_length=1, max_length=50, description="Action type")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Action data")


# ==========================================
# CACHE MODELS
# ==========================================

class CacheStatsResponse(BaseModel):
    """Response model for /api/cache/stats"""
    size: int
    max_size: int
    hits: int
    misses: int
    hit_rate: float
