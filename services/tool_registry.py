"""
Tool Registry — System Control Catalog for LLM Function Calling
================================================================
Converts all Stonic automation services (desktop, browser, phone, camera,
files, system) into JSON-schema tools that the LLM can call natively.

Each tool = one safe, typed, validated action. No raw shell from LLM.
"""

import asyncio
import inspect
import json
from functools import partial
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from services.config import config
from services.desktop_automation import DesktopAutomation
from services.browser_automation import BrowserAutomation
from services.whatsapp_integration import whatsapp
from services.notion_integration import notion_integration
from services.github_integration import github
from services.home_assistant_integration import home_assistant
from services.google_sheets_integration import google_sheets
from services.social_simple_bridge import social_simple  # noqa: F401 — used by handlers below
from services.vercel_integration import vercel
from services.linkedin_integration import linkedin


class ToolRegistry:
    """Single source of truth for every action Stonic can perform."""

    def __init__(self):
        self.desktop = DesktopAutomation()
        self.browser = BrowserAutomation()
        self._tools: Dict[str, Dict[str, Any]] = {}
        self._handlers: Dict[str, Callable] = {}
        self._build_catalog()

    # ==========================================================================
    # Catalog builder helpers
    # ==========================================================================

    def _register(
        self,
        name: str,
        description: str,
        handler: Callable,
        params: Optional[Dict[str, Dict[str, Any]]] = None,
        required: Optional[List[str]] = None,
        category: str = "system",
    ):
        """Register one tool with JSON-schema params."""
        params = params or {}
        required = required or []
        schema_params = {}
        for pname, pdef in params.items():
            prop: Dict[str, Any] = {"type": pdef.get("type", "string")}
            if "description" in pdef:
                prop["description"] = pdef["description"]
            if "enum" in pdef:
                prop["enum"] = pdef["enum"]
            if "default" in pdef:
                prop["default"] = pdef["default"]
            schema_params[pname] = prop

        self._tools[name] = {
            "name": name,
            "description": description,
            "category": category,
            "parameters": {
                "type": "object",
                "properties": schema_params,
                "required": required,
            },
        }
        self._handlers[name] = handler

    # ==========================================================================
    # Catalog — every controllable capability of the system
    # ==========================================================================

    def _build_catalog(self):
        d = self.desktop

        # ── Read-only (safe tier) ─────────────────────────────────────────────
        self._register(
            "read_file", "Read the contents of a text file on the laptop",
            d.read_file,
            {"path": {"type": "string", "description": "Absolute or ~ path of the file"}},
            required=["path"], category="files",
        )
        self._register(
            "list_folder", "List files and folders inside a directory",
            d.list_folder,
            {
                "path": {"type": "string", "description": "Directory path", "default": "~"},
                "show_hidden": {"type": "boolean", "description": "Include hidden files", "default": False},
            },
            category="files",
        )
        self._register(
            "search_files", "Search for files matching a name pattern inside a directory",
            d.search_files,
            {"path": {"type": "string"}, "pattern": {"type": "string", "description": "Glob pattern like *.py"}},
            required=["path", "pattern"], category="files",
        )
        self._register(
            "get_system_info", "Get live CPU, RAM, disk and battery health of the laptop",
            d.get_system_info, category="system",
        )
        self._register(
            "get_top_processes", "List the top resource-consuming processes",
            d.get_processes,
            {"limit": {"type": "integer", "description": "Number of processes", "default": 10}},
            category="system",
        )
        self._register(
            "take_screenshot", "Capture a screenshot of the current screen",
            d.take_screenshot,
            {"output_path": {"type": "string", "description": "Optional save path for the screenshot"}},
            category="system",
        )
        self._register(
            "get_clipboard", "Read the current clipboard text",
            d.get_clipboard, category="system",
        )
        self._register(
            "get_volume", "Get the current system volume percentage",
            d.get_volume, category="system",
        )
        self._register(
            "wifi_status", "Show current Wi-Fi connection status",
            d.wifi_status, category="system",
        )
        self._register(
            "list_wifi_networks", "Scan and list nearby Wi-Fi networks",
            d.list_wifi, category="system",
        )

        # ── App / browser control ─────────────────────────────────────────────
        self._register(
            "open_application", "Launch a desktop application (e.g. firefox, code, files)",
            d.open_app,
            {"app_name": {"type": "string", "description": "App name or command"}, "args": {"type": "array", "items": {"type": "string"}}},
            required=["app_name"], category="apps",
        )
        self._register(
            "close_application", "Close/kill a running application by name",
            d.close_app,
            {"app_name": {"type": "string"}},
            required=["app_name"], category="apps",
        )
        self._register(
            "focus_application", "Bring a running window to the foreground",
            d.focus_app,
            {"app_name": {"type": "string"}},
            required=["app_name"], category="apps",
        )
        self._register(
            "open_url", "Open any website URL in the default browser",
            d.open_url,
            {"url": {"type": "string"}},
            required=["url"], category="browser",
        )
        self._register(
            "open_chrome_profile", "Open Chrome with a specific logged-in profile",
            self.browser.open_chrome_profile,
            {
                "profile_folder": {"type": "string", "description": "Profile folder like Default, Profile 1", "default": "Default"},
                "url": {"type": "string", "description": "Optional URL to open"},
            },
            category="browser",
        )
        self._register(
            "get_chrome_profiles", "List all Chrome profiles with their names and emails",
            self.browser.get_chrome_profiles, category="browser",
        )
        self._register(
            "close_browser", "Close all windows of a browser",
            d.close_browser,
            {"browser": {"type": "string", "enum": ["chrome", "firefox"], "default": "chrome"}},
            category="browser",
        )

        # ── Mouse & Keyboard (desktop control) ──────────────────────────────
        self._register(
            "click_at", "Click at specific screen coordinates (x, y)",
            d.click_at,
            {
                "x": {"type": "integer", "description": "X coordinate"},
                "y": {"type": "integer", "description": "Y coordinate"},
                "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
            },
            required=["x", "y"], category="desktop",
        )
        self._register(
            "move_mouse", "Move mouse cursor to screen coordinates",
            d.move_mouse,
            {
                "x": {"type": "integer", "description": "X coordinate"},
                "y": {"type": "integer", "description": "Y coordinate"},
            },
            required=["x", "y"], category="desktop",
        )
        self._register(
            "type_text", "Type text at current cursor position",
            d.type_text,
            {
                "text": {"type": "string", "description": "Text to type"},
                "delay": {"type": "number", "description": "Delay between keystrokes in seconds", "default": 0.02},
            },
            required=["text"], category="desktop",
        )
        self._register(
            "press_key", "Press a single keyboard key (e.g. enter, space, tab, backspace, escape)",
            d.press_key,
            {"key": {"type": "string", "description": "Key name like enter, space, tab, etc."}},
            required=["key"], category="desktop",
        )
        self._register(
            "hotkey", "Press a key combination (e.g. ctrl+c, alt+tab, ctrl+shift+t)",
            d.hotkey,
            {"keys": {"type": "array", "items": {"type": "string"}, "description": "Keys to press together, e.g. ['ctrl', 'c']"}},
            required=["keys"], category="desktop",
        )
        self._register(
            "scroll", "Scroll mouse wheel up or down",
            d.scroll,
            {
                "direction": {"type": "string", "enum": ["up", "down"], "default": "down"},
                "amount": {"type": "integer", "description": "Number of scroll steps", "default": 5},
            },
            category="desktop",
        )

        # ── Write operations (cautious tier) ─────────────────────────────────
        self._register(
            "write_file", "Write or append text content to a file",
            d.write_file,
            {
                "path": {"type": "string"},
                "content": {"type": "string"},
                "append": {"type": "boolean", "default": False},
            },
            required=["path", "content"], category="files",
        )
        self._register(
            "create_folder", "Create a new directory",
            d.create_folder,
            {"path": {"type": "string"}},
            required=["path"], category="files",
        )
        self._register(
            "delete_file", "Delete a file or empty directory (confirmation required)",
            d.delete_file,
            {"path": {"type": "string"}},
            required=["path"], category="files",
        )
        self._register(
            "delete_folder", "Delete a folder and all its contents (confirmation required)",
            d.delete_folder,
            {
                "path": {"type": "string"},
                "recursive": {"type": "boolean", "default": True},
            },
            required=["path"], category="files",
        )
        self._register(
            "move_file", "Move or rename a file",
            d.move_file,
            {"source": {"type": "string"}, "destination": {"type": "string"}},
            required=["source", "destination"], category="files",
        )
        self._register(
            "copy_file", "Copy a file to a new location",
            d.copy_file,
            {"source": {"type": "string"}, "destination": {"type": "string"}},
            required=["source", "destination"], category="files",
        )
        self._register(
            "set_volume", "Set system output volume",
            d.set_volume,
            {"percent": {"type": "integer", "minimum": 0, "maximum": 100}},
            required=["percent"], category="system",
        )
        self._register(
            "set_clipboard", "Copy text to the system clipboard",
            d.set_clipboard,
            {"text": {"type": "string"}},
            required=["text"], category="system",
        )

        # ── Shell (cautious tier, guarded by risk engine) ─────────────────────
        self._register(
            "run_shell_command", "Run a safe Ubuntu shell command and return output (dangerous commands blocked)",
            d.run_command,
            {"cmd": {"type": "string"}, "timeout": {"type": "integer", "default": 30}},
            required=["cmd"], category="system",
        )

        # ── Phone (ADB) tools are attached by jarvis_agent at runtime ────────
        self._register(
            "check_phone_connection", "Check if the Android phone is connected via ADB",
            self._phone_not_available, category="phone",
        )

        # ── Integration Tools ─────────────────────────────────────────────
        # WhatsApp
        async def _smart_whatsapp_send(to: str, message: str):
            from services.whatsapp_simple_bridge import whatsapp_simple
            if await whatsapp_simple.ensure_connected():
                return await whatsapp_simple.send_to_contact_or_number(to, message)
            return await whatsapp.send_message(to, message)

        self._register(
            "whatsapp_send", "Send a WhatsApp message to a contact name (e.g. Ali, Mama) or phone number",
            _smart_whatsapp_send,
            {"to": {"type": "string", "description": "Contact name or phone number with country code"}, "message": {"type": "string"}},
            required=["to", "message"], category="integrations",
        )
        self._register(
            "whatsapp_history", "Get WhatsApp chat history for a phone number",
            whatsapp.get_chat_history,
            {"phone": {"type": "string"}},
            required=["phone"], category="integrations",
        )
        self._register(
            "whatsapp_unread", "Get unread WhatsApp messages",
            whatsapp.get_unread, category="integrations",
        )

        async def _smart_whatsapp_contacts(query: str = ""):
            from services.whatsapp_simple_bridge import whatsapp_simple
            if await whatsapp_simple.ensure_connected():
                if query:
                    return await whatsapp_simple.search_contacts(query)
                return await whatsapp_simple.get_frequent_contacts()
            return await whatsapp.get_contacts(query)

        self._register(
            "whatsapp_contacts", "Search or list WhatsApp contacts and recent chats by name or number",
            _smart_whatsapp_contacts,
            {"query": {"type": "string", "description": "Name, nickname, or number to search (leave empty for recent contacts)", "default": ""}},
            category="integrations",
        )

        # Notion
        self._register(
            "notion_search", "Search Notion pages and databases",
            notion_integration.search,
            {"query": {"type": "string", "description": "Search query"}, "filter_type": {"type": "string", "default": ""}},
            required=["query"], category="integrations",
        )
        self._register(
            "notion_get_page", "Get Notion page content",
            notion_integration.get_page,
            {"page_id": {"type": "string", "description": "Notion page ID"}},
            required=["page_id"], category="integrations",
        )
        self._register(
            "notion_create_page", "Create a new page in a Notion database",
            notion_integration.create_page,
            {"database_id": {"type": "string"}, "title": {"type": "string"}},
            required=["database_id", "title"], category="integrations",
        )
        self._register(
            "notion_query_db", "Query a Notion database",
            notion_integration.query_database,
            {"database_id": {"type": "string"}, "page_size": {"type": "integer", "default": 10}},
            required=["database_id"], category="integrations",
        )

        # GitHub
        self._register(
            "github_list_repos", "List your GitHub repositories",
            github.list_repos,
            {"sort": {"type": "string", "default": "updated"}, "per_page": {"type": "integer", "default": 10}},
            category="integrations",
        )
        self._register(
            "github_list_issues", "List issues in a GitHub repository",
            github.list_issues,
            {"repo": {"type": "string", "description": "owner/repo format"}, "state": {"type": "string", "default": "open"}},
            required=["repo"], category="integrations",
        )
        self._register(
            "github_create_issue", "Create a new GitHub issue",
            github.create_issue,
            {"repo": {"type": "string"}, "title": {"type": "string"}, "body": {"type": "string", "default": ""}},
            required=["repo", "title"], category="integrations",
        )
        self._register(
            "github_list_prs", "List pull requests in a GitHub repository",
            github.list_pulls,
            {"repo": {"type": "string"}, "state": {"type": "string", "default": "open"}},
            required=["repo"], category="integrations",
        )
        self._register(
            "github_commits", "Get recent commits in a GitHub repository",
            github.get_commits,
            {"repo": {"type": "string"}, "per_page": {"type": "integer", "default": 10}},
            required=["repo"], category="integrations",
        )

        # Home Assistant
        self._register(
            "ha_get_states", "Get all smart home device states",
            home_assistant.get_states,
            {"domain": {"type": "string", "description": "Filter by domain: light, switch, sensor, etc", "default": ""}},
            category="integrations",
        )
        self._register(
            "ha_toggle_light", "Turn on/off/toggle a smart light",
            home_assistant.toggle_light,
            {"entity_id": {"type": "string", "description": "light entity_id"}, "state": {"type": "string", "default": "toggle"}},
            required=["entity_id"], category="integrations",
        )
        self._register(
            "ha_toggle_switch", "Turn on/off/toggle a smart switch",
            home_assistant.toggle_switch,
            {"entity_id": {"type": "string"}, "state": {"type": "string", "default": "toggle"}},
            required=["entity_id"], category="integrations",
        )
        self._register(
            "ha_set_climate", "Set thermostat temperature",
            home_assistant.set_climate,
            {"entity_id": {"type": "string"}, "temperature": {"type": "number"}},
            required=["entity_id", "temperature"], category="integrations",
        )
        self._register(
            "ha_notify", "Send a notification via Home Assistant",
            home_assistant.send_notification,
            {"title": {"type": "string"}, "message": {"type": "string"}},
            required=["title", "message"], category="integrations",
        )

        # Google Sheets
        self._register(
            "sheets_read", "Read data from a Google Sheet",
            google_sheets.read_range,
            {"spreadsheet_id": {"type": "string"}, "range": {"type": "string", "default": "Sheet1!A1:Z100"}},
            required=["spreadsheet_id"], category="integrations",
        )
        self._register(
            "sheets_write", "Write data to a Google Sheet",
            google_sheets.write_range,
            {"spreadsheet_id": {"type": "string"}, "range": {"type": "string"}, "values": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}},
            required=["spreadsheet_id", "range", "values"], category="integrations",
        )
        self._register(
            "sheets_append", "Append rows to a Google Sheet",
            google_sheets.append_rows,
            {"spreadsheet_id": {"type": "string"}, "range": {"type": "string"}, "values": {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}},
            required=["spreadsheet_id", "range", "values"], category="integrations",
        )
        self._register(
            "sheets_create", "Create a new Google Spreadsheet",
            google_sheets.create_spreadsheet,
            {"title": {"type": "string"}},
            required=["title"], category="integrations",
        )

        # Instagram & Facebook (personal accounts via browser — no API keys)
        async def _instagram_dm(target: str, message: str):
            from services.social_simple_bridge import social_simple
            return await social_simple.dm("instagram", target, message)

        async def _instagram_notifications():
            from services.social_simple_bridge import social_simple
            return await social_simple.notifications("instagram")

        async def _instagram_feed():
            from services.social_simple_bridge import social_simple
            return await social_simple.feed("instagram")

        self._register(
            "instagram_dm", "Send an Instagram DM to a username (personal account, browser-based)",
            _instagram_dm,
            {"target": {"type": "string", "description": "Instagram username"}, "message": {"type": "string"}},
            required=["target", "message"], category="integrations",
        )
        self._register(
            "instagram_notifications", "Get Instagram notifications (personal account)",
            _instagram_notifications, category="integrations",
        )
        self._register(
            "instagram_feed", "Get Instagram feed posts (personal account)",
            _instagram_feed, category="integrations",
        )

        async def _facebook_dm(target: str, message: str):
            from services.social_simple_bridge import social_simple
            return await social_simple.dm("facebook", target, message)

        async def _facebook_notifications():
            from services.social_simple_bridge import social_simple
            return await social_simple.notifications("facebook")

        async def _facebook_feed():
            from services.social_simple_bridge import social_simple
            return await social_simple.feed("facebook")

        self._register(
            "facebook_dm", "Send a Facebook Messenger message (personal account, browser-based). Target = profile URL or username",
            _facebook_dm,
            {"target": {"type": "string", "description": "Facebook profile URL or username"}, "message": {"type": "string"}},
            required=["target", "message"], category="integrations",
        )
        self._register(
            "facebook_notifications", "Get Facebook notifications (personal account)",
            _facebook_notifications, category="integrations",
        )
        self._register(
            "facebook_feed", "Get Facebook feed posts (personal account)",
            _facebook_feed, category="integrations",
        )

        # YouTube (browser-based — no API key, includes playback control)
        async def _yt_play(query: str):
            from services.social_simple_bridge import social_simple
            return await social_simple.yt_play(query)

        async def _yt_search(query: str):
            from services.social_simple_bridge import social_simple
            return await social_simple.yt_search(query)

        async def _yt_control(control: str):
            from services.social_simple_bridge import social_simple
            return await social_simple.yt_control(control)

        async def _yt_now_playing():
            from services.social_simple_bridge import social_simple
            return await social_simple.yt_now_playing()

        self._register(
            "youtube_play", "Search YouTube and play the first result in browser",
            _yt_play,
            {"query": {"type": "string", "description": "Video search query"}},
            required=["query"], category="integrations",
        )
        self._register(
            "youtube_search", "Search YouTube videos and return top results (without playing)",
            _yt_search,
            {"query": {"type": "string"}},
            required=["query"], category="integrations",
        )
        self._register(
            "youtube_player_control", "Control YouTube playback: play, pause, toggle, next, previous, volume_up, volume_down, mute, fullscreen",
            _yt_control,
            {"control": {"type": "string", "enum": ["play", "pause", "toggle", "next", "previous", "volume_up", "volume_down", "mute", "fullscreen"]}},
            required=["control"], category="integrations",
        )
        self._register(
            "youtube_now_playing", "Get the currently playing YouTube video",
            _yt_now_playing, category="integrations",
        )

        # Vercel
        self._register(
            "vercel_projects", "List Vercel projects",
            vercel.list_projects,
            {"limit": {"type": "integer", "default": 20}},
            category="integrations",
        )
        self._register(
            "vercel_deployments", "List recent Vercel deployments",
            vercel.list_deployments,
            {"project_id": {"type": "string", "default": ""}, "limit": {"type": "integer", "default": 10}},
            category="integrations",
        )
        self._register(
            "vercel_deploy", "Create a new Vercel deployment",
            vercel.create_deploy,
            {"project_id": {"type": "string"}, "name": {"type": "string"}},
            required=["project_id", "name"], category="integrations",
        )

        # LinkedIn
        self._register(
            "linkedin_profile", "Get LinkedIn profile",
            linkedin.get_profile, category="integrations",
        )
        self._register(
            "linkedin_posts", "Get recent LinkedIn posts",
            linkedin.get_posts,
            {"limit": {"type": "integer", "default": 10}},
            category="integrations",
        )
        self._register(
            "linkedin_create_post", "Create a LinkedIn post",
            linkedin.create_post,
            {"text": {"type": "string", "description": "Post content"}, "visibility": {"type": "string", "default": "PUBLIC"}},
            required=["text"], category="integrations",
        )
        self._register(
            "linkedin_like", "Like a LinkedIn post",
            linkedin.like_post,
            {"post_id": {"type": "string"}},
            required=["post_id"], category="integrations",
        )

    def _phone_not_available(self, *args, **kwargs):
        return {
            "success": False,
            "error": "Phone control not attached yet. Connect ADB first.",
        }

    def attach_phone_tools(self, phone_controller: Any):
        """Dynamically attach ADB phone-control handlers from jarvis_agent."""
        phone_methods = {
            "connect_wireless": "Connect the Android phone over Wi-Fi ADB",
            "unlock_phone": "Send swipe + PIN unlock sequence to the phone",
            "send_whatsapp_message": "Send a WhatsApp message to a number via the phone",
            "read_notifications": "Read recent notifications from the phone",
            "read_sms": "Read recent SMS messages from the phone",
            "take_phone_screenshot": "Capture a screenshot from the phone screen",
        }
        for name, desc in phone_methods.items():
            fn = getattr(phone_controller, name, None)
            if fn and callable(fn):
                # Replace stub
                self._handlers.pop("check_phone_connection", None)
                self._register(
                    name, desc, fn, category="phone",
                    params={"payload": {"type": "object", "description": "Method arguments"}},
                )

    # ==========================================================================
    # LLM-facing APIs
    # ==========================================================================

    def get_tools_for_llm(self, categories: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Return tools in OpenAI/Groq/Gemini function-calling format."""
        tools = []
        for name, tool in self._tools.items():
            if categories and tool["category"] not in categories:
                continue
            tools.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": tool["parameters"],
                },
            })
        return tools[: config.function_calling.MAX_TOOLS_PER_REQUEST]

    def get_tool_names(self) -> List[str]:
        return list(self._tools.keys())

    def has_tool(self, name: str) -> bool:
        return name in self._handlers

    async def execute_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a registered tool with its arguments. Always returns a dict."""
        handler = self._handlers.get(name)
        if not handler:
            return {"success": False, "error": f"Unknown tool: {name}"}
        
        # SECURITY: Validate argument sizes to prevent abuse
        MAX_ARG_SIZE = 50_000  # 50KB max per string argument
        for k, v in arguments.items():
            if isinstance(v, str) and len(v) > MAX_ARG_SIZE:
                return {"success": False, "error": f"Argument '{k}' too large ({len(v)} chars, max {MAX_ARG_SIZE})"}
        
        try:
            if asyncio.iscoroutinefunction(handler):
                result = await handler(**arguments)
            else:
                result = await asyncio.to_thread(handler, **arguments)
            if isinstance(result, dict):
                return result
            return {"success": True, "output": str(result)}
        except TypeError as e:
            # Param mismatch — retry with single positional payload
            try:
                if asyncio.iscoroutinefunction(handler):
                    result = await handler(arguments)
                else:
                    result = await asyncio.to_thread(handler, arguments)
                return result if isinstance(result, dict) else {"success": True, "output": str(result)}
            except Exception:
                return {"success": False, "error": f"Invalid arguments for {name}: {e}"}
        except Exception as e:
            return {"success": False, "error": f"{name} failed: {e}"}

    def get_stats(self) -> Dict[str, Any]:
        by_cat: Dict[str, int] = {}
        for t in self._tools.values():
            by_cat[t["category"]] = by_cat.get(t["category"], 0) + 1
        return {"total_tools": len(self._tools), "by_category": by_cat}


# Global singleton
tool_registry = ToolRegistry()
