import sys
import os
from pathlib import Path


def resource_path(relative: str) -> Path:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return Path(base) / relative


def user_data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    d = base / "Repackr"
    d.mkdir(parents=True, exist_ok=True)
    return d


def games_dir() -> Path:
    d = user_data_dir() / "games"
    d.mkdir(parents=True, exist_ok=True)
    return d


def downloads_dir() -> Path:
    d = user_data_dir() / "downloads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def aria2_bin() -> Path:
    name = "aria2c.exe" if sys.platform == "win32" else "aria2c"
    return resource_path(f"bin/{name}")
