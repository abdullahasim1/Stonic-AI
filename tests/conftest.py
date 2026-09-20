"""Pytest configuration for Jarvis AI tests."""
import sys
import os
import asyncio

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Allow async tests without explicit @pytest.mark.asyncio
pytest_plugins = []
