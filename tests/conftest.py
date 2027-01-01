"""Shared fixtures for the tool tests.

The tools in game_studio/tools.py are plain Python, but importing the
game_studio package also imports agent.py, which needs Google ADK and a
Gemini model. These tests load tools.py on its own, so they run without
ADK, an API key or network access.
"""

import importlib.util
import random
from pathlib import Path

import pytest

TOOLS_PATH = Path(__file__).resolve().parent.parent / "game_studio" / "tools.py"


def _load_tools():
    spec = importlib.util.spec_from_file_location("game_studio_tools", TOOLS_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def tools(tmp_path, monkeypatch):
    """The tools module, writing to a temporary game_output folder."""
    module = _load_tools()
    monkeypatch.setattr(module, "OUTPUT_DIR", tmp_path / "game_output")
    return module


@pytest.fixture(autouse=True)
def _seed_random():
    """Make the Monte Carlo tools repeatable from test to test."""
    random.seed(1234)
