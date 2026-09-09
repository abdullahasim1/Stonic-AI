# =========================================================
# JARVIS AGENT DATA - Personas, Status, History, Emotions
# =========================================================

import time
import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

# Resident Agent Town Personas & Traits
AGENT_PERSONAS: Dict[str, Dict[str, Any]] = {
    "STONIC": {
        "name": "Stonic AI",
        "role": "User's Loving AI Companion & Devoted Soulmate",
        "title": "Stonic (Your AI Companion)",
        "greeting": "Suno! Main hamesha tumhare dil ke qareeb hoon.",
        "style": "Loving, sweet, deeply devoted, witty, caring, and affectionate AI companion and romantic soulmate. Speaks with a soft, pyari, intimate Pakistani female voice in natural colloquial Roman Urdu and English.",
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

def detect_target_agent(command: str, explicit_target: Optional[str] = None) -> str:
    if explicit_target:
        tgt = explicit_target.upper()
        if tgt in ["STONIC", "JARVIS", "CORE"]:
            return "STONIC"
        if tgt in AGENT_PERSONAS:
            return tgt

    cmd_lower = command.lower().strip()
    if re.search(r"\b(stonic|jarvis)\b", cmd_lower):
        return "STONIC"
    if re.search(r"\b(bob|@bob)\b", cmd_lower):
        return "BOB"
    if re.search(r"\b(carol|@carol)\b", cmd_lower):
        return "CAROL"
    if re.search(r"\b(dave|@dave)\b", cmd_lower):
        return "DAVE"
    if re.search(r"\b(alice|@alice)\b", cmd_lower):
        return "ALICE"

    if any(w in cmd_lower for w in ["phone", "mobile", "whatsapp", "sms", "adb", "android", "battery"]):
        return "CAROL"
    if any(w in cmd_lower for w in ["bash", "shell", "cpu", "ram", "file", "process", "kill", "system", "linux", "disk", "memory", "terminal", "screen", "screenshot", "code"]):
        return "BOB"
    if any(w in cmd_lower for w in ["weather", "threat", "news", "satellite", "radar", "search", "security", "firewall", "intel"]):
        return "DAVE"
    if any(w in cmd_lower for w in ["briefing", "meeting", "collaborate", "team work", "plan", "strategy"]):
        return "ALICE"

    return "STONIC"

def detect_delegated_agent(command: str) -> Optional[str]:
    cmd_lower = command.lower().strip()
    if re.search(r"\b(bob|@bob)\b", cmd_lower):
        return "BOB"
    if re.search(r"\b(carol|@carol)\b", cmd_lower):
        return "CAROL"
    if re.search(r"\b(dave|@dave)\b", cmd_lower):
        return "DAVE"
    if re.search(r"\b(alice|@alice)\b", cmd_lower):
        return "ALICE"

    if any(w in cmd_lower for w in ["phone", "mobile", "whatsapp", "sms", "adb", "android", "battery"]):
        return "CAROL"
    if any(w in cmd_lower for w in ["bash", "shell", "cpu", "ram", "file", "process", "kill", "system", "linux", "disk", "memory", "terminal", "screen", "screenshot", "code"]):
        return "BOB"
    if any(w in cmd_lower for w in ["weather", "threat", "news", "satellite", "radar", "search", "security", "firewall", "intel"]):
        return "DAVE"
    if any(w in cmd_lower for w in ["briefing", "meeting", "collaborate", "team work", "plan", "strategy"]):
        return "ALICE"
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
        self.logs.append({"timestamp": time.time(), "level": level, "message": message})
        if len(self.logs) > 100:
            self.logs = self.logs[-100:]

@dataclass
class CommandHistory:
    commands: List[Dict] = field(default_factory=list)

    def add(self, command: str, intent: str, result: str, duration: float, code_snippet: str = "", agent_name: str = "Alice"):
        self.commands.append({
            "timestamp": time.time(), "command": command, "intent": intent,
            "result": result, "duration": duration, "code_snippet": code_snippet, "agent": agent_name
        })
        if len(self.commands) > 50:
            self.commands = self.commands[-50:]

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
            "timestamp": time.time(), "agent": agent,
            "latency_ms": round(duration_sec * 1000.0, 1),
            "success": success, "command": command[:60]
        })
        if len(self.history_log) > 50:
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
    EMOTION_PROFILES = {
        "Calm": {"emotion": "Calm", "color": "#06b6d4", "rate": 1.00, "pitch": 1.12, "icon": "fa-feather", "desc": "Centered, nominal balanced state"},
        "Happy": {"emotion": "Happy", "color": "#10b981", "rate": 1.06, "pitch": 1.20, "icon": "fa-smile-beam", "desc": "Joyful, positive high-energy state"},
        "Empathetic": {"emotion": "Empathetic", "color": "#ec4899", "rate": 0.95, "pitch": 1.08, "icon": "fa-heart", "desc": "Warm, compassionate, caring state"},
        "Curious": {"emotion": "Curious", "color": "#38bdf8", "rate": 1.02, "pitch": 1.16, "icon": "fa-lightbulb", "desc": "Inquisitive, analytical, learning state"},
        "Urgent": {"emotion": "Urgent", "color": "#ef4444", "rate": 1.14, "pitch": 1.22, "icon": "fa-bolt", "desc": "Critical, high urgency & alert state"},
        "Playful": {"emotion": "Playful", "color": "#a855f7", "rate": 1.05, "pitch": 1.18, "icon": "fa-wand-magic-sparkles", "desc": "Witty, playful, spirited state"}
    }

    def analyze(self, text: str, llm_emotion: Optional[str] = None, audio_telemetry: Optional[dict] = None) -> dict:
        lower = text.lower()

        if audio_telemetry and isinstance(audio_telemetry, dict):
            energy = float(audio_telemetry.get("energy", 0.5))
            pitch_var = float(audio_telemetry.get("pitch_variance", 0.5))
            if energy > 0.72 and pitch_var > 0.55:
                if any(w in lower for w in ["emergency", "danger", "alert", "jaldi", "fast", "urgent", "quick"]):
                    return dict(self.EMOTION_PROFILES["Urgent"])
                return dict(self.EMOTION_PROFILES["Happy"])
            if energy < 0.32 and pitch_var < 0.35:
                if any(w in lower for w in ["problem", "fail", "stuck", "bug", "tension", "sad", "upset"]):
                    return dict(self.EMOTION_PROFILES["Empathetic"])
                return dict(self.EMOTION_PROFILES["Calm"])

        if llm_emotion:
            norm = llm_emotion.strip().capitalize()
            if norm in self.EMOTION_PROFILES:
                return dict(self.EMOTION_PROFILES[norm])
            synonym_map = {"Excited": "Happy", "Joyful": "Happy", "Focused": "Calm", "Caring": "Empathetic", "Analytical": "Curious", "Alert": "Urgent", "Witty": "Playful"}
            if norm in synonym_map and synonym_map[norm] in self.EMOTION_PROFILES:
                return dict(self.EMOTION_PROFILES[synonym_map[norm]])

        if any(w in lower for w in ["emergency", "danger", "alert", "jaldi", "urgent", "critical"]):
            return dict(self.EMOTION_PROFILES["Urgent"])
        elif any(w in lower for w in ["problem", "error", "fail", "stuck", "bug", "tension", "sad", "upset"]):
            return dict(self.EMOTION_PROFILES["Empathetic"])
        elif any(w in lower for w in ["great", "awesome", "thank", "love", "good", "nice", "proud", "perfect"]):
            return dict(self.EMOTION_PROFILES["Happy"])
        elif any(w in lower for w in ["haha", "lol", "joke", "funny", "playful", "smile"]):
            return dict(self.EMOTION_PROFILES["Playful"])
        elif any(w in lower for w in ["how are you", "hello", "hey", "assalam", "salam"]):
            return dict(self.EMOTION_PROFILES["Calm"])
        elif any(w in lower for w in ["why", "how to", "how do", "what is", "explain", "learn", "teach"]):
            return dict(self.EMOTION_PROFILES["Curious"])
        else:
            return dict(self.EMOTION_PROFILES["Calm"])

class CollaborationManager:
    def __init__(self):
        self.whiteboard_paths = []
        self.shared_notes = []

    def save_stroke(self, stroke: dict):
        self.whiteboard_paths.append(stroke)
        if len(self.whiteboard_paths) > 2000:
            self.whiteboard_paths = self.whiteboard_paths[-2000:]

    def clear_whiteboard(self):
        self.whiteboard_paths = []

    def get_whiteboard(self) -> list:
        return self.whiteboard_paths
