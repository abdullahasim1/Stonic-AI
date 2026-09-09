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
