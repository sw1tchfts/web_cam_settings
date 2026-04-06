"""Preset management for webcam color correction settings."""

import json
import os

PRESETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "presets")

DEFAULT_SETTINGS = {
    "brightness": 0,
    "contrast": 1.0,
    "saturation": 1.0,
    "hue_shift": 0,
    "gamma": 1.0,
    "white_balance": 6500,
    "r_gain": 1.0,
    "g_gain": 1.0,
    "b_gain": 1.0,
}


def get_default_settings():
    """Return a copy of the default settings."""
    return DEFAULT_SETTINGS.copy()


def save_preset(name, settings):
    """Save settings to a JSON preset file. Returns the file path."""
    os.makedirs(PRESETS_DIR, exist_ok=True)
    path = os.path.join(PRESETS_DIR, f"{name}.json")
    with open(path, "w") as f:
        json.dump(settings, f, indent=2)
    return path


def load_preset(name):
    """Load a preset by name. Missing keys get default values."""
    path = os.path.join(PRESETS_DIR, f"{name}.json")
    with open(path) as f:
        loaded = json.load(f)
    return {**DEFAULT_SETTINGS, **loaded}


def list_presets():
    """Return sorted list of available preset names."""
    if not os.path.isdir(PRESETS_DIR):
        return []
    return sorted(
        os.path.splitext(f)[0]
        for f in os.listdir(PRESETS_DIR)
        if f.endswith(".json")
    )


def delete_preset(name):
    """Delete a preset file. Returns True if deleted, False if not found."""
    path = os.path.join(PRESETS_DIR, f"{name}.json")
    if os.path.exists(path):
        os.remove(path)
        return True
    return False
