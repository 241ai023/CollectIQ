"""Centralized filesystem paths for packaged resources and local user data."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from collectiq.core.config import DATABASE_DIR_NAME, DATABASE_FILENAME


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller frozen executable."""
    return bool(getattr(sys, "frozen", False))


def get_package_root() -> Path:
    """Return the root directory of the ``collectiq`` package."""
    return Path(__file__).resolve().parent.parent


def get_resource_root() -> Path:
    """Return the directory containing read-only bundled application resources.

    Works consistently from source, editable installs, installed wheels, and
    PyInstaller one-folder bundles regardless of the current working directory.
    """
    if is_frozen():
        bundle_root = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        packaged = bundle_root / "collectiq" / "resources"
        if packaged.exists():
            return packaged
        return bundle_root
    return get_package_root() / "resources"


def get_models_dir() -> Path:
    """Return the directory containing the bundled baseline LSTM model."""
    return get_resource_root() / "models"


def get_model_path() -> Path:
    """Return the path to the bundled NumPy LSTM weights archive."""
    return get_models_dir() / "model.npz"


def get_metrics_path() -> Path:
    """Return the path to the bundled baseline evaluation metrics JSON."""
    return get_models_dir() / "metrics.json"


def get_icons_dir() -> Path:
    """Return the directory containing application icons."""
    return get_resource_root() / "icons"


def get_icon_path() -> Path:
    """Return the path to the Windows application icon file."""
    return get_icons_dir() / "CollectIQ.ico"


def get_demo_audio_dir() -> Path:
    """Return the directory containing pre-rendered offline demo WAV clips."""
    return get_resource_root() / "demo_audio"


def get_samples_dir() -> Path:
    """Return the directory containing synthetic sample debtor report PDFs."""
    return get_resource_root() / "samples"


def get_sample_path(filename: str) -> Path:
    """Return the full path to a named sample PDF inside bundled resources."""
    return get_samples_dir() / filename


def get_user_data_dir(create: bool = False) -> Path:
    """Return the mutable per-user data directory (``%LOCALAPPDATA%\\CollectIQ``)."""
    base = Path(os.getenv("LOCALAPPDATA", Path.home()))
    folder = base / DATABASE_DIR_NAME
    if create:
        folder.mkdir(parents=True, exist_ok=True)
    return folder


def get_database_path(create_dir: bool = False) -> Path:
    """Return the path to the persistent local SQLite database."""
    return get_user_data_dir(create=create_dir) / DATABASE_FILENAME
