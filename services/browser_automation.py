"""
services/browser_automation.py
==============================
Full Browser Automation — Access Chrome profiles, send emails, control tabs
"""

import subprocess
import os
import json
import time
import webbrowser
from pathlib import Path
from typing import Dict, List, Optional

from services.config import config


class BrowserAutomation:
    """Full browser automation with profile access."""

    def __init__(self):
        self.chrome_data_dir = os.path.expanduser("~/.config/google-chrome")
        self.firefox_data_dir = os.path.expanduser("~/.mozilla/firefox")

    # ==========================================
    # CHROME PROFILE ACCESS
    # ==========================================

    def get_chrome_profiles(self) -> Dict:
        """List all Chrome profiles."""
        try:
            profiles_path = Path(self.chrome_data_dir) / "Default" / ".."
            profiles = []
            for item in Path(self.chrome_data_dir).iterdir():
                if item.is_dir() and (item / "Preferences").exists():
                    prefs_file = item / "Preferences"
                    try:
                        with open(prefs_file, "r") as f:
                            prefs = json.load(f)
                        name = prefs.get("profile", {}).get("name", item.name)
                        gaia_name = prefs.get("profile", {}).get("gaia_name", "")
                        email = prefs.get("profile", {}).get("gaia_info", {}).get("email", "")
                        profiles.append({
                            "folder": item.name,
                            "name": name or gaia_name,
                            "email": email
                        })
                    except Exception:
                        profiles.append({"folder": item.name, "name": item.name, "email": ""})
            return {"success": True, "profiles": profiles}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_chrome_profile(self, profile_folder: str = "Default", url: str = "") -> Dict:
        """Open Chrome with specific profile."""
        try:
            cmd = [
                "google-chrome",
                f"--profile-directory={profile_folder}",
                "--no-first-run",
                "--no-default-browser-check"
            ]
            if url:
                cmd.append(url)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "profile": profile_folder, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_chrome_logged_in(self, url: str = "") -> Dict:
        """Open Chrome with logged-in profile (default profile)."""
        return self.open_chrome_profile("Default", url)

    # ==========================================
    # BROWSER TAB CONTROL
    # ==========================================

    def open_new_tab(self, url: str = "") -> Dict:
        """Open new tab in Chrome."""
        try:
            cmd = ["google-chrome", "--new-tab"]
            if url:
                cmd.append(url)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_in_current_tab(self, url: str) -> Dict:
        """Navigate current tab to URL."""
        try:
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def close_all_tabs(self) -> Dict:
        """Close Chrome windows opened by automation only (not user's browser)."""
        try:
            subprocess.run(["pkill", "-f", "google-chrome.*automation-user-data"], capture_output=True)
            return {"success": True, "output": "Automation Chrome tabs closed"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def close_current_tab(self) -> Dict:
        """Close current tab using keyboard shortcut."""
        try:
            subprocess.run(["xdotool", "key", "ctrl+w"], capture_output=True)
            return {"success": True, "output": "Current tab closed"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def switch_tab(self, tab_number: int) -> Dict:
        """Switch to specific tab (1-based)."""
        try:
            if 1 <= tab_number <= 8:
                subprocess.run(["xdotool", "key", f"alt+{tab_number}"], capture_output=True)
            elif tab_number == 9:
                subprocess.run(["xdotool", "key", "alt+9"], capture_output=True)
            return {"success": True, "tab": tab_number}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def next_tab(self) -> Dict:
        """Switch to next tab."""
        try:
            subprocess.run(["xdotool", "key", "ctrl+Tab"], capture_output=True)
            return {"success": True, "output": "Switched to next tab"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def previous_tab(self) -> Dict:
        """Switch to previous tab."""
        try:
            subprocess.run(["xdotool", "key", "ctrl+shift+Tab"], capture_output=True)
            return {"success": True, "output": "Switched to previous tab"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def new_window(self, url: str = "") -> Dict:
        """Open new Chrome window."""
        try:
            cmd = ["google-chrome", "--new-window"]
            if url:
                cmd.append(url)
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # EMAIL AUTOMATION (Gmail)
    # ==========================================

    def compose_email_gmail(self, to: str, subject: str, body: str) -> Dict:
        """Open Gmail compose with pre-filled fields."""
        try:
            # Gmail compose URL with pre-filled fields
            params = f"?to={to}&su={subject}&body={body}"
            url = f"https://mail.google.com/mail/?view=cm&fs=1{params}"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "to": to, "subject": subject, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def send_email_gmail(self, to: str, subject: str, body: str) -> Dict:
        """Send email via Gmail API (requires setup)."""
        try:
            # For now, open Gmail compose window
            result = self.compose_email_gmail(to, subject, body)
            return {
                "success": True,
                "to": to,
                "subject": subject,
                "message": "Gmail compose window opened. Click Send to send email.",
                "url": result.get("url", "")
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def send_email_smtp(self, to: str, subject: str, body: str, smtp_server: str = "smtp.gmail.com", smtp_port: int = 587, sender_email: str = "", sender_password: str = "") -> Dict:
        """Send email via SMTP (requires app password)."""
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart

            if not sender_email or not sender_password:
                return {"success": False, "error": "sender_email and sender_password required"}

            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = to
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain"))

            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.send_message(msg)

            return {"success": True, "to": to, "subject": subject, "message": "Email sent!"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # WHATSAPP AUTOMATION (Browser)
    # ==========================================

    def open_whatsapp_web(self) -> Dict:
        """Open WhatsApp Web in browser."""
        try:
            url = "https://web.whatsapp.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_whatsapp_chat(self, phone: str = "", name: str = "") -> Dict:
        """Open WhatsApp chat with specific contact."""
        try:
            if phone:
                # Clean phone number
                phone = phone.replace("+", "").replace(" ", "").replace("-", "")
                url = f"https://web.whatsapp.com/send?phone={phone}"
            elif name:
                url = f"https://web.whatsapp.com/send?text=&phone="
            else:
                url = "https://web.whatsapp.com"

            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "phone": phone, "name": name, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # COMMON WEBSITES
    # ==========================================

    def open_youtube(self, search: str = "") -> Dict:
        """Open YouTube (with optional search)."""
        try:
            if search:
                url = f"https://www.youtube.com/results?search_query={search.replace(' ', '+')}"
            else:
                url = "https://www.youtube.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_google(self, search: str = "") -> Dict:
        """Open Google (with optional search)."""
        try:
            if search:
                url = f"https://www.google.com/search?q={search.replace(' ', '+')}"
            else:
                url = "https://www.google.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_gmail(self) -> Dict:
        """Open Gmail."""
        try:
            url = "https://mail.google.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_github(self) -> Dict:
        """Open GitHub."""
        try:
            url = "https://github.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_chatgpt(self) -> Dict:
        """Open ChatGPT."""
        try:
            url = "https://chat.openai.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_twitter(self) -> Dict:
        """Open Twitter/X."""
        try:
            url = "https://twitter.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_facebook(self) -> Dict:
        """Open Facebook."""
        try:
            url = "https://www.facebook.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_instagram(self) -> Dict:
        """Open Instagram."""
        try:
            url = "https://www.instagram.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_linkedin(self) -> Dict:
        """Open LinkedIn."""
        try:
            url = "https://www.linkedin.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_website(self, url: str) -> Dict:
        """Open any website."""
        try:
            if not url.startswith(("http://", "https://")):
                url = "https://" + url
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # BOOKMARKS & HISTORY
    # ==========================================

    def get_chrome_bookmarks(self) -> Dict:
        """Read Chrome bookmarks."""
        try:
            bookmarks_path = Path(self.chrome_data_dir) / "Default" / "Bookmarks"
            if not bookmarks_path.exists():
                return {"success": False, "error": "Bookmarks not found"}
            with open(bookmarks_path, "r") as f:
                bookmarks = json.load(f)

            result = []
            def extract_bookmarks(node, folder=""):
                if node.get("type") == "url":
                    result.append({
                        "name": node.get("name", ""),
                        "url": node.get("url", ""),
                        "folder": folder
                    })
                elif node.get("type") == "folder":
                    for child in node.get("children", []):
                        extract_bookmarks(child, node.get("name", folder))

            for root in bookmarks.get("roots", {}).values():
                if isinstance(root, dict):
                    extract_bookmarks(root)

            return {"success": True, "bookmarks": result, "count": len(result)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_bookmarks(self, query: str) -> Dict:
        """Search bookmarks by name or URL."""
        try:
            all_bookmarks = self.get_chrome_bookmarks()
            if not all_bookmarks.get("success"):
                return all_bookmarks

            query_lower = query.lower()
            matches = [
                b for b in all_bookmarks["bookmarks"]
                if query_lower in b["name"].lower() or query_lower in b["url"].lower()
            ]
            return {"success": True, "matches": matches, "count": len(matches)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # BROWSER HISTORY
    # ==========================================

    def get_chrome_history(self, limit: int = 20) -> Dict:
        """Read Chrome browsing history."""
        try:
            history_path = Path(self.chrome_data_dir) / "Default" / "History"
            if not history_path.exists():
                return {"success": False, "error": "History not found"}

            # Copy to temp to avoid lock issues
            import shutil
            temp_path = "/tmp/chrome_history_copy"
            shutil.copy2(str(history_path), temp_path)

            # Use sqlite3 to read
            import sqlite3
            conn = sqlite3.connect(temp_path)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT url, title, visit_count, last_visit_time
                FROM urls
                ORDER BY last_visit_time DESC
                LIMIT ?
            """, (limit,))
            rows = cursor.fetchall()
            conn.close()
            os.remove(temp_path)

            history = [
                {"url": r[0], "title": r[1], "visits": r[2]}
                for r in rows
            ]
            return {"success": True, "history": history, "count": len(history)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ==========================================
    # QUICK ACTIONS
    # ==========================================

    def search_google(self, query: str) -> Dict:
        """Quick Google search."""
        return self.open_google(query)

    def play_youtube(self, query: str) -> Dict:
        """Play YouTube video."""
        return self.open_youtube(query)

    def open_maps(self, query: str = "") -> Dict:
        """Open Google Maps."""
        try:
            if query:
                url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"
            else:
                url = "https://www.google.com/maps"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_translate(self, text: str = "") -> Dict:
        """Open Google Translate."""
        try:
            if text:
                url = f"https://translate.google.com/?sl=auto&tl=en&text={text.replace(' ', '%20')}"
            else:
                url = "https://translate.google.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_drive(self) -> Dict:
        """Open Google Drive."""
        try:
            url = "https://drive.google.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_calendar(self) -> Dict:
        """Open Google Calendar."""
        try:
            url = "https://calendar.google.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_docs(self) -> Dict:
        """Open Google Docs."""
        try:
            url = "https://docs.google.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def open_sheets(self) -> Dict:
        """Open Google Sheets."""
        try:
            url = "https://sheets.google.com"
            subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {"success": True, "url": url}
        except Exception as e:
            return {"success": False, "error": str(e)}


# Singleton instance
browser = BrowserAutomation()
