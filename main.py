import os
import sys
import json
import re
from pathlib import Path

# Add current directory to path so we can import tools
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tools.system_tools import run_shell_command, open_application, list_directory, get_system_info
from tools.adb_tools import check_connection, unlock_phone, send_whatsapp_message

# ============================================
# CONFIGURATION - Load from .env file
# ============================================
def load_env():
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

load_env()

USE_REAL_AI = True
# Loaded from .env — never hardcode API keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Initialize Gemini - using google-genai (new package)
gemini_client = None
if GEMINI_API_KEY:
    try:
        from google import genai
        gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"Gemini client error: {e}")

# Available models (try in order)
GEMINI_MODELS = ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash', 'gemini-pro']

def call_gemini(prompt: str) -> str:
    """Call Gemini API with model fallback and error handling."""
    if not gemini_client:
        return None
    
    for model in GEMINI_MODELS:
        try:
            response = gemini_client.models.generate_content(
                model=model,
                contents=prompt
            )
            return response.text
        except Exception as e:
            error_msg = str(e)
            if '429' in error_msg or 'RESOURCE_EXHAUSTED' in error_msg:
                continue
            elif '404' in error_msg:
                continue
            else:
                continue
    
    return None

# ============================================
# SPEAK / OUTPUT
# ============================================
def speak(text):
    print(f"\n🤖 Jarvis: {text}\n")

# ============================================
# MOCK AI BRAIN (Natural Language Understanding without API)
# ============================================
# Ye simple pattern matching use karta hai lekin flexible hai
# Baad mein isko Claude API se replace karenge

INTENT_PATTERNS = [
    # (pattern_regex, intent_name, required_params)
    (r"(open|launch|start)\s+(\w+)", "open_app", ["app_name"]),
    (r"(system|stats|info|health)", "system_info", []),
    (r"(list|show)\s+(files|folder|directory)", "list_files", []),
    (r"(check|status)\s+(phone|adb|device)", "check_phone", []),
    (r"unlock\s+(phone|mobile)", "unlock_phone", []),
    (r"(send|whatsapp)\s+(message|msg)", "send_whatsapp", ["phone", "message"]),
    (r"(run|execute)\s+(.+)", "run_shell", ["command"]),
]

def mock_ai_understand(user_input):
    """
    Simple natural language parser jo user ki baat ko intent + params mein convert karta hai.
    Returns: (intent_name, params_dict) ya (None, None)
    """
    text = user_input.lower().strip()

    for pattern, intent, required_params in INTENT_PATTERNS:
        match = re.search(pattern, text)
        if match:
            params = {}
            groups = match.groups()

            if intent == "open_app":
                params["app_name"] = groups[1] if len(groups) > 1 else groups[0]
            elif intent == "run_shell":
                params["command"] = groups[1] if len(groups) > 1 else groups[0]
            elif intent == "send_whatsapp":
                # phone aur message baad mein input se lenge
                params["need_input"] = True

            return intent, params

    return None, None

# ============================================
# REAL AI BRAIN (Gemini API)
# ============================================
def real_ai_understand(user_input):
    """
    Gemini API se natural language understanding.
    Intent aur parameters extract karta hai.
    """
    if not gemini_client:
        return "general_chat", {"params": {}, "response": "Gemini configured nahi hai."}

    try:
        prompt = f"""You are Jarvis AI - a smart, friendly assistant. Parse this user command.

Return JSON format:
{{
    "intent": "general_chat",
    "params": {{}},
    "response": "your friendly reply here"
}}

For system commands use these intents:
- open_app (params: app_name)
- system_info
- list_files
- check_phone
- unlock_phone
- send_whatsapp (params: phone, message)
- run_shell (params: command)
- time
- joke
- weather (params: city)

For greetings, questions, or casual chat, use "general_chat" with a friendly response.

User: "{user_input}"

Return ONLY valid JSON:"""

        text = call_gemini(prompt)

        # Extract JSON from response
        if text and '{' in text:
            json_str = text[text.index('{'):text.rindex('}') + 1]
            parsed = json.loads(json_str)
            intent = parsed.get('intent', 'general_chat')
            return intent, {
                'params': parsed.get('params', {}),
                'response': parsed.get('response', '')
            }

        return "general_chat", {"params": {}, "response": "Haan bolo?"}

    except Exception as e:
        print(f"Gemini error: {e}")
        return "general_chat", {"params": {}, "response": "Thodi der baad try karo."}

# ============================================
# COMMAND EXECUTOR
# ============================================
def execute_intent(intent, params, ai_response=""):
    """Intent ke hisaab se sahi tool call karta hai."""

    # Agar AI ne response diya hai, usey dikhao
    if ai_response:
        speak(ai_response)

    try:
        if intent == "system_info":
            info = get_system_info()
            speak(f"System Uptime: {info['uptime']}\nDisk Usage: {info['disk_usage']}")

        elif intent == "list_files":
            res = list_directory()
            if res["success"]:
                speak(f"Files here: {', '.join(res['items'][:15])}")
            else:
                speak(f"Error: {res['output']}")

        elif intent == "open_app":
            app = params.get("app_name", "") or params.get("app", "")
            if app:
                speak(f"Opening {app}...")
                res = open_application(app)
                if not res["success"]:
                    speak(f"Could not open: {res['output']}")
            else:
                speak("Which app should I open?")

        elif intent == "check_phone":
            res = check_connection()
            if res["success"]:
                speak(f"Phone connected: {res['devices']}")
            else:
                speak("No phone detected. USB Debugging ON karein aur cable connect karein.")

        elif intent == "unlock_phone":
            speak("Unlocking phone...")
            res = unlock_phone()
            speak(res["output"])

        elif intent == "send_whatsapp":
            speak("WhatsApp message bhejne ke liye details dein:")
            phone = input("Phone number (with country code, e.g. +923001234567): ").strip()
            msg = input("Message: ").strip()
            if phone and msg:
                speak(f"Sending message to {phone}...")
                res = send_whatsapp_message(phone, msg)
                speak(res["output"])
            else:
                speak("Phone number aur message dono chahiye.")

        elif intent == "run_shell":
            cmd = params.get("command", "")
            if cmd:
                speak(f"Running: {cmd}")
                res = run_shell_command(cmd)
                speak(f"Output:\n{res['output']}")
            else:
                speak("Kaunsa command chalana hai?")

        elif intent == "general_chat" or intent is None:
            # AI response already shown
            pass

        elif intent == "time":
            from datetime import datetime
            now = datetime.now()
            speak(f"Abhi {now.strftime('%I:%M %p')} baj rahe hain.")

        elif intent == "joke":
            if gemini_client:
                try:
                    text = call_gemini("Tell me a short funny joke in Hindi/Urdu")
                    if text:
                        speak(text)
                    else:
                        speak("Mujhe ek joke yaad nahi aa raha abhi!")
                except:
                    speak("Mujhe ek joke yaad nahi aa raha abhi!")

        elif intent == "weather":
            city = params.get("city", "Karachi")
            if gemini_client:
                try:
                    text = call_gemini(f"What is the current weather in {city}? Reply briefly in Hindi/Urdu.")
                    if text:
                        speak(text)
                    else:
                        speak("Weather info abhi available nahi hai.")
                except:
                    speak("Weather info abhi available nahi hai.")

        else:
            # Any other intent - just show AI response if available
            pass

    except Exception as e:
        speak(f"Error executing command: {e}")

# ============================================
# MAIN PROCESSOR
# ============================================
def process_command(user_input):
    """User input ko samajh kar execute karta hai."""

    ai_response = ""
    # Pehle AI se samajhne ki koshish karein
    if USE_REAL_AI and gemini_client:
        intent, result = real_ai_understand(user_input)
        if isinstance(result, dict):
            params = result.get('params', {})
            ai_response = result.get('response', '')
        else:
            params = {}
    else:
        intent, params = mock_ai_understand(user_input)

    if intent:
        if intent == "wake_word":
            # Activate the system - send a signal via WebSocket or just speak
            speak("Yes Commander, I'm active and listening!")
            # Set a flag or just provide audio feedback
        execute_intent(intent, params, ai_response)
    else:
        # Fallback: purana keyword matching
        process_legacy_command(user_input)

def process_legacy_command(command):
    """Purana simple keyword matching (backup)."""
    cmd_lower = command.lower()

    if "system info" in cmd_lower or "stats" in cmd_lower:
        info = get_system_info()
        speak(f"System Uptime: {info['uptime']}\nDisk Usage: {info['disk_usage']}")
    elif "list files" in cmd_lower or "show folder" in cmd_lower:
        res = list_directory()
        if res["success"]:
            speak(f"Files here: {', '.join(res['items'][:15])}")
        else:
            speak(f"Error: {res['output']}")
    elif cmd_lower.startswith("open "):
        app = cmd_lower.replace("open ", "").strip()
        speak(f"Opening {app}...")
        res = open_application(app)
        if not res["success"]:
            speak(f"Could not open application: {res['output']}")
    elif "check phone" in cmd_lower or "adb status" in cmd_lower:
        res = check_connection()
        if res["success"]:
            speak(f"Phone connected: {res['devices']}")
        else:
            speak("No phone detected. Make sure USB Debugging is ON and connected.")
    elif "unlock phone" in cmd_lower:
        speak("Unlocking phone...")
        res = unlock_phone()
        speak(res["output"])
    elif "whatsapp" in cmd_lower or "send message" in cmd_lower:
        speak("To send a WhatsApp message, please provide:")
        phone = input("Enter phone number (with country code, e.g., +923001234567): ")
        msg = input("Enter your message: ")
        speak(f"Sending message to {phone}...")
        res = send_whatsapp_message(phone, msg)
        speak(res["output"])
    elif cmd_lower.startswith("run "):
        shell_cmd = command[4:]
        speak(f"Running command: {shell_cmd}")
        res = run_shell_command(shell_cmd)
        speak(f"Output:\n{res['output']}")
    else:
        speak("Main samajh nahi paaya. Try karein: 'open firefox', 'system info', 'check phone', 'unlock phone', 'whatsapp', ya 'run ls -la'")

# ============================================
# MAIN LOOP
# ============================================
def main():
    speak("Jarvis System Online (Ubuntu Edition). Ready for your commands!")
    speak("Natural language try karein: 'mujhe browser khol do', 'phone unlock karo', 'system stats dikhao'")

    while True:
        try:
            user_input = input("You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "bye", "band karo"]:
                speak("Shutting down Jarvis. Goodbye!")
                break

            process_command(user_input)
        except KeyboardInterrupt:
            print("\n")
            speak("Goodbye!")
            break

if __name__ == "__main__":
    main()