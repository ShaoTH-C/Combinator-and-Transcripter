"""Persistent settings stored as JSON in the user's app data directory."""

import json
import os
import sys

if sys.platform == "win32":
    _APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                            "CombinatorTranscriber")
else:
    _APP_DIR = os.path.join(os.path.expanduser("~"), ".combinator-transcriber")

SETTINGS_PATH = os.path.join(_APP_DIR, "settings.json")

_DEFAULTS = {
    # Combiner
    "combiner_output_dir": "",
    "combiner_max_words": "50000",
    # Transcriber
    "transcriber_output_dir": "",
    "transcriber_model": "medium",
    "transcriber_model_dir": os.path.join(os.path.expanduser("~"),
                                           ".cache", "huggingface", "hub"),
}

_cache: dict | None = None


def _ensure_dir():
    os.makedirs(_APP_DIR, exist_ok=True)


def load() -> dict:
    """Load settings from disk, merging with defaults."""
    global _cache
    if _cache is not None:
        return _cache

    settings = dict(_DEFAULTS)
    if os.path.exists(SETTINGS_PATH):
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                stored = json.load(f)
            settings.update(stored)
        except (json.JSONDecodeError, OSError):
            pass
    _cache = settings
    return _cache


def save(key: str, value: str):
    """Save a single setting to disk."""
    settings = load()
    settings[key] = value
    _ensure_dir()
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


def get(key: str) -> str:
    """Get a single setting value."""
    return load().get(key, _DEFAULTS.get(key, ""))
