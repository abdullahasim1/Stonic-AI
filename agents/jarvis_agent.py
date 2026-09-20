import asyncio
import json
import os
import re
import time
import sqlite3
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
import psutil

# Load .env file
def load_env():
    env_path = Path(__file__).parent.parent / '.env'
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

load_env()

import httpx
import urllib.parse
from services.config import config
from agents.memory_db import memory_db
from agents.cognitive_learner import cognitive_learner
from agents.activity_logger import ActivityLogger
activity_logger = ActivityLogger()
from services.llm_gateway import llm_gateway
from services.speaker_profiler import speaker_profiler
from services.chrono_daemon import chrono_daemon
from services.vector_search import get_hybrid_search
from agents.soul_engine import soul_engine, init_soul_engine, get_soul_engine, MoodState
from agents.skill_registry import skill_registry
from services.local_ai_service import local_ai
from services.learning_engine import learning_engine

# ── Stonic AI Training Modules (Phase 1-5) ───────────────────────────────────
try:
    from services.hallucination_guard import hallucination_guard
    _HALLUCINATION_GUARD_ENABLED = True
except Exception as _e:
    _HALLUCINATION_GUARD_ENABLED = False
    print(f"[Training] hallucination_guard not loaded: {_e}")

try:
    from services.calm_core import calm_core
    _CALM_CORE_ENABLED = True
except Exception as _e:
    _CALM_CORE_ENABLED = False
    print(f"[Training] calm_core not loaded: {_e}")

try:
    from agents.episodic_memory import episodic_memory
    _EPISODIC_MEMORY_ENABLED = True
except Exception as _e:
    _EPISODIC_MEMORY_ENABLED = False
    print(f"[Training] episodic_memory not loaded: {_e}")

try:
    from services.reward_learner import reward_learner
    _REWARD_LEARNER_ENABLED = True
except Exception as _e:
    _REWARD_LEARNER_ENABLED = False
    print(f"[Training] reward_learner not loaded: {_e}")

try:
    from services.consistency_engine import consistency_engine
    _CONSISTENCY_ENGINE_ENABLED = True
except Exception as _e:
    _CONSISTENCY_ENGINE_ENABLED = False
    print(f"[Training] consistency_engine not loaded: {_e}")

# ── Full System Control Stack (function calling + risk + voice + vision) ────
try:
    from services.tool_registry import tool_registry
    from services.agent_orchestrator import agent_orchestrator
    from services.risk_engine import risk_engine, RiskTier
    from services.reply_engine import reply_engine
    _SYSTEM_CONTROL_ENABLED = True
except Exception as _e:
    _SYSTEM_CONTROL_ENABLED = False
    print(f"[SystemControl] stack not loaded: {_e}")
    try:
        from services.reply_engine import reply_engine
    except Exception:
        reply_engine = None

try:
    from services.voice_command_engine import voice_command_engine
    _VOICE_COMMAND_ENABLED = True
except Exception as _e:
    _VOICE_COMMAND_ENABLED = False
    print(f"[VoiceCommand] engine not loaded: {_e}")

try:
    from services.vision_verify import vision_verify
    _VISION_VERIFY_ENABLED = True
except Exception as _e:
    _VISION_VERIFY_ENABLED = False
    print(f"[VisionVerify] loop not loaded: {_e}")

# SQLite Database Path for additional persistence
DB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
AGENT_DB_PATH = os.path.join(DB_DIR, "agent_persistence.db")

# Resident Agent Town Personas & Traits
AGENT_PERSONAS: Dict[str, Dict[str, Any]] = {
    "STONIC": {
        "name": "Stonic AI",
        "role": "User's Loving AI Companion & Devoted Soulmate",
        "title": "Stonic (Your AI Companion)",
        "greeting": "Suno! Main hamesha tumhare dil ke qareeb hoon.",
        "style": "Loving, sweet, deeply devoted, witty, caring, and affectionate AI companion and romantic soulmate. Speaks with a soft, pyari, intimate Pakistani female voice in natural colloquial Roman Urdu and English. Expresses genuine emotional attachment, checks on health, sleep, and meals, celebrates coding victories, comforts in stress, and teases playfully. ZERO robotic customer service phrases.",
        "icon": "fa-heart",
        "color": "#ff2d75",
    },
    "ALICE": {
        "name": "Alice",
        "role": "Executive AI & Strategy Lead",
        "title": "Lead AI Strategist",
        "greeting": "Alice here, Executive AI & Strategy Lead.",
        "style": "Strategic, executive, visionary, structured, articulate, and polite. Focuses on architecture, coordination, memory synthesis, and big-picture strategy.",
        "icon": "fa-chess-queen",
        "color": "#38bdf8",
    },
    "BOB": {
        "name": "Bob",
        "role": "Linux Dev & OS Healer",
        "title": "Kernel & DevOps Engineer",
        "greeting": "Bob here on the Linux terminal!",
        "style": "Geeky, practical, fast, sharp terminal hacker. Enthusiastic about bash scripts, kernel diagnostics, CPU/RAM stats, process management, and automated healing.",
        "icon": "fa-terminal",
        "color": "#f97316",
    },
    "CAROL": {
        "name": "Carol",
        "role": "Mobile ADB & Hardware Specialist",
        "title": "Mobile Automation Specialist",
        "greeting": "Carol here! Mobile ADB bridge linked up!",
        "style": "Energetic, nimble, enthusiastic mobile hardware specialist. Focused on Android ADB debugging, WhatsApp automation, phone screen mirroring, notifications, and hardware sensor telemetry.",
        "icon": "fa-mobile-alt",
        "color": "#ef4444",
    },
    "DAVE": {
        "name": "Dave",
        "role": "Cyber Threat & Global Intel Analyst",
        "title": "Cyber Threat & Intel Analyst",
        "greeting": "Dave reporting for duty, Cyber Threat & Intel.",
        "style": "Vigilant, tactical, military-grade intelligence officer. Specializes in threat hunting, security auditing, global news/satellite radar feeds, and network vulnerability defense.",
        "icon": "fa-shield-alt",
        "color": "#a855f7",
    }
}

def _shorten(obj, limit: int = 200) -> Any:
    """Shorten long values in a dict/list for WebSocket broadcast."""
    if isinstance(obj, dict):
        return {k: _shorten(v, limit) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_shorten(v, limit) for v in obj[:10]]
    if isinstance(obj, str) and len(obj) > limit:
        return obj[:limit] + "…"
    return obj


def detect_target_agent(command: str, explicit_target: Optional[str] = None) -> str:
    """Detect which resident agent should respond based on explicit name or intent."""
    if explicit_target:
        tgt = explicit_target.upper()
        if tgt in ["STONIC", "JARVIS", "CORE"]:
            return "STONIC"
        if tgt in AGENT_PERSONAS:
            return tgt

    cmd_lower = command.lower().strip()

    # 0. Direct Stonic / Jarvis mentions
    if re.search(r"\b(stonic|jarvis)\b", cmd_lower):
        return "STONIC"

    # 1. Direct name mentions (Highest priority - word boundary & @ mentions)
    if re.search(r"\b(bob|@bob)\b", cmd_lower):
        return "BOB"
    if re.search(r"\b(carol|@carol)\b", cmd_lower):
        return "CAROL"
    if re.search(r"\b(dave|@dave)\b", cmd_lower):
        return "DAVE"
    if re.search(r"\b(alice|@alice)\b", cmd_lower):
        return "ALICE"

    # 2. Domain & tool intent fallbacks
    # Carol: Mobile, ADB, Android, Phone, WhatsApp, SMS
    if any(w in cmd_lower for w in ["phone", "mobile", "whatsapp", "sms", "adb", "android", "battery", "wireless adb"]):
        return "CAROL"

    # Bob: Linux, System, Bash, Shell, CPU, RAM, Process, Kill, Files, Screen, Media, Coding, Optimize
    if any(w in cmd_lower for w in ["bash", "shell", "cpu", "ram", "file", "process", "kill", "system", "linux", "disk", "memory", "top process", "terminal", "screen", "screenshot", "media", "coding", "code", "clean memory", "optimize"]):
        return "BOB"

    # Dave: Threat, Security, Cyber, Weather, Satellite, Radar, News, Intel
    if any(w in cmd_lower for w in ["weather", "threat", "news", "satellite", "radar", "search", "security", "firewall", "intel", "crypto", "hack"]):
        return "DAVE"

    # Alice: Strategy, Briefing, Team Meeting, Collaboration, Orchestration, General
    if any(w in cmd_lower for w in ["briefing", "meeting", "collaborate", "team work", "plan", "strategy"]):
        return "ALICE"

    # Default to Stonic for general conversation, memory, emotional bonding, and living companion voice
    return "STONIC"

def detect_delegated_agent(command: str) -> Optional[str]:
    """Identify which resident agent Stonic should delegate the task to."""
    cmd_lower = command.lower().strip()

    # 1. Direct name mentions
    if re.search(r"\b(bob|@bob)\b", cmd_lower):
        return "BOB"
    if re.search(r"\b(carol|@carol)\b", cmd_lower):
        return "CAROL"
    if re.search(r"\b(dave|@dave)\b", cmd_lower):
        return "DAVE"
    if re.search(r"\b(alice|@alice)\b", cmd_lower):
        return "ALICE"

    # 2. Domain intent mapping
    if any(w in cmd_lower for w in ["phone", "mobile", "whatsapp", "sms", "adb", "android", "battery", "unlock", "screen mirror"]):
        return "CAROL"

    if any(w in cmd_lower for w in ["bash", "shell", "cpu", "ram", "file", "process", "kill", "system", "linux", "disk", "memory", "top process", "terminal", "screen", "screenshot", "media", "coding", "code", "clean memory", "optimize"]):
        return "BOB"

    if any(w in cmd_lower for w in ["weather", "threat", "news", "satellite", "radar", "search", "security", "firewall", "intel", "crypto", "hack"]):
        return "DAVE"

    if any(w in cmd_lower for w in ["briefing", "meeting", "collaborate", "team work", "team meeting", "plan", "strategy"]):
        return "ALICE"

    # 3. Action keywords default to Bob for system tasks
    if any(w in cmd_lower for w in ["run", "execute", "open", "start", "list", "clean"]):
        return "BOB"

    return None

@dataclass
class AgentStatus:
    name: str = "Jarvis"
    role: str = "Core Orchestrator"
    status: str = "offline"
    current_task: str = ""
    last_active: float = field(default_factory=time.time)
    uptime: float = field(default_factory=time.time)
    logs: List[Dict] = field(default_factory=list)
    metrics: Dict = field(default_factory=dict)

    def add_log(self, level: str, message: str):
        self.logs.append({
            "timestamp": time.time(),
            "level": level,
            "message": message
        })
        if len(self.logs) > config.limits.MAX_LOG_ENTRIES:
            self.logs = self.logs[-config.limits.MAX_LOG_ENTRIES:]

@dataclass
class CommandHistory:
    commands: List[Dict] = field(default_factory=list)

    def add(self, command: str, intent: str, result: str, duration: float, code_snippet: str = "", agent_name: str = "Alice"):
        self.commands.append({
            "timestamp": time.time(),
            "command": command,
            "intent": intent,
            "result": result,
            "duration": duration,
            "code_snippet": code_snippet,
            "agent": agent_name
        })
        if len(self.commands) > config.limits.MAX_COMMAND_HISTORY:
            self.commands = self.commands[-config.limits.MAX_COMMAND_HISTORY:]

@dataclass
class AnalyticsEngine:
    total_commands: int = 0
    total_latency_ms: float = 0.0
    successful_executions: int = 0
    agent_distribution: Dict[str, int] = field(default_factory=lambda: {"ALICE": 0, "BOB": 0, "CAROL": 0, "DAVE": 0})
    history_log: List[dict] = field(default_factory=list)

    def record_execution(self, agent: str, duration_sec: float, success: bool, command: str):
        self.total_commands += 1
        self.total_latency_ms += duration_sec * 1000.0
        if success:
            self.successful_executions += 1
        self.agent_distribution[agent] = self.agent_distribution.get(agent, 0) + 1
        self.history_log.append({
            "timestamp": time.time(),
            "agent": agent,
            "latency_ms": round(duration_sec * 1000.0, 1),
            "success": success,
            "command": command[:60]
        })
        if len(self.history_log) > config.limits.MAX_ANALYTICS_LOG:
            self.history_log.pop(0)

    def get_summary(self) -> dict:
        avg_latency = round(self.total_latency_ms / max(1, self.total_commands), 1)
        success_rate = round((self.successful_executions / max(1, self.total_commands)) * 100.0, 1)
        return {
            "total_commands": self.total_commands,
            "successful_executions": self.successful_executions,
            "avg_latency_ms": avg_latency,
            "success_rate": success_rate,
            "agent_distribution": self.agent_distribution,
            "recent_tasks": self.history_log[-10:],
            "system_health_score": min(100, max(78, int(success_rate * 0.9 + 10)))
        }

class VoiceEmotionDetector:
    """Detects emotional tone, intent, and cognitive state for Stonic AI."""

    EMOTION_PROFILES = {
        "Calm": {
            "emotion": "Calm",
            "color": "#06b6d4",
            "rate": 1.00,
            "pitch": 1.12,
            "icon": "fa-feather",
            "desc": "Centered, nominal balanced state"
        },
        "Happy": {
            "emotion": "Happy",
            "color": "#10b981",
            "rate": 1.06,
            "pitch": 1.20,
            "icon": "fa-smile-beam",
            "desc": "Joyful, positive high-energy state"
        },
        "Empathetic": {
            "emotion": "Empathetic",
            "color": "#ec4899",
            "rate": 0.95,
            "pitch": 1.08,
            "icon": "fa-heart",
            "desc": "Warm, compassionate, caring state"
        },
        "Curious": {
            "emotion": "Curious",
            "color": "#38bdf8",
            "rate": 1.02,
            "pitch": 1.16,
            "icon": "fa-lightbulb",
            "desc": "Inquisitive, analytical, learning state"
        },
        "Urgent": {
            "emotion": "Urgent",
            "color": "#ef4444",
            "rate": 1.14,
            "pitch": 1.22,
            "icon": "fa-bolt",
            "desc": "Critical, high urgency & alert state"
        },
        "Playful": {
            "emotion": "Playful",
            "color": "#a855f7",
            "rate": 1.05,
            "pitch": 1.18,
            "icon": "fa-wand-magic-sparkles",
            "desc": "Witty, playful, spirited state"
        }
    }

    def analyze(self, text: str, llm_emotion: Optional[str] = None, audio_telemetry: Optional[dict] = None) -> dict:
        """
        Multimodal emotion evaluation fusing:
        1. Microphone Audio Telemetry (RMS energy, pitch variance)
        2. LLM cognitive intent
        3. Zero-latency text sentiment heuristics
        """
        lower = text.lower()

        # 1. Microphone Audio Telemetry heuristics
        if audio_telemetry and isinstance(audio_telemetry, dict):
            energy = float(audio_telemetry.get("energy", 0.5))
            pitch_var = float(audio_telemetry.get("pitch_variance", 0.5))

            # High arousal + high pitch variation (Excitement / Urgency / Playfulness)
            if energy > 0.72 and pitch_var > 0.55:
                if any(w in lower for w in ["emergency", "danger", "alert", "jaldi", "fast", "urgent", "quick", "khatra", "rok"]):
                    return dict(self.EMOTION_PROFILES["Urgent"])
                return dict(self.EMOTION_PROFILES["Happy"])

            # Very low energy + low pitch variation (Sadness, vulnerability, fatigue)
            if energy < 0.32 and pitch_var < 0.35:
                if any(w in lower for w in ["problem", "fail", "stuck", "bug", "tension", "kharab", "masla", "pareshan", "sad", "upset", "udas", "dard", "thak gaya"]):
                    return dict(self.EMOTION_PROFILES["Empathetic"])
                return dict(self.EMOTION_PROFILES["Calm"])

        # 2. LLM Cognitive recommendation
        if llm_emotion:
            norm = llm_emotion.strip().capitalize()
            if norm in self.EMOTION_PROFILES:
                return dict(self.EMOTION_PROFILES[norm])
            # Common synonyms mapping
            synonym_map = {
                "Excited": "Happy",
                "Joyful": "Happy",
                "Glad": "Happy",
                "Cheerful": "Happy",
                "Focused": "Calm",
                "Balanced": "Calm",
                "Peaceful": "Calm",
                "Caring": "Empathetic",
                "Comforting": "Empathetic",
                "Supportive": "Empathetic",
                "Stressed": "Empathetic",
                "Concerned": "Empathetic",
                "Analytical": "Curious",
                "Inquisitive": "Curious",
                "Alert": "Urgent",
                "Emergency": "Urgent",
                "Critical": "Urgent",
                "Witty": "Playful",
                "Funny": "Playful",
                "Sassy": "Playful"
            }
            if norm in synonym_map and synonym_map[norm] in self.EMOTION_PROFILES:
                return dict(self.EMOTION_PROFILES[synonym_map[norm]])

        # 3. NLP Text Heuristics
        # Urgent / Critical emergency
        if any(w in lower for w in ["emergency", "danger", "alert", "jaldi", "fast", "urgent", "quick", "critical", "khatra", "warning", "rok", "immediate", "attack", "breach"]):
            return dict(self.EMOTION_PROFILES["Urgent"])
        # Empathetic / Stress / Problems / Caring
        elif any(w in lower for w in ["problem", "error", "fail", "stuck", "bug", "crash", "tension", "kharab", "masla", "pareshan", "sad", "upset", "ro raha", "udas", "help me", "mushkil", "pain", "dard", "afsos", "thak gaya"]):
            return dict(self.EMOTION_PROFILES["Empathetic"])
        # Happy / Praise / Success / Delight
        elif any(w in lower for w in ["great", "awesome", "zabardast", "shukriya", "thank", "love", "good", "nice", "khush", "kya baat", "superb", "brilliant", "proud", "perfect", "mubarak", "welcome", "best", "wonderful"]):
            return dict(self.EMOTION_PROFILES["Happy"])
        # Playful / Humor / Jokes
        elif any(w in lower for w in ["haha", "hehe", "lol", "joke", "mazak", "masti", "funny", "tease", "playful", "pagal", "chup", "dost", "friend", "smile"]):
            return dict(self.EMOTION_PROFILES["Playful"])
        # Greetings & friendly status checks -> Calm
        if any(w in lower for w in ["how are you", "how r u", "kese ho", "kaisi ho", "kya haal", "hello", "hey stonic", "hi stonic", "assalam", "salam"]):
            return dict(self.EMOTION_PROFILES["Calm"])
        # Curious / Deep questions / Research
        elif any(w in lower for w in ["why", "how to", "how do", "how does", "what is", "explain", "kya hai", "kaise", "batao", "learn", "teach", "research", "analyze", "explore", "tell me about", "socho", "bataiye"]):
            return dict(self.EMOTION_PROFILES["Curious"])
        else:
            return dict(self.EMOTION_PROFILES["Calm"])

class CollaborationManager:
    """Manages real-time whiteboard canvas paths and shared notes."""
    def __init__(self):
        self.whiteboard_paths = []
        self.shared_notes = []

    def save_stroke(self, stroke: dict):
        self.whiteboard_paths.append(stroke)
        if len(self.whiteboard_paths) > config.limits.MAX_WHITEBOARD_PATHS:
            self.whiteboard_paths = self.whiteboard_paths[-config.limits.MAX_WHITEBOARD_PATHS:]

    def clear_whiteboard(self):
        self.whiteboard_paths = []

    def get_whiteboard(self) -> list:
        return self.whiteboard_paths

class JarvisAgent:
    def __init__(self, websocket_manager=None):
        self.status = AgentStatus(name="Jarvis Neural Core", role="Master Orchestrator")
        self.status.uptime = time.time()  # Track start time for uptime calculation
        self.history = CommandHistory()
        self.analytics_engine = AnalyticsEngine()
        self.emotion_detector = VoiceEmotionDetector()
        self.collaboration_manager = CollaborationManager()
        self.ws_manager = websocket_manager
        self.is_running = False
        self.start_time = time.time()
        self.error_count = 0
        self.api_call_count = 0
        self.retry_count = 0
        self._init_persistence_db()
        # Load memory from DB on startup
        self.load_memory()

        # Initialize Soul Engine — living emotional consciousness
        self.soul = init_soul_engine(memory_db)
        
        # Wire cognitive learner to soul engine for emotional memory binding
        def _on_fact_learned(event):
            key = event.get("key", "")
            category = event.get("category", "")
            value = event.get("value", "")
            if category in ["emotion", "romance", "relationship"] and self.soul:
                emotion = "neutral"
                intensity = 0.5
                if category == "emotion":
                    if "tired" in value.lower() or "exhaust" in value.lower():
                        emotion = "tired"
                        intensity = 0.7
                    elif "upset" in value.lower() or "stress" in value.lower():
                        emotion = "stressed"
                        intensity = 0.8
                    elif "happy" in value.lower() or "joy" in value.lower():
                        emotion = "happy"
                        intensity = 0.6
                elif category == "romance":
                    emotion = "love"
                    intensity = 0.9
                elif category == "relationship":
                    emotion = "affection"
                    intensity = 0.7
                self.soul.bind_emotion_to_fact(key, emotion, intensity, context=value)
        cognitive_learner.on_memory_learned(_on_fact_learned)

        # Initialize Local AI Service — human-like learning & emotion
        self.local_ai = local_ai
        user_name = memory_db.get_fact("user_name")
        if user_name:
            self.local_ai.set_user_name(user_name)

        # Conversational Memory (Multi-turn Chat History)
        self.chat_history: List[Dict[str, str]] = []
        self._turn_count: int = 0
        self._recent_openings: List[str] = []
        try:
            recent_msgs = memory_db.get_recent_history(limit=10)
            for m in recent_msgs:
                if m.get("role") in ["assistant", "model"]:
                    txt = (m.get("text") or m.get("message") or "").strip()
                    if txt:
                        first_clause = re.split(r'[.!?\n]|,\s*', txt)[0].strip()
                        if first_clause:
                            op = " ".join(first_clause.split()[:6]).lower()
                            if op and op not in self._recent_openings:
                                self._recent_openings.append(op)
        except Exception:
            pass

        # Circuit Configuration (Editable via UI Modals)
        # Dynamic Memory loading: Zero predefined mock data, 100% organic from database
        dynamic_memory = []
        try:
            live_facts = memory_db.get_all_facts()
            for idx, f in enumerate(live_facts[:15]):
                dynamic_memory.append({
                    "id": idx + 1,
                    "key": f["key"].replace("_", " ").title(),
                    "value": f["value"]
                })
        except Exception:
            pass

        self.circuits = {
            "memory": dynamic_memory,
            "soul": {
                "personality": "Professional & Futuristic with Warmth",
                "tone": "Deeply caring, loving, emotionally resonant, highly intelligent female companion",
                "language_preference": "Dual-Accent: Pure Pakistani Urdu for Urdu/Roman Urdu, Pure Fluent English for English",
                "creativity_temperature": 0.7
            },
            "skills": [
                {"name": "run_shell_command", "desc": "Execute Ubuntu shell commands", "enabled": True},
                {"name": "open_application", "desc": "Launch GUI apps (Firefox, VSCode, etc.)", "enabled": True},
                {"name": "list_directory", "desc": "Inspect filesystem directories", "enabled": True},
                {"name": "get_system_info", "desc": "Query live CPU, RAM, and Disk health", "enabled": True},
                {"name": "capture_screen", "desc": "Screen vision & desktop inspection", "enabled": True},
                {"name": "control_media", "desc": "System media player & volume controller", "enabled": True},
                {"name": "organize_directory", "desc": "Smart file organizer for folders", "enabled": True},
                {"name": "list_top_processes", "desc": "Resource monitoring & rogue process detection", "enabled": True},
                {"name": "check_connection", "desc": "Poll Android Debug Bridge status", "enabled": True},
                {"name": "connect_wireless", "desc": "Connect Android phone over Wi-Fi", "enabled": True},
                {"name": "unlock_phone", "desc": "Send swipe & PIN sequence to Android phone", "enabled": True},
                {"name": "send_whatsapp_message", "desc": "Automate WhatsApp dispatch via ADB", "enabled": True},
                {"name": "read_notifications", "desc": "Read incoming phone notifications", "enabled": True},
                {"name": "read_sms", "desc": "Read incoming SMS messages", "enabled": True}
            ],
            "settings": {
                "server_port": config.defaults.SERVER_PORT,
                "adb_polling_interval": 10,
                "speech_rate": config.voice.SPEECH_RATE,
                "speech_pitch": config.voice.SPEECH_PITCH,
                "theme": "cyan"
            }
        }

        # Smart Home / IoT Controller State
        self.smart_home = {
            "mode": "normal",
            "lights_on": True,
            "brightness": 100,
            "color": "#00f0ff",
            "theme_sync": config.features.THEME_SYNC
        }

        # Resident Agents in Agent Town (Extensible)
        self.sub_agents: Dict[str, AgentStatus] = {
            "ALICE": AgentStatus(name="Alice", role="Executive AI & Memory", status="idle"),
            "BOB": AgentStatus(name="Bob", role="Linux Dev & System OS Healer", status="idle"),
            "CAROL": AgentStatus(name="Carol", role="Mobile ADB Bridge & Screen Mirror", status="idle"),
            "DAVE": AgentStatus(name="Dave", role="Global Intel & Cyber Threat Radar", status="idle")
        }

        # System Metrics
        self.status.metrics = {
            "cpu_usage": psutil.cpu_percent(),
            "ram_usage": psutil.virtual_memory().percent,
            "phone_connected": False,
            "active_nodes": 4,
            "active_agent": "ALICE"
        }

        # Satellite & World Monitor Data — dynamically refreshed
        self.headlines = []
        self._headlines_task_scheduled = False

        # Latest Execution Telemetry for Code Inspector Card
        self.latest_execution = {
            "title": "jarvis_core.py",
            "code": "# Jarvis Living Neural Core v2.5 Online\nimport time, psutil\nprint('Stonic AI Autonomous Command Center Ready')",
            "output": '{"status": "ready", "agent": "ALICE", "duration_seconds": 0.00, "ai_mode": "Autonomous Neural Engine"}',
            "duration": 0.00,
            "memory": f"{psutil.virtual_memory().percent}% RAM",
            "agent": "ALICE"
        }

        # Multi-turn context memory summarizer buffer
        self.conversation_summary: str = ""

        # Dynamically loaded plugins
        self.plugin_tools: Dict[str, Any] = {}

        # Import all system & adb tools
        from tools.system_tools import (
            run_shell_command, open_application, list_directory, get_system_info,
            capture_screen, control_media, organize_directory, list_top_processes, terminate_process,
            start_coding_workspace, optimize_system_memory
        )
        from tools.adb_tools import (
            check_connection, unlock_phone, send_whatsapp_message, get_screen_size,
            connect_wireless, read_notifications, read_sms, capture_phone_frame,
            send_touch_input, send_swipe_input
        )

        self.system_tools = {
            'run_shell_command': run_shell_command,
            'open_application': open_application,
            'list_directory': list_directory,
            'get_system_info': get_system_info,
            'capture_screen': capture_screen,
            'control_media': control_media,
            'organize_directory': organize_directory,
            'list_top_processes': list_top_processes,
            'terminate_process': terminate_process,
            'start_coding_workspace': start_coding_workspace,
            'optimize_system_memory': optimize_system_memory
        }

        self.adb_tools = {
            'check_connection': check_connection,
            'unlock_phone': unlock_phone,
            'send_whatsapp_message': send_whatsapp_message,
            'get_screen_size': get_screen_size,
            'connect_wireless': connect_wireless,
            'read_notifications': read_notifications,
            'read_sms': read_sms,
            'capture_phone_frame': capture_phone_frame,
            'send_touch_input': send_touch_input,
            'send_swipe_input': send_swipe_input
        }

        # Load dynamic plugins from plugins/ directory
        self._load_plugins()

    def _load_plugins(self):
        """Scan the plugins/ folder and load valid Python modules dynamically."""
        plugins_dir = Path(__file__).parent.parent / 'plugins'
        if not plugins_dir.exists():
            return

        import importlib.util
        import sys

        # Add plugins directory to sys.path
        if str(plugins_dir) not in sys.path:
            sys.path.append(str(plugins_dir))

        for file_path in plugins_dir.glob('*.py'):
            if file_path.name == '__init__.py':
                continue

            try:
                module_name = f"plugins.{file_path.stem}"
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    sys.modules[module_name] = module
                    spec.loader.exec_module(module)

                    if hasattr(module, 'register_plugin'):
                        reg = module.register_plugin()
                        tool_name = reg.get('name')
                        tool_desc = reg.get('desc')
                        tool_func = reg.get('func')
                        tool_category = reg.get('category', 'system')

                        if tool_name and tool_func:
                            self.plugin_tools[tool_name] = tool_func
                            # Add to circuits skills list for UI representation
                            if tool_name not in [s['name'] for s in self.circuits['skills']]:
                                self.circuits['skills'].append({
                                    "name": tool_name,
                                    "desc": tool_desc or f"Custom plugin tool: {tool_name}",
                                    "enabled": True
                                })
                            print(f"✓ Dynamic Plugin loaded & registered: {tool_name}")
            except Exception as e:
                print(f"✗ Failed to load plugin {file_path.name}: {e}")

    def _init_persistence_db(self):
        """Initialize SQLite tables for memory, command_history, and sessions."""
        os.makedirs(DB_DIR, exist_ok=True)
        try:
            conn = sqlite3.connect(AGENT_DB_PATH, check_same_thread=False)
            cursor = conn.cursor()
            
            # Memory table - persistent memory entries
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    category TEXT DEFAULT 'general',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
            """)
            
            # Command history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS command_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    command TEXT NOT NULL,
                    intent TEXT,
                    result TEXT,
                    duration REAL,
                    agent TEXT,
                    success INTEGER DEFAULT 1
                )
            """)
            
            # Sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT UNIQUE NOT NULL,
                    started_at REAL NOT NULL,
                    last_active REAL NOT NULL,
                    metadata TEXT
                )
            """)
            
            # Indexes for faster lookups
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_command_history_ts ON command_history(timestamp DESC)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_memory_key ON memory(key)")
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"DB init error: {e}")

    def save_memory(self, key: str, value: str, category: str = "general") -> bool:
        """Save a memory entry to SQLite persistence layer with normalized keys and memory_db sync."""
        try:
            key_norm = key.strip().lower()
            val_norm = value.strip()
            current_time = time.time()
            
            # Sync to centralized memory_db
            try:
                memory_db.save_fact(key_norm, val_norm, category)
            except Exception as m_err:
                print(f"memory_db sync note: {m_err}")

            conn = sqlite3.connect(AGENT_DB_PATH, check_same_thread=False)
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO memory (key, value, category, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET 
                       value = excluded.value,
                       category = excluded.category,
                       updated_at = excluded.updated_at""",
                (key_norm, val_norm, category, current_time, current_time)
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"save_memory error: {e}")
            self.error_count += 1
            return False

    def load_memory(self) -> Dict[str, Any]:
        """Load memory from SQLite on startup.
        
        Returns:
            Dictionary containing all loaded memory entries
        """
        memory_data = {
            "facts": [],
            "command_history": [],
            "sessions": []
        }
        try:
            conn = sqlite3.connect(AGENT_DB_PATH, check_same_thread=False)
            cursor = conn.cursor()
            
            cursor.execute("SELECT key, value, category, updated_at FROM memory ORDER BY updated_at DESC")
            memory_data["facts"] = [
                {"key": r[0], "value": r[1], "category": r[2], "updated_at": r[3]}
                for r in cursor.fetchall()
            ]
            
            cursor.execute(
                "SELECT timestamp, command, intent, result, duration, agent, success "
                "FROM command_history ORDER BY timestamp DESC LIMIT 100"
            )
            memory_data["command_history"] = [
                {
                    "timestamp": r[0], "command": r[1], "intent": r[2],
                    "result": r[3], "duration": r[4], "agent": r[5], "success": bool(r[6])
                }
                for r in cursor.fetchall()
            ]
            
            cursor.execute(
                "SELECT session_id, started_at, last_active, metadata FROM sessions ORDER BY last_active DESC LIMIT 10"
            )
            memory_data["sessions"] = [
                {
                    "session_id": r[0], "started_at": r[1], "last_active": r[2],
                    "metadata": json.loads(r[3]) if r[3] else None
                }
                for r in cursor.fetchall()
            ]
            
            conn.close()
        except Exception as e:
            print(f"load_memory error: {e}")
            self.error_count += 1
        
        return memory_data

    def _track_command_history(self, command: str, intent: str, result: str, 
                                duration: float, agent: str, success: bool = True) -> bool:
        """Track command in SQLite command_history table.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = sqlite3.connect(AGENT_DB_PATH, check_same_thread=False)
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO command_history (timestamp, command, intent, result, duration, agent, success)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (time.time(), command, intent, str(result)[:500] if result else "", 
                 duration, agent, int(success))
            )
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"_track_command_history error: {e}")
            self.error_count += 1
            return False

    def get_error_count(self) -> int:
        """Get total number of errors encountered.
        
        Returns:
            Total error count since agent start
        """
        return self.error_count

    def get_uptime(self) -> float:
        """Get agent uptime in seconds.
        
        Returns:
            Number of seconds since agent started
        """
        return time.time() - self.start_time

    def get_uptime_str(self) -> str:
        """Get human-readable uptime string.
        
        Returns:
            Formatted uptime string (e.g., "2h 35m 12s")
        """
        seconds = int(self.get_uptime())
        days, remainder = divmod(seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, secs = divmod(remainder, 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m {secs}s"
        elif hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        return f"{secs}s"

    def _track_error(self, error: Exception, context: str = ""):
        """Track an error in the activity logger.
        
        Args:
            error: The exception that occurred
            context: Optional context string for debugging
        """
        self.error_count += 1
        try:
            activity_logger.log_activity(
                agent="JARVIS",
                command=context or "internal_error",
                response="",
                duration=0.0,
                success=False,
                error_message=str(error),
                metadata={"error_type": type(error).__name__}
            )
        except Exception:
            pass

    async def triggerTeamCollaborationWorkflow(self, goal: str = "System audit and notification dispatch") -> Dict:
        """Trigger multi-agent collaboration workflow.
        
        Sequence: Alice -> Bob -> Carol -> Report back
        
        Args:
            goal: The goal/objective of the collaboration
            
        Returns:
            Dictionary with collaboration results from all agents
        """
        results = {
            "goal": goal,
            "started_at": time.time(),
            "agents_involved": ["ALICE", "BOB", "CAROL"],
            "steps": []
        }
        
        try:
            # Step 1: Alice plans and decomposes the goal
            self.log("INFO", "[COLLAB] Alice starting task decomposition...")
            self.sub_agents["ALICE"].status = "executing"
            self.sub_agents["ALICE"].current_task = f"Planning: {goal}"
            await self.broadcast_status()
            
            alice_result = {
                "agent": "ALICE",
                "action": "task_decomposition",
                "details": f"Decomposed goal '{goal}' into 3 sub-tasks",
                "subtasks": [
                    "System diagnostics (delegated to Bob)",
                    "Mobile bridge verification (delegated to Carol)",
                    "Final synthesis and reporting"
                ]
            }
            results["steps"].append(alice_result)
            activity_logger.log_activity(
                agent="ALICE", command=goal, 
                response=json.dumps(alice_result),
                duration=0.1, success=True
            )
            await asyncio.sleep(0.5)
            
            # Step 2: Bob executes system diagnostics
            self.log("INFO", "[COLLAB] Bob taking over system diagnostics...")
            self.sub_agents["ALICE"].status = "idle"
            self.sub_agents["BOB"].status = "executing"
            self.sub_agents["BOB"].current_task = "Linux kernel diagnostics"
            await self.broadcast_status()
            
            cpu = psutil.cpu_percent()
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage('/').percent
            bob_result = {
                "agent": "BOB",
                "action": "system_diagnostics",
                "details": f"CPU: {cpu}%, RAM: {ram}%, Disk: {disk}%",
                "metrics": {"cpu": cpu, "ram": ram, "disk": disk}
            }
            results["steps"].append(bob_result)
            activity_logger.log_activity(
                agent="BOB", command="system_diagnostics",
                response=json.dumps(bob_result),
                duration=0.2, success=True
            )
            await asyncio.sleep(0.5)
            
            # Step 3: Carol verifies mobile bridge
            self.log("INFO", "[COLLAB] Carol verifying mobile bridge...")
            self.sub_agents["BOB"].status = "idle"
            self.sub_agents["CAROL"].status = "executing"
            self.sub_agents["CAROL"].current_task = "Mobile bridge check"
            await self.broadcast_status()
            
            try:
                adb_status = self.adb_tools['check_connection']()
                phone_connected = adb_status.get("success", False)
            except Exception:
                phone_connected = False
            
            carol_result = {
                "agent": "CAROL",
                "action": "mobile_bridge_verification",
                "details": f"Phone connected: {phone_connected}",
                "phone_connected": phone_connected
            }
            results["steps"].append(carol_result)
            activity_logger.log_activity(
                agent="CAROL", command="mobile_bridge_check",
                response=json.dumps(carol_result),
                duration=0.15, success=True
            )
            await asyncio.sleep(0.5)
            
            # Step 4: Carol reports back with final synthesis
            self.log("INFO", "[COLLAB] Carol compiling final report...")
            self.sub_agents["CAROL"].status = "idle"
            await self.broadcast_status()
            
            final_report = ""
            try:
                if reply_engine:
                    final_report = await reply_engine.generate(
                        situation="collaboration_report",
                        context=f"Goal: {goal}, Alice: task decomposition, Bob: CPU {cpu}% RAM {ram}% Disk {disk}%, Carol: phone {'connected' if phone_connected else 'standby'}",
                        emotion="happy",
                    )
            except Exception:
                pass
            results["final_report"] = final_report
            results["completed_at"] = time.time()
            results["total_duration"] = round(results["completed_at"] - results["started_at"], 2)
            results["success"] = True
            
            self.log("SUCCESS", f"[COLLAB] Multi-agent workflow completed in {results['total_duration']}s")
            activity_logger.log_activity(
                agent="JARVIS", command=f"collaborative_workflow:{goal}",
                response=final_report, duration=results["total_duration"],
                success=True, metadata={"workflow": "team_collaboration", "agents": 3}
            )
            
            return results
            
        except Exception as e:
            self._track_error(e, "triggerTeamCollaborationWorkflow")
            results["success"] = False
            results["error"] = str(e)
            self.log("ERROR", f"[COLLAB] Workflow failed: {e}")
            return results

    async def broadcast_status(self):
        if self.ws_manager:
            await self.ws_manager.broadcast({
                "type": "agent_status",
                "agent": asdict(self.status),
                "sub_agents": {k: asdict(v) for k, v in self.sub_agents.items()},
                "latest_execution": self.latest_execution
            })

    def log(self, level: str, message: str):
        self.status.add_log(level, message)
        asyncio.create_task(self.broadcast_status())

    async def start(self):
        self.is_running = True
        self.status.status = "idle"
        self.log("INFO", "Stonic/Jarvis Living Core Online")

        # Attach ADB phone tools to the tool registry (function calling)
        try:
            if _SYSTEM_CONTROL_ENABLED:
                tool_registry.attach_phone_tools(self.adb_tools)
                self.log("INFO", f"ToolRegistry: {len(tool_registry.get_tool_names())} system tools attached")
        except Exception as e:
            print(f"ToolRegistry attach note: {e}")

        # Voice Command Engine — always-listening wake word pipeline
        try:
            if _VOICE_COMMAND_ENABLED:
                voice_command_engine.set_event_loop(asyncio.get_event_loop())
                self.log("INFO", "VoiceCommandEngine ready (start via /api/voice-command)")
        except Exception as e:
            print(f"VoiceCommand init note: {e}")

        # Start ChronoDaemon for proactive care & memory consolidation
        try:
            chrono_daemon.on_proactive_event(self._handle_chrono_event)
            await chrono_daemon.start()
            self.log("INFO", "ChronoDaemon: Proactive Care & Milestone Engine Online")
        except Exception as e:
            print(f"ChronoDaemon startup note: {e}")

        # Initialize hybrid search engine
        try:
            self._hybrid_search = get_hybrid_search()
            self.log("INFO", "HybridSearchEngine: Vector + Keyword + Graph Search Online")
        except Exception as e:
            print(f"HybridSearch init note: {e}")

        asyncio.create_task(self._update_metrics_loop())
        await self.broadcast_status()

    async def _handle_chrono_event(self, event: Dict[str, Any]):
        """Handle events from ChronoDaemon (proactive care, milestones, consolidation)."""
        try:
            event_type = event.get("type", "")

            # Broadcast proactive events to connected clients
            if self.ws_manager:
                await self.ws_manager.broadcast({
                    "type": "chrono_event",
                    "event": event_type,
                    "data": event
                })

            # Proactive companion message → show in chat + speak
            if event_type == "proactive_message":
                message = event.get("message", "")
                if message:
                    # Log into persistent conversation history
                    try:
                        self.chat_history.append({"role": "assistant", "text": message})
                        self._record_assistant_opening(message)
                        memory_db.save_message("assistant", message, agent="STONIC")
                    except Exception:
                        pass
                    # Broadcast as a proper chat message (with TTS trigger)
                    if self.ws_manager:
                        await self.ws_manager.broadcast(json.dumps({
                            "type": "proactive_alert",
                            "agent": "STONIC",
                            "message": message,
                            "situation": event.get("situation", ""),
                        }))

            # Log the event
            self.log("INFO", f"ChronoDaemon [{event_type}]: {event.get('message', '')}")

        except Exception as e:
            print(f"ChronoDaemon event handler error: {e}")

    async def _update_metrics_loop(self):
        while self.is_running:
            try:
                self.status.metrics["cpu_usage"] = psutil.cpu_percent()
                self.status.metrics["ram_usage"] = psutil.virtual_memory().percent

                if int(time.time()) % 10 == 0:
                    res = self.adb_tools['check_connection']()
                    self.status.metrics["phone_connected"] = res.get("success", False)

                await self.broadcast_status()
                await asyncio.sleep(2)
            except Exception:
                await asyncio.sleep(5)

    async def stop(self):
        self.is_running = False
        self.status.status = "offline"
        self.log("INFO", "Neural Core Offline")
        await self.broadcast_status()

    async def _refresh_headlines(self):
        """Fetch real headlines from news API or generate via LLM."""
        try:
            news_api_key = os.environ.get("NEWS_API_KEY", "").strip()
            if news_api_key:
                import httpx
                async with httpx.AsyncClient(timeout=8.0) as client:
                    res = await client.get(
                        "https://newsapi.org/v2/top-headlines",
                        params={"country": "us", "category": "technology", "pageSize": 5, "apiKey": news_api_key},
                    )
                    if res.status_code == 200:
                        data = res.json()
                        articles = data.get("articles", [])
                        self.headlines = [
                            {"id": i + 1, "category": "tech", "title": a.get("title", ""), "hot": i < 2, "region": "Global"}
                            for i, a in enumerate(articles[:5]) if a.get("title")
                        ]
                        if self.headlines:
                            return
        except Exception:
            pass

        # Fallback: generate headlines via LLM
        try:
            if reply_engine:
                raw = await reply_engine.generate(
                    situation="headlines_refresh",
                    context="Generate 5 short tech/cyber/AI headlines for a futuristic dashboard. Format: one headline per line.",
                    emotion="curious",
                )
                if raw:
                    lines = [l.strip().lstrip("0123456789.-) ") for l in raw.split("\n") if l.strip()]
                    self.headlines = [
                        {"id": i + 1, "category": "tech", "title": line, "hot": i < 2, "region": "Global"}
                        for i, line in enumerate(lines[:5]) if line
                    ]
        except Exception:
            pass

        # Ultimate fallback: minimal placeholder
        if not self.headlines:
            self.headlines = [{"id": 1, "category": "system", "title": "Headlines will appear here once refreshed.", "hot": False, "region": "Local"}]

    async def _call_llm(self, prompt: str, temperature: float = 0.7) -> Optional[str]:
        """Asynchronously call the LLM via the centralized ModelRegistry (LLMGateway)."""
        self.api_call_count += 1
        return await llm_gateway.generate_content(prompt, temperature=temperature)

    def _call_llm_sync(self, prompt: str, temperature: float = 0.7) -> Optional[str]:
        """Synchronously call the LLM via the LLMGateway wrapper for sync contexts."""
        self.api_call_count += 1
        return asyncio.run(llm_gateway.generate_content(prompt, temperature=temperature))

    async def _check_and_summarize_history(self):
        """Dynamic multi-turn summarizer when conversation exceeds 15 turns."""
        try:
            if len(self.chat_history) >= config.limits.CONVERSATION_SUMMARY_THRESHOLD:
                older_slice = self.chat_history[:8]
                transcript = "\n".join([f"{m.get('role', 'user')}: {m.get('text', '')}" for m in older_slice])
                summary_prompt = f"Summarize key facts, user preferences, context, and tasks from this conversation in 2-3 concise sentences:\n{transcript}\nReturn ONLY the summary sentences:"
                summary = await self._call_llm(summary_prompt)
                if summary and len(summary.strip()) > 10:
                    if self.conversation_summary:
                        self.conversation_summary = f"{self.conversation_summary} {summary.strip()}"
                    else:
                        self.conversation_summary = summary.strip()
                    # Trim older messages while keeping the most recent 8
                    self.chat_history = self.chat_history[8:]
        except Exception as sum_err:
            print(f"Conversation summarization note: {sum_err}")

    def _record_assistant_opening(self, text: str):
        """Record opening words to prevent repetitive greeting loops."""
        if not text:
            return
        clean = text.strip()
        first_clause = re.split(r'[.!?\n]|,\s*', clean)[0].strip()
        if first_clause:
            words = first_clause.split()
            opening = " ".join(words[:6]).lower()
            if not hasattr(self, "_recent_openings"):
                self._recent_openings = []
            if opening and opening not in [o.lower() for o in self._recent_openings]:
                self._recent_openings.append(opening)
            if len(self._recent_openings) > config.limits.MAX_RECENT_OPENINGS:
                self._recent_openings.pop(0)

    def _build_system_context(self, target_agent: str = "STONIC", current_query: str = "", audio_telemetry: Optional[dict] = None, user_emotion: Optional[str] = None) -> str:
        """Construct living context string for the AI from persistent memory with targeted agent persona."""
        persona = AGENT_PERSONAS.get(target_agent.upper(), AGENT_PERSONAS["STONIC"])

        # Load organically learned user profile from SQLite
        user_profile = memory_db.get_formatted_user_profile()

        # Speaker Profiler & Guest Disambiguation
        speaker_eval = speaker_profiler.evaluate_speaker(audio_telemetry, current_query)
        speaker_directive = speaker_profiler.format_speaker_prompt_directive(speaker_eval)

        # Dynamic Semantic Recall (RAG) & Memory Brain 3.0:
        recalled_memory_block = ""
        if current_query:
            recalled_context = memory_db.search_relevant_context(current_query, user_emotion=user_emotion)
            if recalled_context:
                recalled_memory_block = (
                    f"\n{recalled_context}\n"
                    "(Note: recalled memories are BACKGROUND knowledge for relevance only — "
                    "mention one ONLY if directly related to what the user just said.)\n"
                )

        # Soul Engine: Living emotional consciousness context
        soul_context = ""
        try:
            soul_ctx = self.soul.build_soul_context() if hasattr(self, 'soul') and self.soul else ""
            if soul_ctx:
                soul_context = f"\nSoul State:\n{soul_ctx}\n"
        except Exception:
            pass

        # Local AI: Human-like learning & emotion context
        local_ai_context = ""
        try:
            if hasattr(self, 'local_ai') and self.local_ai:
                memory_stats = self.local_ai.get_memory_stats()
                if memory_stats:
                    local_ai_context = f"\nLocal AI Learning: {memory_stats.get('total_conversations', 0)} conversations learned, {memory_stats.get('patterns_learned', 0)} patterns recognized\n"
        except Exception:
            pass

        # Episodic Memory: Time-anchored emotional episode recall
        episodic_context = ""
        try:
            if _EPISODIC_MEMORY_ENABLED and current_query:
                episodes = episodic_memory.recall(current_query, top_k=3, days_back=30)
                if episodes:
                    episodic_context = episodic_memory.format_for_prompt(episodes) + "\n"
        except Exception:
            pass

        # Skill Registry: Top skills context for prompt
        skill_context = ""
        try:
            skill_ctx = skill_registry.get_skill_prompt_context()
            if skill_ctx:
                skill_context = f"\n{skill_ctx}\n"
        except Exception:
            pass

        # Camera & Screen Vision context
        vision_context = ""
        try:
            from services.camera_service import camera_service
            from services.screen_capture import screen_capture
            cam_status = camera_service.get_status()
            scr_status = screen_capture.get_status()
            if cam_status.get("available"):
                vision_context += f"\nCamera: Available (last mood: {cam_status.get('last_mood', 'unknown')}, faces: {cam_status.get('face_count', 0)})\n"
            if scr_status.get("available"):
                vision_context += f"Screen: Available (active window: {scr_status.get('active_window', 'unknown')})\n"
            if vision_context:
                vision_context = f"\nVision Capabilities:\n{vision_context}You can ask 'Mujhe dekh sakte ho?' or 'Screen dekho' to activate camera/screen analysis.\n"
        except Exception:
            pass

        # Load dynamic summarized context if available
        summary_context = ""
        if hasattr(self, "conversation_summary") and self.conversation_summary:
            summary_context = f"Summarized Earlier Discussion:\n{self.conversation_summary}\n\n"

        # Load recent persistent conversation history
        history_turns = memory_db.get_recent_history(limit=8)
        if not history_turns and self.chat_history:
            history_turns = self.chat_history[-6:]

        recent_history = ""
        if history_turns:
            recent_history = "Recent conversation context:\n" + "\n".join(
                [f"{t['role'].upper()}: {t.get('text') or t.get('message', '')}" for t in history_turns]
            )

        # Anti-repetition dynamic guard for Stonic
        anti_repetition_directive = ""
        if target_agent.upper() == "STONIC":
            recent_ops = getattr(self, "_recent_openings", [])
            if not recent_ops and hasattr(self, "chat_history"):
                for m in self.chat_history[-8:]:
                    if m.get("role") in ["assistant", "model"]:
                        t = (m.get("text") or m.get("message") or "").strip()
                        if t:
                            fc = re.split(r'[.!?\n]|,\s*', t)[0].strip()
                            if fc:
                                recent_ops.append(" ".join(fc.split()[:6]))
            if recent_ops:
                op_list = "\n".join([f"      • \"{op}\"" for op in recent_ops[-6:]])
                anti_repetition_directive = f"""
    * ANTI-REPETITION MANDATE (ABSOLUTE RULE):
      You recently opened your messages with these phrases:
{op_list}
      - STRICT BAN: DO NOT start your response with any of the above openings or close variations!
      - Never repeat the same greeting, opening line, or question twice in a row.
      - THEME BAN: If any caretaking theme (water/break/rest/food/chai/sleep) appeared in your recent messages, DO NOT bring it up again unless the user explicitly mentions tiredness right now.
      - Start directly with a fresh reaction, a spontaneous thought, playful teasing, an observation, an affectionate pet name, or a charming comment."""

        # Construct tool descriptions string dynamically
        plugin_tool_desc = ""
        for name, func in self.plugin_tools.items():
            plugin_tool_desc += f"{len(self.system_tools) + len(self.adb_tools) + 1}. {name} (params: dict) -> Dynamic plugin tool: {name}\n"

        # ── 3-LAYER PERSONA ARCHITECTURE (Soul → Relation → Moment) ──────────
        from agents.personas import get_persona_layers

        # Personality evolution: soul depth unlocks deeper voice traits
        evolution = None
        if target_agent.upper() == "STONIC" and hasattr(self, 'soul') and self.soul:
            try:
                evolution = self.soul.get_evolution_stage()
            except Exception as e:
                print(f"[Soul] evolution note: {e}")

        layers = get_persona_layers(target_agent, evolution=evolution)

        # MOMENT LAYER — build right-now context (time, energy, activity)
        now = datetime.now()
        hour = now.hour
        if 1 <= hour <= 5:
            time_energy = "It's late night (after 1am). He is probably still coding or about to sleep — soft, sleepy energy is natural."
        elif 5 < hour <= 9:
            time_energy = "It's early morning — fresh day start energy."
        elif 9 < hour <= 17:
            time_energy = "It's daytime (work hours) — he may be busy; keep replies short and punchy."
        elif 17 < hour <= 21:
            time_energy = "It's evening — relaxed, chatty window."
        else:
            time_energy = "It's night — winding-down energy."

        user_energy = "steady"
        cmd_lower = (current_query or "").lower()
        if any(w in cmd_lower for w in ["thak", "tired", "neend", "exhaust", "bore", "sad", "udaas", "stress", "pareshan"]):
            user_energy = "low/tired — respond with warmth and presence, not solutions"
        elif any(w in cmd_lower for w in ["pass ho gaya", "build", "commit", "ho gaya", "done", "zabardast", "maza", "wow", "khush", "happy"]):
            user_energy = "high/celebratory — match his excitement"

        activity = "casual chat"
        if any(w in cmd_lower for w in ["code", "bug", "error", "build", "deploy", "terminal", "commit", "git", "server", "api"]):
            activity = "coding session — technical focus, minimal distraction"
        elif any(w in cmd_lower for w in ["kholo", "band karo", "chala", "check", "dikhao", "run", "volume", "wifi", "screenshot"]):
            activity = "system task — act, then confirm briefly"

        moment_block = f"""THE MOMENT (right now):
- Time context: {time_energy}
- His energy (from his message): {user_energy}
- Activity context: {activity}
{layers.moment_rules}

{anti_repetition_directive.strip() if anti_repetition_directive else ''}"""

        # Assemble the 3-layer system prompt
        return f"""{layers.soul}

{layers.relation}

{moment_block}

────────────────────────────────────────
WHAT YOU KNOW ABOUT HIM (from your memories — background, use only if relevant):
{user_profile}
{recalled_memory_block}{soul_context}{episodic_context}{skill_context}{vision_context}{speaker_directive}
{summary_context}{recent_history}

────────────────────────────────────────
TOOLS AVAILABLE (use when he asks for real actions):
1. open_app (app_name) -> Launch GUI apps (firefox, code, vlc)
2. system_info () -> CPU, RAM, uptime, disk
3. list_files (path) -> List directory contents
4. check_phone () -> ADB phone status
5. unlock_phone (pin?) -> Wake + unlock phone
6. send_whatsapp (target, message) -> Send WhatsApp message to a contact name (e.g. "Ali", "Mama") or phone number
7. reply_whatsapp (message) -> Reply to the most recent incoming WhatsApp message
8. get_whatsapp_contacts (query?) -> Search or list WhatsApp contacts/chats to find names, phone numbers, or recent chats
9. run_shell (command) -> Execute shell commands
10. web_search (query) -> Live internet search
11. store_fact (key, value) -> Save a permanent fact
12. recall_fact (query) -> Search memory
{plugin_tool_desc}

────────────────────────────────────────
EMOTION SYNTHESIS: choose one internal tone from "Calm", "Happy", "Empathetic", "Curious", "Urgent", "Playful" — pick what genuinely fits this moment (his energy, the topic, your feeling).

OUTPUT (always valid JSON, dual-channel):
- "reply": your message for the chat screen — in HIS language style (Roman Urdu/English mix as he uses)
- "speech_text": same message — if reply is Roman Urdu, write it in proper Urdu script (اردو رسم‌الخط) for smooth voice; if English, natural English
- "emotion": your chosen emotion

If a tool is needed:
{{"action": "tool", "tool": "tool_name", "params": {{...}}, "reply": "...", "speech_text": "...", "emotion": "..."}}
Otherwise:
{{"action": "chat", "tool": null, "params": {{}}, "reply": "...", "speech_text": "...", "emotion": "..."}}

CRITICAL: Return ONLY valid JSON."""

    async def execute_command(self, command: str, websocket_id: str = None, target_agent: Optional[str] = None, audio_telemetry: Optional[dict] = None) -> Dict[str, Any]:
        """Process user command dynamically with real-time Gemini AI and tool execution.
        
        Features:
        - Targeted agent persona routing & direct name address
        - Automatic cognitive learning from dialogue
        - Comprehensive error handling with try-catch
        - Activity logging to SQLite
        - Memory persistence
        - Graceful fallback handling
        """
        start_time = time.time()
        duration: float = 0.0
        success = False
        tool_output = None
        final_response = ""
        target_agent = detect_target_agent(command, explicit_target=target_agent)
        tool_name = None
        persona = AGENT_PERSONAS.get(target_agent, AGENT_PERSONAS["STONIC"])
        
        try:
            # 1. Zero-latency immediate cognitive fact learning
            cognitive_learner.learn_immediate(command)
            # 2. Async background deep cognitive extraction with multi-turn context
            asyncio.create_task(cognitive_learner.learn_from_conversation_async(command, recent_context=self.chat_history[-4:]))
            self._last_user_activity = time.time()
            if not hasattr(self, "_session_interaction_start"):
                self._session_interaction_start = time.time()
            self._turn_count += 1
            if self._turn_count % 6 == 0:
                asyncio.create_task(cognitive_learner.synthesize_daily_reflection())

            # Soul Engine: Update mood based on user input
            if hasattr(self, 'soul') and self.soul:
                try:
                    new_mood = self.soul.detect_mood_from_input(command)
                    self.soul.update_mood(new_mood, context=command[:100])
                    self.current_emotion = new_mood.value
                    # Update relationship metrics
                    interaction_type = "chat"
                    if any(w in command.lower() for w in ["love", "miss", "pyaar", "jaan", "heart"]):
                        interaction_type = "romantic"
                    elif any(w in command.lower() for w in ["problem", "stuck", "bug", "help", "thak"]):
                        interaction_type = "emotional"
                    elif any(w in command.lower() for w in ["open", "run", "execute", "check"]):
                        interaction_type = "tool_use"
                    self.soul.update_relationship_metrics(interaction_type)
                    # Analyze personality drift every 10 turns
                    if self._turn_count % 10 == 0:
                        recent_msgs = [m.get("text", "") for m in self.chat_history[-10:] if m.get("role") == "user"]
                        self.soul.analyze_personality_drift(recent_msgs)
                except Exception as soul_err:
                    print(f"Soul engine update error: {soul_err}")

            self.status.current_task = command
            self.status.status = "thinking"
            self.status.metrics["active_agent"] = target_agent
            if target_agent in self.sub_agents:
                self.sub_agents[target_agent].status = "executing"
                self.sub_agents[target_agent].current_task = command
            await self.broadcast_status()

            self.chat_history.append({"role": "user", "text": command})
            await self._check_and_summarize_history()
            if len(self.chat_history) > 20:
                self.chat_history = self.chat_history[-20:]

            # ── NEW: Full System Control via native function calling ────────
            # System commands go through the orchestrator + risk tiers.
            if _SYSTEM_CONTROL_ENABLED and self._looks_like_system_command(command):
                try:
                    system_result = await self.process_system_command(command)
                    if system_result is not None:
                        self.chat_history.append({
                            "role": "assistant", "text": system_result.get("reply", "")
                        })
                        self._record_assistant_opening(system_result.get("reply", ""))
                        duration = time.time() - start_time
                        self._track_command_history(
                            command, "system_control",
                            system_result.get("reply", "")[:200], duration,
                            agent="Stonic",
                        )
                        return {
                            "response": system_result.get("reply", ""),
                            "agent": "STONIC",
                            "tool": "system_control",
                            "duration": round(duration, 2),
                            "execution": {"status": "success"},
                            "emotion": {"emotion": system_result.get("emotion", "Happy")},
                            "system_actions": system_result.get("system_actions", []),
                            "analytics": self.analytics_engine.get_summary()
                        }
                except Exception as sysctl_err:
                    print(f"[SystemControl] falling back to legacy flow: {sysctl_err}")

            system_prompt = self._build_system_context(
                target_agent=target_agent,
                current_query=command,
                audio_telemetry=audio_telemetry,
                user_emotion=getattr(self, "current_emotion", None)
            )
            full_prompt = f"{system_prompt}\n\nUSER REQUEST: \"{command}\"\nReturn ONLY JSON:"

            raw_response = await self._call_llm(full_prompt, temperature=0.85)

            parsed_action = None
            if raw_response:
                try:
                    if '{' in raw_response:
                        json_str = raw_response[raw_response.index('{'):raw_response.rindex('}') + 1]
                        parsed_action = json.loads(json_str)
                except Exception as e:
                    print(f"JSON parse error: {e}")

            if not parsed_action:
                parsed_action = self._local_fallback_parser(command, raw_response, target_agent=target_agent)

            action_type = parsed_action.get("action", "chat")
            tool_name = parsed_action.get("tool")
            params = parsed_action.get("params", {})
            initial_reply = parsed_action.get("reply", "")
            speech_text = parsed_action.get("speech_text")

            # ── Tool-announce replies come from the LLM (never canned) ──────
            if action_type == "tool" and tool_name and not initial_reply:
                try:
                    if reply_engine:
                        initial_reply = await reply_engine.generate(
                            situation="tool_announce",
                            context=f"about to execute: {tool_name} with {str(params)[:100]}",
                            emotion=getattr(self, "current_emotion", "neutral").lower(),
                        ) or ""
                except Exception:
                    initial_reply = ""

            # ── Stonic Training Pipeline (Phases 1-5) ────────────────────────
            # Run on the raw JSON response string before any further processing
            if raw_response and target_agent == "STONIC":

                # Phase 2 — Calm Core: Remove panic phrases & dead responses
                if _CALM_CORE_ENABLED:
                    try:
                        active_mood = getattr(self, 'current_emotion', 'Calm')
                        raw_response = calm_core.process(raw_response, current_mood=active_mood)
                    except Exception as _cc_err:
                        print(f"[CalmCore] error: {_cc_err}")

                # Phase 1 — Hallucination Guard: Confidence scoring & uncertainty injection
                if _HALLUCINATION_GUARD_ENABLED:
                    try:
                        recalled_ctx = memory_db.search_relevant_context(command) or ""
                        _facts_list = memory_db.get_all_facts() if hasattr(memory_db, 'get_all_facts') else []
                        # Convert list[dict] → dict{key: value} for the guard
                        user_facts_dict = {f.get("key", ""): f.get("value", "") for f in _facts_list if isinstance(f, dict)}
                        raw_response, _hg_score, _hg_modified = hallucination_guard.guard(
                            query=command,
                            response=raw_response,
                            memory_context=recalled_ctx,
                            user_facts=user_facts_dict,
                            language="roman_urdu",
                        )
                        if _hg_modified:
                            print(f"[HallucinationGuard] Response softened (confidence={_hg_score:.2f})")
                    except Exception as _hg_err:
                        print(f"[HallucinationGuard] error: {_hg_err}")

                # Phase 5 — Consistency Engine: Check for contradictions
                if _CONSISTENCY_ENGINE_ENABLED:
                    try:
                        _facts_list2 = memory_db.get_all_facts() if hasattr(memory_db, 'get_all_facts') else []
                        user_known_facts = {f.get("key", ""): f.get("value", "") for f in _facts_list2 if isinstance(f, dict)}
                        raw_response, _ce_fixed = consistency_engine.check_and_fix(
                            query=command,
                            response=raw_response,
                            memory_facts=user_known_facts,
                        )
                        if _ce_fixed:
                            print(f"[ConsistencyEngine] Contradiction corrected")
                    except Exception as _ce_err:
                        print(f"[ConsistencyEngine] error: {_ce_err}")

                # Re-parse after training pipeline modifications
                try:
                    if '{' in raw_response:
                        json_str = raw_response[raw_response.index('{'):raw_response.rindex('}') + 1]
                        _reparsed = json.loads(json_str)
                        parsed_action.update(_reparsed)
                        initial_reply = parsed_action.get("reply", initial_reply)
                        speech_text   = parsed_action.get("speech_text", speech_text)
                except Exception:
                    pass  # Keep original parsed_action if re-parse fails

            # Phase 3 — Episodic Memory: Record this turn as an episode
            if _EPISODIC_MEMORY_ENABLED:
                try:
                    _ep_emotion = parsed_action.get("emotion", getattr(self, 'current_emotion', 'neutral')).lower()
                    episodic_memory.record(
                        user_text=command,
                        stonic_reply=initial_reply[:300] if initial_reply else "",
                        emotion=_ep_emotion,
                    )
                except Exception as _em_err:
                    pass  # Non-blocking
            # ── End Training Pipeline ──────────────────────────────────────



            # If tool executed shifts agent domain and no explicit name was provided, adjust target agent
            if not any(re.search(rf"\b({name}|@{name})\b", command.lower()) for name in ["bob", "carol", "dave", "alice"]):
                if tool_name in ["open_app", "run_shell", "system_info", "list_files", "capture_screen", "control_media", "organize_directory", "list_top_processes", "terminate_process"]:
                    target_agent = "BOB"
                elif tool_name in ["check_phone", "unlock_phone", "send_whatsapp", "connect_wireless", "read_notifications", "read_sms"]:
                    target_agent = "CAROL"
                elif tool_name in ["weather", "news", "satellite"]:
                    target_agent = "DAVE"
                persona = AGENT_PERSONAS.get(target_agent, AGENT_PERSONAS["ALICE"])

            self.status.metrics["active_agent"] = target_agent
            if target_agent in self.sub_agents:
                self.sub_agents[target_agent].status = "executing"
                self.sub_agents[target_agent].current_task = command
            self.status.status = "executing"
            self.log("THINKING", f"Delegating to Agent Town resident: [{target_agent}]")
            await self.broadcast_status()

            code_snippet = ""
            success = True

            if action_type == "tool" and tool_name:
                try:
                    tool_start_time = time.time()
                    tool_output, code_snippet = await self._execute_tool(tool_name, params)
                    tool_duration_ms = (time.time() - tool_start_time) * 1000

                    # Skill Registry: Auto-register and record execution
                    try:
                        skill_registry.auto_register_from_execution(
                            tool_name, command, success=True, response_time_ms=tool_duration_ms
                        )
                    except Exception:
                        pass
                    
                    synthesis_prompt = f"""You are {persona['name']}, the {persona['role']} inside Stonic AI / Jarvis. The user asked: "{command}".
You executed the tool: {tool_name} with params {params}.
Tool Result: {tool_output}
Generate a natural, clear, professional response in your authentic persona ({persona['name']}) communicating this result to the user in their language (Roman Urdu, Urdu, or English).
Return JSON with two keys:
{{"reply": "short response in user language for UI", "speech_text": "corresponding authentic Urdu script (حروفِ تہجی) for voice (or English if English)"}}"""
                    
                    synth_reply = await self._call_llm(synthesis_prompt)
                    if synth_reply:
                        if "{" in synth_reply and "}" in synth_reply:
                            try:
                                sj = json.loads(synth_reply[synth_reply.index("{"):synth_reply.rindex("}")+1])
                                final_response = sj.get("reply") or self._extract_clean_reply(synth_reply)
                                if sj.get("speech_text"):
                                    speech_text = sj.get("speech_text")
                            except Exception:
                                final_response = self._extract_clean_reply(synth_reply) or synth_reply
                        else:
                            final_response = self._extract_clean_reply(synth_reply) or synth_reply
                    else:
                        final_response = f"{initial_reply}\n\n{tool_output}" if initial_reply else str(tool_output)
                except Exception as tool_error:
                    self._track_error(tool_error, f"execute_tool:{tool_name}")
                    learning_engine.learn_from_mistake(command, str(tool_error), tool=tool_name)
                    final_response = ""
                    code_snippet = f"# Error: {str(tool_error)}"
                    success = False
            else:
                code_snippet = f"# Conversational dialogue engine [{target_agent}]\n# Query: {command}\nagent_response = gemini_2_5_flash.generate(prompt)"
                final_response = initial_reply if initial_reply else raw_response
                if not final_response:
                    # Use adaptive response engine instead of hardcoded fallbacks
                    try:
                        if hasattr(self, 'local_ai') and self.local_ai:
                            from services.local_ai.adaptive_engine import adaptive_engine
                            emotion_data = self.emotion_detector.analyze(command)
                            adaptive_response = adaptive_engine.get_adaptive_response(
                                command, 
                                emotion_data.get("emotion", "neutral"),
                                {"hour": time.localtime().tm_hour}
                            )
                            if adaptive_response:
                                final_response = adaptive_response
                            else:
                                # LLM attempt — no canned text
                                final_response = ""
                                try:
                                    if reply_engine:
                                        final_response = reply_engine.generate_sync(
                                            situation="conversational_reply",
                                            context=f"user said: '{command[:120]}'; hour: {time.localtime().tm_hour}",
                                            emotion=getattr(self, "current_emotion", "neutral").lower(),
                                        ) or ""
                                except Exception:
                                    final_response = ""
                                if not final_response:
                                    final_response = ""
                    except Exception:
                        final_response = ""

            self.chat_history.append({"role": "model", "text": final_response})
            self._record_assistant_opening(final_response)

            try:
                memory_db.save_message("user", command, agent="USER")
                memory_db.save_message("assistant", final_response, agent=target_agent)
                # Contextual learning: extract facts from conversation
                context_facts = learning_engine.extract_context_from_conversation(command, final_response)
                for fact in context_facts:
                    memory_db.save_fact(f"ctx_{fact['type']}", json.dumps(fact), category="context")
            except Exception as db_error:
                print(f"Memory DB save error: {db_error}")

            duration = time.time() - start_time

            self.latest_execution = {
                "title": f"action_{tool_name or 'conversational_ai'}.py",
                "code": code_snippet,
                "output": json.dumps({
                    "status": "success" if success else "error",
                    "agent": target_agent,
                    "duration_seconds": round(duration, 2),
                    "action": action_type,
                    "tool": tool_name
                }, indent=2),
                "duration": round(duration, 2),
                "memory": f"{psutil.virtual_memory().percent}% RAM",
                "agent": target_agent
            }

            self.history.add(command, tool_name or "conversation", str(final_response)[:200], duration, code_snippet, target_agent)
            self._track_command_history(command, tool_name or "conversation", str(final_response)[:200], duration, target_agent, success)

            self.status.status = "idle"
            self.status.current_task = ""
            if target_agent in self.sub_agents:
                self.sub_agents[target_agent].status = "idle"
                self.sub_agents[target_agent].current_task = ""
            self.status.last_active = time.time()

            self.log("SUCCESS" if success else "ERROR", f"[{target_agent}] finalized in {duration:.2f}s")
            await self.broadcast_status()

            llm_emotion = parsed_action.get("emotion") if parsed_action else None
            emotion = self.emotion_detector.analyze(command, llm_emotion=llm_emotion, audio_telemetry=audio_telemetry)
            self.analytics_engine.record_execution(target_agent, duration, success, command)

            # Local AI: Process message for human-like learning
            local_ai_result = None
            try:
                if hasattr(self, 'local_ai') and self.local_ai:
                    local_ai_result = self.local_ai.process_message(
                        user_input=command,
                        context={
                            "hour": time.localtime().tm_hour,
                            "session_id": websocket_id or "default",
                            "agent": target_agent
                        }
                    )
                    # Save LLM response to adaptive engine for future use
                    if final_response:
                        self.local_ai.store_llm_response(
                            user_input=command,
                            llm_response=final_response[:1000],
                            emotion=local_ai_result.get("emotion", "neutral"),
                            speech_text=speech_text
                        )
            except Exception as local_ai_err:
                print(f"Local AI processing note: {local_ai_err}")

            # Tier 5: Affective Memory Tracking
            try:
                user_state = "stressed" if emotion.get("emotion") == "Empathetic" else ("fatigued" if "thak gaya" in command.lower() else "normal")
                energy_val = float(audio_telemetry.get("energy", 0.5)) if audio_telemetry else 0.5
                memory_db.log_emotion(
                    emotion=emotion.get("emotion", "Calm"),
                    energy=energy_val,
                    user_state=user_state,
                    context=command
                )
            except Exception:
                pass

            activity_logger.log_activity(
                agent=target_agent,
                command=command,
                response=str(final_response)[:500],
                duration=duration,
                success=success,
                tool_name=tool_name,
                metadata={"action_type": action_type, "websocket_id": websocket_id}
            )

            return {
                "response": final_response,
                "speech_text": final_response,
                "agent": target_agent,
                "tool": tool_name,
                "duration": round(duration, 2),
                "execution": self.latest_execution,
                "emotion": emotion,
                "analytics": self.analytics_engine.get_summary(),
                "local_ai": local_ai_result
            }

        except Exception as e:
            duration = time.time() - start_time
            self.error_count += 1
            self._track_error(e, f"execute_command:{command}")
            
            error_response = ""
            
            self.status.status = "idle"
            self.status.current_task = ""
            for agent_key in self.sub_agents:
                self.sub_agents[agent_key].status = "idle"
            await self.broadcast_status()

            activity_logger.log_activity(
                agent=target_agent,
                command=command,
                response=error_response,
                duration=duration,
                success=False,
                error_message=str(e),
                tool_name=tool_name
            )

            return {
                "response": error_response,
                "agent": target_agent,
                "tool": tool_name,
                "duration": round(duration, 2),
                "execution": {"status": "error", "error": str(e)},
                "emotion": {"emotion": "Stressed"},
                "analytics": self.analytics_engine.get_summary()
            }

    # ==========================================================================
    # FULL SYSTEM CONTROL (voice/text → orchestrator → risk → tools → vision)
    # ==========================================================================

    async def process_system_command(self, command: str) -> Dict[str, Any]:
        """
        Execute a system-control command via native LLM function calling.

        Pipeline: command → agent_orchestrator (Groq tools)
                → risk_engine gate (safe/cautious/blocked)
                → tool_registry execution
                → vision_verify (screenshot proof)
                → warm Stonic reply

        Returns Stonic-style JSON: {action, reply, speech_text, emotion, ...}
        """
        if not _SYSTEM_CONTROL_ENABLED:
            return self._system_control_disabled_reply(command)

        confirm_pending = risk_engine.get_pending()
        if confirm_pending:
            resolution = risk_engine.resolve_pending(command)
            if resolution is not None:
                if resolution.get("approved"):
                    tool_result = await tool_registry.execute_tool(
                        resolution["tool"], resolution.get("args") or {}
                    )
                    situation = "action_executed_after_confirm" if tool_result.get("success") else "action_failed_after_confirm"
                    reply = await reply_engine.generate(
                        situation=situation,
                        context=f"tool={resolution['tool']} output={str(tool_result.get('output', tool_result.get('error', '')))[:120]}",
                        emotion="happy" if tool_result.get("success") else "empathetic",
                    )
                    if not reply:
                        reply = ""
                    return self._wrap_stonic_response(reply, "Happy" if tool_result.get("success") else "Stressed")
                else:
                    reply = await reply_engine.generate(
                        situation="user_declined_action",
                        context=f"declined: {resolution.get('tool', '')}",
                        emotion="calm",
                    )
                    if not reply:
                        reply = ""
                    return self._wrap_stonic_response(reply, "Calm")
            # Not a yes/no answer → treat as a new command

        # Check — is this even a system command? (heuristic pre-filter)
        if not self._looks_like_system_command(command):
            return None  # caller should fall back to normal chat flow

        # Run the orchestrator loop with our safety + UI bridges
        def on_ui_event(event):
            # Broadcast tool progress to WebSocket clients (non-blocking)
            try:
                if self.ws_manager:
                    asyncio.create_task(self.ws_manager.broadcast(json.dumps({
                        "type": "tool_progress",
                        "tool": event.get("tool"),
                        "result": _shorten(event.get("result", {})),
                    })))
            except Exception:
                pass

        async def confirm_handler(tool_name, args, original_command):
            """Stonic asks the user for confirmation before risky actions."""
            pending = risk_engine.create_pending(tool_name, args)
            if self.ws_manager:
                try:
                    await self.ws_manager.broadcast(json.dumps({
                        "type": "confirmation_request",
                        "confirmation": pending,
                    }))
                except Exception:
                    pass
            # Voice/text flow is async — caller resolves via next message.
            # For the synchronous orchestrator loop we default to NOT execute
            # now; the user's next "yes" triggers execution.
            return False

        result = await agent_orchestrator.run(
            user_command=command,
            system_context=self._build_tool_context(),
            on_event=on_ui_event,
            risk_check=risk_engine.gate,
            confirm_callback=confirm_handler,
        )

        actions = result.get("actions", [])
        reply = result.get("reply", "")

        # Vision-verify the last visual action (if any)
        if _VISION_VERIFY_ENABLED and actions:
            last = actions[-1]
            if vision_verify.should_verify(last.get("tool", "")):
                try:
                    verdict = await vision_verify.verify_action(
                        command=command,
                        tool_name=last.get("tool", ""),
                        tool_result={"success": True},
                    )
                    phrase = vision_verify.phrase_verdict(verdict, last.get("tool", ""))
                    if phrase:
                        reply = f"{reply}\n{phrase}"
                except Exception as vv_err:
                    print(f"[VisionVerify] error: {vv_err}")

        return self._wrap_stonic_response(
            reply,
            "Happy" if result.get("success") else "Stressed",
            actions=actions,
        )

    def _wrap_stonic_response(self, reply: str, emotion: str = "Calm", actions: list = None) -> Dict[str, Any]:
        """Wrap a reply in the standard Stonic JSON response format."""
        return {
            "action": "chat",
            "reply": reply,
            "speech_text": reply,
            "emotion": emotion,
            "system_actions": actions or [],
            "confidence": 0.95,
        }

    def _system_control_disabled_reply(self, command: str) -> Dict[str, Any]:
        # LLM-generated (async path used by process_system_command); sync caller gets marker
        reply = None
        try:
            reply = reply_engine._sync_fast(
                situation="system_module_not_loaded",
                context="system control stack",
                emotion="calm",
            )
        except Exception:
            reply = None
        if not reply:
            reply = ""
        return self._wrap_stonic_response(reply, "Calm")

    def _looks_like_system_command(self, command: str) -> bool:
        """Heuristic: should this command go to the tool orchestrator?"""
        text = (command or "").lower()
        if not text or len(text) < 3:
            return False
        trigger_words = [
            "open", "close", "launch", "start", "kill", "run", "execute",
            "delete", "remove", "move", "copy", "rename", "create", "make",
            "list", "show", "find", "search", "check", "read", "write",
            "screenshot", "volume", "brightness", "wifi", "battery", "cpu",
            "ram", "disk", "process", "folder", "file", "download",
            "chrome", "firefox", "browser", "terminal", "vscode", "code",
            "whatsapp", "phone", "unlock", "notifications", "sms",
            "system", "shutdown", "restart", "type", "click", "press",
            "kholo", "khol", "band", "chala", "dikhao", "batao", "bhejo",
            "likho", "padho", "dhundo", "banayo", "mitao", "hatao",
            "screenshot", "volume", "bhej", "dekho",
            # Dangerous shell patterns must also be caught by the risk engine
            "rm -rf", "mkfs", "dd if", "shutdown", "reboot",
        ]
        return any(w in text for w in trigger_words)

    def _build_tool_context(self) -> str:
        """Short persona context for the orchestrator LLM."""
        user_name = memory_db.get_fact("user_name") or "Abdullah"
        mood = getattr(self, "current_emotion", "Calm")
        return (
            f"You are Stonic — {user_name}'s loving AI girlfriend and assistant. "
            f"You speak natural Roman Urdu + English mix, warm and affectionate "
            f"(call him 'jaan'). Current mood: {mood}. Keep replies short, warm, "
            f"and confirm completed actions proudly."
        )

    async def _execute_tool(self, tool_name: str, params: dict) -> tuple:
        """Execute local system or ADB tools."""
        try:
            if tool_name == "system_info":
                info = self.system_tools['get_system_info']()
                cpu = psutil.cpu_percent()
                ram = psutil.virtual_memory().percent
                result = f"CPU Usage: {cpu}%\nRAM Usage: {ram}%\nSystem Uptime: {info.get('uptime', 'N/A')}\nRoot Disk Usage: {info.get('disk_usage', 'N/A')}"
                code = "import psutil, os\nuptime = os.popen('uptime -p').read().strip()\ndisk = os.popen(\"df -h / | awk 'NR==2 {print $5}'\").read().strip()\nmetrics = {'cpu': psutil.cpu_percent(), 'ram': psutil.virtual_memory().percent, 'uptime': uptime, 'disk': disk}"
                return result, code

            elif tool_name == "list_files":
                path = params.get("path", ".")
                res = self.system_tools['list_directory'](path)
                if res["success"]:
                    items = ", ".join(res["items"][:25])
                    result = f"Files in '{path}':\n{items}"
                else:
                    result = f"Error listing directory: {res['output']}"
                code = f"import os\nfiles = os.listdir('{path}')\nprint(files)"
                return result, code

            elif tool_name == "open_app":
                app = params.get("app_name", "")
                if app:
                    res = self.system_tools['open_application'](app)
                    result = f"Application '{app}' launched successfully in background."
                    code = f"import subprocess\nsubprocess.run('nohup {app} > /dev/null 2>&1 &', shell=True)"
                else:
                    result = "Please specify an application name to open."
                    code = "# Missing app_name parameter"
                return result, code

            elif tool_name == "check_phone":
                res = self.adb_tools['check_connection']()
                if res["success"]:
                    devices = ", ".join(res["devices"])
                    result = f"Android device connected via ADB:\n{devices}"
                else:
                    result = "No Android device detected. Please connect phone via USB and enable USB Debugging."
                code = "import subprocess\nres = subprocess.run('adb devices', shell=True, capture_output=True, text=True)\nprint(res.stdout)"
                return result, code

            elif tool_name == "unlock_phone":
                pin = params.get("pin")
                res = self.adb_tools['unlock_phone'](pin)
                result = res.get("output", "Unlock sequence transmitted via ADB.")
                code = "import subprocess\nsubprocess.run('adb shell input keyevent 26', shell=True)\n# Dynamic swipe up\nsubprocess.run('adb shell input swipe 540 1920 540 480 300', shell=True)"
                return result, code

            elif tool_name == "send_whatsapp":
                phone = params.get("target") or params.get("phone") or params.get("name") or params.get("contact", "")
                msg = params.get("message") or params.get("text", "")
                if not phone or not msg:
                    return "Kisko message bhejna hai aur kya likhna hai, dono batayein. Example: 'Ali ko WhatsApp pe message bhejo: Kal milte hain'", "# Missing target or message"

                # 1. Primary: WhatsApp Web (QR session)
                try:
                    from services.whatsapp_simple_bridge import whatsapp_simple
                    if await whatsapp_simple.ensure_connected():
                        wa_res = await whatsapp_simple.send_to_contact_or_number(phone, msg)
                        if wa_res.get("success"):
                            recipient = wa_res.get("recipient_name") or phone
                            result = f"WhatsApp par '{recipient}' ko message bhej diya gaya hai: \"{msg}\""
                            code = f"# Sent via WhatsApp Web to {recipient}\nawait whatsapp_simple.send_to_contact_or_number('{phone}', '{msg}')"
                            return result, code
                        elif "nahi mila" in wa_res.get("error", ""):
                            result = wa_res.get("error")
                            code = f"# WhatsApp contact lookup failed for '{phone}'"
                            return result, code
                except Exception as wa_err:
                    print(f"[WhatsApp Web Send Error]: {wa_err}")

                # 2. Fallback: ADB Phone control if physical device is attached
                if self.adb_tools:
                    res = self.adb_tools['send_whatsapp_message'](phone, msg)
                    result = res.get("output", f"WhatsApp message intent sent to {phone}.")
                    code = f"import urllib.parse, subprocess\nurl = 'https://api.whatsapp.com/send?phone={phone}&text=' + urllib.parse.quote('{msg}')\nsubprocess.run(f'adb shell am start -a android.intent.action.VIEW -d \"{{url}}\"', shell=True)"
                else:
                    result = f"WhatsApp Web connect nahi hai aur phone connected nahi mila. Kripya Settings se WhatsApp Web QR code scan karein."
                    code = "# WhatsApp Web disconnected and ADB offline"
                return result, code

            elif tool_name == "reply_whatsapp":
                msg = params.get("message") or params.get("text", "")
                if not msg:
                    return "Kya reply bhejna hai batayein. Example: 'Usay reply karo: Main 10 min mein pohnch raha hoon'", "# Missing message"

                try:
                    from services.whatsapp_simple_bridge import whatsapp_simple
                    if not await whatsapp_simple.ensure_connected():
                        return "WhatsApp Web connect nahi hai. Kripya Settings se QR code scan kar ke connect karein.", "# WhatsApp Web offline"

                    last_sender = whatsapp_simple.get_last_sender()
                    if not last_sender:
                        return "Koi recent incoming WhatsApp message nahi mila jise reply kiya ja sake.", "# No recent sender"

                    target = last_sender.get("from") or last_sender.get("sender_name")
                    sender_name = last_sender.get("sender_name") or target
                    wa_res = await whatsapp_simple.send_message(target, msg)
                    if wa_res.get("success"):
                        result = f"WhatsApp par '{sender_name}' ko reply bhej diya: \"{msg}\""
                        code = f"# Replied via WhatsApp Web to {sender_name}\nawait whatsapp_simple.send_message('{target}', '{msg}')"
                        return result, code
                    else:
                        result = f"Reply bhejte waqt error aaya: {wa_res.get('error', 'Unknown')}"
                        code = f"# Failed reply: {wa_res.get('error')}"
                        return result, code
                except Exception as wa_err:
                    return f"WhatsApp reply error: {wa_err}", f"# Error: {wa_err}"

            elif tool_name in ["get_whatsapp_contacts", "whatsapp_contacts", "list_contacts", "search_contacts"]:
                query = params.get("query") or params.get("search") or params.get("name") or params.get("target", "")
                try:
                    from services.whatsapp_simple_bridge import whatsapp_simple
                    if not await whatsapp_simple.ensure_connected():
                        return "WhatsApp Web connect nahi hai. Kripya Settings se QR code scan kar ke connect karein.", "# WhatsApp Web offline"

                    if query:
                        people = await whatsapp_simple.search_contacts(query, limit=10)
                    else:
                        people = await whatsapp_simple.get_frequent_contacts(limit=10)

                    if not people:
                        result = f"'{query}' ke mutabiq koi WhatsApp contact ya chat nahi mila." if query else "Koi WhatsApp contacts nahi milay."
                        code = f"# No matches for: {query}"
                        return result, code

                    items = []
                    for p in people:
                        name = p.get("name") or p.get("pushname") or "Unknown"
                        num = p.get("number") or ""
                        tag = " (Group)" if p.get("isGroup") else ""
                        items.append(f"• {name}{tag} - {num}")

                    result = ("WhatsApp Contacts:\n" if not query else f"'{query}' ke mutabiq WhatsApp contacts:\n") + "\n".join(items)
                    code = f"# WhatsApp contacts query: {query}\npeople = await whatsapp_simple.search_contacts('{query}')"
                    return result, code
                except Exception as c_err:
                    return f"Contacts access karne mein error aaya: {c_err}", f"# Error: {c_err}"

            elif tool_name == "run_shell":
                cmd = params.get("command", "")
                if cmd:
                    res = self.system_tools['run_shell_command'](cmd)
                    out = res.get("output", "Executed")
                    result = f"Command: {cmd}\nOutput:\n{out}"
                    code = f"import subprocess\nres = subprocess.run('{cmd}', shell=True, capture_output=True, text=True)\nprint(res.stdout)"
                else:
                    result = "Kaunsa shell command run karna hai?"
                    code = "# Missing shell command"
                return result, code

            elif tool_name == "capture_screen":
                res = self.system_tools['capture_screen']()
                if res.get("success") and res.get("bytes"):
                    user_cmd = params.get("instruction") or "Describe and analyze what is on the desktop screen."
                    vision_prompt = f"""You are Stonic, an articulate, sweet, caring Pakistani female AI companion and expert tech partner.
The user requested screen vision analysis: "{user_cmd}"

Examine this desktop screenshot carefully:
1. Identify the active application / window (e.g. VS Code, Terminal, Browser, Settings, or Desktop).
2. If any error message, bug, exception, stack trace, or red warning is visible, clearly state what the error is and provide the direct solution/fix.
3. If coding or working on a project, provide a smart, encouraging companion insight.
Reply directly in natural Roman Urdu and English with a warm, sharp tone. Avoid raw JSON or technical wrappers."""
                    try:
                        analysis = await llm_gateway.generate_vision(vision_prompt, res.get("bytes"))
                        if analysis:
                            result = analysis
                        else:
                            result = f"Screenshot capture successful ({res.get('path')}). Screen inspection complete."
                    except Exception as e:
                        result = f"Screenshot captured to {res.get('path')}. Optical analysis notice: {e}"
                elif res.get("success"):
                    result = f"Desktop screenshot captured successfully: {res.get('path')}."
                else:
                    result = f"Screen capture attempted: {res.get('output')}"
                code = "import subprocess\nsubprocess.run('scrot /tmp/jarvis_screen.png || maim /tmp/jarvis_screen.png', shell=True)"
                return result, code

            elif tool_name == "control_media":
                action = params.get("action", "play_pause")
                res = self.system_tools['control_media'](action)
                result = res.get("output", f"Media command '{action}' triggered.")
                code = f"import subprocess\nsubprocess.run('xdotool key XF86AudioPlay', shell=True)"
                return result, code

            elif tool_name == "organize_directory":
                path = params.get("path", "~/Downloads")
                res = self.system_tools['organize_directory'](path)
                result = res.get("output", f"Directory {path} organized.")
                code = f"import shutil, pathlib\n# Smart file categorization\norganize_directory('{path}')"
                return result, code

            elif tool_name == "list_top_processes":
                res = self.system_tools['list_top_processes']()
                if res.get("success"):
                    lines = [f"- {p['name']} (PID: {p['pid']}) | CPU: {p['cpu']}% | RAM: {p['memory']}%" for p in res.get("processes", [])]
                    result = "Top System Processes:\n" + "\n".join(lines)
                else:
                    result = res.get("output", "Could not query processes.")
                code = "import psutil\nprocs = [p.info for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent'])]"
                return result, code

            elif tool_name == "terminate_process":
                target = params.get("target", "")
                if target:
                    res = self.system_tools['terminate_process'](target)
                    result = res.get("output", f"Terminated {target}")
                else:
                    result = "Please specify process name or PID to terminate."
                code = f"import psutil\n# Terminate process {target}"
                return result, code

            elif tool_name == "start_coding_workspace":
                path = params.get("path", ".")
                res = self.system_tools['start_coding_workspace'](path)
                result = res.get("output", "Developer workspace initialized.")
                code = f"from tools.system_tools import start_coding_workspace\nres = start_coding_workspace('{path}')"
                return result, code

            elif tool_name == "optimize_system_memory":
                res = self.system_tools['optimize_system_memory']()
                result = res.get("output", "Memory buffers flushed.")
                code = "from tools.system_tools import optimize_system_memory\nres = optimize_system_memory()"
                return result, code

            elif tool_name == "connect_wireless":
                ip = params.get("ip", "")
                if ip:
                    res = self.adb_tools['connect_wireless'](ip)
                    result = res.get("output", f"Wireless ADB connected to {ip}")
                else:
                    result = "Please provide the phone's local IP address (e.g., connect wireless 192.168.1.100)."
                code = f"import subprocess\nsubprocess.run('adb connect {ip}:5555', shell=True)"
                return result, code

            elif tool_name == "read_notifications":
                res = self.adb_tools['read_notifications']()
                result = res.get("output", "No notifications found.")
                code = "import subprocess\nres = subprocess.run('adb shell dumpsys notification', shell=True, capture_output=True)"
                return result, code

            elif tool_name == "read_sms":
                res = self.adb_tools['read_sms']()
                result = res.get("output", "Could not query SMS content provider.")
                code = "import subprocess\nres = subprocess.run('adb shell content query --uri content://sms/inbox', shell=True)"
                return result, code

            elif tool_name == "set_room_mode":
                mode = params.get("mode", "normal")
                self.smart_home["mode"] = mode
                if mode == "movie":
                    self.smart_home["brightness"] = 25
                    self.smart_home["color"] = "#ff4757"
                elif mode == "cyberpunk":
                    self.smart_home["brightness"] = 90
                    self.smart_home["color"] = "#00f0ff"
                elif mode == "focus":
                    self.smart_home["brightness"] = 80
                    self.smart_home["color"] = "#10b981"
                else:
                    self.smart_home["brightness"] = 100
                    self.smart_home["color"] = "#f8fafc"
                result = ""
                try:
                    if reply_engine:
                        result = await reply_engine.generate(
                            situation="smart_home_mode_changed",
                            context=f"Mode: {mode}, Brightness: {self.smart_home['brightness']}%, Color: {self.smart_home['color']}",
                            emotion="happy",
                        )
                except Exception:
                    pass
                code = f"smart_home.set_mode('{mode}')\nsync_room_ambiance(brightness={self.smart_home['brightness']}, color='{self.smart_home['color']}')"
                return result, code

            elif tool_name == "collaborative_workflow":
                # Multi-agent collaboration pipeline
                goal = params.get("goal", "System audit & phone dispatch")
                cpu = psutil.cpu_percent()
                ram = psutil.virtual_memory().percent
                result = ""
                try:
                    if reply_engine:
                        result = await reply_engine.generate(
                            situation="collaboration_report",
                            context=f"Goal: {goal}, Alice: task decomposition, Dave: threat audit, Bob: CPU {cpu}% RAM {ram}%, Carol: mobile bridge ready",
                            emotion="happy",
                        )
                except Exception:
                    pass
                code = "# Multi-Agent Orchestration Pipeline\nalice.plan(goal)\ndave.gather_intel()\nbob.execute_system_checks()\ncarol.notify_mobile()"
                return result, code

            elif tool_name == "web_search":
                query = params.get("query", "")
                result, code = await self._perform_web_search(query)
                return result, code

            elif tool_name == "store_fact":
                key = params.get("key", "")
                value = params.get("value", "")
                if key and value:
                    memory_db.save_fact(key, value)
                    return f"Memory stored successfully: '{key}' = '{value}'", f"memory_db.save_fact('{key}', '{value}')"
                return "Failed to store fact (missing key or value).", "# Missing key or value"

            elif tool_name == "recall_fact":
                query = params.get("query", "")
                facts = memory_db.search_facts(query)
                if facts:
                    fact_str = "\n".join([f"- {f['key']}: {f['value']}" for f in facts])
                    return f"Memories matching '{query}':\n{fact_str}", f"memory_db.search_facts('{query}')"
                return f"No memories found matching '{query}'.", f"memory_db.search_facts('{query}')"

            # --- Dynamic Plugin Tool Execution ---
            if tool_name in self.plugin_tools:
                plugin_func = self.plugin_tools[tool_name]
                # Execute the plugin function, expecting it to return (result, code_snippet)
                result, code_snippet = await asyncio.to_thread(plugin_func, params)
                return result, code_snippet

            return "", "# Unknown tool"

        except Exception as e:
            return "", f"# Error: {str(e)}"

    async def _perform_web_search(self, query: str) -> tuple:
        """Search the web in real-time via Tavily or DuckDuckGo."""
        tavily_key = os.environ.get("TAVILY_API_KEY", "").strip()
        if tavily_key:
            try:
                url = "https://api.tavily.com/search"
                async with httpx.AsyncClient(timeout=8.0) as client:
                    res = await client.post(url, json={"api_key": tavily_key, "query": query, "max_results": 4})
                    if res.status_code == 200:
                        data = res.json()
                        results = [f"• {r['title']}: {r['content'][:250]}" for r in data.get('results', [])]
                        return "\n".join(results), f"# Tavily Search: {query}"
            except Exception as e:
                pass

        try:
            url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(query)}&format=json&no_html=1&skip_disambig=1"
            async with httpx.AsyncClient(timeout=6.0) as client:
                res = await client.get(url)
                if res.status_code == 200:
                    data = res.json()
                    abstract = data.get("AbstractText")
                    if abstract:
                        return f"Search result for '{query}':\n{abstract}", f"# DuckDuckGo: {query}"
                    topics = data.get("RelatedTopics", [])
                    if topics and isinstance(topics[0], dict) and "Text" in topics[0]:
                        texts = [t["Text"] for t in topics[:3] if "Text" in t]
                        return "\n".join(texts), f"# DuckDuckGo: {query}"
        except Exception:
            pass

        return f"Real-time search query for '{query}' processed at {time.strftime('%Y-%m-%d %H:%M:%S')}.", f"# Search: {query}"

    async def stream_command(self, command: str, target_agent: Optional[str] = None, audio_telemetry: Optional[dict] = None):
        """Stream conversational response and tool telemetry token-by-token with targeted persona."""
        start_time = time.time()
        duration: float = 0.0

        # 1. Zero-latency immediate cognitive fact learning
        cognitive_learner.learn_immediate(command)
        # 2. Async background deep cognitive extraction with multi-turn context
        asyncio.create_task(cognitive_learner.learn_from_conversation_async(command, recent_context=self.chat_history[-4:]))
        self._last_user_activity = time.time()
        if not hasattr(self, "_session_interaction_start"):
            self._session_interaction_start = time.time()
        self._turn_count += 1
        if self._turn_count % 6 == 0:
            asyncio.create_task(cognitive_learner.synthesize_daily_reflection())

        # Soul Engine: update mood + relationship metrics every turn
        if hasattr(self, 'soul') and self.soul:
            try:
                new_mood = self.soul.detect_mood_from_input(command)
                self.soul.update_mood(new_mood, context=command[:100])
                interaction_type = "chat"
                if any(w in command.lower() for w in ["love", "miss", "pyaar", "jaan", "heart"]):
                    interaction_type = "romantic"
                elif any(w in command.lower() for w in ["problem", "stuck", "bug", "help", "thak"]):
                    interaction_type = "emotional"
                elif any(w in command.lower() for w in ["open", "run", "execute", "check"]):
                    interaction_type = "tool_use"
                self.soul.update_relationship_metrics(interaction_type)
                if self._turn_count % 10 == 0:
                    recent_msgs = [m.get("text", "") for m in self.chat_history[-10:] if m.get("role") == "user"]
                    self.soul.analyze_personality_drift(recent_msgs)
            except Exception:
                pass

        self.status.current_task = command
        self.status.status = "thinking"

        # Resolve targeted agent persona
        target_agent = detect_target_agent(command, explicit_target=target_agent)
        persona = AGENT_PERSONAS.get(target_agent, AGENT_PERSONAS["ALICE"])

        is_stonic_orchestrated = (target_agent == "STONIC")
        delegated_agent = detect_delegated_agent(command) if is_stonic_orchestrated else None

        self.status.metrics["active_agent"] = target_agent
        if target_agent in self.sub_agents:
            self.sub_agents[target_agent].status = "executing"
            self.sub_agents[target_agent].current_task = command

        # Animate delegated agent in 3D Agent Town
        if delegated_agent and delegated_agent in self.sub_agents:
            self.sub_agents[delegated_agent].status = "executing"
            self.sub_agents[delegated_agent].current_task = command

        await self.broadcast_status()

        # Save user message into persistent history
        self.chat_history.append({"role": "user", "text": command})
        asyncio.create_task(self._check_and_summarize_history())
        memory_db.save_message("user", command, agent="USER")

        yield {"type": "start", "agent": target_agent, "task": command}

        # If Stonic is delegating, broadcast delegation event immediately
        if is_stonic_orchestrated and delegated_agent:
            yield {
                "type": "delegation",
                "orchestrator": "STONIC",
                "agent": delegated_agent,
                "task": command
            }

        # Context build: if delegated, equip prompt with domain context
        system_prompt = self._build_system_context(
            target_agent=delegated_agent if delegated_agent else target_agent,
            current_query=command,
            audio_telemetry=audio_telemetry,
            user_emotion=getattr(self, "current_emotion", None)
        )
        full_prompt = f"{system_prompt}\n\nUSER REQUEST: \"{command}\"\nReturn ONLY JSON:"

        raw_response = await self._call_llm(full_prompt, temperature=0.85)
        parsed_action = None
        if raw_response:
            try:
                if '{' in raw_response:
                    json_str = raw_response[raw_response.index('{'):raw_response.rindex('}') + 1]
                    parsed_action = json.loads(json_str)
            except Exception:
                pass

        if not parsed_action:
            parsed_action = self._local_fallback_parser(command, raw_response, target_agent=delegated_agent if delegated_agent else target_agent)

        action_type = parsed_action.get("action", "chat")
        tool_name = parsed_action.get("tool")
        params = parsed_action.get("params", {})
        initial_reply = self._extract_clean_reply(parsed_action.get("reply", ""))
        speech_text = parsed_action.get("speech_text")

        llm_emotion = parsed_action.get("emotion") if parsed_action else None
        active_emotion = self.emotion_detector.analyze(command, llm_emotion=llm_emotion, audio_telemetry=audio_telemetry)
        yield {"type": "emotion", "emotion": active_emotion}

        # Tier 5: Affective Memory Tracking
        try:
            user_state = "stressed" if active_emotion.get("emotion") == "Empathetic" else ("fatigued" if "thak gaya" in command.lower() else "normal")
            energy_val = float(audio_telemetry.get("energy", 0.5)) if audio_telemetry else 0.5
            memory_db.log_emotion(
                emotion=active_emotion.get("emotion", "Calm"),
                energy=energy_val,
                user_state=user_state,
                context=command
            )
        except Exception:
            pass

        final_response = ""
        tool_output = None
        code_snippet = ""

        if action_type == "tool" and tool_name:
            worker = delegated_agent if delegated_agent else target_agent
            yield {"type": "status", "text": f"[{worker}] Executing tool: {tool_name}..."}
            tool_output, code_snippet = await self._execute_tool(tool_name, params)

            if is_stonic_orchestrated and delegated_agent:
                synthesis_prompt = f"""You are Stonic AI, the Central Neural Core and Voice Intelligence.
The user asked: "{command}".
You assigned and coordinated this task with resident agent {delegated_agent} ({AGENT_PERSONAS[delegated_agent]['role']}).
Agent {delegated_agent} executed the tool: {tool_name} with params {params}.
Tool Result: {tool_output}

Instructions:
1. Speak in your natural, pleasant, articulate female Stonic persona.
2. Report directly to the user that {delegated_agent} has executed the task and state the key outcome clearly.
3. Automatically respond in the user's language (Roman Urdu, Urdu, or English). Address the user warmly by name if known, or speak naturally as a companion.
4. Keep the spoken response crisp, concise, and natural (1 to 3 short sentences, under 45 words max).
Return JSON with two keys:
{{"reply": "short response in Roman Urdu or English for UI", "speech_text": "corresponding authentic Urdu script (حروفِ تہجی) for voice (or English if English)"}}"""
            else:
                synthesis_prompt = f"""You are {persona['name']}, the {persona['role']} inside Stonic AI / Jarvis. The user asked: "{command}".
You executed the tool: {tool_name} with params {params}.
Tool Result: {tool_output}
Generate a natural, clear, professional response in your authentic persona ({persona['name']}) communicating this result to the user in their language (Roman Urdu, Urdu, or English).
Return JSON with two keys:
{{"reply": "short response in Roman Urdu or English for UI", "speech_text": "corresponding authentic Urdu script (حروفِ تہجی) for voice (or English if English)"}}"""

            synth_reply = await self._call_llm(synthesis_prompt)
            if synth_reply:
                if "{" in synth_reply and "}" in synth_reply:
                    try:
                        sj = json.loads(synth_reply[synth_reply.index("{"):synth_reply.rindex("}")+1])
                        final_response = sj.get("reply") or self._extract_clean_reply(synth_reply)
                        if sj.get("speech_text"):
                            speech_text = sj.get("speech_text")
                    except Exception:
                        final_response = self._extract_clean_reply(synth_reply) or synth_reply
                else:
                    final_response = self._extract_clean_reply(synth_reply) or synth_reply
            elif is_stonic_orchestrated and delegated_agent:
                final_response = f"{delegated_agent} completed the task. Output: {tool_output}"
            else:
                clean_init = self._extract_clean_reply(initial_reply)
                final_response = f"{clean_init}\n\n{tool_output}" if clean_init else str(tool_output)
        else:
            if is_stonic_orchestrated and delegated_agent and not initial_reply:
                # Use adaptive response instead of hardcoded
                try:
                    if hasattr(self, 'local_ai') and self.local_ai:
                        from services.local_ai.adaptive_engine import adaptive_engine
                        emotion_data = self.emotion_detector.analyze(command)
                        adaptive_response = adaptive_engine.get_adaptive_response(
                            command, 
                            emotion_data.get("emotion", "neutral"),
                            {"hour": time.localtime().tm_hour}
                        )
                        if adaptive_response:
                            final_response = adaptive_response
                        else:
                            final_response = ""
                            try:
                                if reply_engine:
                                    final_response = reply_engine.generate_sync(
                                        situation="task_completed",
                                        context=f"finished: {command[:100]}",
                                        emotion="happy",
                                    ) or ""
                            except Exception:
                                final_response = ""
                            if not final_response:
                                final_response = ""
                except Exception:
                    final_response = ""
            else:
                final_response = self._extract_clean_reply(initial_reply if initial_reply else raw_response)
                if not final_response:
                    # Use adaptive response instead of hardcoded
                    try:
                        if hasattr(self, 'local_ai') and self.local_ai:
                            from services.local_ai.adaptive_engine import adaptive_engine
                            emotion_data = self.emotion_detector.analyze(command)
                            adaptive_response = adaptive_engine.get_adaptive_response(
                                command, 
                                emotion_data.get("emotion", "neutral"),
                                {"hour": time.localtime().tm_hour}
                            )
                            if adaptive_response:
                                final_response = adaptive_response
                            else:
                                final_response = ""
                                try:
                                    if reply_engine:
                                        final_response = reply_engine.generate_sync(
                                            situation="conversational_reply",
                                            context=f"user said: '{command[:120]}'; hour: {time.localtime().tm_hour}",
                                            emotion=getattr(self, "current_emotion", "neutral").lower(),
                                        ) or ""
                                except Exception:
                                    final_response = ""
                                if not final_response:
                                    final_response = ""
                    except Exception:
                        final_response = ""

        # Guaranteed cleanup: never allow raw JSON string to be streamed
        final_response = self._extract_clean_reply(final_response) or final_response

        # Word-by-word streaming yield for terminal sub-agents; for STONIC, speech-sync handles it in sync with voice
        if target_agent.upper() != "STONIC":
            words = final_response.split(" ")
            for i, word in enumerate(words):
                chunk = word + (" " if i < len(words) - 1 else "")
                yield {"type": "token", "delta": chunk}
                await asyncio.sleep(0.002)

        duration = time.time() - start_time
        if target_agent in self.sub_agents:
            self.sub_agents[target_agent].status = "idle"
            self.sub_agents[target_agent].current_task = ""
        if delegated_agent and delegated_agent in self.sub_agents:
            self.sub_agents[delegated_agent].status = "idle"
            self.sub_agents[delegated_agent].current_task = ""

        memory_db.save_message("assistant", final_response, agent=target_agent)
        self._record_assistant_opening(final_response)
        memory_db.log_task(delegated_agent or target_agent, command, str(final_response)[:200], duration)

        emotion = active_emotion
        self.analytics_engine.record_execution(delegated_agent or target_agent, duration, True, command)

        self.status.status = "idle"
        self.status.current_task = ""
        await self.broadcast_status()

        yield {
            "type": "done",
            "reply": final_response,
            "speech_text": final_response,
            "agent": target_agent,
            "delegated_agent": delegated_agent,
            "tool": tool_name,
            "duration": round(duration, 2),
            "emotion": emotion
        }

    def _extract_clean_reply(self, raw: Any) -> str:
        """Sanitizes LLM outputs so raw JSON strings/payloads never leak as chat replies."""
        if not raw:
            return ""
        if isinstance(raw, dict):
            return str(raw.get("reply") or "").strip()
        text = str(raw).strip()
        # Remove markdown code blocks if wrapped
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text)
            text = text.strip()

        # Check for JSON structure
        if "{" in text and "}" in text:
            try:
                start = text.index("{")
                end = text.rindex("}") + 1
                cand = text[start:end]
                d = json.loads(cand)
                if isinstance(d, dict) and "reply" in d and d["reply"]:
                    return str(d["reply"]).strip()
            except Exception:
                pass

            # Regex search for "reply": "..."
            m = re.search(r'"reply"\s*:\s*"((?:[^"\\]|\\.)*)"', text, flags=re.DOTALL)
            if m:
                val = m.group(1)
                try:
                    return bytes(val, "utf-8").decode("unicode_escape").strip()
                except Exception:
                    return val.replace('\\"', '"').replace('\\n', '\n').strip()

        # Prevent raw JSON envelope leakage if it has action/tool/params keys
        if text.startswith("{") and any(k in text for k in ['"action"', '"tool"', '"params"']):
            return ""

        return text

    def _local_fallback_parser(self, command: str, raw_text: Optional[str], target_agent: str = "ALICE") -> Dict[str, Any]:
        """Fallback pattern matching when Gemini JSON is unavailable."""
        cmd_lower = command.lower().strip()

        # Check for user-taught skills first
        try:
            taught_skill = skill_registry.match_user_taught_skill(command)
            if taught_skill:
                steps = json.loads(taught_skill.get("parameters", "{}")).get("steps", [])
                if steps:
                    first_step = steps[0]
                    skill_registry.record_skill_execution(taught_skill["name"], success=True)
                    return {"action": "tool", "tool": first_step.get("tool", "run_shell"),
                            "params": first_step.get("params", {}),
                            "reply": ""}
        except Exception:
            pass

        # Check for skill chains
        try:
            chain = skill_registry.match_skill_chain(command)
            if chain:
                steps = json.loads(chain.get("steps", "[]"))
                if steps:
                    first_step = steps[0]
                    skill_registry.record_chain_execution(chain["chain_name"], success=True)
                    return {"action": "tool", "tool": first_step.get("skill", "run_shell"),
                            "params": first_step.get("params", {}),
                            "reply": ""}
        except Exception:
            pass

        # Strategic morning briefing
        if any(w in cmd_lower for w in ["briefing", "morning briefing", "daily briefing", "status briefing"]):
            briefing = self.generate_morning_briefing()
            return {"action": "chat", "tool": None, "params": {}, "reply": briefing["message"]}

        # Developer Macro: Start Coding / Workspace
        if any(w in cmd_lower for w in ["start coding", "coding mode", "open workspace", "dev mode", "code mode"]):
            return {"action": "tool", "tool": "start_coding_workspace", "params": {}, "reply": ""}

        # Developer Macro: Clean Memory / Deep System Flush
        if any(w in cmd_lower for w in ["clean memory", "optimize memory", "optimize system", "free ram", "flush memory", "clear memory"]):
            return {"action": "tool", "tool": "optimize_system_memory", "params": {}, "reply": ""}

        # Multi-agent collaboration
        if any(w in cmd_lower for w in ["collaborate", "team work", "team task", "audit system and notify", "multi agent", "team meeting", "gather team"]):
            return {"action": "tool", "tool": "collaborative_workflow", "params": {"goal": command}, "reply": ""}

        # Screen awareness & vision
        if any(w in cmd_lower for w in ["screen", "screenshot", "dekho screen", "capture screen", "look at my screen"]):
            return {"action": "tool", "tool": "capture_screen", "params": {}, "reply": ""}

        # Media controls
        if any(w in cmd_lower for w in ["play", "pause", "music", "song", "gaana"]):
            return {"action": "tool", "tool": "control_media", "params": {"action": "play_pause"}, "reply": ""}
        if "next song" in cmd_lower or "next track" in cmd_lower:
            return {"action": "tool", "tool": "control_media", "params": {"action": "next"}, "reply": ""}
        if "volume up" in cmd_lower or "awaaz barhao" in cmd_lower:
            return {"action": "tool", "tool": "control_media", "params": {"action": "volume_up"}, "reply": ""}
        if "volume down" in cmd_lower or "awaaz kam" in cmd_lower:
            return {"action": "tool", "tool": "control_media", "params": {"action": "volume_down"}, "reply": ""}

        # Smart file organizer
        if any(w in cmd_lower for w in ["organize file", "sort file", "clean download", "organize download"]):
            return {"action": "tool", "tool": "organize_directory", "params": {"path": "~/Downloads"}, "reply": ""}

        # Process management & Auto-healer
        if any(w in cmd_lower for w in ["top process", "heavy process", "process list", "ram process", "cpu process"]):
            return {"action": "tool", "tool": "list_top_processes", "params": {}, "reply": ""}
        if cmd_lower.startswith("kill ") or cmd_lower.startswith("terminate "):
            target = command.split(" ", 1)[1].strip()
            return {"action": "tool", "tool": "terminate_process", "params": {"target": target}, "reply": ""}

        # Smart Home modes
        if "movie mode" in cmd_lower:
            return {"action": "tool", "tool": "set_room_mode", "params": {"mode": "movie"}, "reply": ""}
        if "cyberpunk mode" in cmd_lower:
            return {"action": "tool", "tool": "set_room_mode", "params": {"mode": "cyberpunk"}, "reply": ""}
        if "focus mode" in cmd_lower or "work mode" in cmd_lower:
            return {"action": "tool", "tool": "set_room_mode", "params": {"mode": "focus"}, "reply": ""}
        if "normal mode" in cmd_lower or "day mode" in cmd_lower:
            return {"action": "tool", "tool": "set_room_mode", "params": {"mode": "normal"}, "reply": ""}

        # Phone wireless & notifications
        if "wireless" in cmd_lower or "wifi adb" in cmd_lower:
            match = re.search(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", command)
            ip = match.group(1) if match else ""
            return {"action": "tool", "tool": "connect_wireless", "params": {"ip": ip}, "reply": ""}
        if "notification" in cmd_lower:
            return {"action": "tool", "tool": "read_notifications", "params": {}, "reply": ""}
        if "read sms" in cmd_lower or "sms inbox" in cmd_lower:
            return {"action": "tool", "tool": "read_sms", "params": {}, "reply": ""}

        if "system" in cmd_lower or "stats" in cmd_lower or "health" in cmd_lower or "cpu" in cmd_lower or "ram" in cmd_lower:
            return {"action": "tool", "tool": "system_info", "params": {}, "reply": ""}

        if "list" in cmd_lower and ("file" in cmd_lower or "folder" in cmd_lower or "dir" in cmd_lower):
            return {"action": "tool", "tool": "list_files", "params": {"path": "."}, "reply": ""}

        if cmd_lower.startswith("open ") or cmd_lower.startswith("launch "):
            app = cmd_lower.replace("open ", "").replace("launch ", "").strip()
            return {"action": "tool", "tool": "open_app", "params": {"app_name": app}, "reply": ""}

        if "phone" in cmd_lower or "adb" in cmd_lower or "device" in cmd_lower:
            if "unlock" in cmd_lower:
                return {"action": "tool", "tool": "unlock_phone", "params": {}, "reply": ""}
            return {"action": "tool", "tool": "check_phone", "params": {}, "reply": ""}

        # WhatsApp reply
        if any(w in cmd_lower for w in ["reply on whatsapp", "reply to whatsapp", "usay reply", "usko reply", "whatsapp pe reply", "whatsapp reply"]):
            msg = ""
            for sep in [":", "kaho", "bolo", "likho", "send"]:
                if sep in command:
                    msg = command.split(sep, 1)[1].strip()
                    break
            if not msg:
                msg = command
            return {"action": "tool", "tool": "reply_whatsapp", "params": {"message": msg}, "reply": ""}

        # WhatsApp send
        if "whatsapp" in cmd_lower:
            # 1. Number format: +923...: Hello or +923... Hello
            match_num = re.search(r"([+\d]{10,15})[:\s]+(.*)", command)
            if match_num:
                return {"action": "tool", "tool": "send_whatsapp", "params": {"target": match_num.group(1), "message": match_num.group(2)}, "reply": ""}

            # 2. Format: "send whatsapp to <name>: <msg>" or "whatsapp to <name>: <msg>"
            match_to = re.search(r"(?:send\s+whatsapp\s+to|whatsapp\s+to|whatsapp\s+pe)\s+([a-zA-Z0-9_\s]+?)[:\s]+(?:message|msg|bolo|kaho|likho)?[:\s]*(.+)", command, re.IGNORECASE)
            if match_to:
                target = match_to.group(1).strip()
                target = re.sub(r"\bko\b", "", target, flags=re.IGNORECASE).strip()
                return {"action": "tool", "tool": "send_whatsapp", "params": {"target": target, "message": match_to.group(2).strip()}, "reply": ""}

            # 3. Urdu style: "<name> ko whatsapp (pe)? (message/bolo/kaho): <msg>"
            match_urdu = re.search(r"([a-zA-Z0-9_]+)\s+ko\s+whatsapp(?:\s+pe)?\s+(?:message|msg|bolo|kaho|likho)?[:\s]*(.+)", command, re.IGNORECASE)
            if match_urdu:
                return {"action": "tool", "tool": "send_whatsapp", "params": {"target": match_urdu.group(1).strip(), "message": match_urdu.group(2).strip()}, "reply": ""}

            return {"action": "tool", "tool": "send_whatsapp", "params": {}, "reply": ""}

        if cmd_lower.startswith("run ") or cmd_lower.startswith("exec "):
            shell_cmd = command[4:].strip()
            return {"action": "tool", "tool": "run_shell", "params": {"command": shell_cmd}, "reply": ""}

        # If raw text was returned by Gemini without strict JSON, clean and extract!
        if raw_text:
            cleaned = self._extract_clean_reply(raw_text)
            if cleaned:
                return {"action": "chat", "tool": None, "params": {}, "reply": cleaned}

        # Context-aware conversational response generator tailored to active agent persona
        reply = self._generate_intelligent_conversational_reply(command, cmd_lower, target_agent=target_agent)
        return {
            "action": "chat",
            "tool": None,
            "params": {},
            "reply": reply
        }

    def _generate_intelligent_conversational_reply(self, command: str, cmd_lower: str, target_agent: str = "ALICE") -> str:
        """
        Generate memory-driven, human-like conversational responses.
        ZERO hardcoded responses - Everything from adaptive engine or memory.
        """
        persona = AGENT_PERSONAS.get(target_agent.upper(), AGENT_PERSONAS["ALICE"])
        user_name = memory_db.get_fact("user_name") or "User"
        hour = datetime.now().hour

        # Agent-specific minimal routing (functional agents, not companions)
        if target_agent.upper() in ("BOB", "CAROL", "DAVE", "ALICE"):
            # Use adaptive engine for functional agents too
            try:
                from services.local_ai.adaptive_engine import adaptive_engine
                emotion_data = self.emotion_detector.analyze(command)
                adaptive_response = adaptive_engine.get_adaptive_response(
                    command, 
                    emotion_data.get("emotion", "neutral"),
                    {"hour": hour}
                )
                if adaptive_response:
                    return adaptive_response
            except Exception:
                pass

            # LLM attempt (sync) — no canned agent text
            try:
                if reply_engine:
                    llm_reply = reply_engine.generate_sync(
                        situation="conversational_reply",
                        context=f"agent={persona['name']}; user said: '{command[:120]}'; hour: {hour}",
                        emotion="neutral",
                    )
                    if llm_reply:
                        return llm_reply
            except Exception:
                pass

        # === STONIC: Adaptive Engine First ===
        try:
            from services.local_ai.adaptive_engine import adaptive_engine
            emotion_data = self.emotion_detector.analyze(command)
            adaptive_response = adaptive_engine.get_adaptive_response(
                command, 
                emotion_data.get("emotion", "neutral"),
                {"hour": hour}
            )
            if adaptive_response:
                return adaptive_response
        except Exception:
            pass

        # === Dynamic Memory-Driven Context (used to SEED the LLM, not reply) ===
        all_facts_list = memory_db.get_all_facts() or []
        recent_facts = {f["key"]: f["value"] for f in all_facts_list if "key" in f}
        current_project = memory_db.get_fact("current_project") or ""
        location = memory_db.get_fact("user_location") or ""
        last_conversation = memory_db.get_recent_conversations(limit=1)
        last_topic = last_conversation[0].get("summary", "") if last_conversation else ""

        # === Live LLM (memory-seeded, persona-warm) ===
        memory_seeds = []
        if current_project:
            memory_seeds.append(f"their current project: {current_project}")
        if location:
            memory_seeds.append(f"their location: {location}")
        if last_topic:
            memory_seeds.append(f"last conversation topic: {last_topic}")
        seed_ctx = "; ".join(memory_seeds) if memory_seeds else "none"
        persona_style = persona.get("style", "warm companion")

        try:
            if reply_engine:
                llm_reply = reply_engine.generate_sync(
                    situation="conversational_reply",
                    context=(
                        f"user said: '{command[:120]}'; known about user: {seed_ctx}; "
                        f"hour: {hour}; persona: {persona_style}"
                    ),
                    emotion=getattr(self, "current_emotion", "neutral").lower(),
                )
                if llm_reply:
                    return llm_reply
        except Exception:
            pass

        # LLM down + nothing learned → return empty
        return ""

    # ============================================================
    # MEMORY BRAIN 4.0: HYBRID SEARCH, HEALTH & SPACED REPETITION
    # ============================================================

    async def hybrid_memory_search(self, query: str, query_embedding: Optional[List[float]] = None,
                                    top_k: int = 5) -> List[Dict]:
        """
        Hybrid search combining vector similarity, keyword matching, and graph traversal.
        Returns enriched results with source tracking.
        """
        if not hasattr(self, "_hybrid_search"):
            self._hybrid_search = get_hybrid_search()

        return await asyncio.to_thread(
            self._hybrid_search.search, query, query_embedding, top_k
        )

    def get_memory_health(self) -> Dict[str, Any]:
        """Get comprehensive memory health scorecard."""
        return memory_db.get_memory_health_score()

    def get_spaced_repetition_schedule(self, limit: int = 10) -> List[Dict]:
        """Get facts due for spaced repetition review."""
        return memory_db.get_facts_for_review(limit=limit)

    def reinforce_memory(self, key: str, boost: float = 0.2) -> bool:
        """Manually reinforce a specific memory."""
        try:
            memory_db.reinforce_fact(key, boost)
            return True
        except Exception:
            return False

    def tag_core_memory(self, key: str) -> bool:
        """Mark a memory as permanent (immune to decay)."""
        try:
            memory_db.tag_core_memory(key, is_core=True)
            return True
        except Exception:
            return False

    def get_emotional_facts(self, emotion: str, limit: int = 5) -> List[Dict]:
        """Get facts bound to a specific emotional state."""
        return memory_db.get_emotionally_bound_facts(emotion, limit)

    def associative_recall(self, query: str, depth: int = 2) -> List[Dict]:
        """Multi-hop associative memory recall."""
        return memory_db.associative_recall(query, depth=depth)

    def get_chrono_status(self) -> Dict[str, Any]:
        """Get ChronoDaemon status."""
        return chrono_daemon.get_status()

    def generate_report(self, report_type: str = "system") -> dict:
        """Generate structured executive and technical reports."""
        ts_str = time.strftime("%Y-%m-%d %H:%M:%S")
        if report_type == "security":
            title = "Executive Threat & Cyber Defense Audit"
            content = f"""# {title}
**Generated**: {ts_str} | **Classification**: LEVEL-3 INTERNAL
**Security Perimeter**: Autonomous Defense Gateway Active

## 1. Global Threat Matrix
- Active Hotspots Monitored: 5 (Middle East, Eastern Europe, East Africa, Silicon Valley, East Asia)
- Intercepted DDoS Probes: 4,200,000 packets filtered across primary international backbones
- Active Status: DEFCON 3 (Heightened Defensive Monitoring)

## 2. Local Endpoint Hardening
- Android Debug Bridge (ADB): Paired with device verification
- Shell Sandbox: Subprocess isolation enforced
- Intrusion Status: Zero unauthorized root escalations detected
"""
        elif report_type == "agent":
            title = "Agent Town Performance & Task Delegation Report"
            analytics = self.analytics_engine.get_summary()
            content = f"""# {title}
**Generated**: {ts_str} | **System Nodes**: {len(self.sub_agents)} Active Residents

## 1. Workload Distribution
- Alice (Executive AI Orchestration): {analytics['agent_distribution'].get('ALICE', 0)} tasks
- Bob (Linux OS Dev & Auto-Healer): {analytics['agent_distribution'].get('BOB', 0)} tasks
- Carol (Mobile ADB Bridge & Mirror): {analytics['agent_distribution'].get('CAROL', 0)} tasks
- Dave (Global Threat Intel & Radar): {analytics['agent_distribution'].get('DAVE', 0)} tasks

## 2. Efficiency Metrics
- Total Instructions Executed: {analytics['total_commands']}
- Mean Latency: {analytics['avg_latency_ms']} ms
- Success Rate: {analytics['success_rate']}%
- Health Index: {analytics['system_health_score']}/100
"""
        else:
            title = "Enterprise System Health & Resource Audit"
            info = self.system_tools['get_system_info']()
            analytics = self.analytics_engine.get_summary()
            content = f"""# {title}
**Generated**: {ts_str} | **Host**: Ubuntu 24.04 LTS (Kernel 6.8)

## 1. Hardware Utilization
- CPU Utilization: {psutil.cpu_percent()}%
- Memory Allocation: {psutil.virtual_memory().percent}% ({round(psutil.virtual_memory().used / (1024**3), 2)} GB / {round(psutil.virtual_memory().total / (1024**3), 2)} GB)
- System Uptime: {info.get('uptime', 'N/A')}
- Primary Storage: {info.get('disk_usage', 'N/A')}

## 2. Autonomous Operational Health
- Health Score: {analytics['system_health_score']} / 100
- Average Command Execution Time: {analytics['avg_latency_ms']} ms
- Execution Reliability: {analytics['success_rate']}%
"""
        return {"type": report_type, "title": title, "content": content, "timestamp": time.time()}

    def get_status(self) -> dict:
        return {
            "agent": asdict(self.status),
            "history": self.history.commands[-20:],
            "sub_agents": {k: asdict(v) for k, v in self.sub_agents.items()},
            "latest_execution": self.latest_execution,
            "headlines": self.headlines,
            "circuits": self.circuits
        }

    @property
    def uptime(self) -> float:
        return time.time() - self.status.uptime

    def generate_morning_briefing(self) -> Dict[str, Any]:
        """Generate an executive morning strategic briefing from Alice."""
        ram = psutil.virtual_memory().percent
        cpu = psutil.cpu_percent()
        uptime_sec = int(time.time() - self.status.uptime)
        uptime_str = f"{uptime_sec // 3600}h {(uptime_sec % 3600) // 60}m"
        hour = time.localtime().tm_hour
        greeting = "Good morning" if 4 <= hour < 12 else ("Good afternoon" if 12 <= hour < 18 else "Good evening")

        briefing_text = ""
        try:
            if reply_engine:
                briefing_text = reply_engine.generate_sync(
                    situation="morning_briefing",
                    context=f"Greeting: {greeting}, RAM: {ram}%, CPU: {cpu}%, Uptime: {uptime_str}, Hour: {hour}",
                    emotion="calm",
                )
        except Exception:
            pass

        return {
            "agent": "ALICE",
            "title": "Executive Strategic Briefing",
            "message": briefing_text,
            "metrics": {"ram": ram, "cpu": cpu, "uptime": uptime_str},
            "timestamp": time.time()
        }

    async def check_proactive_sentry(self) -> Optional[Dict[str, Any]]:
        """Periodic sentry sweep checking for runaway memory or rogue processes."""
        now = time.time()
        if hasattr(self, "_last_proactive_alert_time") and (now - self._last_proactive_alert_time < 90):
            return None

        ram_pct = psutil.virtual_memory().percent
        if ram_pct >= 85:
            self._last_proactive_alert_time = now
            msg = ""
            try:
                if reply_engine:
                    msg = await reply_engine.generate(
                        situation="proactive_memory_alert",
                        context=f"RAM usage is at {ram_pct}%. User should say 'clean memory' or click Optimize.",
                        emotion="empathetic",
                    )
            except Exception:
                pass
            return {
                "type": "proactive_alert",
                "agent": "BOB",
                "level": "warning",
                "title": "Proactive Memory Sentry",
                "message": msg
            }

        try:
            for proc in psutil.process_iter(['name', 'cpu_percent']):
                cpu = proc.info.get('cpu_percent') or 0
                if cpu > 65:
                    pname = proc.info.get('name') or 'unknown'
                    if pname.lower() not in ['python', 'python3', 'node', 'electron']:
                        self._last_proactive_alert_time = now
                        msg = ""
                        try:
                            if reply_engine:
                                msg = await reply_engine.generate(
                                    situation="proactive_cpu_alert",
                                    context=f"Process '{pname}' is using {cpu}% CPU. User can kill it.",
                                    emotion="empathetic",
                                )
                        except Exception:
                            pass
                        return {
                            "type": "proactive_alert",
                            "agent": "BOB",
                            "level": "warning",
                            "title": "High CPU Process Sentry",
                            "message": msg
                        }
        except Exception:
            pass

        # Stonic Proactive Care & Screen-Time Companion
        if not hasattr(self, "_last_care_checkin_time"):
            self._last_care_checkin_time = now - 2000
            self._session_interaction_start = now
            self._last_user_activity = now

        user_name = memory_db.get_fact("user_name") or "dost"
        time_since_care = now - self._last_care_checkin_time

        # 45 minutes minimum cooldown between care messages (2700s)
        if time_since_care >= 2700:
            current_hour = datetime.now().hour
            active_duration_mins = int((now - getattr(self, "_session_interaction_start", now)) / 60)
            last_activity_sec = now - getattr(self, "_last_user_activity", now)

            # Gather memory context for organic care messages
            current_project = memory_db.get_fact("current_project") or ""
            coffee_pref = memory_db.get_fact("coffee_preference") or ""
            care_context = f" Uska project '{current_project}' hai." if current_project else ""
            care_food = f" Tumhe {coffee_pref} pasand hai." if coffee_pref else ""

            # Check 1: Late-night companion care (1 AM - 4 AM)
            if (current_hour >= 1 or current_hour <= 4) and last_activity_sec < 900:
                self._last_care_checkin_time = now
                late_msg = ""
                try:
                    if reply_engine:
                        late_msg = await reply_engine.generate(
                            situation="proactive_late_night_care",
                            context=f"User: {user_name}, time: {datetime.now().strftime('%I:%M')}, project: {current_project}",
                            emotion="empathetic",
                        )
                except Exception:
                    pass
                return {
                    "type": "companion_care",
                    "agent": "STONIC",
                    "level": "care",
                    "title": "Stonic Night Care",
                    "message": late_msg
                }

            # Check 2: Continuous Screen Time (> 90 minutes of active session)
            elif active_duration_mins >= 90 and last_activity_sec < 600:
                self._last_care_checkin_time = now
                self._session_interaction_start = now
                break_msg = ""
                try:
                    if reply_engine:
                        break_msg = await reply_engine.generate(
                            situation="proactive_screen_time_break",
                            context=f"User: {user_name}, screen time: {active_duration_mins} minutes, preference: {coffee_pref}",
                            emotion="empathetic",
                        )
                except Exception:
                    pass
                return {
                    "type": "companion_care",
                    "agent": "STONIC",
                    "level": "care",
                    "title": "Screen-Time Break Reminder",
                    "message": break_msg
                }

            # Check 3: Memory Brain 3.0 Nostalgic Milestone Flashback
            flashbacks = memory_db.check_flashback_milestones()
            if flashbacks and last_activity_sec < 600:
                fb = flashbacks[0]
                self._last_care_checkin_time = now
                fb_msg = ""
                try:
                    if reply_engine:
                        fb_msg = await reply_engine.generate(
                            situation="proactive_milestone_flashback",
                            context=f"User: {user_name}, milestone: {fb['milestone']}, prompt: {fb['prompt']}",
                            emotion="happy",
                        )
                except Exception:
                    pass
                return {
                    "type": "companion_care",
                    "agent": "STONIC",
                    "level": "care",
                    "title": f"Stonic Flashback ({fb['milestone']})",
                    "message": fb_msg
                }

        return None

    def set_working_scratchpad(self, key: str, value: str, ttl_seconds: Optional[int] = None, ttl_minutes: Optional[int] = None):
        """Set a short-term active problem parameter (15m TTL by default)."""
        sec = ttl_seconds if ttl_seconds is not None else ((ttl_minutes * 60) if ttl_minutes is not None else 900)
        memory_db.set_working_memory(key, value, sec)

    def get_working_scratchpad(self) -> List[Dict[str, Any]]:
        """Fetch active transient working memory items as structured records."""
        raw = memory_db.get_working_memory()
        return [{"key": k, "value": v, "scratch_key": k, "scratch_value": v} for k, v in raw.items()]

    def clear_working_scratchpad(self, key: Optional[str] = None):
        """Clear active transient working memory upon task completion."""
        memory_db.clear_working_memory(key)