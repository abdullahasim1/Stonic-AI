"""Tests for Plugin Loader — Dynamic plugin discovery and execution."""
import sys
import os
import pytest
import importlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.plugin_loader import PluginLoader, Plugin


SAMPLE_PLUGIN = '''\
"""
My Test Plugin
Version: 1.2.3
Author: TestBot

A sample test plugin.
"""

def register():
    pass

def unregister():
    pass

def on_startup():
    return "started"
'''


@pytest.fixture
def loader(tmp_path):
    """Create a PluginLoader pointing at a temp plugins dir."""
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()
    return PluginLoader(plugin_dir=str(plugin_dir))


@pytest.fixture
def sample_plugin_file(loader):
    """Write a sample plugin .py file into the loader's plugin dir."""
    path = loader.plugin_dir / "my_test_plugin.py"
    path.write_text(SAMPLE_PLUGIN)
    return path


def test_discover_finds_plugins(loader, sample_plugin_file):
    plugins = loader.discover()
    assert len(plugins) == 1
    assert plugins[0].name == "My Test Plugin"
    assert plugins[0].version == "1.2.3"
    assert plugins[0].author == "TestBot"
    assert plugins[0].description == "A sample test plugin."


def test_discover_skips_underscore_files(loader):
    (loader.plugin_dir / "_internal.py").write_text('"""Skip me."""\n')
    (loader.plugin_dir / "real.py").write_text('"""Real Plugin.\n"""')
    plugins = loader.discover()
    names = [p.name for p in plugins]
    assert "_internal" not in names
    assert len(plugins) == 1


def test_discover_empty_dir(loader):
    plugins = loader.discover()
    assert plugins == []


def test_load_plugin(loader, sample_plugin_file):
    loader.discover()
    plugin = loader.load_plugin("My Test Plugin")
    assert plugin.loaded_at is not None
    assert "My Test Plugin" in loader._loaded


def test_unload_plugin(loader, sample_plugin_file):
    loader.discover()
    loader.load_plugin("My Test Plugin")
    loader.unload_plugin("My Test Plugin")
    assert "My Test Plugin" not in loader._loaded
    assert loader._plugins["My Test Plugin"].loaded_at is None


def test_unload_raises_on_missing(loader):
    with pytest.raises(KeyError):
        loader.unload_plugin("Nonexistent")


def test_list_plugins(loader, sample_plugin_file):
    loader.discover()
    listed = loader.list_plugins()
    assert len(listed) == 1
    assert listed[0]["name"] == "My Test Plugin"
    assert listed[0]["loaded"] is False

    loader.load_plugin("My Test Plugin")
    listed = loader.list_plugins()
    assert listed[0]["loaded"] is True


def test_get_plugin(loader, sample_plugin_file):
    loader.discover()
    info = loader.get_plugin("My Test Plugin")
    assert info is not None
    assert info["name"] == "My Test Plugin"
    assert info["loaded"] is False

    assert loader.get_plugin("Nonexistent") is None


def test_execute_hook(loader, sample_plugin_file):
    loader.discover()
    loader.load_plugin("My Test Plugin")
    results = loader.execute_hook("on_startup")
    assert results["My Test Plugin"] == "started"


def test_execute_hook_skips_missing(loader, sample_plugin_file):
    loader.discover()
    loader.load_plugin("My Test Plugin")
    results = loader.execute_hook("nonexistent_hook")
    assert results == {}


def test_reload_plugin(loader, sample_plugin_file):
    loader.discover()
    loader.load_plugin("My Test Plugin")
    old_time = loader._plugins["My Test Plugin"].loaded_at

    plugin = loader.reload_plugin("My Test Plugin")
    assert plugin.loaded_at > old_time
    assert "My Test Plugin" in loader._loaded
