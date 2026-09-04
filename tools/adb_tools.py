import subprocess
import re
import urllib.parse
import time
import base64
import os
import json

LAST_SEEN_NOTIFICATIONS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_last_seen_notifications.json")
LAST_SEEN_SMS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_last_seen_sms.json")

def _load_last_seen(file_path):
    if os.path.exists(file_path):
        with open(file_path, 'r') as f:
            return json.load(f)
    return {}

def _save_last_seen(file_path, data):
    with open(file_path, 'w') as f:
        json.dump(data, f)

def run_adb(cmd):
    """Run an ADB command and return result."""
    try:
        result = subprocess.run(f"adb {cmd}", shell=True, capture_output=True, text=True, timeout=15)
        if result.returncode == 0:
            return {"success": True, "output": result.stdout.strip()}
        else:
            return {"success": False, "output": result.stderr.strip() or result.stdout.strip()}
    except Exception as e:
        return {"success": False, "output": str(e)}

def check_connection():
    """Check if an Android device is connected via ADB."""
    res = run_adb("devices")
    if res["success"]:
        lines = res["output"].splitlines()
        devices = [l for l in lines[1:] if l.strip() and not l.startswith("*")]
        if devices:
            return {"success": True, "devices": devices}
    return {"success": False, "output": "No Android device connected or ADB not running."}

def get_screen_size():
    """Detect connected phone's screen resolution dynamically."""
    res = run_adb("shell wm size")
    if res["success"]:
        match = re.search(r"(\d+)x(\d+)", res["output"])
        if match:
            return int(match.group(1)), int(match.group(2))
    return 1080, 2400

def unlock_phone(pin=None):
    """Wake screen and dynamically swipe to unlock (or enter PIN if provided)."""
    conn = check_connection()
    if not conn["success"]:
        return conn

    width, height = get_screen_size()

    # Wake up screen (power key)
    run_adb("shell input keyevent 26")
    time.sleep(0.3)

    # Dynamic swipe up from 80% to 20% height
    x = int(width * 0.5)
    y_start = int(height * 0.8)
    y_end = int(height * 0.2)
    run_adb(f"shell input swipe {x} {y_start} {x} {y_end} 300")

    if pin:
        time.sleep(0.5)
        run_adb(f"shell input text {pin}")
        run_adb("shell input keyevent 66")  # Enter key

    return {"success": True, "output": f"Phone unlock sequence sent (detected {width}x{height})."}

def send_whatsapp_message(phone_number, message):
    """Send a WhatsApp message via URI intent with dynamic tap calculation."""
    conn = check_connection()
    if not conn["success"]:
        return conn

    # Format message for URL
    encoded_msg = urllib.parse.quote(message)
    clean_phone = re.sub(r"[^\d+]", "", phone_number)
    intent_url = f"https://api.whatsapp.com/send?phone={clean_phone}&text={encoded_msg}"

    # Launch WhatsApp URI via ADB
    cmd = f"shell am start -a android.intent.action.VIEW -d '{intent_url}'"
    res = run_adb(cmd)

    if not res["success"]:
        return res

    time.sleep(2.2)

    width, height = get_screen_size()
    send_x = int(width * 0.91)
    send_y = int(height * 0.92)

    run_adb(f"shell input tap {send_x} {send_y}")

    return {"success": True, "output": f"WhatsApp message sent to {clean_phone} via ADB."}

# =========================================================
# NEXT-LEVEL ADB & MIRRORING TOOLS
# =========================================================

def fetch_new_notifications():
    """Fetches new notifications and returns those not seen previously."""
    res = read_notifications()
    if not res.get("success"):
        return []

    notifications = res.get("notifications", [])
    if notifications == ["No active notifications found."]:
        return []

    last_seen = _load_last_seen(LAST_SEEN_NOTIFICATIONS_FILE)
    new_notifs = []

    for n in notifications:
        n_hash = str(hash(n))
        if n_hash not in last_seen:
            new_notifs.append(n)
            last_seen[n_hash] = time.time()

    _save_last_seen(LAST_SEEN_NOTIFICATIONS_FILE, last_seen)
    return new_notifs

def fetch_new_sms():
    """Fetches new SMS messages not seen previously."""
    res = read_sms(limit=5)
    if not res.get("success"):
        return []

    sms_lines = res.get("output", "").split('\n')
    last_seen = _load_last_seen(LAST_SEEN_SMS_FILE)
    new_sms = []

    for line in sms_lines:
        if line.strip() and not line.startswith("address"):
            sms_hash = str(hash(line))
            if sms_hash not in last_seen:
                new_sms.append(line)
                last_seen[sms_hash] = time.time()

    _save_last_seen(LAST_SEEN_SMS_FILE, last_seen)
    return new_sms

def read_notifications():
    """Read recent notifications from connected phone."""
    conn = check_connection()
    if not conn["success"]:
        return conn
    
    cmd = "shell dumpsys notification --noredact"
    res = run_adb(cmd)
    if not res.get("success"):
        return res
        
    lines = res.get("output", "").splitlines()
    notifs = []
    for line in lines:
        if "tickerText=" in line or "android.title=" in line or "android.text=" in line:
            clean = line.strip()
            if clean and clean not in notifs:
                notifs.append(clean[:80])
        if len(notifs) >= 6:
            break
            
    if notifs:
        return {"success": True, "notifications": notifs, "output": "\n".join(notifs)}
    return {"success": True, "notifications": ["No active notifications found."], "output": "No active notifications."}

def read_sms(limit=5):
    """Query recent incoming SMS messages via ADB content provider."""
    conn = check_connection()
    if not conn["success"]:
        return conn

    cmd = f"shell content query --uri content://sms/inbox --projection address,body,date --sort 'date DESC' 2>/dev/null"
    res = run_adb(cmd)
    if res.get("success") and res.get("output"):
        return {"success": True, "output": res.get("output")}
    return {"success": False, "output": "Could not access SMS content provider (permission required or no messages)."}

def capture_phone_frame():
    """Capture a single phone frame for real-time mirroring."""
    try:
        conn = check_connection()
        if not conn.get("success"):
            return {"success": False, "is_simulator": True, "output": "Device offline - using virtual stream."}

        proc = subprocess.run("adb exec-out screencap -p", shell=True, capture_output=True, timeout=3)
        if proc.returncode == 0 and proc.stdout:
            b64 = base64.b64encode(proc.stdout).decode('utf-8')
            return {"success": True, "is_simulator": False, "frame": f"data:image/png;base64,{b64}"}
        return {"success": False, "is_simulator": True, "output": "Screencap failed"}
    except Exception as e:
        return {"success": False, "is_simulator": True, "output": str(e)}

def send_touch_input(x_pct, y_pct):
    """Send touch tap at percentage coordinates."""
    conn = check_connection()
    if not conn.get("success"):
        return conn
    w, h = get_screen_size()
    real_x = int(w * float(x_pct))
    real_y = int(h * float(y_pct))
    return run_adb(f"shell input tap {real_x} {real_y}")

def connect_wireless(ip_address, port=5555):
    """Connect to an Android device over local Wi-Fi."""
    clean_ip = ip_address.strip()
    # First restart in TCP mode if wired
    run_adb(f"tcpip {port}")
    time.sleep(1)
    res = run_adb(f"connect {clean_ip}:{port}")
    return res

def read_notifications():
    """Read recent notifications from connected phone."""
    conn = check_connection()
    if not conn["success"]:
        return conn

    cmd = "shell dumpsys notification --noredact"
    res = run_adb(cmd)
    if not res.get("success"):
        return res

    lines = res.get("output", "").splitlines()
    notifs = []
    for line in lines:
        if "tickerText=" in line or "android.title=" in line or "android.text=" in line:
            clean = line.strip()
            if clean and clean not in notifs:
                notifs.append(clean[:80])
        if len(notifs) >= 6:
            break

    if notifs:
        return {"success": True, "notifications": notifs, "output": "\n".join(notifs)}
    return {"success": True, "notifications": ["No active notifications found."], "output": "No active notifications."}

def read_sms(limit=5):
    """Query recent incoming SMS messages via ADB content provider."""
    conn = check_connection()
    if not conn["success"]:
        return conn

    cmd = f"shell content query --uri content://sms/inbox --projection address,body,date --sort 'date DESC' 2>/dev/null"
    res = run_adb(cmd)
    if res.get("success") and res.get("output"):
        return {"success": True, "output": res.get("output")}
    return {"success": False, "output": "Could not access SMS content provider (permission required or no messages)."}

def capture_phone_frame():
    """Capture a single phone frame for real-time mirroring."""
    try:
        conn = check_connection()
        if not conn.get("success"):
            return {"success": False, "is_simulator": True, "output": "Device offline - using virtual stream."}

        proc = subprocess.run("adb exec-out screencap -p", shell=True, capture_output=True, timeout=3)
        if proc.returncode == 0 and proc.stdout:
            b64 = base64.b64encode(proc.stdout).decode('utf-8')
            return {"success": True, "is_simulator": False, "frame": f"data:image/png;base64,{b64}"}
        return {"success": False, "is_simulator": True, "output": "Screencap failed"}
    except Exception as e:
        return {"success": False, "is_simulator": True, "output": str(e)}

def send_touch_input(x_pct, y_pct):
    """Send touch tap at percentage coordinates."""
    conn = check_connection()
    if not conn.get("success"):
        return conn
    w, h = get_screen_size()
    real_x = int(w * float(x_pct))
    real_y = int(h * float(y_pct))
    return run_adb(f"shell input tap {real_x} {real_y}")

def send_swipe_input(x1_pct, y1_pct, x2_pct, y2_pct, duration_ms=250):
    """Send swipe gesture at percentage coordinates."""
    conn = check_connection()
    if not conn.get("success"):
        return conn
    w, h = get_screen_size()
    rx1 = int(w * float(x1_pct))
    """Send swipe gesture at percentage coordinates."""
    conn = check_connection()
    if not conn.get("success"):
        return conn
    w, h = get_screen_size()
    rx1 = int(w * float(x1_pct))
    ry1 = int(h * float(y1_pct))
    rx2 = int(w * float(x2_pct))
    ry2 = int(h * float(y2_pct))
    return run_adb(f"shell input swipe {rx1} {ry1} {rx2} {ry2} {duration_ms}")
