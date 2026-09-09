# =========================================================
# SUPER FEATURES PACK - Modular Feature System
# =========================================================

from services.super_features.base import get_db, init_super_features_db
from services.super_features.chat_memory import ChatMemory
from services.super_features.smart_replies import SmartReplies
from services.super_features.voice_history import VoiceHistory
from services.super_features.learning import LearningDashboard
from services.super_features.tasks import TaskManager
from services.super_features.daily_report import DailyReport
from services.super_features.password import PasswordGenerator
from services.super_features.image import ImageGenerator
from services.super_features.document import DocSummarizer
from services.super_features.notifications import NotificationCenter
from services.super_features.activity import ActivityMonitor
from services.super_features.phone_features import (
    AppUsageTracker, CallLog, SMSAutomation,
    BatteryOptimizer, PhotoSync, LocationTracker
)
from services.super_features.browser_features import TabManager, YouTubeControl

# Initialize DB on import
init_super_features_db()

# Create singleton instances
chat_memory = ChatMemory()
smart_replies = SmartReplies()
voice_history = VoiceHistory()
learning_dashboard = LearningDashboard()
task_manager = TaskManager()
daily_report = DailyReport()
password_generator = PasswordGenerator()
image_generator = ImageGenerator()
doc_summarizer = DocSummarizer()
notification_center = NotificationCenter()
activity_monitor = ActivityMonitor()
app_usage_tracker = AppUsageTracker()
call_log = CallLog()
sms_automation = SMSAutomation()
battery_optimizer = BatteryOptimizer()
photo_sync = PhotoSync()
location_tracker = LocationTracker()
tab_manager = TabManager()
youtube_control = YouTubeControl()

__all__ = [
    "chat_memory", "smart_replies", "voice_history", "learning_dashboard",
    "task_manager", "daily_report", "password_generator", "image_generator",
    "doc_summarizer", "notification_center", "activity_monitor",
    "app_usage_tracker", "call_log", "sms_automation", "battery_optimizer",
    "photo_sync", "location_tracker", "tab_manager", "youtube_control"
]
