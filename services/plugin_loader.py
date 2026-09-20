"""
Dynamic Plugin Loader — Runtime Extension System
=================================================
Discover, load, unload, and hook into Python plugins.
Plugins are .py files in a plugins/ dir with optional register()/unregister().
"""

import ast
import importlib
import importlib.util
import sys
import types
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Plugin:
    """Metadata for a discovered plugin."""
    name: str
    version: str
    description: str
    author: str
    module_path: Path
    enabled: bool = True
    loaded_at: Optional[datetime] = None
    _module: Optional[types.ModuleType] = field(default=None, repr=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "author": self.author,
            "module_path": str(self.module_path),
            "enabled": self.enabled,
            "loaded_at": self.loaded_at.isoformat() if self.loaded_at else None,
        }


class PluginLoader:
    """Discovers, loads, and manages plugins at runtime."""

    def __init__(self, plugin_dir: str = "plugins"):
        self._plugin_dir = Path(plugin_dir)
        self._plugins: Dict[str, Plugin] = {}
        self._loaded: Dict[str, types.ModuleType] = {}

    @property
    def plugin_dir(self) -> Path:
        return self._plugin_dir

    def discover(self, plugin_dir: Optional[str] = None) -> List[Plugin]:
        """Scan directory for .py files, extract docstring metadata."""
        if plugin_dir is not None:
            self._plugin_dir = Path(plugin_dir)

        self._plugins.clear()
        if not self._plugin_dir.exists():
            return []

        for py_file in sorted(self._plugin_dir.glob("*.py")):
            if py_file.name.startswith("_"):
                continue
            meta = self._parse_metadata(py_file)
            self._plugins[meta.name] = meta

        return list(self._plugins.values())

    def load_plugin(self, module_name: str) -> Plugin:
        """Import a discovered plugin and call its register() if present."""
        if module_name not in self._plugins:
            raise KeyError(f"Plugin '{module_name}' not discovered. Run discover() first.")

        plugin = self._plugins[module_name]
        spec = importlib.util.spec_from_file_location(
            f"plugin_{module_name}", plugin.module_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)

        if hasattr(module, "register") and callable(module.register):
            module.register()

        plugin._module = module
        plugin.loaded_at = datetime.now()
        self._loaded[module_name] = module
        return plugin

    def unload_plugin(self, module_name: str) -> None:
        """Call unregister() if present, then remove from sys.modules."""
        if module_name not in self._loaded:
            raise KeyError(f"Plugin '{module_name}' is not loaded.")

        module = self._loaded[module_name]
        if hasattr(module, "unregister") and callable(module.unregister):
            module.unregister()

        mod_key = f"plugin_{module_name}"
        sys.modules.pop(mod_key, None)
        del self._loaded[module_name]
        self._plugins[module_name]._module = None
        self._plugins[module_name].loaded_at = None

    def reload_plugin(self, module_name: str) -> Plugin:
        """Unload then load a plugin, refreshing its code from disk."""
        if module_name in self._loaded:
            self.unload_plugin(module_name)
        return self.load_plugin(module_name)

    def list_plugins(self) -> List[Dict[str, Any]]:
        """Return all discovered plugins with their status."""
        result = []
        for name, plugin in self._plugins.items():
            info = plugin.to_dict()
            info["loaded"] = name in self._loaded
            result.append(info)
        return result

    def get_plugin(self, name: str) -> Optional[Dict[str, Any]]:
        """Return info for a specific plugin, or None."""
        plugin = self._plugins.get(name)
        if plugin is None:
            return None
        info = plugin.to_dict()
        info["loaded"] = name in self._loaded
        return info

    def execute_hook(self, hook_name: str, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        """Call a named function on all loaded plugins that define it."""
        results = {}
        for name, module in self._loaded.items():
            fn = getattr(module, hook_name, None)
            if fn is not None and callable(fn):
                results[name] = fn(*args, **kwargs)
        return results

    def _parse_metadata(self, path: Path) -> Plugin:
        """Extract name, version, description from a plugin's docstring."""
        content = path.read_text(encoding="utf-8", errors="replace")
        docstring = ""
        try:
            tree = ast.parse(content)
            docstring = ast.get_docstring(tree) or ""
        except Exception:
            pass

        lines = docstring.strip().splitlines()
        name = lines[0].strip() if lines else path.stem
        version = "0.1.0"
        description = ""
        author = ""

        for line in lines[1:]:
            low = line.strip().lower()
            if low.startswith("version:"):
                version = line.split(":", 1)[1].strip()
            elif low.startswith("author:"):
                author = line.split(":", 1)[1].strip()
            elif not description and line.strip():
                description = line.strip()

        return Plugin(
            name=name,
            version=version,
            description=description,
            author=author,
            module_path=path,
        )


plugin_loader = PluginLoader()
