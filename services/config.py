"""
Centralized Configuration Service for Jarvis AI
All hardcoded values moved here - single source of truth
"""

import os
import json
from pathlib import Path
from typing import Any, Optional, Dict, List
from dataclasses import dataclass, field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ==========================================
# PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
UI_DIR = PROJECT_ROOT / "ui"
STATIC_DIR = UI_DIR / "static"
TEMPLATES_DIR = UI_DIR / "templates"
TEMP_DIR = Path(os.getenv("TEMP_DIR", "/tmp"))

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def get_env(key: str, default: Any = None, cast: type = str) -> Any:
    """Get environment variable with type casting."""
    value = os.getenv(key, default)
    if value is None:
        return None
    try:
        if cast == bool:
            return str(value).lower() in ("true", "1", "yes")
        return cast(value)
    except (ValueError, TypeError):
        return default


def get_env_list(key: str, default: str = "") -> List[str]:
    """Get environment variable as a list (comma-separated)."""
    value = os.getenv(key, default)
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def get_data_path(filename: str) -> Path:
    """Get absolute path to a file in the data directory."""
    return DATA_DIR / filename


# ==========================================
# API KEYS & CREDENTIALS
# ==========================================

@dataclass
class APIKeys:
    """All API keys and credentials."""
    
    # LLM Providers
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # TTS Providers
    ELEVENLABS_API_KEY: str = os.getenv("ELEVENLABS_API_KEY", "")
    
    # Search & Knowledge
    TAVILY_API_KEY: str = os.getenv("TAVILY_API_KEY", "")
    
    # Communication
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
    
    # Google Services
    GMAIL_CREDENTIALS_FILE: str = os.getenv("GMAIL_CREDENTIALS_FILE", str(get_data_path("gmail_credentials.json")))
    GMAIL_TOKEN_FILE: str = os.getenv("GMAIL_TOKEN_FILE", str(get_data_path("gmail_token.json")))
    
    # Weather
    OPENWEATHER_API_KEY: str = os.getenv("OPENWEATHER_API_KEY", "")
    
    # News
    NEWS_API_KEY: str = os.getenv("NEWS_API_KEY", "")
    
    # Maps
    GOOGLE_MAPS_API_KEY: str = os.getenv("GOOGLE_MAPS_API_KEY", "")
    
    # Music
    SPOTIFY_CLIENT_ID: str = os.getenv("SPOTIFY_CLIENT_ID", "")
    SPOTIFY_CLIENT_SECRET: str = os.getenv("SPOTIFY_CLIENT_SECRET", "")
    SPOTIFY_ACCESS_TOKEN: str = os.getenv("SPOTIFY_ACCESS_TOKEN", "")
    
    # GitHub
    GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
    GITHUB_USERNAME: str = os.getenv("GITHUB_USERNAME", "abdullahasim1")
    
    # Notion
    NOTION_TOKEN: str = os.getenv("NOTION_TOKEN", "")
    NOTION_API_VERSION: str = os.getenv("NOTION_API_VERSION", "2022-06-28")
    
    # WhatsApp Business (Optional)
    WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    WHATSAPP_ACCESS_TOKEN: str = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
    WHATSAPP_VERIFY_TOKEN: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "")


# ==========================================
# API ENDPOINTS & URLS
# ==========================================

@dataclass
class APIEndpoints:
    """All API base URLs and endpoints."""
    
    # LLM APIs
    GROQ_API_BASE_URL: str = os.getenv("GROQ_API_BASE_URL", "https://api.groq.com/openai/v1/chat/completions")
    FREE_LLM_BASE_URL: str = os.getenv("FREE_LLM_BASE_URL", "http://127.0.0.1:3001/v1")
    OPENAI_API_BASE_URL: str = os.getenv("OPENAI_API_BASE_URL", "https://api.openai.com/v1/chat/completions")
    OPENAI_API_URL: str = os.getenv("OPENAI_API_URL", "https://api.openai.com/v1")

    # Local Ollama (hybrid routing — simple chat local, tools cloud)
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434/v1")
    OLLAMA_CHAT_URL: str = os.getenv("OLLAMA_CHAT_URL", "http://127.0.0.1:11434/v1/chat/completions")
    OLLAMA_TAGS_URL: str = os.getenv("OLLAMA_TAGS_URL", "http://127.0.0.1:11434/api/tags")
    
    # TTS APIs
    ELEVENLABS_API_BASE_URL: str = os.getenv("ELEVENLABS_API_BASE_URL", "https://api.elevenlabs.io/v1")
    OPENAI_TTS_BASE_URL: str = os.getenv("OPENAI_TTS_BASE_URL", "https://api.openai.com/v1/audio/speech")
    
    # Communication APIs
    TELEGRAM_API_BASE_URL: str = os.getenv("TELEGRAM_API_BASE_URL", "https://api.telegram.org/bot")
    WHATSAPP_API_URL: str = os.getenv("WHATSAPP_API_URL", "https://graph.facebook.com/v18.0")
    WHATSAPP_SEND_URL: str = os.getenv("WHATSAPP_SEND_URL", "https://api.whatsapp.com/send?phone=")
    WHATSAPP_WEB_URL: str = os.getenv("WHATSAPP_WEB_URL", "https://web.whatsapp.com")
    
    # Weather API
    OPENWEATHER_API_URL: str = os.getenv("OPENWEATHER_API_URL", "https://api.openweathermap.org/data/2.5")
    
    # News API
    NEWS_API_BASE_URL: str = os.getenv("NEWS_API_BASE_URL", "https://newsapi.org/v2")
    
    # Maps API
    GOOGLE_MAPS_API_URL: str = os.getenv("GOOGLE_MAPS_API_URL", "https://maps.googleapis.com/maps/api")
    
    # Notion API
    NOTION_API_BASE_URL: str = os.getenv("NOTION_API_BASE_URL", "https://api.notion.com/v1")
    
    # GitHub API
    GITHUB_API_BASE_URL: str = os.getenv("GITHUB_API_BASE_URL", "https://api.github.com")
    
    # Gmail
    GMAIL_COMPOSE_URL: str = os.getenv("GMAIL_COMPOSE_URL", "https://mail.google.com/mail/?view=cm&fs=1")
    GMAIL_FEED_URL: str = os.getenv("GMAIL_FEED_URL", "https://mail.google.com/mail/u/0/feed/atom")


# ==========================================
# AI MODELS CONFIGURATION
# ==========================================

@dataclass
class AIModels:
    """AI model configurations."""
    
    # Groq Models
    GROQ_MODELS: List[str] = field(default_factory=lambda: get_env_list(
        "GROQ_MODELS", "openai/gpt-oss-120b,openai/gpt-oss-120b-optimized,deepseek-r1-distill-llama-70b,meta-llama/llama-4-scout-17b-16e-instruct"
    ))
    
    # Gemini Models
    GEMINI_MODELS: List[str] = field(default_factory=lambda: get_env_list(
        "GEMINI_MODELS", "gemini-flash-lite-latest,gemini-2.0-flash,gemini-2.5-flash,gemini-2.5-pro"
    ))
    GEMINI_TTS_MODEL: str = os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-native-audio-preview-12-2025")
    
    # OpenAI Models
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_VISION_MODEL: str = os.getenv("OPENAI_VISION_MODEL", "gpt-4o-mini")
    OPENAI_TTS_MODEL: str = os.getenv("OPENAI_TTS_MODEL", "tts-1-hd")
    
    # ElevenLabs
    ELEVENLABS_MODEL_ID: str = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
    
    # Voice Models
    VOSK_MODEL_URDU: str = os.getenv("VOSK_MODEL_URDU", "vosk-model-small-urdu-0.22")
    VOSK_MODEL_ENGLISH: str = os.getenv("VOSK_MODEL_ENGLISH", "vosk-model-small-en-us-0.15")
    
    # Sentence Transformers
    SENTENCE_TRANSFORMER_MODEL: str = os.getenv("SENTENCE_TRANSFORMER_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


# ==========================================
# VOICE & TTS CONFIGURATION
# ==========================================

@dataclass
class VoiceConfig:
    """Voice and TTS configuration."""
    
    # ElevenLabs Voice IDs
    VOICE_IDS: Dict[str, str] = field(default_factory=lambda: {
        "default": os.getenv("ELEVENLABS_VOICE_DEFAULT", "0mLOQqwA3kovxF1ID7z6"),
        "alt": os.getenv("ELEVENLABS_VOICE_ALT", "jqcCZkN6Knx8BJ5TBdYR"),
        "v3": os.getenv("ELEVENLABS_VOICE_V3", "jdrqQ2ZMWENd1cuRByWG"),
        "eleven_default": os.getenv("ELEVENLABS_VOICE_ELEVEN_DEFAULT", "21m00Tcm4TlvDq8ikWAM"),
        "eleven_bella": os.getenv("ELEVENLABS_VOICE_BELLA", "EXAVITQu4vr4xnSDxMaL"),
        "eleven_ella": os.getenv("ELEVENLABS_VOICE_ELLA", "FGY2WhTYpPnrIDTdsKH5"),
    })
    
    # Agent Voice Presets
    AGENT_VOICES: Dict[str, str] = field(default_factory=lambda: {
        "jarvis": os.getenv("VOICE_JARVIS", "N2lVS1w4EtoT3dr4eOWO"),
        "alice": os.getenv("VOICE_ALICE", "Xb7hH8MSUJpSbSDYk0k2"),
        "bob": os.getenv("VOICE_BOB", "N2lVS1w4EtoT3dr4eOWO"),
        "carol": os.getenv("VOICE_CAROL", "FGY2WhTYpPnrIDTdsKH5"),
        "dave": os.getenv("VOICE_DAVE", "N2lVS1w4EtoT3dr4eOWO"),
    })
    
    # Voice Settings
    SPEECH_RATE: float = get_env("SPEECH_RATE", 1.05, float)
    SPEECH_PITCH: float = get_env("SPEECH_PITCH", 0.95, float)
    TTS_WORD_LIMIT: int = get_env("TTS_WORD_LIMIT", 55, int)
    TTS_TEXT_LIMIT: int = get_env("TTS_TEXT_LIMIT", 2000, int)
    GEMINI_LIVE_TEXT_LIMIT: int = get_env("GEMINI_LIVE_TEXT_LIMIT", 1000, int)
    
    # Audio Settings
    AUDIO_SAMPLE_RATE: int = get_env("AUDIO_SAMPLE_RATE", 16000, int)
    AUDIO_FORMAT: str = os.getenv("AUDIO_FORMAT", "-f S16_LE -r 16000 -c 1")
    VOSK_READ_CHUNK_SIZE: int = get_env("VOSK_READ_CHUNK_SIZE", 4000, int)
    
    # Voice Input Settings
    RECORDING_TIMEOUT_BUFFER: int = get_env("RECORDING_TIMEOUT_BUFFER", 5, int)
    AMBIENT_NOISE_DURATION: int = get_env("AMBIENT_NOISE_DURATION", 1, int)
    LISTEN_TIMEOUT: int = get_env("LISTEN_TIMEOUT", 10, int)
    PHRASE_TIME_LIMIT: int = get_env("PHRASE_TIME_LIMIT", 10, int)
    DESKTOP_LISTEN_TIMEOUT: int = get_env("DESKTOP_LISTEN_TIMEOUT", 5, int)
    MIC_TEST_SIZE_THRESHOLD: int = get_env("MIC_TEST_SIZE_THRESHOLD", 1000, int)


# ==========================================
# TIMEOUTS & LIMITS
# ==========================================

@dataclass
class Timeouts:
    """All timeout configurations."""
    
    # API Timeouts
    GROQ_API_TIMEOUT: float = get_env("GROQ_API_TIMEOUT", 6.0, float)
    GROQ_TOOL_TIMEOUT: float = get_env("GROQ_TOOL_TIMEOUT", 30.0, float)
    GEMINI_API_TIMEOUT: float = get_env("GEMINI_API_TIMEOUT", 30.0, float)
    FREELLM_TIMEOUT_READ: float = get_env("FREELLM_TIMEOUT_READ", 5.0, float)
    FREELLM_TIMEOUT_CONNECT: float = get_env("FREELLM_TIMEOUT_CONNECT", 0.15, float)
    FREELLM_TIMEOUT_WRITE: float = get_env("FREELLM_TIMEOUT_WRITE", 3.0, float)
    FREELLM_TIMEOUT_POOL: float = get_env("FREELLM_TIMEOUT_POOL", 3.0, float)
    OPENAI_API_TIMEOUT: float = get_env("OPENAI_API_TIMEOUT", 10.0, float)
    OPENAI_VISION_TIMEOUT: float = get_env("OPENAI_VISION_TIMEOUT", 20.0, float)
    ELEVENLABS_TIMEOUT: float = get_env("ELEVENLABS_TIMEOUT", 12.0, float)
    OPENAI_TTS_TIMEOUT: float = get_env("OPENAI_TTS_TIMEOUT", 10.0, float)
    
    # Command Timeouts
    SHELL_COMMAND_TIMEOUT: int = get_env("SHELL_COMMAND_TIMEOUT", 30, int)
    ADB_COMMAND_TIMEOUT: int = get_env("ADB_COMMAND_TIMEOUT", 15, int)
    CODE_EXECUTION_TIMEOUT: int = get_env("CODE_EXECUTION_TIMEOUT", 30, int)
    
    # System Timeouts
    SENTRY_INITIAL_DELAY: int = get_env("SENTRY_INITIAL_DELAY", 12, int)
    SENTRY_CHECK_INTERVAL: int = get_env("SENTRY_CHECK_INTERVAL", 45, int)
    SCRCPY_START_WAIT: int = get_env("SCRCPY_START_WAIT", 2, int)
    SCRCPY_STOP_TIMEOUT: int = get_env("SCRCPY_STOP_TIMEOUT", 5, int)
    SCREENCAP_TIMEOUT: int = get_env("SCREENCAP_TIMEOUT", 5, int)


@dataclass
class Limits:
    """All limit configurations."""
    
    # History Limits
    DEFAULT_HISTORY_LIMIT: int = get_env("DEFAULT_HISTORY_LIMIT", 50, int)
    DEFAULT_MEMORY_HISTORY_LIMIT: int = get_env("DEFAULT_MEMORY_HISTORY_LIMIT", 25, int)
    DEFAULT_EVOLUTION_LIMIT: int = get_env("DEFAULT_EVOLUTION_LIMIT", 50, int)
    DEFAULT_CHAT_HISTORY_LIMIT: int = get_env("DEFAULT_CHAT_HISTORY_LIMIT", 50, int)
    DEFAULT_VOICE_HISTORY_LIMIT: int = get_env("DEFAULT_VOICE_HISTORY_LIMIT", 20, int)
    DEFAULT_ACTIVITY_LOG_LIMIT: int = get_env("DEFAULT_ACTIVITY_LOG_LIMIT", 50, int)
    DEFAULT_CALL_LOG_LIMIT: int = get_env("DEFAULT_CALL_LOG_LIMIT", 10, int)
    DEFAULT_PHOTO_LIMIT: int = get_env("DEFAULT_PHOTO_LIMIT", 10, int)
    
    # Notification Limits
    DEFAULT_NOTIFICATION_LIMIT: int = get_env("DEFAULT_NOTIFICATION_LIMIT", 10, int)
    DEFAULT_RELAY_HISTORY_LIMIT: int = get_env("DEFAULT_RELAY_HISTORY_LIMIT", 20, int)
    DEFAULT_WHATSAPP_NOTIF_LIMIT: int = get_env("DEFAULT_WHATSAPP_NOTIF_LIMIT", 5, int)
    DEFAULT_WHATSAPP_HISTORY_LIMIT: int = get_env("DEFAULT_WHATSAPP_HISTORY_LIMIT", 20, int)
    
    # Feature Limits
    DEFAULT_SCRATCHPAD_TTL: int = get_env("DEFAULT_SCRATCHPAD_TTL", 15, int)
    DEFAULT_SPACED_REP_LIMIT: int = get_env("DEFAULT_SPACED_REP_LIMIT", 10, int)
    DEFAULT_EMOTIONAL_FACTS_LIMIT: int = get_env("DEFAULT_EMOTIONAL_FACTS_LIMIT", 5, int)
    DEFAULT_RECALL_DEPTH: int = get_env("DEFAULT_RECALL_DEPTH", 2, int)
    DEFAULT_HYBRID_SEARCH_K: int = get_env("DEFAULT_HYBRID_SEARCH_K", 5, int)
    DEFAULT_SKILLS_TOP_LIMIT: int = get_env("DEFAULT_SKILLS_TOP_LIMIT", 10, int)
    DEFAULT_PROCESS_LIMIT: int = get_env("DEFAULT_PROCESS_LIMIT", 10, int)
    DEFAULT_BROWSER_HISTORY_LIMIT: int = get_env("DEFAULT_BROWSER_HISTORY_LIMIT", 20, int)
    DEFAULT_REMINDER_HOURS: int = get_env("DEFAULT_REMINDER_HOURS", 24, int)
    DEFAULT_LEARNING_METRICS_DAYS: int = get_env("DEFAULT_LEARNING_METRICS_DAYS", 7, int)
    DEFAULT_PASSWORD_LENGTH: int = get_env("DEFAULT_PASSWORD_LENGTH", 16, int)
    DEFAULT_SUMMARY_MAX_LENGTH: int = get_env("DEFAULT_SUMMARY_MAX_LENGTH", 200, int)
    
    # Code Execution Limits
    MAX_CODE_LENGTH: int = get_env("MAX_CODE_LENGTH", 50000, int)
    CODE_OUTPUT_LIMIT: int = get_env("CODE_OUTPUT_LIMIT", 5000, int)
    
    # Memory Limits
    MAX_LOG_ENTRIES: int = get_env("MAX_LOG_ENTRIES", 100, int)
    MAX_COMMAND_HISTORY: int = get_env("MAX_COMMAND_HISTORY", 50, int)
    MAX_ANALYTICS_LOG: int = get_env("MAX_ANALYTICS_LOG", 50, int)
    MAX_WHITEBOARD_PATHS: int = get_env("MAX_WHITEBOARD_PATHS", 2000, int)
    CONVERSATION_SUMMARY_THRESHOLD: int = get_env("CONVERSATION_SUMMARY_THRESHOLD", 16, int)
    MAX_RECENT_OPENINGS: int = get_env("MAX_RECENT_OPENINGS", 12, int)
    MAX_EMBEDDING_CACHE_SIZE: int = get_env("MAX_EMBEDDING_CACHE_SIZE", 1500, int)
    MAX_SEARCH_RESULTS: int = get_env("MAX_SEARCH_RESULTS", 50, int)
    MAX_CLIPBOARD_HISTORY: int = get_env("MAX_CLIPBOARD_HISTORY", 20, int)
    MAX_NOTIFICATION_HISTORY: int = get_env("MAX_NOTIFICATION_HISTORY", 100, int)
    MAX_SEEN_HASHES: int = get_env("MAX_SEEN_HASHES", 500, int)
    SEEN_HASHES_TRIM_SIZE: int = get_env("SEEN_HASHES_TRIM_SIZE", 250, int)
    MAX_CHAT_HISTORY: int = get_env("MAX_CHAT_HISTORY", 100, int)
    MAX_ACTION_LOG_ENTRIES: int = get_env("MAX_ACTION_LOG_ENTRIES", 1000, int)
    MAX_RESPONSE_HISTORY: int = get_env("MAX_RESPONSE_HISTORY", 100, int)
    
    # Camera Settings
    CAMERA_CAPTURE_INTERVAL: float = get_env("CAMERA_CAPTURE_INTERVAL", 2.0, float)
    MAX_CAMERA_INDEX_SCAN: int = get_env("MAX_CAMERA_INDEX_SCAN", 5, int)
    JPEG_QUALITY: int = get_env("JPEG_QUALITY", 80, int)
    FACE_DETECT_SCALE: float = get_env("FACE_DETECT_SCALE", 1.3, float)
    FACE_DETECT_MIN_NEIGHBORS: int = get_env("FACE_DETECT_MIN_NEIGHBORS", 5, int)
    
    # Screen Capture
    SCREEN_CAPTURE_INTERVAL: float = get_env("SCREEN_CAPTURE_INTERVAL", 5.0, float)
    
    # File Limits
    MAX_FILE_READ_SIZE: int = get_env("MAX_FILE_READ_SIZE", 10485760, int)  # 10MB
    
    # Voice Limits
    OPENAI_VISION_MAX_TOKENS: int = get_env("OPENAI_VISION_MAX_TOKENS", 1000, int)
    
    # Badge Limits
    MAX_NOTIFICATIONS_READ: int = get_env("MAX_NOTIFICATIONS_READ", 6, int)
    
    # WhatsApp Settings
    WHATSAPP_LAUNCH_WAIT: float = get_env("WHATSAPP_LAUNCH_WAIT", 2.2, float)
    WHATSAPP_LOAD_WAIT: float = get_env("WHATSAPP_LOAD_WAIT", 2.5, float)
    WHATSAPP_CHAT_OPEN_WAIT: float = get_env("WHATSAPP_CHAT_OPEN_WAIT", 2.0, float)
    
    # Agent Limits
    MAX_SKILL_SUGGESTIONS: int = get_env("MAX_SKILL_SUGGESTIONS", 5, int)
    MAX_SKILL_PROMPT_CONTEXT: int = get_env("MAX_SKILL_PROMPT_CONTEXT", 8, int)
    MAX_BACKUPS_PER_DB: int = get_env("MAX_BACKUPS_PER_DB", 7, int)
    
    # Network Limits
    MAX_RECONNECT_ATTEMPTS: int = get_env("MAX_RECONNECT_ATTEMPTS", 5, int)
    MAX_CONNECTION_HISTORY: int = get_env("MAX_CONNECTION_HISTORY", 50, int)
    
    # Memory Decay
    MEMORY_DECAY_THRESHOLD_DAYS: float = get_env("MEMORY_DECAY_THRESHOLD_DAYS", 1.0, float)
    DEFAULT_WORKING_MEMORY_TTL: int = get_env("DEFAULT_WORKING_MEMORY_TTL", 900, int)
    DEFAULT_EPISODES_LIMIT: int = get_env("DEFAULT_EPISODES_LIMIT", 10, int)
    
    # Reward Learner
    RETRAIN_FEEDBACK_THRESHOLD: int = get_env("RETRAIN_FEEDBACK_THRESHOLD", 30, int)
    REWARD_TRAIN_EPOCHS: int = get_env("REWARD_TRAIN_EPOCHS", 5, int)
    REWARD_LEARNING_RATE: float = get_env("REWARD_LEARNING_RATE", 0.01, float)
    REWARD_TRAINING_DATA_LIMIT: int = get_env("REWARD_TRAINING_DATA_LIMIT", 500, int)
    
    # Emotion Detector
    EMBEDDING_MAX_LENGTH: int = get_env("EMBEDDING_MAX_LENGTH", 128, int)
    EMOTION_TRAIN_LR: float = get_env("EMOTION_TRAIN_LR", 0.001, float)
    EMOTION_TRAIN_EPOCHS: int = get_env("EMOTION_TRAIN_EPOCHS", 50, int)
    EMOTION_FINETUNE_LR: float = get_env("EMOTION_FINETUNE_LR", 0.0001, float)
    
    # Response Generator
    MIN_WORD_LENGTH: int = get_env("MIN_WORD_LENGTH", 3, int)
    QUALITY_UPDATE_WEIGHT: float = get_env("QUALITY_UPDATE_WEIGHT", 0.7, float)
    QUALITY_BOOST: float = get_env("QUALITY_BOOST", 0.1, float)
    QUALITY_PENALTY: float = get_env("QUALITY_PENALTY", 0.15, float)
    
    # User Profiler
    CONFIDENCE_UPDATE_WEIGHT: float = get_env("CONFIDENCE_UPDATE_WEIGHT", 0.7, float)
    MAX_CONFIDENCE: float = get_env("MAX_CONFIDENCE", 0.95, float)
    STYLE_CHANGE_STEP: float = get_env("STYLE_CHANGE_STEP", 0.1, float)
    INITIAL_POSITIVE_LEVEL: float = get_env("INITIAL_POSITIVE_LEVEL", 0.7, float)
    INITIAL_NEGATIVE_LEVEL: float = get_env("INITIAL_NEGATIVE_LEVEL", 0.3, float)
    
    # Episodic Memory
    IMPORTANCE_LENGTH_THRESHOLD: int = get_env("IMPORTANCE_LENGTH_THRESHOLD", 100, int)
    EPISODE_TEXT_MAX_LENGTH: int = get_env("EPISODE_TEXT_MAX_LENGTH", 500, int)
    EPISODE_RECALL_QUERY_LIMIT: int = get_env("EPISODE_RECALL_QUERY_LIMIT", 200, int)
    EPISODE_PROMPT_TEXT_MAX: int = get_env("EPISODE_PROMPT_TEXT_MAX", 120, int)
    
    # Activity Logger
    LOG_RESPONSE_MAX_LENGTH: int = get_env("LOG_RESPONSE_MAX_LENGTH", 200, int)
    AGENT_STATS_ACTIVITIES_LIMIT: int = get_env("AGENT_STATS_ACTIVITIES_LIMIT", 100, int)
    SYSTEM_STATS_ACTIVITIES_LIMIT: int = get_env("SYSTEM_STATS_ACTIVITIES_LIMIT", 200, int)
    
    # Voice Input
    VOSK_READ_CHUNK_SIZE: int = get_env("VOSK_READ_CHUNK_SIZE", 4000, int)
    
    # Passive Ingestor
    PASSIVE_INGESTOR_INITIAL_DELAY: int = get_env("PASSIVE_INGESTOR_INITIAL_DELAY", 10, int)
    
    # Auto Agent
    AUTO_AGENT_CHECK_INTERVAL: int = get_env("AUTO_AGENT_CHECK_INTERVAL", 30, int)
    AUTO_AGENT_ERROR_WAIT: int = get_env("AUTO_AGENT_ERROR_WAIT", 60, int)
    
    # Vector Search
    VECTOR_REBUILD_INTERVAL: int = get_env("VECTOR_REBUILD_INTERVAL", 300, int)
    VECTOR_CACHE_TTL: int = get_env("VECTOR_CACHE_TTL", 60, int)
    VECTOR_CACHE_MAX_SIZE: int = get_env("VECTOR_CACHE_MAX_SIZE", 500, int)
    
    # Vault
    VAULT_KDF_ITERATIONS: int = get_env("VAULT_KDF_ITERATIONS", 100000, int)


# ==========================================
# DEFAULT VALUES & LOCALIZATION
# ==========================================

@dataclass
class Defaults:
    """Default values and localization."""
    
    # Location Defaults
    DEFAULT_CITY: str = os.getenv("DEFAULT_CITY", "Lahore")
    DEFAULT_COUNTRY_CODE: str = os.getenv("DEFAULT_COUNTRY_CODE", "pk")
    DEFAULT_LATITUDE: float = get_env("DEFAULT_LATITUDE", 31.5204, float)
    DEFAULT_LONGITUDE: float = get_env("DEFAULT_LONGITUDE", 74.3587, float)
    DEFAULT_TIMEZONE: str = os.getenv("DEFAULT_TIMEZONE", "Asia/Karachi")
    
    # User Defaults
    DEFAULT_USER_NAME: str = os.getenv("DEFAULT_USER_NAME", "Dost")
    USER_NAME: str = os.getenv("USER_NAME", "Abdullah")
    OWNER_NAME: str = os.getenv("OWNER_NAME", "Abdullah")
    
    # Voice Defaults
    DEFAULT_VOICE_LANGUAGE: str = os.getenv("DEFAULT_VOICE_LANGUAGE", "ur")
    DEFAULT_VOICE_RECORD_DURATION: int = get_env("DEFAULT_VOICE_RECORD_DURATION", 5, int)
    
    # Theme Defaults
    DEFAULT_THEME: str = os.getenv("DEFAULT_THEME", "professional")
    DEFAULT_FONT_SCALE: float = get_env("DEFAULT_FONT_SCALE", 1.0, float)
    
    # Server Defaults
    SERVER_PORT: int = get_env("SERVER_PORT", 8000, int)
    ADB_DEFAULT_PORT: int = get_env("ADB_DEFAULT_PORT", 5555, int)
    CHECK_INTERVAL: int = get_env("CHECK_INTERVAL", 30, int)
    EMAIL_SIGNATURE: str = os.getenv("EMAIL_SIGNATURE", "Best regards")
    WHATSAPP_GREETING: str = os.getenv("WHATSAPP_GREETING", "Hello! I'm currently unavailable. I'll get back to you soon.")


# ==========================================
# FEATURE FLAGS
# ==========================================

@dataclass
class FeatureFlags:
    """Feature toggles and flags."""
    
    # AI Features
    USE_REAL_AI: bool = get_env("USE_REAL_AI", True, bool)
    HALLUCINATION_GUARD_ENABLED: bool = get_env("HALLUCINATION_GUARD_ENABLED", True, bool)
    CALM_CORE_ENABLED: bool = get_env("CALM_CORE_ENABLED", True, bool)
    EPISODIC_MEMORY_ENABLED: bool = get_env("EPISODIC_MEMORY_ENABLED", True, bool)
    REWARD_LEARNER_ENABLED: bool = get_env("REWARD_LEARNER_ENABLED", True, bool)
    CONSISTENCY_ENGINE_ENABLED: bool = get_env("CONSISTENCY_ENGINE_ENABLED", True, bool)
    
    # Auto Agent Features
    AUTO_REPLY_EMAIL: bool = get_env("AUTO_REPLY_EMAIL", False, bool)
    AUTO_REPLY_WHATSAPP: bool = get_env("AUTO_REPLY_WHATSAPP", False, bool)
    AUTO_SEND_APPROVED: bool = get_env("AUTO_SEND_APPROVED", False, bool)
    NOTIFY_DESKTOP: bool = get_env("NOTIFY_DESKTOP", True, bool)
    
    # UI Features
    THEME_SYNC: bool = get_env("THEME_SYNC", True, bool)


# ==========================================
# SECURITY SETTINGS
# ==========================================

@dataclass
class Security:
    """Security configurations."""
    
    # Vault
    VAULT_SALT: str = os.getenv("VAULT_SALT", "stonic_neural_salt_v3")
    STONIC_VAULT_SECRET: str = os.getenv("STONIC_VAULT_SECRET", "stonic_local_sovereign_brain_key")
    
    # Gmail
    GMAIL_SCOPES: List[str] = field(default_factory=lambda: get_env_list(
        "GMAIL_SCOPES", "https://www.googleapis.com/auth/gmail.modify"
    ))
    
    # SMTP
    SMTP_SERVER: str = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    SMTP_PORT: int = get_env("SMTP_PORT", 587, int)
    
    # Dangerous patterns for shell commands
    DANGEROUS_SHELL_PATTERNS: List[str] = field(default_factory=lambda: [
        "rm -rf /", "mkfs", "dd if=", "> /dev/", ":(){ :|:&", "chmod 777 /",
        "wget", "curl", "shutdown", "reboot", "halt", "poweroff"
    ])


# ==========================================
# CHRONO DAEMON SETTINGS
# ==========================================

@dataclass
class ChronoDaemon:
    """Chrono daemon intervals."""
    
    MILESTONE_CHECK_INTERVAL: int = get_env("CHRONO_MILESTONE_INTERVAL", 3600, int)
    CONSOLIDATION_INTERVAL: int = get_env("CHRONO_CONSOLIDATION_INTERVAL", 21600, int)
    SPACED_REP_INTERVAL: int = get_env("CHRONO_SPACED_REP_INTERVAL", 7200, int)
    HEALTH_CHECK_INTERVAL: int = get_env("CHRONO_HEALTH_CHECK_INTERVAL", 1800, int)
    BACKUP_INTERVAL: int = get_env("CHRONO_BACKUP_INTERVAL", 86400, int)
    LOOP_INTERVAL: int = get_env("CHRONO_LOOP_INTERVAL", 30, int)
    ERROR_WAIT: int = get_env("CHRONO_ERROR_WAIT", 60, int)
    
    # Database files to backup
    DB_FILES: List[str] = field(default_factory=lambda: get_env_list(
        "CHRONO_DB_FILES", "jarvis_memory.db,agent_persistence.db,skill_registry.db"
    ))


# ==========================================
# HALLUCINATION GUARD SETTINGS
# ==========================================

@dataclass
class HallucinationGuard:
    """Hallucination guard configurations."""
    
    CONFIDENCE_THRESHOLD: float = get_env("HALLUCINATION_CONFIDENCE_THRESHOLD", 0.45, float)
    MAX_REPLY_WORDS_MULTIPLIER: int = get_env("MAX_REPLY_WORDS_MULTIPLIER", 7, int)
    BASE_MAX_REPLY_WORDS: int = get_env("BASE_MAX_REPLY_WORDS", 60, int)
    
    # Fabrication signals
    FABRICATION_SIGNALS: List[str] = field(default_factory=lambda: [
        "according to my training", "based on my knowledge", "i was trained",
        "my training data", "i believe", "i think", "probably", "maybe"
    ])
    
    # Grounding signals
    GROUNDING_SIGNALS: List[str] = field(default_factory=lambda: [
        "as shown", "as seen", "based on the", "from the file", "according to",
        "the document", "the image", "the screen", "the code"
    ])


# ==========================================
# SOUL ENGINE SETTINGS
# ==========================================

@dataclass
class SoulEngine:
    """Soul engine configurations."""
    
    MOOD_EXPIRY_SECONDS: int = get_env("MOOD_EXPIRY_SECONDS", 14400, int)
    MAX_SHARED_EXPERIENCES: int = get_env("MAX_SHARED_EXPERIENCES", 100, int)
    MAX_CONVERSATIONS_FOR_DEPTH: int = get_env("MAX_CONVERSATIONS_FOR_DEPTH", 500, int)
    
    # Mood keywords
    MOOD_KEYWORDS: Dict[str, List[str]] = field(default_factory=lambda: {
        "happy": ["khush", "happy", "mast", "awesome", "great", "amazing"],
        "sad": ["udaas", "sad", "dukh", "hurt", "pain"],
        "angry": ["gussa", "angry", "naraz", "frustrated"],
        "love": ["pyaar", "love", "mohabbat", "dil"],
        "tired": ["thaka", "tired", "exhausted", "exhaust"],
        "stressed": ["stress", "tension", "worried", "anxious"],
        "excited": ["excited", "josh", "thrilled"],
        "neutral": ["theek", "okay", "fine", "normal"]
    })
    
    # Mood transitions
    MOOD_TRANSITIONS: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        "happy": {"happy": 0.8, "love": 0.3, "excited": 0.4, "neutral": 0.2},
        "sad": {"sad": 0.7, "angry": 0.2, "love": 0.1, "neutral": 0.3},
        "angry": {"angry": 0.6, "sad": 0.3, "neutral": 0.4},
        "love": {"love": 0.7, "happy": 0.4, "neutral": 0.2},
        "tired": {"tired": 0.6, "stressed": 0.3, "neutral": 0.3},
        "stressed": {"stressed": 0.6, "angry": 0.2, "tired": 0.3, "neutral": 0.2},
        "excited": {"excited": 0.5, "happy": 0.5, "love": 0.2},
        "neutral": {"neutral": 0.4, "happy": 0.2, "sad": 0.1}
    })
    
    # Relationship levels
    RELATIONSHIP_LEVELS: Dict[int, str] = field(default_factory=lambda: {
        0: "Stranger - Shuruaat",
        1: "Acquaintance - Pehchaan",
        2: "Friend - Dost",
        3: "Close Friend - Qareebi Dost",
        4: "Best Friend - Behtareen Dost",
        5: "Soulmate - Rooh Ka Saathi"
    })


# ==========================================
# EMOTION DETECTOR SETTINGS
# ==========================================

@dataclass
class EmotionDetector:
    """Emotion detector configurations."""
    
    EMOTIONS: List[str] = field(default_factory=lambda: [
        "happy", "sad", "angry", "fear", "surprise", "disgust", "neutral", "love", "tired", "stressed"
    ])
    
    # Neural network config
    INPUT_SIZE: int = 384
    HIDDEN_SIZE: int = 128
    NUM_CLASSES: int = 10
    DROPOUT_1: float = 0.3
    DROPOUT_2: float = 0.2
    
    # Roman Urdu keywords
    ROMAN_URDU_KEYWORDS: Dict[str, List[str]] = field(default_factory=lambda: {
        "happy": ["khush", "happy", "mast", "awesome", "great", "maza", "maze"],
        "sad": ["udaas", "sad", "dukh", "hurt", "pain", "dard"],
        "angry": ["gussa", "angry", "naraz", "frustrated", "irritate"],
        "love": ["pyaar", "love", "mohabbat", "dil", "jaan"],
        "tired": ["thaka", "tired", "exhausted", "exhaust", "thakan"],
        "stressed": ["stress", "tension", "worried", "anxious", "fikr"],
        "excited": ["excited", "josh", "thrilled", "mazedaar"],
        "neutral": ["theek", "okay", "fine", "normal", "acha"]
    })


# ==========================================
# GLOBAL CONFIG INSTANCE
# ==========================================

@dataclass
class FunctionCallingConfig:
    """LLM native function calling (tool use) configuration."""

    ENABLED: bool = get_env("FUNCTION_CALLING_ENABLED", True, bool)
    MAX_TOOLS_PER_REQUEST: int = get_env("MAX_TOOLS_PER_REQUEST", 80, int)
    MAX_EXECUTION_STEPS: int = get_env("MAX_EXECUTION_STEPS", 5, int)
    STEP_TIMEOUT_SECONDS: float = get_env("STEP_TIMEOUT_SECONDS", 20.0, float)
    GROQ_TOOL_MODEL: str = os.getenv("GROQ_TOOL_MODEL", "openai/gpt-oss-120b")
    GEMINI_TOOL_MODEL: str = os.getenv("GEMINI_TOOL_MODEL", "gemini-2.5-flash")


@dataclass
class OllamaConfig:
    """Local Ollama hybrid routing — free offline chat on laptop CPU.

    Routing policy:
    - Simple chat (no tools) → Ollama FIRST if healthy (free, instant offline)
    - Function calling (66 tools) → always cloud (Groq/Gemini — small
      local models unreliable at complex tool selection)
    - Ollama down/slow → transparent fallback to Groq → Gemini
    """
    ENABLED: bool = get_env("OLLAMA_ENABLED", True, bool)
    CHAT_MODEL: str = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:3b")
    BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    # Health probe: skip Ollama for this long after a failure (seconds)
    FAIL_COOLDOWN: float = get_env("OLLAMA_FAIL_COOLDOWN", 60.0, float)
    # Max prompt chars routed to local model (long prompts → cloud)
    MAX_PROMPT_CHARS: int = get_env("OLLAMA_MAX_PROMPT_CHARS", 12000, int)
    # Health/timeout (CPU inference is slower than cloud)
    HEALTH_TIMEOUT: float = get_env("OLLAMA_HEALTH_TIMEOUT", 2.0, float)
    CHAT_TIMEOUT: float = get_env("OLLAMA_CHAT_TIMEOUT", 90.0, float)


@dataclass
class RiskTierConfig:
    """System-control risk tiers for safe autonomous execution."""

    # Auto-execute (read-only, harmless)
    SAFE_PATTERNS: List[str] = field(default_factory=lambda: [
        "get_", "read_", "list_", "search_", "check_", "capture", "screenshot",
        "open_url", "open_app", "open_chrome", "open_firefox", "wifi_status",
        "get_system_info", "get_processes", "get_volume", "get_clipboard",
        "detect_faces", "show_help", "status",
    ])

    # Require explicit confirmation
    CAUTIOUS_PATTERNS: List[str] = field(default_factory=lambda: [
        "write_file", "create_file", "delete_file", "delete_folder",
        "move_file", "copy_file", "rename_file", "create_folder",
        "set_clipboard", "send_whatsapp", "send_email", "auto_reply",
        "kill_process", "set_volume", "mute", "organize", "click_at",
        "type_text", "press_key", "hotkey", "scroll", "move_mouse",
        "unlock_phone", "connect_wireless", "run_shell_command",
    ])

    # Hard-blocked unless explicitly whitelisted by owner
    BLOCKED_PATTERNS: List[str] = field(default_factory=lambda: [
        "shutdown", "restart", "suspend", "rm -rf", "mkfs", "dd if=",
        "> /dev/", "chmod 777 /", "wget", "curl", ":(){ :|:&",
    ])

    VOICE_CONFIRM_PHRASES: List[str] = field(default_factory=lambda: [
        "yes", "haan", "kar do", "kardo", "confirm", "ok", "okay",
        "bhej do", "chalo", "go ahead", "sure", "done",
    ])
    VOICE_CANCEL_PHRASES: List[str] = field(default_factory=lambda: [
        "no", "nahi", "cancel", "ruko", "stop", "mat karo", "wait",
        "rehne do", "galti", "nahi chahiye",
    ])


@dataclass
class WakeWordConfig:
    """Wake word + always-listening voice pipeline configuration."""

    # DISABLED by default — browser SpeechRecognition (mic button) is the
    # primary voice pipeline; local Vosk+Whisper engine holds the system mic
    # and conflicts with browser mic access.
    ENABLED: bool = get_env("WAKE_WORD_ENABLED", False, bool)
    WAKE_WORDS: List[str] = field(default_factory=lambda: get_env_list(
        "WAKE_WORDS", "hey stonic,stonic,suno,jarvis"
    ))
    # Lightweight local STT for wake detection (vosk small model)
    VOSK_MODEL_PATH: str = os.getenv(
        "VOSK_MODEL_PATH",
        "models/vosk-model-small-en-us-0.15"
    )
    VOSK_SAMPLE_RATE: int = get_env("VOSK_SAMPLE_RATE", 16000, int)
    # Whisper (runs after wake word detected)
    WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "small")
    WHISPER_LANGUAGE: str = os.getenv("WHISPER_LANGUAGE", "en")
    WHISPER_DEVICE: str = os.getenv("WHISPER_DEVICE", "cpu")
    # Mic settings
    MIC_CHUNK: int = get_env("MIC_CHUNK", 8000, int)
    MIC_CHANNELS: int = get_env("MIC_CHANNELS", 1, int)
    SILENCE_TIMEOUT_SECONDS: float = get_env("SILENCE_TIMEOUT_SECONDS", 1.2, float)
    MAX_RECORD_SECONDS: float = get_env("MAX_RECORD_SECONDS", 12.0, float)
    ENERGY_THRESHOLD: int = get_env("ENERGY_THRESHOLD", 300, int)


@dataclass
class VisionVerifyConfig:
    """Screenshot-based action verification loop."""

    ENABLED: bool = get_env("VISION_VERIFY_ENABLED", True, bool)
    VERIFY_AFTER_PATTERNS: List[str] = field(default_factory=lambda: [
        "open_app", "open_url", "open_chrome", "open_firefox", "open_application",
        "click_at", "type_text", "press_key", "hotkey", "run_shell_command",
        "close_app", "close_browser", "maximize_app", "minimize_app", "focus_app",
    ])
    VERIFY_COOLDOWN_SECONDS: float = get_env("VERIFY_COOLDOWN_SECONDS", 2.0, float)
    VISION_PROMPT_TEMPLATE: str = os.getenv(
        "VISION_PROMPT_TEMPLATE",
        "Look at this screenshot. The user asked: '{command}'. "
        "The intended action was: '{action}'. Did the action succeed? "
        "Respond with ONLY raw JSON, no markdown fences, no explanation: "
        "{{\"success\": true, \"what_you_see\": \"<short description>\", "
        "\"next_step\": \"<suggestion or empty>\"}}"
    )


class Config:
    """Main configuration class - single source of truth."""

    def __init__(self):
        self.paths = {
            "project_root": PROJECT_ROOT,
            "data_dir": DATA_DIR,
            "logs_dir": LOGS_DIR,
            "ui_dir": UI_DIR,
            "static_dir": STATIC_DIR,
            "templates_dir": TEMPLATES_DIR,
            "temp_dir": TEMP_DIR,
        }

        # Load all configurations
        self.api_keys = APIKeys()
        self.api_endpoints = APIEndpoints()
        self.ai_models = AIModels()
        self.voice = VoiceConfig()
        self.timeouts = Timeouts()
        self.limits = Limits()
        self.defaults = Defaults()
        self.features = FeatureFlags()
        self.security = Security()
        self.chrono = ChronoDaemon()
        self.hallucination = HallucinationGuard()
        self.soul = SoulEngine()
        self.emotion = EmotionDetector()
        self.function_calling = FunctionCallingConfig()
        self.ollama = OllamaConfig()
        self.risk_tiers = RiskTierConfig()
        self.wake_word = WakeWordConfig()
        self.vision_verify = VisionVerifyConfig()
    
    def get_data_path(self, filename: str) -> Path:
        """Get absolute path to a file in the data directory."""
        return DATA_DIR / filename
    
    def get_temp_path(self, filename: str) -> Path:
        """Get absolute path to a file in the temp directory."""
        return TEMP_DIR / filename
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary (for API responses)."""
        return {
            "paths": {k: str(v) for k, v in self.paths.items()},
            "defaults": {
                "city": self.defaults.DEFAULT_CITY,
                "country": self.defaults.DEFAULT_COUNTRY_CODE,
                "timezone": self.defaults.DEFAULT_TIMEZONE,
                "user_name": self.defaults.USER_NAME,
            },
            "features": {
                "use_real_ai": self.features.USE_REAL_AI,
                "hallucination_guard": self.features.HALLUCINATION_GUARD_ENABLED,
                "calm_core": self.features.CALM_CORE_ENABLED,
                "episodic_memory": self.features.EPISODIC_MEMORY_ENABLED,
            },
        }
    
    def reload(self):
        """Reload configuration from environment."""
        load_dotenv(override=True)
        self.__init__()


# Global config instance
config = Config()
