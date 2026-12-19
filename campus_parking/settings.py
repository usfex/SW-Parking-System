"""Where the desktop application and the website keep their data."""

import os
from pathlib import Path


def data_folder() -> Path:
    """Both versions use this folder, so they show the same records on one computer."""
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share"
    folder = Path(base) / "SmartCampusParking"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def default_database() -> Path:
    return data_folder() / "parking.db"
